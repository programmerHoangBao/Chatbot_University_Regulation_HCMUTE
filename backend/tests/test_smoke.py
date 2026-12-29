"""Exercise the offline model fixtures against the shared service contracts."""

from typing import Any
from unittest.mock import Mock

import pytest

from hcmute_backend.contracts import Chunk, Message, RetrievalResult
from hcmute_backend.settings import Settings


@pytest.mark.smoke
def test_model_responses(
    mock_models: Mock, test_settings: Settings, service_examples: dict[str, dict[str, Any]]
) -> None:
    retrieval = RetrievalResult.model_validate(service_examples["retrieval_result"])
    rewrite = mock_models.generate_content(
        model=test_settings.rewriting_model_id, contents="Synthetic follow-up"
    )
    assert rewrite.text == retrieval.query

    hit = retrieval.results[0]
    embedding = mock_models.embed_content(model=test_settings.embedding_model_id, contents=hit.text)
    chunk = Chunk(
        **service_examples["chunk"],
        embedding=embedding.embeddings[0].values,
        embedding_model=test_settings.embedding_model_id,
    )
    assert chunk.embedding == [0.25, 0.5, 0.75]
    assert chunk.chunk_id == hit.chunk_id

    answer = mock_models.generate_content(model=test_settings.generation_model_id, contents=hit.text)
    message = Message.model_validate(service_examples["message"])
    assert answer.text == message.content
    assert message.citations[0].chunk_id == chunk.chunk_id
    assert message.citations[0].spans == hit.source_spans
