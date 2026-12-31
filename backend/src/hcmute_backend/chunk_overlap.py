"""Choose a bounded suffix of the preceding paragraph fragment."""

import re

from ._chunking import TokenCounter, count


def prepend_overlap(
    previous: str, text: str, *, overlap_tokens: int, max_tokens: int, count_tokens: TokenCounter
) -> tuple[str, int] | None:
    """Return the combined text and its measured size when a word suffix fits."""
    best = None
    for match in reversed(list(re.finditer(r"\S+", previous))):
        suffix = previous[match.start():]
        if count(suffix, count_tokens) > overlap_tokens:
            break
        candidate = suffix + "\n\n" + text
        size = count(candidate, count_tokens)
        if size > max_tokens:
            break
        best = candidate, size
    return best
