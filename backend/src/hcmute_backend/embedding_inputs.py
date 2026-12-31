"""Measure and validate individual texts before embedding."""

from ._chunking import TokenCounter, count

MAX_EMBEDDING_INPUT_TOKENS = 2_048


class EmbeddingInputError(ValueError):
    """The embedding text needs to be supplied, shortened or split."""


def validate_embedding_input(text: str, *, count_tokens: TokenCounter) -> int:
    """Measure the original text and return its count if it fits."""
    if not isinstance(text, str) or not text.strip():
        raise EmbeddingInputError("Provide nonblank text for embedding.")

    tokens = count(text, count_tokens)
    if tokens > MAX_EMBEDDING_INPUT_TOKENS:
        raise EmbeddingInputError(
            f"Embedding input has {tokens:,} tokens. Shorten or split it to "
            f"{MAX_EMBEDDING_INPUT_TOKENS:,} tokens or fewer per text."
        )
    return tokens
