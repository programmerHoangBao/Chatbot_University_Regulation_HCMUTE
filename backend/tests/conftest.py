"""Function-scoped fixtures for offline backend tests."""

import json
from pathlib import Path
from typing import Any
from unittest.mock import Mock, create_autospec

import pytest
from google.genai import types
from google.genai.models import Models

from hcmute_backend.settings import Settings


@pytest.fixture
def service_examples() -> dict[str, dict[str, Any]]:
    path = Path(__file__).resolve().parents[1] / "examples" / "service_contracts.json"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def test_settings() -> Settings:
    return Settings.model_validate(
        {
            "HCMUTE_DATABASE_URL": "postgresql+psycopg://db.invalid/test",
            "EMBEDDING_MODEL": "test-embedding",
            "EMBEDDING_PROVIDER": "MOCK",
            "REWRITING_MODEL": "test-rewriting",
            "REWRITING_PROVIDER": "MOCK",
            "GENERATION_MODEL": "test-generation",
            "GENERATION_PROVIDER": "MOCK",
        }
    )


@pytest.fixture
def mock_models(test_settings: Settings, service_examples: dict[str, dict[str, Any]]) -> Mock:
    """Mock the SDK's models interface without constructing an API client."""
    models = create_autospec(Models, instance=True, spec_set=True)
    models.embed_content.return_value = types.EmbedContentResponse(
        embeddings=[types.ContentEmbedding(values=[0.25, 0.5, 0.75])]
    )
    responses = {
        test_settings.rewriting_model_id: service_examples["retrieval_result"]["query"],
        test_settings.generation_model_id: service_examples["message"]["content"],
    }

    def generate_content(*, model: str, **kwargs: Any) -> types.GenerateContentResponse:
        content = types.Content(role="model", parts=[types.Part(text=responses[model])])
        return types.GenerateContentResponse(candidates=[types.Candidate(content=content)])

    models.generate_content.side_effect = generate_content
    return models
