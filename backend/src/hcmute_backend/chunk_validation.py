"""Check persisted or newly prepared chunks before embedding and indexing."""

from collections.abc import Iterable, Mapping
from itertools import pairwise
from uuid import UUID

from ._chunking import TokenCounter, count
from .chunk_provenance import ChunkSourceIndex
from .contracts import Chunk
from .source_lines import LineNumberingResult


def validate_chunks_for_indexing(
    chunks: Iterable[Chunk | Mapping[str, object]],
    *,
    max_tokens: int,
    count_tokens: TokenCounter | None = None,
    source_maps: Iterable[LineNumberingResult] | None = None,
) -> list[Chunk]:
    """Validate the complete batch and return records in input order.

    Use the effective token limit for the embedding configuration. Serialized
    records must include their allocated ID so a retry keeps the same identity.
    Pass count_tokens and source_maps to verify against the tokenizer and PDF layouts.
    """
    if type(max_tokens) is not int or max_tokens < 1:
        raise ValueError("max_tokens must be a positive integer")

    sources: dict[tuple[UUID, UUID], ChunkSourceIndex] = {}
    if source_maps is not None:
        for numbered in source_maps:
            key = (numbered.document_id, numbered.version_id)
            if key in sources:
                raise ValueError(f"duplicate source map for version {numbered.version_id}")
            sources[key] = ChunkSourceIndex(numbered)

    validated: list[Chunk] = []
    chunk_ids: set[UUID] = set()
    version_ordinals: set[tuple[UUID, int]] = set()
    version_documents: dict[UUID, UUID] = {}
    for position, record in enumerate(chunks, start=1):
        if isinstance(record, Mapping) and "chunk_id" not in record:
            raise ValueError(f"chunk {position} is missing chunk_id")
        chunk = Chunk.model_validate(record)
        if chunk.token_count > max_tokens:
            raise ValueError(f"chunk {chunk.chunk_id} exceeds max_tokens")
        if count_tokens is not None:
            measured = count(chunk.text, count_tokens)
            if measured > max_tokens:
                raise ValueError(f"chunk {chunk.chunk_id} measured token count exceeds max_tokens")
            if measured != chunk.token_count:
                raise ValueError(
                    f"chunk {chunk.chunk_id} token_count is {chunk.token_count}, measured {measured}"
                )
        if any(span.section_path != chunk.section_path for span in chunk.source_spans):
            raise ValueError(f"chunk {chunk.chunk_id} cites a different section")
        if any(
            (left.pdf_page, left.line_start) > (right.pdf_page, right.line_start)
            for left, right in pairwise(chunk.source_spans)
        ):
            raise ValueError(f"chunk {chunk.chunk_id} has source spans out of reading order")

        if chunk.chunk_id in chunk_ids:
            raise ValueError(f"duplicate chunk_id {chunk.chunk_id}")
        version_position = chunk.version_id, chunk.ordinal
        if version_position in version_ordinals:
            raise ValueError(f"duplicate ordinal {chunk.ordinal} in version {chunk.version_id}")
        owner = version_documents.setdefault(chunk.version_id, chunk.document_id)
        if owner != chunk.document_id:
            raise ValueError(f"version {chunk.version_id} has multiple document IDs")

        if source_maps is not None:
            source = sources.get((chunk.document_id, chunk.version_id))
            if source is None:
                raise ValueError(f"chunk {chunk.chunk_id} has no source map for its document version")
            source.validate(chunk)

        chunk_ids.add(chunk.chunk_id)
        version_ordinals.add(version_position)
        validated.append(chunk)
    return validated
