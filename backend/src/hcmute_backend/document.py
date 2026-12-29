"""Page layout and source identity before section and line assignment."""

from __future__ import annotations

from collections.abc import Iterator
from itertools import pairwise
from typing import Annotated, Literal
from uuid import UUID, uuid5

from pydantic import Field, model_validator

from .contracts import ContractModel, DocumentBlockType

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

    source_index: Position
    text: Text
    bbox: BoundingBox | None = None


class Heading(_Block):
    content_type: Literal[DocumentBlockType.HEADING] = DocumentBlockType.HEADING
    level: Position | None = None


class Paragraph(_Block):
    content_type: Literal[DocumentBlockType.PARAGRAPH] = DocumentBlockType.PARAGRAPH


class Table(_Block):
    """A page fragment with original text and optional cell structure."""

    content_type: Literal[DocumentBlockType.TABLE] = DocumentBlockType.TABLE
    headers: tuple[str, ...] = ()
    rows: tuple[tuple[str, ...], ...] = ()

    @model_validator(mode="after")
    def check_columns(self) -> Table:
        if self.rows:
            width = len(self.headers or self.rows[0])
            if not width or any(len(row) != width for row in self.rows):
                raise ValueError("table rows must have a consistent, positive column count")
        return self


class Formula(_Block):
    """The expression is kept in text, with nearby definitions when known."""

    content_type: Literal[DocumentBlockType.FORMULA] = DocumentBlockType.FORMULA
    definitions: tuple[Text, ...] = ()


PageBlock = Annotated[Heading | Paragraph | Table | Formula, Field(discriminator="content_type")]


class DocumentPage(ContractModel, frozen=True):
    """One physical PDF page, including pages with no readable blocks."""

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


class ExtractedDocument(ContractModel, frozen=True):
    """Ordered pages of one PDF version, possibly a subset during extraction."""

    document_id: UUID
    version_id: UUID
    pages: tuple[DocumentPage, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def check_page_order(self) -> ExtractedDocument:
        if any(left.pdf_page >= right.pdf_page for left, right in pairwise(self.pages)):
            raise ValueError("PDF page numbers must be strictly increasing")
        return self

    def page_id(self, page: DocumentPage) -> UUID:
        """Identify even an empty page without depending on its position in pages."""
        return uuid5(self.version_id, f"{self.document_id}/page/{page.pdf_page}")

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
                    block_id=uuid5(page_id, f"block/{block.source_index}"),
                    ordinal=ordinal,
                    block=block,
                )
