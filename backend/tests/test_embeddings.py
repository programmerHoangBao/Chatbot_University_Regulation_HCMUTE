"""Offline tests for the Gemini adapter's configuration and request behavior."""

from collections.abc import Iterator
from math import hypot
from traceback import format_exception
from unittest.mock import MagicMock, Mock, call

import httpx
import pytest
from google.genai import errors, types

from hcmute_backend.embedding_inputs import EmbeddingInputError
from hcmute_backend.embeddings import EmbeddingProviderError, GeminiEmbeddingAdapter
from hcmute_backend.settings import Settings

_TEST_KEY = "synthetic-embedding-test-key"
_MODEL = "gemini-embedding-001"
_DOCUMENT_CONFIG = types.EmbedContentConfig(
    task_type="RETRIEVAL_DOCUMENT", output_dimensionality=1536
)
_QUERY_CONFIG = types.EmbedContentConfig(
    task_type="RETRIEVAL_QUERY", output_dimensionality=1536
)


@pytest.fixture
def gemini_settings(test_settings: Settings) -> Settings:
    return Settings.model_validate(
        {
            **test_settings.model_dump(by_alias=True),
            "EMBEDDING_PROVIDER": "GEMINI",
            "EMBEDDING_MODEL": _MODEL,
            "API_KEY_EMBEDDING": _TEST_KEY,
            "HCMUTE_MODEL_TIMEOUT_SECONDS": 2.5,
        }
    )


def _count_tokens(text: str) -> int:
    return len(text.split())


def _response(values: list[float]) -> types.EmbedContentResponse:
    return types.EmbedContentResponse(embeddings=[types.ContentEmbedding(values=values)])


@pytest.fixture
def mock_client_factory(monkeypatch: pytest.MonkeyPatch, mock_models: Mock) -> Mock:
    mock_models.embed_content.return_value = _response([3.0, 4.0] + [0.0] * 1534)
    factory = Mock(return_value=Mock(models=mock_models))
    monkeypatch.setattr("hcmute_backend.embeddings.genai.Client", factory)
    return factory


@pytest.mark.parametrize(
    ("setting", "value", "message"),
    [
        ("EMBEDDING_PROVIDER", "LOCAL", "EMBEDDING_PROVIDER=GEMINI"),
        ("EMBEDDING_MODEL", "gemini-embedding-2", "EMBEDDING_MODEL=gemini-embedding-001"),
        ("API_KEY_EMBEDDING", None, "Set API_KEY_EMBEDDING"),
        ("API_KEY_EMBEDDING", "  ", "Set API_KEY_EMBEDDING"),
    ],
)
def test_invalid_settings_stop_before_client_creation(
    gemini_settings: Settings,
    mock_client_factory: Mock,
    setting: str,
    value: str | None,
    message: str,
) -> None:
    settings = Settings.model_validate({**gemini_settings.model_dump(by_alias=True), setting: value})

    with pytest.raises(ValueError, match=message):
        GeminiEmbeddingAdapter(settings, count_tokens=_count_tokens)

    mock_client_factory.assert_not_called()


def test_document_preflight_runs_before_source_iteration(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock
) -> None:
    class Passages:
        def __iter__(self) -> Iterator[str]:
            mock_models.embed_content.assert_called_once()
            return iter(("  Quy chế đào tạo  ", "Điều kiện tốt nghiệp"))

    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        vectors = adapter.embed_documents(Passages())
        mock_models.embed_content.assert_called_once_with(
            model=_MODEL, contents="Embedding availability check.", config=_DOCUMENT_CONFIG
        )
        processed = list(vectors)

    assert mock_models.embed_content.call_args_list[1:] == [
        call(model=_MODEL, contents="  Quy chế đào tạo  ", config=_DOCUMENT_CONFIG),
        call(model=_MODEL, contents="Điều kiện tốt nghiệp", config=_DOCUMENT_CONFIG),
    ]
    assert [len(vector) for vector in processed] == [1536, 1536]
    assert [hypot(*vector) for vector in processed] == [1.0, 1.0]
    mock_client_factory.return_value.close.assert_called_once_with()


