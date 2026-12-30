"""Extract the embedded PDF text layer in original page coordinates."""

from __future__ import annotations

import math
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Literal
from unicodedata import combining
from uuid import UUID

from pdfminer.converter import PDFPageAggregator
from pdfminer.layout import (
    LAParams,
    LTChar,
    LTFigure,
    LTPage,
    LTTextLine,
    LTTextLineHorizontal,
    LTTextLineVertical,
)
from pdfminer.pdfcolor import PDFColorSpace
from pdfminer.pdfdevice import PDFTextSeq
from pdfminer.pdfinterp import (
    PDFGraphicState,
    PDFPageInterpreter,
    PDFResourceManager,
    PDFTextState,
)
from pdfminer.pdfpage import PDFPage
from pdfminer.pdftypes import resolve1
from pdfminer.psexceptions import PSException
from pdfminer.utils import MATRIX_IDENTITY, Rect, parse_rect

from .contracts import ContractModel
from .document import BoundingBox, DocumentPage, ExtractedDocument, Paragraph, Position

ReviewReason = Literal["empty", "unreadable", "invisible_text"]
_UNDECODED = re.compile(
    r"\(cid:\d+\)|[\ufffd\x00-\x08\x0b\x0e-\x1f\x7f-\x9f\ud800-\udfff\ue000-\uf8ff]"
)


class PageReview(ContractModel, frozen=True):
    pdf_page: Position
    reason: ReviewReason
    extraction_failed: bool = False


class PageTextResult(ContractModel, frozen=True):
    """The source layout and the physical pages that require inspection."""

    document: ExtractedDocument
    reviews: tuple[PageReview, ...]


def has_undecoded_text(text: str) -> bool:
    """Check extracted or recognized text for missing glyphs and invalid characters."""
    return _UNDECODED.search(text) is not None


class _TextLayer(PDFPageAggregator):
    """Remember text that the PDF viewer does not paint, including hidden OCR."""

    invisible = False

    def render_string(
        self,
        textstate: PDFTextState,
        seq: PDFTextSeq,
        ncs: PDFColorSpace,
        graphicstate: PDFGraphicState,
    ) -> None:
        before = len(self.cur_item)
        super().render_string(textstate, seq, ncs, graphicstate)
        if textstate.render in (3, 7) and len(self.cur_item) > before:
            self.invisible = True


def _characters(layout: LTPage | LTFigure) -> Iterator[LTChar]:
    for item in layout:
        if isinstance(item, LTChar):
            yield item
        elif isinstance(item, LTFigure):
            yield from _characters(item)


def _lines(layout: LTPage) -> Iterator[LTTextLine]:
    characters = list(_characters(layout))
    if not characters:
        return

    # Group adjacent characters without sorting the page into reading order.
    current = None
    for line in layout.group_objects(LAParams(detect_vertical=True), characters):
        if isinstance(current, LTTextLineVertical) and isinstance(line, LTTextLineHorizontal):
            # An isolated variable can pull the first letter of the next line
            # into a vertical run. Recheck only runs that join that baseline.
            column = [c for c in current if isinstance(c, LTChar)]
            last = column[-1]
            if (
                all(c.upright for c in column)
                and last.voverlap(line) > last.height / 2
                and abs(last.x1 - line.x0) < last.width
            ):
                row = [c for c in line if isinstance(c, LTChar)]
                *separate, current = layout.group_objects(LAParams(), column + row)
                yield from separate
                continue
        if current is not None:
            # Two zero-width Vietnamese marks can split a single vowel across lines.
            text = line.get_text()
            if (
                text
                and combining(text[0])
                and current.is_hoverlap(line)
                and current.is_voverlap(line)
            ):
                current.add(line)
                continue
            yield current
        current = line
    if current is not None:
        yield current


def _box(rect: Rect) -> BoundingBox | None:
    x0, y0, x1, y1 = rect
    if x0 >= x1 or y0 >= y1 or not all(map(math.isfinite, rect)):
        return None
    return BoundingBox(x0=x0, y0=y0, x1=x1, y1=y1)


def _page_bounds(page: PDFPage) -> BoundingBox | None:
    # pdfminer substitutes US Letter for missing or malformed media boxes.
    try:
        values = resolve1(page.attrs["MediaBox"])
        return _box(parse_rect(resolve1(value) for value in values))
    except (PSException, KeyError, TypeError, ValueError):
        return None


def read_page_lines(
    page: PDFPage, resources: PDFResourceManager
) -> tuple[dict[int, LTTextLine], bool]:
    """Keep glyph positions by source index and report any invisible text."""
    layer = _TextLayer(resources)
    with layer:
        # process_page would rotate and translate the media box to a zero origin.
        layer.begin_page(page, MATRIX_IDENTITY)
        PDFPageInterpreter(resources, layer).render_contents(page.resources, page.contents)
        layer.end_page(page)
        lines = {
            index: line
            for index, line in enumerate(_lines(layer.get_result()), start=1)
            if line.get_text().strip()
        }
    return lines, layer.invisible


def _read_page(
    page: PDFPage, resources: PDFResourceManager
) -> tuple[tuple[Paragraph, ...], ReviewReason | None]:
    lines, invisible = read_page_lines(page, resources)
    blocks = tuple(
        Paragraph(source_index=index, text=line.get_text(), bbox=_box(line.bbox))
        for index, line in lines.items()
    )

    if not blocks:
        return (), "empty"
    if not any(char.isalnum() for block in blocks for char in block.text):
        return blocks, "unreadable"
    if any(block.bbox is None or has_undecoded_text(block.text) for block in blocks):
        return blocks, "unreadable"
    return blocks, "invisible_text" if invisible else None


def extract_page_text(
    path: str | Path,
    *,
    document_id: UUID,
    version_id: UUID,
    previous: ExtractedDocument | None = None,
) -> PageTextResult:
    """Keep one entry per physical page, including pages requiring manual review."""
    resources = PDFResourceManager()
    pages = []
    reviews = []
    with Path(path).open("rb") as stream:
        source = PDFPage.get_pages(stream, caching=False, check_extractable=True)
        for number, page in enumerate(source, start=1):
            bounds = _page_bounds(page)
            rotation = page.rotate if page.rotate in (0, 90, 180, 270) else None
            extraction_failed = False
            try:
                blocks, reason = _read_page(page, resources)
            except (PSException, ArithmeticError, LookupError, TypeError, ValueError):
                blocks, reason = (), "unreadable"
                extraction_failed = True
            pages.append(
                DocumentPage(pdf_page=number, bounds=bounds, rotation=rotation, blocks=blocks)
            )
            if bounds is None or rotation is None:
                reason = "unreadable"
            if reason is not None:
                reviews.append(
                    PageReview(pdf_page=number, reason=reason, extraction_failed=extraction_failed)
                )

    if not pages:
        raise ValueError("PDF contains no pages")
    document = ExtractedDocument(
        document_id=document_id, version_id=version_id, pages=tuple(pages)
    )
    if previous is not None:
        document = document.reuse_source_ids(previous)
    return PageTextResult(document=document, reviews=tuple(reviews))
