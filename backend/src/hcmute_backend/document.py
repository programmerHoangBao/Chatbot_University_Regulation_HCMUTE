"""Page layout, source identity and optional section context before line assignment."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import pairwise
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, ValidationInfo, field_validator, model_validator

from .contracts import ContractModel, DocumentBlockType
from .identifiers import new_id

Position = Annotated[int, Field(strict=True, gt=0)]
Text = Annotated[str, Field(pattern=r"\S")]


class BoundingBox(ContractModel, frozen=True, strict=True, allow_inf_nan=False):
    """Extents in the original, unrotated PDF user space, with y increasing up."""

    x0: float
    y0: float
    x1: float
    y1: float

    @model_validator(mode="after")
    def check_extents(self) -> BoundingBox:
        if self.x0 >= self.x1 or self.y0 >= self.y1:
            raise ValueError("bounding box must have positive width and height")
        return self


class _Block(ContractModel, frozen=True):
    """A page-local source position and text, independent of reading order."""

    block_id: UUID = Field(default_factory=new_id)
    source_index: Position
    text: Text
    bbox: BoundingBox | None = None
    section_path: Text | None = None


class Heading(_Block):
    content_type: Literal[DocumentBlockType.HEADING] = DocumentBlockType.HEADING
    level: Position | None = None


class Paragraph(_Block):
    content_type: Literal[DocumentBlockType.PARAGRAPH] = DocumentBlockType.PARAGRAPH


class MergedCell(ContractModel, frozen=True):
    """One-based upper-left slot, counting the header as a row when present."""

    row: Position
    column: Position
    row_span: Position = 1
    column_span: Position = 1

    @model_validator(mode="after")
    def check_span(self) -> MergedCell:
        if self.row_span == self.column_span == 1:
            raise ValueError("a merged cell must cover at least two slots")
        return self


class Table(_Block):
    """A page fragment with original text and optional cell structure."""

    content_type: Literal[DocumentBlockType.TABLE] = DocumentBlockType.TABLE
    caption: Text | None = None
    headers: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()
    merged_cells: tuple[MergedCell, ...] = ()
    source_block_ids: tuple[UUID, ...] = ()

    @model_validator(mode="after")
    def check_columns(self) -> Table:
        grid = (self.headers, *self.rows) if self.headers else self.rows
        width = len(grid[0]) if grid else 0
        if grid and (not width or any(len(row) != width for row in grid)):
            raise ValueError("table rows must have a consistent, positive column count")
        covered = set()
        for cell in self.merged_cells:
            top, left = cell.row - 1, cell.column - 1
            if top + cell.row_span > len(grid) or left + cell.column_span > width:
                raise ValueError("merged cell extends outside the table")
            for row in range(top, top + cell.row_span):
                for column in range(left, left + cell.column_span):
                    if (row, column) in covered:
                        raise ValueError("merged cells must not overlap")
                    if (row, column) != (top, left) and grid[row][column]:
                        raise ValueError("only the upper-left slot may hold merged text")
                    covered.add((row, column))
        return self


class Formula(_Block):
    """The expression is kept in text, with nearby definitions when known."""

    content_type: Literal[DocumentBlockType.FORMULA] = DocumentBlockType.FORMULA
    definitions: tuple[Text, ...] = ()
    source_block_ids: tuple[UUID, ...] = ()


PageBlock = Annotated[Heading | Paragraph | Table | Formula, Field(discriminator="content_type")]


class DocumentPage(ContractModel, frozen=True):
    """One physical PDF page, including pages with no readable blocks."""

    page_id: UUID = Field(default_factory=new_id)
    pdf_page: Position
    bounds: BoundingBox | None = None
    rotation: Literal[0, 90, 180, 270] | None = None
    blocks: tuple[PageBlock, ...] = ()

    @model_validator(mode="after")
    def check_sources(self) -> DocumentPage:
        if len({block.source_index for block in self.blocks}) != len(self.blocks):
            raise ValueError("source_index must be unique within a page")
        return self


class LocatedBlock(ContractModel, frozen=True):
    """A block with its source identifiers and current document-wide ordinal."""

    document_id: UUID
    version_id: UUID
    pdf_page: Position
    page_id: UUID
    block_id: UUID
    ordinal: Position
    block: PageBlock

    @field_validator("block", mode="before")
    @classmethod
    def restore_block_id(cls, value: object, info: ValidationInfo) -> object:
        """Older serialized locations stored the ID only on the outer record."""
        if isinstance(value, dict) and "block_id" not in value and "block_id" in info.data:
            return {**value, "block_id": info.data["block_id"]}
        return value

    @model_validator(mode="after")
    def check_block_id(self) -> LocatedBlock:
        if self.block_id != self.block.block_id:
            raise ValueError("located block ID must match its source block")
        return self


class ExtractedDocument(ContractModel, frozen=True):
    """Ordered pages of one PDF version, possibly a subset during extraction."""

    document_id: UUID
    version_id: UUID
    pages: tuple[DocumentPage, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_page_sources(self) -> ExtractedDocument:
        if any(left.pdf_page >= right.pdf_page for left, right in pairwise(self.pages)):
            raise ValueError("PDF page numbers must be strictly increasing")
        if len({page.page_id for page in self.pages}) != len(self.pages):
            raise ValueError("page_id must be unique within a document version")
        block_ids = {block.block_id for page in self.pages for block in page.blocks}
        if len(block_ids) != sum(len(page.blocks) for page in self.pages):
            raise ValueError("block_id must be unique within a document version")
        return self

    def page_id(self, page: DocumentPage) -> UUID:
        """Return the stored source ID, including for an empty page."""
        return page.page_id

    def reuse_source_ids(self, previous: ExtractedDocument) -> ExtractedDocument:
        """Restore IDs for matching sources when re-extracting the same PDF version."""
        if (self.document_id, self.version_id) != (previous.document_id, previous.version_id):
            raise ValueError("source IDs can only be reused for the same document version")

        prior_pages = {page.pdf_page: page for page in previous.pages}
        pages = []
        for page in self.pages:
            prior = prior_pages.get(page.pdf_page)
            if prior is None:
                pages.append(page)
                continue
            prior_ids = {block.source_index: block.block_id for block in prior.blocks}
            blocks = tuple(
                block.model_copy(update={"block_id": prior_ids[block.source_index]})
                if block.source_index in prior_ids
                else block
                for block in page.blocks
            )
            pages.append(page.model_copy(update={"page_id": prior.page_id, "blocks": blocks}))
        return ExtractedDocument(
            document_id=self.document_id, version_id=self.version_id, pages=tuple(pages)
        )

    def iter_blocks(self) -> Iterator[LocatedBlock]:
        """Read blocks in supplied order without renumbering their sources."""
        ordinal = 0
        for page in self.pages:
            page_id = self.page_id(page)
            for block in page.blocks:
                ordinal += 1
                yield LocatedBlock(
                    document_id=self.document_id,
                    version_id=self.version_id,
                    pdf_page=page.pdf_page,
                    page_id=page_id,
                    block_id=block.block_id,
                    ordinal=ordinal,
                    block=block,
                )
