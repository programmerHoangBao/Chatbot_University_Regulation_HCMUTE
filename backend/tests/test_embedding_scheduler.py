"""Offline scheduling checks with synthetic consumers and virtual time."""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import TypeVar
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import create_engine

from hcmute_backend.embedding_quota_store import SqlQuotaStore
from hcmute_backend.embedding_scheduler import (
    Clock,
    EmbeddingResult,
    EmbeddingScheduler,
    QuotaUsage,
    RequestTooLarge,
    RetryableError,
    RetryPolicy,
    SchedulerLimits,
)

T = TypeVar("T")
MIDNIGHT = datetime(2026, 1, 1, tzinfo=UTC).timestamp()


class MemoryStore:
    def __init__(self) -> None:
        self.usage = QuotaUsage()

    async def update(self, change: Callable[[QuotaUsage], T]) -> T:
        return change(self.usage)


class VirtualClock(Clock):
    def __init__(self, start: float = MIDNIGHT, *, paused: bool = False) -> None:
        self.now_seconds = start
        self.paused = paused
        self.delays: list[float] = []
        self.waiting = asyncio.Event()

    def now(self) -> float:
        return self.now_seconds

    async def wait(self, seconds: float, wake: asyncio.Event | None = None) -> None:
        self.delays.append(seconds)
        if self.paused:
            self.waiting.set()
            await (wake or asyncio.Event()).wait()
        else:
            self.now_seconds += seconds
            await asyncio.sleep(0)


def test_defaults_and_permanently_invalid_jobs() -> None:
    limits = SchedulerLimits()
    assert (limits.requests_per_minute, limits.tokens_per_minute, limits.requests_per_day) == (
        15, 250_000, 500
    )
    store = MemoryStore()
    scheduler = EmbeddingScheduler(count_tokens=len, store=store)
    consume = AsyncMock()
    with pytest.raises(RequestTooLarge):
        asyncio.run(scheduler.schedule("x" * 250_001, consume))
    with pytest.raises(ValueError):
        asyncio.run(scheduler.schedule(" ", consume))
    with pytest.raises(ValueError):
        EmbeddingResult("bad", actual_tokens=-1)
    with pytest.raises(ValueError):
        SchedulerLimits(concurrency=0)
    with pytest.raises(ValueError):
        RetryPolicy(initial_delay=float("nan"))
    consume.assert_not_awaited()
    assert store.usage.requests == 0


def test_rolling_minute_expires_individual_attempts_at_sixty_seconds() -> None:
    async def scenario() -> None:
        clock = VirtualClock(MIDNIGHT + 55)
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=MemoryStore(), clock=clock,
            limits=SchedulerLimits(requests_per_minute=2),
        )
        consume = AsyncMock(return_value=EmbeddingResult("ok"))
        await scheduler.schedule("first", consume)
        clock.now_seconds += 15
        await scheduler.schedule("second", consume)
        await scheduler.schedule("third", consume)
        await scheduler.schedule("fourth", consume)
        assert clock.delays == [45, 15]

    asyncio.run(scenario())


