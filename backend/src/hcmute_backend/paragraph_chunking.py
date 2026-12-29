"""Pack ordered paragraphs into token-bounded chunks with their PDF references."""

import re
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from itertools import chain

from .contracts import Chunk, ChunkContentType, DocumentBlock, DocumentBlockType

TokenCounter = Callable[[str], int]

_PARAGRAPH_BREAK = re.compile(r"(?:\r?\n[^\S\r\n]*){2,}")
_SENTENCE_END = re.compile(r"""(?<![.!?…])[.!?…]+["'”’»)\]]*(?=\s)""")
_NON_TERMINAL_PERIOD = re.compile(r"(?:\b(?:TP|TS|ThS|PGS|GS|Th|Q|P)|^\d+)\.$")
_WORD_END = re.compile(r"(?<=\S)(?=\s)")


def _sentence_ends(text: str) -> Iterator[int]:
    start = 0
    for match in _SENTENCE_END.finditer(text):
        end = match.end()
        if match.group() != "." or not _NON_TERMINAL_PERIOD.search(text, start, end):
            yield end
        start = end


def _word_ends(text: str) -> Iterator[int]:
    return (match.start() for match in _WORD_END.finditer(text))


def _character_ends(text: str) -> Iterator[int]:
    # Keep decomposed Vietnamese accents attached to their base character.
    return (i for i in range(1, len(text)) if not unicodedata.combining(text[i]))


def _count(text: str, count_tokens: TokenCounter) -> int:
    count = count_tokens(text)
    if type(count) is not int or count < 0:
        raise ValueError("count_tokens must return a nonnegative integer")
    return count


def _split_oversized(
    text: str,
    max_tokens: int,
    count_tokens: TokenCounter,
    boundaries: tuple[Callable[[str], Iterator[int]], ...] = (
        _sentence_ends,
        _word_ends,
        _character_ends,
    ),
) -> Iterator[tuple[str, int]]:
    """Descend to a finer boundary only when one unit cannot fit on its own."""
    if not boundaries:
        raise ValueError("a single character exceeds max_tokens")

    start = previous = 0
    pending = None
    for end in chain(boundaries[0](text), (len(text),)):
        if previous == 0 and end == len(text):
            # No internal boundary at this level. The whole input already failed.
            yield from _split_oversized(text, max_tokens, count_tokens, boundaries[1:])
            return
        candidate = text[start:end].strip()
        size = _count(candidate, count_tokens)
        if size > max_tokens and pending is not None:
            yield pending
            start = previous
            candidate = text[start:end].strip()
            size = _count(candidate, count_tokens)
        if size > max_tokens:
            yield from _split_oversized(candidate, max_tokens, count_tokens, boundaries[1:])
            start = end
            pending = None
        else:
            pending = candidate, size
        previous = end
    if pending is not None:
        yield pending


def chunk_paragraphs(
    blocks: Iterable[DocumentBlock],
    *,
    max_tokens: int,
    count_tokens: TokenCounter,
    start_ordinal: int = 1,
) -> list[Chunk]:
    """Chunk paragraphs from one version. Other block types end the current run.

    Pass settings.chunk_size_tokens and the selected tokenizer's counting function.
    Each split fragment keeps the source spans supplied for its entire block.
    """
    if type(max_tokens) is not int or max_tokens <= 0:
        raise ValueError("max_tokens must be a positive integer")
    if type(start_ordinal) is not int or start_ordinal <= 0:
        raise ValueError("start_ordinal must be a positive integer")

    chunks: list[Chunk] = []
    previous: DocumentBlock | None = None
    current: Chunk | None = None

    for block in blocks:
        if previous is not None:
            if (
                block.document_id != previous.document_id
                or block.version_id != previous.version_id
            ):
                raise ValueError("blocks must belong to one document version")
            if block.ordinal <= previous.ordinal:
                raise ValueError("block ordinals must be strictly increasing")
            if block.section_path != previous.section_path:
                current = None
        previous = block
        if block.content_type != DocumentBlockType.PARAGRAPH:
            current = None
            continue
        if not block.text.strip() or not block.section_path.strip():
            raise ValueError(f"paragraph {block.ordinal} needs nonblank text and section_path")

        for index, paragraph in enumerate(_PARAGRAPH_BREAK.split(block.text.strip())):
            paragraph = paragraph.strip()
            if current is not None:
                candidate = current.text + "\n\n" + paragraph
                size = _count(candidate, count_tokens)
                if size <= max_tokens:
                    current.text, current.token_count = candidate, size
                    if index == 0:
                        current.source_spans.extend(block.source_spans)
                    continue

            size = _count(paragraph, count_tokens)
            parts = (
                [(paragraph, size)]
                if size <= max_tokens
                else _split_oversized(paragraph, max_tokens, count_tokens)
            )
            for part, tokens in parts:
                current = Chunk(
                    document_id=block.document_id,
                    version_id=block.version_id,
                    ordinal=start_ordinal + len(chunks),
                    content_type=ChunkContentType.PARAGRAPH,
                    text=part,
                    section_path=block.section_path,
                    source_spans=block.source_spans,
                    token_count=tokens,
                )
                chunks.append(current)
    return chunks
