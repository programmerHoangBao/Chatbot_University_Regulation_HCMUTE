"""Resume document indexing and publish only complete PostgreSQL revisions."""

import asyncio
import json
import time
from collections.abc import Awaitable, Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import file_digest, sha256
from pathlib import Path
from uuid import UUID

from sqlalchemy import Connection, Engine, text

from .chunk_validation import validate_chunks_for_indexing
from .contracts import Chunk
from .embedding_failures import SqlEmbeddingFailureStore
from .embedding_jobs import EmbeddingJobs
from .embedding_scheduler import EmbeddingResult, EmbeddingScheduler
from .identifiers import new_id
from .vector_store import PgVectorStore, read_chunk_metadata, write_chunk_metadata

_LOCK = text("SELECT pg_try_advisory_lock(hashtextextended(CAST(:document_id AS text), 0))")
_UNLOCK = text("SELECT pg_advisory_unlock(hashtextextended(CAST(:document_id AS text), 0))")
_DOCUMENT = text("SELECT active_version_id FROM documents WHERE document_id = :document_id")
_VERSION = text("""
    SELECT version_id, state, embedding_model_id
    FROM document_versions
    WHERE document_id = :document_id AND content_hash = :content_hash
""")
_NEW_VERSION = text("""
    INSERT INTO document_versions (version_id, document_id, content_hash, source_location, state)
    VALUES (:version_id, :document_id, :content_hash, :source_location, 'staged')
""")
_VERSION_CHUNKS = text("SELECT ordinal, chunk_id FROM chunks WHERE version_id = :version_id")
_COUNTS = text("""
    SELECT count(*), count(e.chunk_id)
    FROM chunks AS c
    LEFT JOIN chunk_embeddings AS e ON e.chunk_id = c.chunk_id AND e.model_id = :model_id
    WHERE c.version_id = :version_id
""")
_CACHED_VECTORS = text("""
    SELECT c.chunk_id, c.version_id, c.content, CAST(e.embedding AS text) AS embedding
    FROM chunks AS c
    JOIN chunk_embeddings AS e ON e.chunk_id = c.chunk_id
    WHERE (c.version_id = :version_id OR c.version_id = :active_version_id)
      AND e.model_id = :model_id
    ORDER BY CASE WHEN c.version_id = :version_id THEN 0 ELSE 1 END, c.ordinal
""")
_FIND_RUN = text("""
    SELECT run_id FROM ingestion_runs
    WHERE version_id = :version_id AND diagnostics->>'model_id' = :model_id
      AND state IN ('running', 'failed')
    ORDER BY started_at DESC, run_id DESC
    LIMIT 1
""")
_START_RUN = text("""
    INSERT INTO ingestion_runs (run_id, version_id, state, diagnostics, started_at)
    VALUES (:run_id, :version_id, 'running', CAST(:diagnostics AS jsonb), now())
    ON CONFLICT (run_id) DO UPDATE SET state = 'running', started_at = now(), finished_at = NULL
""")
_END_RUN = text("UPDATE ingestion_runs SET state = :state, finished_at = now() WHERE run_id = :run_id")
_ACTIVATE = text("""
    UPDATE documents SET active_version_id = :version_id
    WHERE document_id = :document_id
      AND active_version_id IS NOT DISTINCT FROM CAST(:active_version_id AS uuid)
    RETURNING document_id
""")
_VALIDATE = text("""
    UPDATE document_versions SET state = 'validated', embedding_model_id = :model_id
    WHERE version_id = :version_id
""")
_RETIRE = text("UPDATE document_versions SET state = 'retired' WHERE version_id = :active_version_id")


class IndexingError(ValueError):
    """The supplied revision cannot be indexed or activated safely."""


@dataclass(frozen=True)
class IndexingResult:
    version_id: UUID
    run_id: UUID | None
    embedded_chunks: int
    reused_chunks: int


def _file_fingerprint(path: Path) -> str:
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def _chunk_key(content: str) -> tuple[bytes, str]:
    # Include the exact input text in the lookup and keep its source metadata separate.
    return sha256(content.encode("utf-8")).digest(), content


@contextmanager
def _lock_document(engine: Engine, document_id: UUID) -> Iterator[Connection]:
    params = {"document_id": document_id}
    with engine.connect() as connection:
        if not connection.execute(_LOCK, params).scalar_one():
            raise IndexingError("An indexing job is already running for this document")
        try:
            connection.commit()
            yield connection
        finally:
            try:
                connection.rollback()
                if not connection.execute(_UNLOCK, params).scalar_one():
                    raise RuntimeError("Could not release the indexing lock")
                connection.commit()
            except BaseException:
                connection.invalidate()
                raise


def _stage_chunks(connection: Connection, version_id: UUID, chunks: list[Chunk]) -> list[Chunk]:
    existing = dict(connection.execute(_VERSION_CHUNKS, {"version_id": version_id}).all())
    if existing.keys() - {chunk.ordinal for chunk in chunks}:
        raise IndexingError("Prepared chunks do not cover the already staged revision")
    staged = []
    for chunk in chunks:
        if chunk.ordinal in existing:
            chunk = chunk.model_copy(update={"chunk_id": existing[chunk.ordinal]})
            if read_chunk_metadata(connection, chunk.chunk_id) != chunk:
                raise IndexingError(f"Chunk metadata changed at ordinal {chunk.ordinal}")
        else:
            write_chunk_metadata(connection, chunk)
        staged.append(chunk)
    return staged


