"""Resolve chunk citations against the retained blocks of a PDF version."""

from collections import defaultdict
from uuid import UUID

from .contracts import Chunk, ChunkContentType, DocumentBlockType
from .source_lines import LineNumberingResult


class ChunkSourceIndex:
    """Look up raw block IDs and processed block types by section and PDF line."""

    def __init__(self, numbered: LineNumberingResult) -> None:
        blocks = {block.ordinal: block for block in numbered.blocks}
        self._lines: dict[
            tuple[str, int, int], list[tuple[DocumentBlockType, UUID, UUID]]
        ] = defaultdict(list)
        self._raw_ids: dict[UUID, set[UUID]] = defaultdict(set)
        for line in numbered.lines:
            for fragment in line.fragments:
                if fragment.block_id is None or fragment.ordinal is None:
                    continue
                block = blocks.get(fragment.ordinal)
                if block is None or (block.document_id, block.version_id) != (
                    numbered.document_id, numbered.version_id
                ):
                    raise ValueError(
                        f"source map for version {numbered.version_id} "
                        f"has an invalid block at ordinal {fragment.ordinal}"
                    )
                location = (block.section_path, line.pdf_page, line.line_number)
                self._lines[location].append(
                    (block.content_type, fragment.block_id, fragment.source_block_id)
                )
                self._raw_ids[fragment.block_id].add(fragment.source_block_id)

    def validate(self, chunk: Chunk) -> None:
        requested = set(chunk.source_block_ids)
        if chunk.content_type == ChunkContentType.TABLE and chunk.table_id is None:
            raise ValueError(f"table chunk {chunk.chunk_id} is missing table_id")
        if chunk.content_type == ChunkContentType.FORMULA and not requested:
            raise ValueError(f"formula chunk {chunk.chunk_id} is missing source_block_ids")
        if len(requested) != len(chunk.source_block_ids):
            raise ValueError(f"chunk {chunk.chunk_id} has duplicate source block IDs")

        kinds = {DocumentBlockType(chunk.content_type)}
        if chunk.content_type == ChunkContentType.FORMULA:
            kinds.add(DocumentBlockType.PARAGRAPH)
        elif chunk.content_type == ChunkContentType.MIXED:
            kinds = set(DocumentBlockType)

        resolved: set[UUID] = set()
        structured: set[UUID] = set()
        for span in chunk.source_spans:
            for number in range(span.line_start, span.line_end + 1):
                covered = False
                for kind, owner_id, raw_id in self._lines.get(
                    (span.section_path, span.pdf_page, number), ()
                ):
                    if requested and raw_id not in requested:
                        continue
                    if chunk.content_type == ChunkContentType.TABLE and owner_id != chunk.table_id:
                        continue
                    if kind not in kinds:
                        continue
                    covered = True
                    resolved.add(raw_id)
                    if kind in (DocumentBlockType.FORMULA, DocumentBlockType.TABLE):
                        structured.add(owner_id)
                if not covered:
                    raise ValueError(
                        f"chunk {chunk.chunk_id} cannot resolve PDF page {span.pdf_page} "
                        f"line {number} in section {span.section_path!r}"
                    )

        if requested and requested != resolved:
            raise ValueError(f"chunk {chunk.chunk_id} has source block IDs outside its citations")
        if chunk.content_type in (ChunkContentType.FORMULA, ChunkContentType.TABLE) and (
            not structured or any(not self._raw_ids[owner] <= resolved for owner in structured)
        ):
            raise ValueError(f"chunk {chunk.chunk_id} has incomplete formula or table sources")
