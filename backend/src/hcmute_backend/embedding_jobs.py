"""Record terminal document embedding failures after quota-aware scheduling."""

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar
from uuid import UUID

from .contracts import Chunk
from .embedding_failures import EmbeddingFailure, SqlEmbeddingFailureStore
from .embedding_scheduler import EmbeddingResult, EmbeddingScheduler, RetryableError

T = TypeVar("T")


class EmbeddingJobs:
    """Run document chunks with a caller-supplied async embedding consumer."""

    def __init__(self, scheduler: EmbeddingScheduler, failures: SqlEmbeddingFailureStore) -> None:
        self._scheduler = scheduler
        self._failures = failures

    async def embed_chunk(
        self,
        run_id: UUID,
        chunk: Chunk,
        consume: Callable[[str], Awaitable[EmbeddingResult[T]]],
    ) -> T:
        """Persist the chunk ID if the job fails, then propagate the original failure."""
        try:
            return await self._scheduler.schedule(chunk.text, consume)
        except Exception as error:
            if isinstance(error, RetryableError):
                reason = "transient_failure"
                delay = error.retry_after_seconds
            else:
                reason = "embedding_failed"
                delay = None
            failure = EmbeddingFailure(
                run_id,
                chunk.chunk_id,
                reason,
                retry_not_before=None if delay is None else time.time() + delay,
            )
            await asyncio.to_thread(self._failures.record, failure)
            raise
