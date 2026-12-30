"""Replace lines in ruled PDF tables with page-local, retrievable table blocks."""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import defaultdict
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path
from typing import Literal

import cv2
import pypdfium2 as pdf
from pdfminer.layout import LTChar, LTTextLine
from pdfminer.pdfinterp import PDFResourceManager
from pdfminer.pdfpage import PDFPage
from pdfminer.psexceptions import PSException

from ._table_grid import Grid, find_grids
from .contracts import ContractModel
from .document import BoundingBox, DocumentPage, ExtractedDocument, Paragraph, Position, Table
from .page_text_extraction import PageTextResult, read_page_lines

# The supplied invisible text layer routinely decodes "Bảng" as "Bing".
_CAPTION = re.compile(r"^\s*(?:B[ảai]ng|Table)\s+[A-Z]?\d+\b", re.IGNORECASE)
Slot = tuple[int, int]


class TableReview(ContractModel, frozen=True):
    pdf_page: Position
    bbox: BoundingBox | None = None
    reason: Literal["ambiguous_grid", "crossing_text", "missing_text", "processing_failed"]


class TableExtractionResult(PageTextResult, frozen=True):
    """Preserve the original page reviews alongside table-specific issues."""

    table_reviews: tuple[TableReview, ...]


def _glyphs(line: LTTextLine) -> Iterator[LTChar | None]:
    for item in line:
        if isinstance(item, LTTextLine):
            yield from _glyphs(item)
        else:
            # PDFMiner inserts spaces between runs without coordinates.
            yield item if isinstance(item, LTChar) else None


def _parts(
    line: LTTextLine, grid: Grid, coords: pdf.PdfPosConv, anchors: dict[Slot, Slot]
) -> dict[Slot, str]:
    """Separate neighboring cells even when the PDF treats them as one line."""
    parts: dict[Slot, list[str]] = defaultdict(list)
    slot = None
    for glyph in _glyphs(line):
        if glyph is None or glyph.get_text().isspace():
            if slot is not None:
                parts[slot].append(" ")
            continue
        x, y = coords.to_bitmap((glyph.x0 + glyph.x1) / 2, (glyph.y0 + glyph.y1) / 2)
        pos = bisect_right(grid.ys, y) - 1, bisect_right(grid.xs, x) - 1
        slot = anchors.get(pos, pos)
        parts[slot].append(glyph.get_text())
    return {key: "".join(value).strip() for key, value in parts.items()}


def _display_box(box: BoundingBox, coords: pdf.PdfPosConv) -> tuple[int, int, int, int]:
    x0, y0 = coords.to_bitmap(box.x0, box.y0)
    x1, y1 = coords.to_bitmap(box.x1, box.y1)
    return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


def _caption(page: DocumentPage, grid: Grid, coords: pdf.PdfPosConv) -> list[Paragraph]:
    """Match a nearby numbered caption, including a wrapped second line."""
    candidates = []
    for block in page.blocks:
        if isinstance(block, Paragraph) and block.bbox:
            left, top, right, bottom = _display_box(block.bbox, coords)
            if left < grid.xs[-1] and right > grid.xs[0] and bottom <= grid.ys[0] + 3:
                candidates.append((top, left, bottom, block))
    lines = []
    edge = grid.ys[0]
    for top, _, bottom, block in sorted(candidates, key=lambda c: c[:2], reverse=True)[:2]:
        if edge - bottom > 1.5 * (bottom - top):
            break
        lines.insert(0, block)
        if _CAPTION.match(block.text):
            return lines
        edge = top
    return []


def _cell_text(parts: list[tuple[int, int, int, str]]) -> str:
    """Read across a shared baseline before moving down a multiline cell."""
    lines = []
    row = []
    start = 0
    for top, left, height, text in sorted(parts):
        if row and top - start > height / 2:
            lines.extend(value for _, value in sorted(row))
            row = []
        if not row:
            start = top
        row.append((left, text))
    lines.extend(value for _, value in sorted(row))
    return " ".join(lines)


def _retrieval_text(
    title: str, rows: list[tuple[str, ...]], anchors: dict[Slot, Slot]
) -> str:
    """Repeat shared values down their column without filling unrelated blanks."""
    lines = [title] if title else []
    for r, row in enumerate(rows):
        values = []
        for c in range(len(row)):
            top, left = anchors.get((r, c), (r, c))
            values.append(rows[top][left] if left == c else "")
        lines.append(" | ".join(values))
    return "\n".join(lines)


