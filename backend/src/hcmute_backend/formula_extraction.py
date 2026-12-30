"""Group displayed math and its definitions without inferring missing symbols."""

from __future__ import annotations

import re
from hashlib import file_digest
from pathlib import Path
from typing import Literal
from unicodedata import normalize

from pydantic import Field

from .contracts import ContractModel
from .document import (
    BoundingBox,
    DocumentPage,
    ExtractedDocument,
    Formula,
    PageBlock,
    Paragraph,
    Position,
    Text,
)
from .identifiers import new_id
from .page_text_extraction import PageTextResult, has_undecoded_text
from .reading_order import recover_reading_order
from .table_extraction import TableExtractionResult

# Include unaccented Vietnamese and common OCR substitutions in the cues only.
_INTRO = re.compile(r"(?:\bc[ôo6]ng\s+th(?:ứ|u|ri)c(?:\s+(?:như\s+)?sau)?|\bformula)\s*:\s*$", re.I)
_WHERE = re.compile(r"\b(?:trong\s+[đd][óo6]|where)\b\s*[:：]?", re.I)
_DEFINITION = re.compile(
    r"^[-•]?\s*(?:với\s+)?(?:[^\W\d_](?:_?\w{1,2})?|[A-ZĐ]{2,8})"
    r"(?:\s*:|\s+(?i:là|is|means)\b)"
)
_EQUATION = re.compile(r"^[-−(\\]*\w[\w.+−*/×^(){}\[\]\\-]*(?:\s+[+−*/×-]\s*\w+)*\s*(?:=|≈|≡|:=)")
_MATH = re.compile(r"^[∑∏∫√]|^\\(?:frac|sum|prod|sqrt|int)\b|^\\\[|^\$\$")
# A plain hyphen or slash alone is also common in labels, dates and OCR noise.
_ARITHMETIC = re.compile(r"^[^\W\d_](?:_\w+|[²³])?(?:\s*[+×÷*−^]\s*[\w()]+)+$")
_TRAILING = re.compile(r"(?:[=≈≡+−×÷*/^_(∑∏∫√-]|\\(?:frac|sum|prod|sqrt|int))\s*$")

ReviewReason = Literal[
    "missing_expression",
    "fragmented",
    "unclear_expression",
    "unclear_definitions",
    "unreliable_page",
    "transcribed",
]


class FormulaReview(ContractModel, frozen=True):
    """Locate a formula, or the introduction when the expression is missing."""

    pdf_page: Position
    source_index: Position
    bbox: BoundingBox | None
    reasons: tuple[ReviewReason, ...] = Field(min_length=1)


class FormulaExtractionResult(TableExtractionResult, frozen=True):
    formula_reviews: tuple[FormulaReview, ...]


class _Transcription(ContractModel, frozen=True):
    pdf_page: Position
    source_lines: tuple[tuple[Position, Text], ...] = Field(min_length=1)
    text: Text
    definitions: tuple[Text, ...] = ()


class _Transcriptions(ContractModel, frozen=True):
    pdf_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    formulas: tuple[_Transcription, ...]


_Entries = dict[tuple[int, tuple[tuple[int, str], ...]], _Transcription]


def _load_transcriptions(path: str | Path, annotations: str | Path) -> _Entries:
    data = _Transcriptions.model_validate_json(Path(annotations).read_bytes())
    with Path(path).open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != data.pdf_sha256:
            raise ValueError("formula transcriptions belong to a different PDF")
    entries = {(item.pdf_page, item.source_lines): item for item in data.formulas}
    if len(entries) != len(data.formulas):
        raise ValueError("duplicate formula transcription")
    return entries


def _is_math(text: str) -> bool:
    return bool(_EQUATION.match(text) or _MATH.match(text) or _ARITHMETIC.match(text))


