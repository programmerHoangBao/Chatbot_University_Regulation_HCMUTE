"""Shared checks for token-bounded document chunkers."""

from collections.abc import Callable

TokenCounter = Callable[[str], int]


def check_limits(max_tokens: int, start_ordinal: int) -> None:
    if type(max_tokens) is not int or max_tokens <= 0:
        raise ValueError("max_tokens must be a positive integer")
    if type(start_ordinal) is not int or start_ordinal <= 0:
        raise ValueError("start_ordinal must be a positive integer")


def count(text: str, count_tokens: TokenCounter) -> int:
    tokens = count_tokens(text)
    if type(tokens) is not int or tokens < 0:
        raise ValueError("count_tokens must return a nonnegative integer")
    return tokens