def _extract_grid(
    page: DocumentPage,
    lines: dict[int, LTTextLine],
    grid: Grid,
    coords: pdf.PdfPosConv,
    source_index: int,
) -> Table | TableReview:
    x0, y0 = coords.to_page(grid.xs[0], grid.ys[0])
    x1, y1 = coords.to_page(grid.xs[-1], grid.ys[-1])
    box = BoundingBox(x0=min(x0, x1), y0=min(y0, y1), x1=max(x0, x1), y1=max(y0, y1))
    if grid.merged_cells is None:
        return TableReview(pdf_page=page.pdf_page, bbox=box, reason="ambiguous_grid")

    anchors = {}
    for cell in grid.merged_cells:
        row, col = cell.row - 1, cell.column - 1
        for r in range(row, row + cell.row_span):
            for c in range(col, col + cell.column_span):
                anchors[r, c] = row, col

    nrows, ncols = len(grid.ys) - 1, len(grid.xs) - 1
    cells = defaultdict(list)
    caption = _caption(page, grid, coords)
    sources = [block.block_id for block in caption]
    for block in page.blocks:
        if not isinstance(block, Paragraph) or block.bbox is None or block in caption:
            continue
        left, top, right, bottom = _display_box(block.bbox, coords)
        if right <= grid.xs[0] or left >= grid.xs[-1]:
            continue
        if bottom <= grid.ys[0] or top >= grid.ys[-1]:
            continue
        parts = _parts(lines[block.source_index], grid, coords, anchors)
        inside = {key for key in parts if 0 <= key[0] < nrows and 0 <= key[1] < ncols}
        if not inside:
            continue
        if len(inside) != len(parts):
            return TableReview(pdf_page=page.pdf_page, bbox=box, reason="crossing_text")
        sources.append(block.block_id)
        for slot, text in parts.items():
            cells[slot].append((top, left, bottom - top, text))

    if not cells:
        return TableReview(pdf_page=page.pdf_page, bbox=box, reason="missing_text")
    rows = [tuple(_cell_text(cells[r, c]) for c in range(ncols)) for r in range(nrows)]
    title = " ".join(line.text.strip() for line in caption)
    return Table(
        source_index=source_index,
        bbox=box,
        text=_retrieval_text(title, rows, anchors),
        caption=title or None,
        headers=rows[0],
        rows=tuple(rows[1:]),
        merged_cells=grid.merged_cells,
        source_block_ids=tuple(sources),
    )


def _extract_page(
    page: DocumentPage, source: PDFPage, rendered: pdf.PdfPage, resources: PDFResourceManager
) -> tuple[DocumentPage, list[TableReview]]:
    # Bound the longer side to avoid unbounded raster allocation on oversized pages.
    scale = min(3.0, 3200 / max(rendered.get_size()))
    with closing(rendered.render(scale=scale, grayscale=True)) as bitmap:
        grids = sorted(find_grids(bitmap.to_numpy()), key=lambda g: (g.ys[0], g.xs[0]))
        if not grids:
            return page, []
        coords = bitmap.get_posconv(rendered)
        try:
            lines, _ = read_page_lines(source, resources)
        except (PSException, ArithmeticError, LookupError, TypeError, ValueError):
            return page, [TableReview(pdf_page=page.pdf_page, reason="processing_failed")]
        if len(lines) != len(page.blocks) or any(
            not isinstance(block, Paragraph)
            or block.source_index not in lines
            or lines[block.source_index].get_text() != block.text
            or (
                block.bbox is not None
                and lines[block.source_index].bbox
                != (block.bbox.x0, block.bbox.y0, block.bbox.x1, block.bbox.y1)
            )
            for block in page.blocks
        ):
            raise ValueError("table extraction requires the raw text of the same PDF")
        first = max(lines, default=0) + 1
        replacements = {}
        reviews = []
        for index, grid in enumerate(grids, start=first):
            result = _extract_grid(page, lines, grid, coords, index)
            if isinstance(result, TableReview):
                reviews.append(result)
            elif not replacements.keys().isdisjoint(result.source_block_ids):
                reviews.append(
                    TableReview(pdf_page=page.pdf_page, bbox=result.bbox, reason="ambiguous_grid")
                )
            else:
                replacements.update(dict.fromkeys(result.source_block_ids, result))

    blocks = []
    emitted = set()
    for block in page.blocks:
        table = replacements.get(block.block_id)
        if table is None:
            blocks.append(block)
        elif table.block_id not in emitted:
            blocks.append(table)
            emitted.add(table.block_id)
    return page.model_copy(update={"blocks": tuple(blocks)}), reviews


def extract_tables(path: str | Path, extraction: PageTextResult) -> TableExtractionResult:
    """Group raw page lines into ruled tables before reading-order recovery."""
    document = extraction.document
    by_number = {page.pdf_page: page for page in document.pages}
    pages = []
    reviews = []
    resources = PDFResourceManager()
    with Path(path).open("rb") as stream, pdf.PdfDocument(str(path)) as rendered:
        if document.pages[-1].pdf_page > len(rendered):
            raise ValueError("extracted page is outside the source PDF")
        sources = PDFPage.get_pages(stream, caching=False, check_extractable=True)
        for number, source in enumerate(sources, start=1):
            if number not in by_number:
                continue
            page = by_number[number]
            try:
                with closing(rendered[number - 1]) as view:
                    page, issues = _extract_page(page, source, view, resources)
                reviews.extend(issues)
            except (pdf.PdfiumError, cv2.error, ArithmeticError, LookupError):
                reviews.append(TableReview(pdf_page=number, reason="processing_failed"))
            pages.append(page)
    if len(pages) != len(document.pages):
        raise ValueError("inconsistent PDF page count")
    return TableExtractionResult(
        document=ExtractedDocument(
            document_id=document.document_id, version_id=document.version_id, pages=tuple(pages)
        ),
        reviews=extraction.reviews,
        table_reviews=tuple(reviews),
    )