def _fragment(text: str) -> bool:
    """Allow short stacked glyph runs but stop at prose and numbered clauses."""
    return (
        0 < len(text) <= 80
        and not re.match(r"^(?:\d+\.|[a-zđ]\))\s", text, re.I)
        and not _WHERE.match(text)
        and not _DEFINITION.match(text)
        and not re.search(r"[^\W\d_]{3,}\s+[^\W\d_]{3,}", text)
    )


def _expression_end(page: DocumentPage, lines: list[str], start: int, introduced: bool) -> int:
    text = lines[start]
    if not text or _WHERE.match(text):
        return start
    if _is_math(text):
        end = start + 1
    elif (
        start + 1 < len(lines)
        and lines[start + 1].startswith(("=", "≈", "≡"))
        and _fragment(text)
        and _nearby(page, start + 1)
    ):
        # PDF text runs sometimes separate the left side from the equals sign.
        end = start + 2
    elif introduced:
        # A display can lose every math symbol in OCR. Only group these fragments
        # after an explicit introduction, retaining the original line breaks.
        end = start
        while end < len(lines) and _fragment(lines[end]) and _nearby(page, end):
            end += 1
        return end
    else:
        return start

    while end < len(lines) and _TRAILING.search(lines[end - 1]):
        if _EQUATION.match(lines[end]) or not _fragment(lines[end]) or not _nearby(page, end):
            break
        end += 1
    return end


def _nearby(page: DocumentPage, index: int) -> bool:
    """Keep an adjacent line only when it is also close in the displayed layout."""
    a, b = page.blocks[index - 1].bbox, page.blocks[index].bbox
    if a is None or b is None:
        return True
    if page.rotation in (90, 270):
        height = max(a.x1 - a.x0, b.x1 - b.x0)
    else:
        height = max(a.y1 - a.y0, b.y1 - b.y0)
    gap = max(a.x0 - b.x1, b.x0 - a.x1, a.y0 - b.y1, b.y0 - a.y1)
    return gap <= 2 * height


def _definition_end(page: DocumentPage, lines: list[str], start: int, inline: str) -> int:
    end = start
    previous = inline
    while end < len(lines) and (text := lines[end]):
        if not _nearby(page, end) or _is_math(text) or _INTRO.search(text):
            break
        if not (_WHERE.match(text) or _DEFINITION.match(text)):
            # A definition can wrap onto the next line before its final period.
            if not previous or previous.endswith((".", "!", "?", ";")) or not text[0].islower():
                break
            if re.match(r"^[a-zđ]\)", text, re.I):
                break
        previous = text
        end += 1
    return end


def _bounds(blocks: tuple[PageBlock, ...]) -> BoundingBox | None:
    boxes = [b.bbox for b in blocks if b.bbox is not None]
    if len(boxes) != len(blocks):
        return None
    return BoundingBox(
        x0=min(b.x0 for b in boxes),
        y0=min(b.y0 for b in boxes),
        x1=max(b.x1 for b in boxes),
        y1=max(b.y1 for b in boxes),
    )


def _unclear(text: str) -> bool:
    if not _is_math(text) or has_undecoded_text(text) or "?" in text or _TRAILING.search(text):
        return True
    if re.search(r"\{\s*\}|[=≈≡]\s*[.,;]?$", text):
        return True
    pairs = {")": "(", "]": "[", "}": "{"}
    stack = []
    for char in text:
        if char in "([{":
            stack.append(char)
        elif char in pairs and (not stack or stack.pop() != pairs[char]):
            return True
    return bool(stack)


def _review_reasons(
    text: str, definitions: tuple[str, ...], fragmented: bool, unreliable: bool
) -> list[ReviewReason]:
    reasons: list[ReviewReason] = []
    if fragmented:
        reasons.append("fragmented")
    if _unclear(text.strip()):
        reasons.append("unclear_expression")
    if any(has_undecoded_text(d) for d in definitions) or (
        len(definitions) == 1 and _WHERE.fullmatch(definitions[0].strip())
    ):
        reasons.append("unclear_definitions")
    if unreliable:
        reasons.append("unreliable_page")
    return reasons


