"""Store embedded chunks and their source metadata in PostgreSQL."""

import json
from array import array
from math import isfinite
from uuid import UUID

from sqlalchemy import Connection, Engine, text

from .contracts import Chunk

VECTOR_DIMENSIONS = 1_536

_INSERT_CHUNK = text("""
    INSERT INTO chunks (
        chunk_id, version_id, ordinal, content_type, content, section_path,
        token_count, table_id, source_block_ids
    )
    SELECT :chunk_id, v.version_id, :ordinal, :content_type, :text, :section_path,
           :token_count, :table_id, CAST(:source_block_ids AS uuid[])
    FROM document_versions AS v
    WHERE v.version_id = :version_id AND v.document_id = :document_id
    ON CONFLICT (chunk_id) DO NOTHING
    RETURNING chunk_id
""")
_INSERT_SPAN = text("""
    INSERT INTO chunk_source_spans (
        chunk_id, span_no, section_path, pdf_page, line_start, line_end
    )
    VALUES (:chunk_id, :span_no, :section_path, :pdf_page, :line_start, :line_end)
""")
_REGISTER_MODEL = text("""
    INSERT INTO embedding_models (model_id, dimensions) VALUES (:model_id, :dimensions)
    ON CONFLICT (model_id) DO NOTHING
""")
_MODEL_DIMENSIONS = text("SELECT dimensions FROM embedding_models WHERE model_id = :model_id")
_INSERT_VECTOR = text("""
    INSERT INTO chunk_embeddings (chunk_id, model_id, embedding)
    VALUES (:chunk_id, :model_id, CAST(:vector AS vector))
    ON CONFLICT (chunk_id, model_id) DO NOTHING
    RETURNING chunk_id
""")
_MATCH_VECTOR = text("""
    SELECT embedding = CAST(:vector AS vector)
    FROM chunk_embeddings
    WHERE chunk_id = :chunk_id AND model_id = :model_id
""")
_READ_CHUNK = text("""
    SELECT c.chunk_id, v.document_id, c.version_id, c.ordinal, c.content_type,
           c.content AS text, c.section_path, c.token_count, c.table_id, c.source_block_ids
    FROM chunks AS c
    JOIN document_versions AS v ON v.version_id = c.version_id
    WHERE c.chunk_id = :chunk_id
""")
_READ_SPANS = text("""
    SELECT pdf_page, line_start, line_end, section_path
    FROM chunk_source_spans
    WHERE chunk_id = :chunk_id
    ORDER BY span_no
""")
_READ_VECTOR = text("""
    SELECT CAST(embedding AS text)
    FROM chunk_embeddings
    WHERE chunk_id = :chunk_id AND model_id = :model_id
""")


class VectorStorageError(ValueError):
    """A chunk does not satisfy the vector store's write contract."""


def _serialize_vector(chunk: Chunk) -> str:
    values = chunk.embedding
    if values is None or len(values) != VECTOR_DIMENSIONS:
        raise VectorStorageError(f"An embedding must have exactly {VECTOR_DIMENSIONS:,} dimensions")

    # pgvector stores single-precision values and skips zero vectors in cosine indexes.
    try:
        stored = array("f", values)
    except OverflowError:
        raise VectorStorageError("Embedding values must fit in finite float32") from None
    if not all(isfinite(value) for value in stored):
        raise VectorStorageError("Embedding values must fit in finite float32")
    if not any(stored):
        raise VectorStorageError("An embedding must be nonzero at float32 precision")
    return json.dumps(stored.tolist(), allow_nan=False, separators=(",", ":"))


def read_chunk_metadata(connection: Connection, chunk_id: UUID) -> Chunk | None:
    """Load a chunk and its source spans without loading an embedding."""
    params = {"chunk_id": chunk_id}
    row = connection.execute(_READ_CHUNK, params).mappings().one_or_none()
    if row is None:
        return None
    spans = connection.execute(_READ_SPANS, params).mappings()
    return Chunk.model_validate({**row, "source_spans": [dict(span) for span in spans]})


def write_chunk_metadata(connection: Connection, chunk: Chunk) -> None:
    """Stage metadata in the caller's transaction, including before embedding succeeds."""
    params = chunk.model_dump(exclude={"embedding", "embedding_model", "source_spans"})
    params["source_block_ids"] = list(chunk.source_block_ids)
    if connection.execute(_INSERT_CHUNK, params).scalar_one_or_none() is None:
        existing = read_chunk_metadata(connection, chunk.chunk_id)
        if existing is None:
            raise VectorStorageError("The version must belong to the chunk's document")
        if existing != chunk.model_copy(update={"embedding": None, "embedding_model": None}):
            raise VectorStorageError(f"Stored metadata differs for chunk {chunk.chunk_id}")
        return

    connection.execute(
        _INSERT_SPAN,
        [
            {"chunk_id": chunk.chunk_id, "span_no": index, **span.model_dump()}
            for index, span in enumerate(chunk.source_spans, start=1)
        ],
    )


class PgVectorStore:
    """Persist embedded chunks against the baseline schema on the engine's search path."""

    def __init__(self, engine: Engine) -> None:
        if engine.dialect.name != "postgresql":
            raise ValueError("Vector storage requires PostgreSQL with pgvector")
        self._engine = engine

    def write(self, chunk: Chunk) -> None:
        """Write one chunk atomically. Replaying identical data is safe."""
        chunk = Chunk.model_validate(chunk)
        model_id = chunk.embedding_model
        if model_id is None or not model_id.strip():
            raise VectorStorageError("An embedding model ID is required")
        vector = _serialize_vector(chunk)
        model = {"model_id": model_id, "dimensions": VECTOR_DIMENSIONS}
        embedding = {"chunk_id": chunk.chunk_id, "model_id": model_id, "vector": vector}

        with self._engine.begin() as connection:
            write_chunk_metadata(connection, chunk)
            connection.execute(_REGISTER_MODEL, model)
            if connection.execute(_MODEL_DIMENSIONS, model).scalar_one() != VECTOR_DIMENSIONS:
                raise VectorStorageError("The registered model has incompatible dimensions")
            if (
                connection.execute(_INSERT_VECTOR, embedding).scalar_one_or_none() is None
                and not connection.execute(_MATCH_VECTOR, embedding).scalar_one()
            ):
                raise VectorStorageError("A different embedding already exists for the chunk and model")

    def get(self, chunk_id: UUID, model_id: str) -> Chunk | None:
        """Load a stored chunk with its vector for the requested model configuration."""
        with self._engine.connect() as connection:
            vector = connection.execute(
                _READ_VECTOR, {"chunk_id": chunk_id, "model_id": model_id}
            ).scalar_one_or_none()
            if vector is None:
                return None
            chunk = read_chunk_metadata(connection, chunk_id)
            if chunk is None:
                raise VectorStorageError("A stored embedding has no matching chunk")
            return Chunk.model_validate(
                {
                    **chunk.model_dump(),
                    "embedding": json.loads(vector),
                    "embedding_model": model_id,
                }
            )
