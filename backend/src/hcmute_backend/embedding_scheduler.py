"""FIFO admission and quota accounting for asynchronous embedding consumers."""

import asyncio
import math
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, tzinfo
from email.utils import parsedate_to_datetime
from typing import Generic, Protocol, TypeVar

from ._chunking import TokenCounter, count
from .identifiers import new_id

T = TypeVar("T")


@dataclass(frozen=True)
class SchedulerLimits:
    requests_per_minute: int = 15
    tokens_per_minute: int = 250_000
    requests_per_day: int = 500
    timezone: tzinfo = UTC
    concurrency: int = 1

    def __post_init__(self) -> None:
        for name in ("requests_per_minute", "tokens_per_minute", "requests_per_day", "concurrency"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if not isinstance(self.timezone, tzinfo):
            raise ValueError("timezone must be a tzinfo instance")


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0

    def __post_init__(self) -> None:
        if type(self.max_attempts) is not int or self.max_attempts <= 0:
            raise ValueError("max_attempts must be a positive integer")
        for delay in (self.initial_delay, self.max_delay):
            if type(delay) not in (int, float) or not math.isfinite(delay) or delay <= 0:
                raise ValueError("retry delays must be positive and finite")


class RetryableError(Exception):
    """The consumer signals a transient failure. Other exceptions propagate."""

    def __init__(
        self, message: str = "", *, retry_after_seconds: float | None = None
    ) -> None:
        super().__init__(message)
        if retry_after_seconds is not None and (
            not math.isfinite(retry_after_seconds) or retry_after_seconds < 0
        ):
            raise ValueError("retry_after_seconds must be finite and nonnegative")
        self.retry_after_seconds = retry_after_seconds


def parse_retry_after(value: str | None, *, now: float | None = None) -> float | None:
    """Read an HTTP Retry-After header as delta-seconds or an HTTP date."""
    if value is None:
        return None
    value = value.strip()
    if value.isascii() and value.isdecimal():
        seconds = float(value)
        return seconds if math.isfinite(seconds) else None
    try:
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            date = date.replace(tzinfo=UTC)
        return max(0.0, date.timestamp() - (time.time() if now is None else now))
    except (ValueError, OverflowError, OSError):
        return None


class RequestTooLarge(ValueError):
    """The estimate cannot fit even in an empty minute."""


@dataclass(frozen=True)
class EmbeddingResult(Generic[T]):
    value: T
    actual_tokens: int | None = None

    def __post_init__(self) -> None:
        tokens = self.actual_tokens
        if tokens is not None and (type(tokens) is not int or tokens < 0):
            raise ValueError("actual_tokens must be a nonnegative integer or None")


class Clock:
    def now(self) -> float:
        """UTC Unix timestamp in seconds."""
        return time.time()

    async def wait(self, seconds: float, wake: asyncio.Event | None = None) -> None:
        if wake is None:
            await asyncio.sleep(seconds)
            return
        try:
            async with asyncio.timeout(seconds):
                await wake.wait()
        except TimeoutError:
            pass


@dataclass
class Attempt:
    started: float
    estimated: int
    actual: int | None = None

    @property
    def tokens(self) -> int:
        return self.estimated if self.actual is None else self.actual


@dataclass
class QuotaUsage:
    day: date | None = None
    requests: int = 0
    window: dict[str, Attempt] = field(default_factory=dict)

    def reserve(self, now: float, estimate: int, limits: SchedulerLimits) -> str | float:
        """Return a reservation ID, or a timestamp to recheck without charging."""
        today = datetime.fromtimestamp(now, limits.timezone).date()
        if self.day != today:
            self.day, self.requests = today, 0
        self.window = {
            key: item for key, item in self.window.items() if item.started + 60 > now
        }
        if self.requests >= limits.requests_per_day:
            tomorrow = today + timedelta(days=1)
            return datetime.combine(tomorrow, datetime.min.time(), limits.timezone).timestamp()

        attempts = self.window.values()
        if (
            len(attempts) >= limits.requests_per_minute
            or sum(item.tokens for item in attempts) + estimate > limits.tokens_per_minute
        ):
            return min(item.started for item in attempts) + 60

        key = str(new_id())
        self.window[key] = Attempt(now, estimate)
        self.requests += 1
        return key

    def cancel(self, key: str, zone: tzinfo) -> None:
        """Undo an admission cancelled before dispatch, even across midnight."""
        item = self.window.pop(key, None)
        if item is not None and datetime.fromtimestamp(item.started, zone).date() == self.day:
            self.requests -= 1


class QuotaStore(Protocol):
    async def update(self, change: Callable[[QuotaUsage], T]) -> T:
        """Atomically load, change and commit one shared quota scope."""
        ...


class EmbeddingScheduler:
    """Share one scheduler per event loop for FIFO ordering and concurrency."""

    def __init__(
        self,
        *,
        count_tokens: TokenCounter,
        store: QuotaStore,
        limits: SchedulerLimits = SchedulerLimits(),
        retry: RetryPolicy = RetryPolicy(),
        clock: Clock | None = None,
    ) -> None:
        self._count_tokens = count_tokens
        self._store = store
        self._limits = limits
        self._retry = retry
        self._clock = clock or Clock()
        self._slots = asyncio.Semaphore(limits.concurrency)
        self._queue = asyncio.Lock()
        self._changed = asyncio.Event()

    async def schedule(
        self, text: str, consume: Callable[[str], Awaitable[EmbeddingResult[T]]]
    ) -> T:
        """Await one job. Cancelling the caller also cancels its wait or consumer."""
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Provide nonblank text for embedding.")
        estimate = count(text, self._count_tokens)
        if not estimate:
            raise ValueError("A nonblank request needs a positive token estimate")
        if estimate > self._limits.tokens_per_minute:
            raise RequestTooLarge("Estimated tokens exceed the per-minute limit")

        delay = min(self._retry.initial_delay, self._retry.max_delay)
        attempt = 1
        while True:
            async with self._slots:
                key = await self._admit(estimate)
                try:
                    result = await consume(text)
                except RetryableError as exc:
                    retry_delay = max(delay, exc.retry_after_seconds or 0)
                    # A shorter wait would violate the provider's minimum delay.
                    if attempt == self._retry.max_attempts or retry_delay > self._retry.max_delay:
                        raise
                else:
                    if result.actual_tokens is not None:
                        await self._record(key, result.actual_tokens)
                    return result.value
            # Retrying jobs rejoin the tail without occupying an execution slot.
            await self._clock.wait(retry_delay)
            attempt += 1
            delay = min(delay * 2, self._retry.max_delay)

    async def _admit(self, estimate: int) -> str:
        # asyncio.Lock is FIFO. Only the head may wait for quota, so a smaller
        # request cannot skip a large one. No store transaction spans a wait.
        async with self._queue:
            while True:
                self._changed.clear()
                decision = await self._reserve(estimate)
                if isinstance(decision, str):
                    return decision
                delay = decision - self._clock.now()
                if delay > 0:
                    await self._clock.wait(delay, self._changed)

    async def _reserve(self, estimate: int) -> str | float:
        def reserve(usage: QuotaUsage) -> str | float:
            return usage.reserve(self._clock.now(), estimate, self._limits)

        # Cancelling a coroutine cannot stop an in-progress database commit.
        # Observe its outcome before allowing the next job through the queue.
        pending = asyncio.create_task(self._store.update(reserve))
        try:
            return await asyncio.shield(pending)
        except asyncio.CancelledError:
            decision = await pending
            if isinstance(decision, str):
                await self._store.update(
                    lambda usage: usage.cancel(decision, self._limits.timezone)
                )
            raise

    async def _record(self, key: str, tokens: int) -> None:
        def reconcile(usage: QuotaUsage) -> None:
            # A late response may already have aged out of the rolling window.
            if key in usage.window:
                usage.window[key].actual = tokens

        await self._store.update(reconcile)
        self._changed.set()
