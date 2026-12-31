"""Typed records shared by document processing, retrieval, and chat services."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, field_validator, model_validator

from .identifiers import new_id


class ContractModel(BaseModel):
    """Base type that rejects fields outside the documented contract."""

    model_config = ConfigDict(extra="forbid")


class DocumentBlockType(StrEnum):
    """Content kinds produced while extracting an ordered document."""

    HEADING = "heading"
    PARAGRAPH = "paragraph"
    TABLE = "table"
    FORMULA = "formula"
    MIXED = "mixed"


class ChunkContentType(StrEnum):
    """Content kinds supported by indexed chunks."""

    PARAGRAPH = "paragraph"
    TABLE = "table"
    FORMULA = "formula"
    MIXED = "mixed"


class MessageRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class MessageState(StrEnum):
    COMPLETE = "complete"
    INCOMPLETE = "incomplete"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    FAILED = "failed"


class UsageStage(StrEnum):
    INDEX_EMBEDDING = "index_embedding"
    QUERY_EMBEDDING = "query_embedding"
    REWRITING = "rewriting"
    GENERATION = "generation"


class SourceSpan(ContractModel, revalidate_instances="always"):
    """One inclusive line range in a PDF page and its section context."""

    pdf_page: int = Field(strict=True, gt=0)
    line_start: int = Field(strict=True, gt=0)
    line_end: int = Field(strict=True, gt=0)
    section_path: str = Field(pattern=r"\S")

    @model_validator(mode="after")
    def line_range_is_ordered(self) -> SourceSpan:
        if self.line_end < self.line_start:
            raise ValueError("line_end must be greater than or equal to line_start")
        return self


class DocumentBlock(ContractModel):
    """An ordered extracted block before it is split into indexed chunks."""

    document_id: UUID
    version_id: UUID
    ordinal: int = Field(gt=0)
    content_type: DocumentBlockType
    text: str = Field(min_length=1)
    section_path: str = Field(min_length=1)
    source_spans: list[SourceSpan] = Field(min_length=1)


class Chunk(ContractModel, revalidate_instances="always"):
    """A token-counted unit of document text with resolvable source spans."""

    chunk_id: UUID = Field(default_factory=new_id)
    document_id: UUID
    version_id: UUID
    ordinal: int = Field(strict=True, gt=0)
    content_type: ChunkContentType
    table_id: UUID | None = None
    source_block_ids: tuple[UUID, ...] = ()
    text: str = Field(pattern=r"\S")
    section_path: str = Field(pattern=r"\S")
    source_spans: list[SourceSpan] = Field(min_length=1)
    token_count: int = Field(strict=True, ge=0)
    embedding: list[FiniteFloat] | None = Field(default=None, min_length=1)
    embedding_model: str | None = Field(default=None, pattern=r"\S")

    @model_validator(mode="after")
    def embedding_has_model(self) -> Chunk:
        if self.embedding is not None and self.embedding_model is None:
            raise ValueError("embedding_model is required when embedding is present")
        return self


class RetrievalHit(ContractModel):
    """A ranked passage returned by retrieval, without its stored vector."""

    chunk_id: UUID
    document_id: UUID
    version_id: UUID
    ordinal: int = Field(gt=0)
    content_type: ChunkContentType
    text: str = Field(min_length=1)
    section_path: str = Field(min_length=1)
    source_spans: list[SourceSpan] = Field(min_length=1)
    score: float = Field(allow_inf_nan=False)
    rank: int = Field(gt=0)


class RetrievalResult(ContractModel):
    """Top-K retrieval output for the standalone query sent to search."""

    query: str = Field(min_length=1)
    top_k: int = Field(gt=0)
    results: list[RetrievalHit]

    @model_validator(mode="after")
    def result_count_does_not_exceed_top_k(self) -> RetrievalResult:
        if len(self.results) > self.top_k:
            raise ValueError("results cannot contain more items than top_k")
        ranks = [result.rank for result in self.results]
        if ranks != list(range(1, len(ranks) + 1)):
            raise ValueError("results must be ordered by consecutive rank starting at 1")
        return self


class Citation(ContractModel):
    """A source reference used by an assistant message and API response."""

    label: str = Field(min_length=1)
    document_id: UUID
    version_id: UUID
    chunk_id: UUID
    section_path: str = Field(min_length=1)
    spans: list[SourceSpan] = Field(min_length=1)
    pdf_path: str = Field(min_length=1)


class Message(ContractModel):
    """An ordered user or assistant message in a conversation session."""

    message_id: UUID = Field(default_factory=new_id)
    session_id: UUID
    sequence_no: int = Field(gt=0)
    role: MessageRole
    content: str = Field(min_length=1)
    state: MessageState
    citations: list[Citation] = Field(default_factory=list)
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def created_at_is_utc(cls, value: datetime) -> datetime:
        return _require_utc(value)

    @model_validator(mode="after")
    def citations_belong_to_assistant(self) -> Message:
        if self.role is MessageRole.USER and self.citations:
            raise ValueError("user messages cannot contain citations")
        labels = [citation.label for citation in self.citations]
        if len(labels) != len(set(labels)):
            raise ValueError("citation labels must be unique within a message")
        return self


class UsageEvent(ContractModel):
    """Token usage associated with exactly one chat session or ingestion run."""

    usage_id: UUID = Field(default_factory=new_id)
    session_id: UUID | None = None
    run_id: UUID | None = None
    stage: UsageStage
    model_id: str = Field(min_length=1)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    estimated_cost: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(
        default=None,
        min_length=3,
        max_length=3,
        pattern="^[A-Z]{3}$",
    )
    recorded_at: datetime

    @field_validator("recorded_at")
    @classmethod
    def recorded_at_is_utc(cls, value: datetime) -> datetime:
        return _require_utc(value)

    @model_validator(mode="after")
    def owner_matches_stage_and_cost(self) -> UsageEvent:
        has_session = self.session_id is not None
        has_run = self.run_id is not None
        if has_session == has_run:
            raise ValueError("exactly one of session_id or run_id must be set")
        if self.stage is UsageStage.INDEX_EMBEDDING and not has_run:
            raise ValueError("index_embedding usage must belong to an ingestion run")
        if self.stage is not UsageStage.INDEX_EMBEDDING and not has_session:
            raise ValueError("chat usage stages must belong to a session")
        if (self.estimated_cost is None) != (self.currency is None):
            raise ValueError("estimated_cost and currency must either both be set or both be null")
        return self


def _require_utc(value: datetime) -> datetime:
    """Reject naive or non-UTC timestamps so serialized records remain consistent."""

    if value.tzinfo is None or value.utcoffset() != timedelta(0):
        raise ValueError("timestamp must include the UTC timezone")
    return value.astimezone(timezone.utc)