def test_query_uses_gemini_retrieval_query_configuration(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock
) -> None:
    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        vector = adapter.embed_query("  Điều kiện tốt nghiệp là gì?  ")

    options = mock_client_factory.call_args.kwargs
    assert options["api_key"] == _TEST_KEY
    assert options["vertexai"] is False
    assert options["http_options"].timeout == 2500
    assert options["http_options"].base_url == "https://generativelanguage.googleapis.com"
    mock_models.embed_content.assert_called_once_with(
        model=_MODEL, contents="  Điều kiện tốt nghiệp là gì?  ", config=_QUERY_CONFIG
    )
    assert len(vector) == 1536
    assert vector[:2] == pytest.approx([0.6, 0.8])
    assert hypot(*vector) == pytest.approx(1.0)


def test_http_error_redacts_key_and_blocks_document_source(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock
) -> None:
    mock_models.embed_content.side_effect = errors.ClientError(
        403,
        {"error": {"status": "PERMISSION_DENIED", "message": f"Key rejected: {_TEST_KEY}"}},
    )
    passages = MagicMock()

    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        with pytest.raises(EmbeddingProviderError, match=r"HTTP 403.*PERMISSION_DENIED") as exc:
            adapter.embed_documents(passages)

    assert exc.value.http_status == 403
    assert "Key rejected: [redacted]" in str(exc.value)
    assert _TEST_KEY not in "".join(format_exception(exc.value))
    passages.__iter__.assert_not_called()
    mock_client_factory.return_value.close.assert_called_once_with()


def test_transport_error_has_no_http_status(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock
) -> None:
    mock_models.embed_content.side_effect = httpx.ConnectTimeout("Synthetic timeout")

    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        with pytest.raises(EmbeddingProviderError, match="ConnectTimeout") as exc:
            adapter.embed_query("Synthetic query")

    assert exc.value.http_status is None


@pytest.mark.parametrize("dimensions", [0, 768, 1535, 3072])
def test_preflight_rejects_wrong_dimensions_before_source_iteration(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock, dimensions: int
) -> None:
    mock_models.embed_content.return_value = _response([1.0] * dimensions)
    passages = MagicMock()

    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        with pytest.raises(EmbeddingProviderError, match=f"{dimensions:,} embedding dimensions"):
            adapter.embed_documents(passages)

    passages.__iter__.assert_not_called()


def test_document_response_is_validated_after_successful_preflight(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock
) -> None:
    mock_models.embed_content.side_effect = [
        _response([1.0] * 1536),
        _response([1.0] * 768),
    ]

    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        vectors = adapter.embed_documents(["Synthetic passage"])
        with pytest.raises(EmbeddingProviderError, match="768 embedding dimensions"):
            next(vectors)


@pytest.mark.parametrize("invalid_value", [0.0, float("nan"), float("inf")])
def test_query_rejects_invalid_vector_values(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock, invalid_value: float
) -> None:
    mock_models.embed_content.return_value = _response([invalid_value] * 1536)

    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        with pytest.raises(EmbeddingProviderError, match="non-finite or zero embedding"):
            adapter.embed_query("Synthetic query")


@pytest.mark.parametrize("invalid_text", [" ", "word " * 2049])
def test_invalid_text_never_reaches_embedding_request(
    gemini_settings: Settings, mock_models: Mock, mock_client_factory: Mock, invalid_text: str
) -> None:
    with GeminiEmbeddingAdapter(gemini_settings, count_tokens=_count_tokens) as adapter:
        with pytest.raises(EmbeddingInputError):
            adapter.embed_query(invalid_text)
        mock_models.embed_content.assert_not_called()

        vectors = adapter.embed_documents([invalid_text])
        with pytest.raises(EmbeddingInputError):
            next(vectors)

    mock_models.embed_content.assert_called_once_with(
        model=_MODEL, contents="Embedding availability check.", config=_DOCUMENT_CONFIG
    )