def test_concurrent_burst_obeys_default_minute_and_daily_limits() -> None:
    async def scenario() -> None:
        clock = VirtualClock()
        starts: list[tuple[str, float]] = []
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=MemoryStore(), clock=clock,
            limits=SchedulerLimits(concurrency=10),
        )

        async def consume(text: str) -> EmbeddingResult[str]:
            starts.append((text, clock.now() - MIDNIGHT))
            await asyncio.sleep(0)
            return EmbeddingResult(text)

        await asyncio.gather(*(scheduler.schedule(str(i), consume) for i in range(501)))
        assert starts[:500] == [(str(i), (i // 15) * 60) for i in range(500)]
        assert starts[500] == ("500", 86_400)

    asyncio.run(scenario())


def test_actual_tokens_replace_estimate_including_zero_and_overrun() -> None:
    async def scenario() -> None:
        clock, store = VirtualClock(), MemoryStore()
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=store, clock=clock,
            limits=SchedulerLimits(tokens_per_minute=5),
        )
        consume = AsyncMock(side_effect=[
            EmbeddingResult(1, 0), EmbeddingResult(2, 7), EmbeddingResult(3)
        ])
        assert await scheduler.schedule("12345", consume) == 1
        assert await scheduler.schedule("12345", consume) == 2
        assert clock.delays == []
        assert [item.actual for item in store.usage.window.values()] == [0, 7]
        assert await scheduler.schedule("a", consume) == 3
        assert clock.delays == [60]
        assert store.usage.requests == 3
        assert [item.tokens for item in store.usage.window.values()] == [1]

    asyncio.run(scenario())


def test_daily_reset_preserves_the_previous_minutes_tail() -> None:
    async def scenario() -> None:
        clock = VirtualClock(MIDNIGHT - 7 * 3600 - 10)
        store = MemoryStore()
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=store, clock=clock,
            limits=SchedulerLimits(
                requests_per_day=1, requests_per_minute=1,
                timezone=timezone(timedelta(hours=7)),
            ),
        )
        consume = AsyncMock(return_value=EmbeddingResult("ok"))
        await scheduler.schedule("before midnight", consume)
        await scheduler.schedule("after midnight", consume)
        assert clock.delays == [10, 50]
        assert store.usage.requests == 1
        assert store.usage.day == datetime(2026, 1, 1).date()

    asyncio.run(scenario())


def test_concurrent_fifo_cancellation_and_consumer_failure_release_slots() -> None:
    async def scenario() -> None:
        started: list[str] = []
        release = asyncio.Event()
        full = asyncio.Event()
        advanced = asyncio.Event()
        store = MemoryStore()
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=store, limits=SchedulerLimits(concurrency=2)
        )

        async def consume(text: str) -> EmbeddingResult[str]:
            started.append(text)
            if text == "fail":
                full.set()
            if text == "next":
                advanced.set()
            await release.wait()
            if text == "fail":
                raise ValueError("permanent")
            return EmbeddingResult(text)

        jobs = [
            asyncio.create_task(scheduler.schedule(text, consume))
            for text in ("running", "fail", "queued", "next", "last")
        ]
        await full.wait()
        assert started == ["running", "fail"]
        jobs[2].cancel()
        jobs[0].cancel()
        for job in (jobs[2], jobs[0]):
            with pytest.raises(asyncio.CancelledError):
                await job
        await advanced.wait()
        assert started == ["running", "fail", "next"]
        release.set()
        with pytest.raises(ValueError, match="permanent"):
            await jobs[1]
        assert await asyncio.gather(*jobs[3:]) == ["next", "last"]
        assert started == ["running", "fail", "next", "last"]
        assert store.usage.requests == 4

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_cancellation_during_persistence_refunds_undispatched_job() -> None:
    async def scenario() -> None:
        saving, committed = asyncio.Event(), asyncio.Event()

        class SlowStore(MemoryStore):
            async def update(self, change: Callable[[QuotaUsage], T]) -> T:
                result = change(self.usage)
                saving.set()
                await committed.wait()
                return result

        store, consume = SlowStore(), AsyncMock()
        scheduler = EmbeddingScheduler(count_tokens=len, store=store)
        job = asyncio.create_task(scheduler.schedule("cancel", consume))
        await saving.wait()
        job.cancel()
        committed.set()
        with pytest.raises(asyncio.CancelledError):
            await job
        consume.assert_not_awaited()
        assert store.usage.requests == 0
        assert not store.usage.window

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_cancelling_head_waiter_unblocks_smaller_job_without_charge() -> None:
    async def scenario() -> None:
        clock, store = VirtualClock(paused=True), MemoryStore()
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=store, clock=clock,
            limits=SchedulerLimits(tokens_per_minute=5, concurrency=3),
        )
        consume = AsyncMock(return_value=EmbeddingResult("ok"))
        await scheduler.schedule("1234", consume)
        head = asyncio.create_task(scheduler.schedule("ab", consume))
        tail = asyncio.create_task(scheduler.schedule("c", consume))
        await clock.waiting.wait()
        assert consume.await_count == 1
        head.cancel()
        with pytest.raises(asyncio.CancelledError):
            await head
        assert await tail == "ok"
        assert store.usage.requests == 2

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_in_flight_reservation_blocks_until_actual_count_releases_capacity() -> None:
    async def scenario() -> None:
        clock = VirtualClock(paused=True)
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=MemoryStore(), clock=clock,
            limits=SchedulerLimits(tokens_per_minute=5, concurrency=2),
        )
        started: list[str] = []

        async def consume(text: str) -> EmbeddingResult[str]:
            started.append(text)
            if text == "first":
                await clock.waiting.wait()
                assert started == ["first"]
            return EmbeddingResult(text, 1)

        results = await asyncio.gather(
            scheduler.schedule("first", consume), scheduler.schedule("next", consume)
        )
        assert results == ["first", "next"]
        assert clock.delays == [60]
        assert clock.now() == MIDNIGHT

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_retries_use_capped_backoff_and_reserve_each_attempt() -> None:
    async def scenario() -> None:
        clock, store = VirtualClock(), MemoryStore()
        scheduler = EmbeddingScheduler(
            count_tokens=len, store=store, clock=clock,
            limits=SchedulerLimits(requests_per_minute=3),
            retry=RetryPolicy(max_attempts=4, initial_delay=2, max_delay=5),
        )
        consume = AsyncMock(side_effect=[RetryableError] * 3 + [EmbeddingResult(42)])
        assert await scheduler.schedule("retry", consume) == 42
        assert clock.delays == [2, 4, 5, 49]
        assert store.usage.requests == 4

        failing = AsyncMock(side_effect=RetryableError("temporary"))
        with pytest.raises(RetryableError, match="temporary"):
            await scheduler.schedule("again", failing)
        assert failing.await_count == 4
        assert store.usage.requests == 8

    asyncio.run(scenario())


