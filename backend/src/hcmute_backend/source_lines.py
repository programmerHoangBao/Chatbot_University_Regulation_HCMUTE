"""Number physical layout rows and resolve processed blocks to their source boxes."""

from __future__ import annotations

from collections import defaultdict
from uuid import UUID

from pydantic import Field

from .contracts import ContractModel, DocumentBlock, SourceSpan
from .document import (
    BoundingBox,
    DocumentPage,
    ExtractedDocument,
    Formula,
    LocatedBlock,
    Position,
    Table,
)
from .reading_order import layout_rows


class SourceFragment(ContractModel, frozen=True):
    """One raw line fragment, optionally retained by a processed block."""

    source_block_id: UUID
    source_index: Position
    bbox: BoundingBox
    block_id: UUID | None
    ordinal: Position | None


class SourceLine(ContractModel, frozen=True):
    page_id: UUID
    pdf_page: Position
    line_number: Position
    fragments: tuple[SourceFragment, ...] = Field(min_length=1)


class LineNumberingResult(ContractModel, frozen=True):
    document_id: UUID
    version_id: UUID
    lines: tuple[SourceLine, ...]
    blocks: tuple[DocumentBlock, ...]


def _owners(document: ExtractedDocument) -> dict[UUID, LocatedBlock]:
    owners = {}
    for item in document.iter_blocks():
        block = item.block
        sources = block.source_block_ids if isinstance(block, (Table, Formula)) else ()
        for source_id in sources or (item.block_id,):
            if source_id in owners:
                raise ValueError(f"duplicate raw source at block {item.ordinal}")
            owners[source_id] = item
    return owners


def _page_lines(page: DocumentPage, owners: dict[UUID, LocatedBlock]) -> list[SourceLine]:
    for source in page.blocks:
        if source.bbox is None or len(source.text.splitlines()) != 1:
            raise ValueError(
                f"expected one positioned raw line at page {page.pdf_page}, "
                f"source {source.source_index}"
            )

    lines = []
    for number, row in enumerate(layout_rows(page), start=1):
        fragments = []
        for source in row:
            owner = owners.pop(source.block_id, None)
            if owner and owner.page_id != page.page_id:
                raise ValueError(f"raw source on wrong page for block {owner.ordinal}")
            fragments.append(
                SourceFragment(
                    source_block_id=source.block_id,
                    source_index=source.source_index,
                    bbox=source.bbox,
                    block_id=owner.block_id if owner else None,
                    ordinal=owner.ordinal if owner else None,
                )
            )
        lines.append(
            SourceLine(
                page_id=page.page_id,
                pdf_page=page.pdf_page,
                line_number=number,
                fragments=tuple(fragments),
            )
        )
    return lines


def _document_block(item: LocatedBlock, numbers: set[int]) -> DocumentBlock:
    section = item.block.section_path
    if section is None:
        raise ValueError(f"assign a section path to block {item.ordinal} first")

    # Never include an intervening line from unrelated content in a citation.
    spans: list[SourceSpan] = []
    for number in sorted(numbers):
        if spans and number == spans[-1].line_end + 1:
            spans[-1].line_end = number
            continue
        spans.append(
            SourceSpan(
                pdf_page=item.pdf_page,
                line_start=number,
                line_end=number,
                section_path=section,
            )
        )
    return DocumentBlock(
        document_id=item.document_id,
        version_id=item.version_id,
        ordinal=item.ordinal,
        content_type=item.block.content_type,
        text=item.block.text,
        section_path=section,
        source_spans=spans,
    )


def assign_source_line_numbers(
    document: ExtractedDocument, *, raw: ExtractedDocument
) -> LineNumberingResult:
    """Map sectioned blocks to one-based rows of the same version's raw page text."""
    if (document.document_id, document.version_id) != (raw.document_id, raw.version_id):
        raise ValueError("raw layout must belong to the same document version")

    pages = {page.pdf_page: page for page in raw.pages}
    owners = _owners(document)
    lines = []
    numbers: dict[int, set[int]] = defaultdict(set)
    for page in document.pages:
        original = pages.get(page.pdf_page)
        if original is None or original.page_id != page.page_id:
            raise ValueError(f"missing or mismatched raw page {page.pdf_page}")
        for line in _page_lines(original, owners):
            lines.append(line)
            for fragment in line.fragments:
                if fragment.ordinal is not None:
                    numbers[fragment.ordinal].add(line.line_number)
    if owners:
        missing = next(iter(owners.values()))
        raise ValueError(f"missing raw source for block {missing.ordinal}")

    return LineNumberingResult(
        document_id=document.document_id,
        version_id=document.version_id,
        lines=tuple(lines),
        blocks=tuple(
            _document_block(item, numbers[item.ordinal]) for item in document.iter_blocks()
        ),
    )