def _start_run(connection: Connection, version_id: UUID, model_id: str) -> UUID:
    params = {"version_id": version_id, "model_id": model_id}
    run_id = connection.execute(_FIND_RUN, params).scalar_one_or_none() or new_id()
    connection.execute(
        _START_RUN, {**params, "run_id": run_id, "diagnostics": json.dumps({"model_id": model_id})}
    )
    return run_id


class IncrementalIndexer:
    """Index already reviewed source chunks using a caller-supplied embedding consumer."""

    def __init__(
        self,
        engine: Engine,
        scheduler: EmbeddingScheduler,
        failures: SqlEmbeddingFailureStore,
    ) -> None:
        self._engine = engine
        self._store = PgVectorStore(engine)
        self._jobs = EmbeddingJobs(scheduler, failures)
        self._failures = failures

    async def index(
        self,
        document_id: UUID,
        pdf_path: Path,
        model_id: str,
        prepare_reviewed_chunks: Callable[[UUID], Iterable[Chunk]],
        consume: Callable[[str], Awaitable[EmbeddingResult[list[float]]]],
        *,
        max_tokens: int,
    ) -> IndexingResult:
        """Index one revision. The preparation callback must reject unreviewed input."""
        if not isinstance(model_id, str) or not model_id.strip():
            raise IndexingError("Provide a stable model configuration ID")
        fingerprint = _file_fingerprint(pdf_path)
        params = {"document_id": document_id, "content_hash": fingerprint, "model_id": model_id}
        with _lock_document(self._engine, document_id) as connection:
            with connection.begin():
                document = connection.execute(_DOCUMENT, params).one_or_none()
                if document is None:
                    raise IndexingError("Register the document before indexing it")
                active_version_id = document.active_version_id
                version = connection.execute(_VERSION, params).one_or_none()
                version_id = new_id() if version is None else version.version_id
                params.update(version_id=version_id, active_version_id=active_version_id)
                if version is None:
                    connection.execute(_NEW_VERSION, {**params, "source_location": str(pdf_path)})
                elif version.state == "retired":
                    raise IndexingError("A retired PDF revision cannot replace the current version")
                elif version.state == "validated" and (
                    version_id == active_version_id and version.embedding_model_id == model_id
                ):
                    total, indexed = connection.execute(_COUNTS, params).one()
                    if total and total == indexed:
                        return IndexingResult(version_id, None, 0, total)

            chunks = validate_chunks_for_indexing(
                prepare_reviewed_chunks(version_id), max_tokens=max_tokens
            )
            if not chunks or any(
                chunk.document_id != document_id or chunk.version_id != version_id
                for chunk in chunks
            ):
                raise IndexingError("Provide a nonempty set of chunks for this document revision")
            if _file_fingerprint(pdf_path) != fingerprint:
                raise IndexingError("The source PDF changed during preparation")
            chunks = [
                chunk.model_copy(update={"embedding": None, "embedding_model": None})
                for chunk in sorted(chunks, key=lambda item: item.ordinal)
            ]

            with connection.begin():
                chunks = _stage_chunks(connection, version_id, chunks)
                run_id = _start_run(connection, version_id, model_id)
                saved = connection.execute(_CACHED_VECTORS, params).all()
            ready_ids = {row.chunk_id for row in saved if row.version_id == version_id}
            cache = {}
            for row in saved:
                cache.setdefault(_chunk_key(row.content), row.embedding)

            try:
                pending = {
                    failure.chunk_id: failure for failure in await asyncio.to_thread(
                        self._failures.list_failed, run_id
                    )
                }
                embedded = 0
                for chunk in chunks:
                    if chunk.chunk_id not in ready_ids:
                        key = _chunk_key(chunk.text)
                        failure = pending.get(chunk.chunk_id)
                        cached = cache.get(key)
                        if cached is not None:
                            vector = json.loads(cached)
                        else:
                            if failure and (failure.retry_not_before or 0) > time.time():
                                raise IndexingError(f"Retry is deferred for chunk {chunk.chunk_id}")
                            vector = await self._jobs.embed_chunk(run_id, chunk, consume)
                            embedded += 1
                        self._store.write(chunk.model_copy(
                            update={"embedding": vector, "embedding_model": model_id}
                        ))
                        cache[key] = json.dumps(vector)
                    if chunk.chunk_id in pending:
                        await asyncio.to_thread(self._failures.resolve, run_id, chunk.chunk_id)

                with connection.begin():
                    total, indexed = connection.execute(_COUNTS, params).one()
                    if total != len(chunks) or indexed != total:
                        raise IndexingError("The replacement revision has incomplete embeddings")
                    if connection.execute(_ACTIVATE, params).scalar_one_or_none() is None:
                        raise IndexingError("The active revision changed during indexing")
                    connection.execute(_VALIDATE, params)
                    if active_version_id is not None and active_version_id != version_id:
                        connection.execute(_RETIRE, params)
                    connection.execute(_END_RUN, {"run_id": run_id, "state": "completed"})
            except (Exception, asyncio.CancelledError):
                with connection.begin():
                    connection.execute(_END_RUN, {"run_id": run_id, "state": "failed"})
                raise
        return IndexingResult(version_id, run_id, embedded, len(chunks) - embedded)
