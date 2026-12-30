"""Route pages with insufficient or unreliable PDF text to optional OCR for review."""

from collections.abc import Callable
from typing import Literal
from uuid import UUID

from pydantic import Field, NonNegativeInt

from .contracts import ContractModel
from .document import DocumentPage, Position, Text
from .page_text_extraction import PageTextResult, ReviewReason, has_undecoded_text

PageOcr = Callable[[DocumentPage], str]
ScanReason = ReviewReason | Literal["insufficient_text", "extraction_failed"]
OcrStatus = Literal["not_requested", "recognized", "insufficient_text", "failed"]


class ScanDiagnostic(ContractModel, frozen=True):
    """A page reference and outcomes suitable for ingestion diagnostics."""

    document_id: UUID
    version_id: UUID
    page_id: UUID
    pdf_page: Position
    reason: ScanReason
    alphanumeric_count: NonNegativeInt
    ocr_status: OcrStatus


class ScanResult(ContractModel, frozen=True):
    """Keep proposed OCR text separate from diagnostics and original PDF blocks."""

    diagnostics: tuple[ScanDiagnostic, ...]
    ocr_text_by_page_id: dict[UUID, Text] = Field(repr=False)


def _count_characters(text: str) -> int:
    return sum(char.isalnum() for char in text)


def _recognize(
    page: DocumentPage, ocr: PageOcr | None, minimum: int
) -> tuple[OcrStatus, str | None]:
    if ocr is None:
        return "not_requested", None
    try:
        text = ocr(page)
    except Exception:
        # Isolate provider failures by page and keep provider details out of diagnostics.
        return "failed", None
    if not isinstance(text, str) or has_undecoded_text(text):
        return "failed", None
    if _count_characters(text) < minimum:
        return "insufficient_text", text if text.strip() else None
    return "recognized", text


def detect_scanned_pages(
    extraction: PageTextResult,
    *,
    min_text_chars: int = 20,
    ocr: PageOcr | None = None,
) -> ScanResult:
    """Inspect raw extraction and optionally recognize each flagged page once.

    Bind the OCR callback to the source PDF. It receives the original page, including
    its one-based physical number, and returns candidate text for manual verification.
    """
    if type(min_text_chars) is not int or min_text_chars < 1:
        raise ValueError("min_text_chars must be a positive integer")
    if ocr is not None and not callable(ocr):
        raise TypeError("ocr must be a callable or None")

    document = extraction.document
    reviews = {review.pdf_page: review for review in extraction.reviews}
    if len(reviews) != len(extraction.reviews):
        raise ValueError("duplicate extraction reviews for a PDF page")
    if reviews.keys() - {page.pdf_page for page in document.pages}:
        raise ValueError("extraction review references a missing PDF page")

    diagnostics = []
    ocr_text = {}
    for page in document.pages:
        count = sum(_count_characters(block.text) for block in page.blocks)
        review = reviews.get(page.pdf_page)
        reason: ScanReason
        if review is not None:
            reason = "extraction_failed" if review.extraction_failed else review.reason
        elif not page.blocks:
            reason = "empty"
        elif count < min_text_chars:
            reason = "insufficient_text"
        else:
            continue

        status, text = _recognize(page, ocr, min_text_chars)
        if text is not None:
            ocr_text[page.page_id] = text
        diagnostics.append(
            ScanDiagnostic(
                document_id=document.document_id,
                version_id=document.version_id,
                page_id=page.page_id,
                pdf_page=page.pdf_page,
                reason=reason,
                alphanumeric_count=count,
                ocr_status=status,
            )
        )
    return ScanResult(diagnostics=tuple(diagnostics), ocr_text_by_page_id=ocr_text)