def test_backoff_can_be_cancelled_and_does_not_hold_an_execution_slot() -> None:
    async def scenario() -> None:
        clock, store = VirtualClock(paused=True), MemoryStore()
        scheduler = EmbeddingScheduler(count_tokens=len, store=store, clock=clock)
        failing = AsyncMock(side_effect=RetryableError())
        retrying = asyncio.create_task(scheduler.schedule("retry", failing))
        await clock.waiting.wait()
        other = AsyncMock(return_value=EmbeddingResult("ok"))
        assert await scheduler.schedule("next", other) == "ok"
        retrying.cancel()
        with pytest.raises(asyncio.CancelledError):
            await retrying
        failing.assert_awaited_once()
        assert store.usage.requests == 2

    asyncio.run(asyncio.wait_for(scenario(), timeout=3))


def test_sql_restart_recovers_daily_and_minute_usage(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'quota.db'}"
    clock = VirtualClock()
    limits = SchedulerLimits(requests_per_day=2, tokens_per_minute=5)

    async def run_once() -> None:
        engine = create_engine(url)
        try:
            store = SqlQuotaStore(engine, scope="shared")
            store.initialize()
            scheduler = EmbeddingScheduler(
                count_tokens=len, store=store, clock=clock, limits=limits
            )
            await scheduler.schedule("x", AsyncMock(return_value=EmbeddingResult(1, 5)))
        finally:
            engine.dispose()

    for _ in range(3):
        asyncio.run(run_once())
    assert clock.delays == [60, 86_340]


def test_concurrent_schedulers_share_atomic_daily_limit(tmp_path: Path) -> None:
    engine = create_engine(f"sqlite:///{tmp_path / 'shared.db'}")
    clock = VirtualClock(paused=True)
    consume = AsyncMock(return_value=EmbeddingResult("ok"))
    store = SqlQuotaStore(engine, scope="one")
    store.initialize()

    async def scenario() -> None:
        schedulers = [
            EmbeddingScheduler(
                count_tokens=len, store=SqlQuotaStore(engine, scope="one"), clock=clock,
                limits=SchedulerLimits(requests_per_day=1),
            )
            for _ in range(2)
        ]
        jobs = [asyncio.create_task(s.schedule("x", consume)) for s in schedulers]
        await clock.waiting.wait()
        await asyncio.wait(jobs, return_when=asyncio.FIRST_COMPLETED)
        assert consume.await_count == 1
        assert clock.delays == [86_400]
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
        assert await store.update(lambda usage: usage.requests) == 1

    try:
        asyncio.run(asyncio.wait_for(scenario(), timeout=5))
    finally:
        engine.dispose()
