"""Persistent failure records for resuming document embedding by chunk ID."""

import time
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Column, Engine, Float, MetaData, String, Table, Uuid, or_, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

_failures = Table(
    "embedding_failures",
    MetaData(),
    Column("run_id", Uuid, primary_key=True),
    Column("chunk_id", Uuid, primary_key=True),
    Column("reason", String, nullable=False),
    Column("retry_not_before", Float),
)


@dataclass(frozen=True)
class EmbeddingFailure:
    run_id: UUID
    chunk_id: UUID
    reason: str
    retry_not_before: float | None = None


class SqlEmbeddingFailureStore:
    """Persist terminal failures without saving provider responses or passage text."""

    def __init__(self, engine: Engine) -> None:
        if engine.dialect.name not in {"postgresql", "sqlite"}:
            raise ValueError("Embedding failure storage requires PostgreSQL or SQLite")
        self._engine = engine

    def initialize(self) -> None:
        """Create the table during worker setup."""
        _failures.create(self._engine, checkfirst=True)

    def record(self, failure: EmbeddingFailure) -> None:
        insert = sqlite_insert if self._engine.dialect.name == "sqlite" else pg_insert
        values = {
            "reason": failure.reason,
            "retry_not_before": failure.retry_not_before,
        }
        stmt = insert(_failures).values(
            run_id=failure.run_id, chunk_id=failure.chunk_id, **values
        )
        with self._engine.begin() as connection:
            connection.execute(
                stmt.on_conflict_do_update(index_elements=["run_id", "chunk_id"], set_=values)
            )

    def list_failed(self, run_id: UUID, *, ready_only: bool = False) -> list[EmbeddingFailure]:
        table = _failures.c
        stmt = select(_failures).where(table.run_id == run_id).order_by(table.chunk_id)
        if ready_only:
            stmt = stmt.where(
                or_(table.retry_not_before.is_(None), table.retry_not_before <= time.time())
            )
        with self._engine.connect() as connection:
            return [EmbeddingFailure(**values) for values in connection.execute(stmt).mappings()]

    def resolve(self, run_id: UUID, chunk_id: UUID) -> None:
        """Clear a failure after the recovered vector has been durably handled."""
        with self._engine.begin() as connection:
            connection.execute(
                _failures.delete().where(
                    _failures.c.run_id == run_id, _failures.c.chunk_id == chunk_id
                )
            )