def _extract_page(
    page: DocumentPage, unreliable: bool, entries: _Entries, next_index: int
) -> tuple[DocumentPage, list[FormulaReview]]:
    # Empty slots act as barriers around tables, headings and existing formulas.
    lines = [
        normalize("NFC", b.text.strip()) if isinstance(b, Paragraph) else ""
        for b in page.blocks
    ]
    blocks: list[PageBlock] = []
    reviews = []
    start = 0
    while start <= len(lines):
        introduced = bool(start and _INTRO.search(lines[start - 1]))
        end = _expression_end(page, lines, start, introduced) if start < len(lines) else start
        if end == start:
            if introduced and (start == len(lines) or not isinstance(page.blocks[start], Formula)):
                intro = page.blocks[start - 1]
                reviews.append(
                    FormulaReview(
                        pdf_page=page.pdf_page,
                        source_index=intro.source_index,
                        bbox=intro.bbox,
                        reasons=("missing_expression",),
                    )
                )
            if start == len(lines):
                break
            blocks.append(page.blocks[start])
            start += 1
            continue

        text = "\n".join(b.text for b in page.blocks[start:end])
        inline = ""
        if marker := _WHERE.search(text):
            inline = text[marker.start() :]
            text = text[: marker.start()].rstrip(" ,;")
        stop = _definition_end(page, lines, end, inline)
        definitions = (inline,) if inline else ()
        definitions += tuple(b.text for b in page.blocks[end:stop])
        sources = page.blocks[start:stop]
        reasons = _review_reasons(text, definitions, end - start > 1, unreliable)
        key = page.pdf_page, tuple((b.source_index, b.text) for b in sources)
        if transcription := entries.pop(key, None):
            text = transcription.text
            definitions = transcription.definitions
            reasons.append("transcribed")

        single = len(sources) == 1
        formula = Formula(
            source_index=sources[0].source_index if single else next_index,
            block_id=sources[0].block_id if single else new_id(),
            text=text,
            definitions=definitions,
            bbox=_bounds(sources),
            source_block_ids=tuple(b.block_id for b in sources),
        )
        if not single:
            next_index += 1
        if reasons:
            reviews.append(
                FormulaReview(
                    pdf_page=page.pdf_page,
                    source_index=formula.source_index,
                    bbox=formula.bbox,
                    reasons=tuple(reasons),
                )
            )
        blocks.append(formula)
        start = stop
    return page.model_copy(update={"blocks": tuple(blocks)}), reviews


def extract_formulas(
    path: str | Path,
    extraction: PageTextResult,
    *,
    transcriptions: str | Path | None = None,
) -> FormulaExtractionResult:
    """Read displayed expressions in page order, keeping uncertain sources for review.

    Optional image transcriptions must match the PDF and every original source line.
    """
    if isinstance(extraction, FormulaExtractionResult):
        if transcriptions is not None:
            raise ValueError("apply transcriptions to the original page or table extraction")
        return extraction
    entries = _load_transcriptions(path, transcriptions) if transcriptions is not None else {}
    flagged = {review.pdf_page for review in extraction.reviews}
    document = recover_reading_order(extraction.document)
    pages = []
    reviews = []
    for original, page in zip(extraction.document.pages, document.pages, strict=True):
        next_index = max((b.source_index for b in original.blocks), default=0) + 1
        updated, issues = _extract_page(page, page.pdf_page in flagged, entries, next_index)
        pages.append(updated)
        reviews.extend(issues)
    if entries:
        raise ValueError("formula transcription does not match extracted source lines")
    return FormulaExtractionResult(
        document=ExtractedDocument(
            document_id=document.document_id, version_id=document.version_id, pages=tuple(pages)
        ),
        reviews=extraction.reviews,
        table_reviews=(
            extraction.table_reviews if isinstance(extraction, TableExtractionResult) else ()
        ),
        formula_reviews=tuple(reviews),
    )
