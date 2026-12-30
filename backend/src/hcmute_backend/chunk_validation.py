"""Check persisted or newly prepared chunks before embedding and indexing."""

from collections.abc import Iterable, Mapping
from uuid import UUID

from .contracts import Chunk


def validate_chunks_for_indexing(
    chunks: Iterable[Chunk | Mapping[str, object]],
    *,
    max_tokens: int,
) -> list[Chunk]:
    """Validate the complete batch and return records in input order.

    Use the effective token limit for the embedding configuration. Serialized
    records must include their allocated ID so a retry keeps the same identity.
    """
    if type(max_tokens) is not int or max_tokens < 1:
        raise ValueError("max_tokens must be a positive integer")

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

        if chunk.chunk_id in chunk_ids:
            raise ValueError(f"duplicate chunk_id {chunk.chunk_id}")
        version_position = chunk.version_id, chunk.ordinal
        if version_position in version_ordinals:
            raise ValueError(f"duplicate ordinal {chunk.ordinal} in version {chunk.version_id}")
        owner = version_documents.setdefault(chunk.version_id, chunk.document_id)
        if owner != chunk.document_id:
            raise ValueError(f"version {chunk.version_id} has multiple document IDs")

        chunk_ids.add(chunk.chunk_id)
        version_ordinals.add(version_position)
        validated.append(chunk)
    return validated
