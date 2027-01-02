"""Transactional scheduler state for a caller-supplied SQLAlchemy engine."""

import asyncio
from collections.abc import Callable
from dataclasses import asdict
from typing import TypeVar

from sqlalchemy import JSON, Column, Date, Engine, Integer, MetaData, String, Table, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .embedding_scheduler import Attempt, QuotaUsage

T = TypeVar("T")

_quotas = Table(
    "embedding_quotas",
    MetaData(),
    Column("scope", String, primary_key=True),
    Column("day", Date),
    Column("requests", Integer, nullable=False),
    Column("attempts", JSON, nullable=False),
)


class SqlQuotaStore:
    """Share a scope across schedulers using the same limits and timezone."""

    def __init__(self, engine: Engine, *, scope: str) -> None:
        if not scope.strip():
            raise ValueError("Provide a nonblank quota scope")
        if engine.dialect.name not in {"postgresql", "sqlite"}:
            raise ValueError("Quota storage requires PostgreSQL or SQLite")
        self._engine = engine
        self._scope = scope

    def initialize(self) -> None:
        """Create the table once at setup, before starting workers."""
        _quotas.create(self._engine, checkfirst=True)

    async def update(self, change: Callable[[QuotaUsage], T]) -> T:
        return await asyncio.to_thread(self._update, change)

    def _update(self, change: Callable[[QuotaUsage], T]) -> T:
        # The first write also takes SQLite's writer lock. PostgreSQL locks
        # only this scope's row with SELECT FOR UPDATE until commit.
        insert = sqlite_insert if self._engine.dialect.name == "sqlite" else pg_insert
        seed = insert(_quotas).values(scope=self._scope, requests=0, attempts={})
        scope = _quotas.c.scope == self._scope
        with self._engine.begin() as connection:
            connection.execute(seed.on_conflict_do_nothing(index_elements=["scope"]))
            row = connection.execute(select(_quotas).where(scope).with_for_update()).one()
            usage = QuotaUsage(
                day=row.day,
                requests=row.requests,
                window={key: Attempt(**item) for key, item in row.attempts.items()},
            )
            result = change(usage)
            connection.execute(
                _quotas.update().where(scope).values(
                    day=usage.day,
                    requests=usage.requests,
                    attempts={key: asdict(item) for key, item in usage.window.items()},
                )
            )
        return result
