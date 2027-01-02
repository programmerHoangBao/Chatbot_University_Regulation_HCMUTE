"""Gemini text embeddings for regulation indexing and query retrieval."""

from collections.abc import Iterable, Iterator
from json import JSONDecodeError
from math import hypot, isfinite
from typing import Literal, Self

from google import genai
from google.genai import errors, types
from httpx import RequestError
from pydantic import ValidationError

from ._chunking import TokenCounter
from .embedding_inputs import validate_embedding_input
from .settings import Settings

EMBEDDING_DIMENSIONS = 1_536
_MODEL = "gemini-embedding-001"
_TaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]


class EmbeddingProviderError(RuntimeError):
    """The Gemini request failed or returned an unusable embedding."""

    def __init__(self, message: str, *, http_status: int | None = None) -> None:
        super().__init__(message)
        self.http_status = http_status


class GeminiEmbeddingAdapter:
    """Use the configured Gemini model for document and query embeddings."""

    def __init__(self, settings: Settings, *, count_tokens: TokenCounter) -> None:
        if settings.embedding_provider.upper() != "GEMINI":
            raise ValueError("Set EMBEDDING_PROVIDER=GEMINI to use the Gemini embedding adapter.")
        if settings.embedding_model_id != _MODEL:
            raise ValueError(f"Set EMBEDDING_MODEL={_MODEL} to use this embedding adapter.")
        if settings.embedding_api_key is None:
            raise ValueError("Set API_KEY_EMBEDDING to use the Gemini embedding adapter.")

        self._model = settings.embedding_model_id
        self._api_key = settings.embedding_api_key
        self._count_tokens = count_tokens
        self._client = genai.Client(
            vertexai=False,
            api_key=self._api_key.get_secret_value(),
            http_options=types.HttpOptions(
                base_url="https://generativelanguage.googleapis.com",
                timeout=max(1, int(settings.model_timeout_seconds * 1_000)),
            ),
        )

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exception: object) -> None:
        self._client.close()

    def check_availability(self) -> int:
        """Verify the configured model with synthetic input and return its vector length."""
        return len(self._request_embedding("Embedding availability check.", "RETRIEVAL_DOCUMENT"))

    def embed_documents(self, passages: Iterable[str]) -> Iterator[list[float]]:
        """Run the preflight before reading any passages, then embed them in order."""
        self.check_availability()
        return (self._embed_passage(passage) for passage in passages)

    def embed_query(self, query: str) -> list[float]:
        """Embed a retrieval query in the same vector space as the documents."""
        validate_embedding_input(query, count_tokens=self._count_tokens)
        return self._request_embedding(query, "RETRIEVAL_QUERY")

    def _embed_passage(self, passage: str) -> list[float]:
        validate_embedding_input(passage, count_tokens=self._count_tokens)
        return self._request_embedding(passage, "RETRIEVAL_DOCUMENT")

    def _request_embedding(self, text: str, task_type: _TaskType) -> list[float]:
        try:
            response = self._client.models.embed_content(
                model=self._model,
                contents=text,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=EMBEDDING_DIMENSIONS,
                ),
            )
        except errors.APIError as exc:
            details = f"{exc.status or 'Unknown status'}: {exc.message or 'No error message provided'}"
            details = details.replace(self._api_key.get_secret_value(), "[redacted]")
            raise EmbeddingProviderError(
                f"Gemini embedding request failed (HTTP {exc.code}): {details}",
                http_status=exc.code,
            ) from None
        except RequestError as exc:
            raise EmbeddingProviderError(
                f"Gemini embedding request failed before receiving an HTTP response "
                f"({type(exc).__name__})."
            ) from None
        except (JSONDecodeError, ValidationError):
            raise EmbeddingProviderError("Gemini returned an invalid embedding response.") from None

        if not response.embeddings or len(response.embeddings) != 1:
            raise EmbeddingProviderError("Gemini did not return exactly one embedding.")

        values = response.embeddings[0].values or []
        if len(values) != EMBEDDING_DIMENSIONS:
            raise EmbeddingProviderError(
                f"Gemini returned {len(values):,} embedding dimensions. "
                f"Expected {EMBEDDING_DIMENSIONS:,}."
            )
        norm = hypot(*values)
        if not isfinite(norm) or norm == 0:
            raise EmbeddingProviderError("Gemini returned a non-finite or zero embedding.")
        return [value / norm for value in values]
