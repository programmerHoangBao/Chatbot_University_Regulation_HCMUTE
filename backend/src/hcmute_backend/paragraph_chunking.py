"""Pack ordered paragraphs into token-bounded chunks with their PDF references."""

import re
import unicodedata
from collections.abc import Callable, Iterable, Iterator
from itertools import chain

from ._chunking import TokenCounter, check_limits, count
from .chunk_overlap import prepend_overlap
from .contracts import Chunk, ChunkContentType, DocumentBlock, DocumentBlockType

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


def _split_oversized(
    text: str,
    max_tokens: int,
    count_tokens: TokenCounter,
    boundaries: tuple[Callable[[str], Iterator[int]], ...] = (
        _sentence_ends,
        _word_ends,
        _character_ends,
    ),
    overlap_tokens: int = 0,
) -> Iterator[tuple[str, int]]:
    """Descend to a finer boundary only when one unit cannot fit on its own."""
    if not boundaries:
        raise ValueError("a single character exceeds max_tokens")

    limit = max_tokens - overlap_tokens
    if overlap_tokens and len(boundaries) == 1:
        # A word can use the full budget before we resort to character splits.
        size = count(text, count_tokens)
        if size <= max_tokens:
            yield text, size
            return
        limit = max_tokens

    start = previous = 0
    pending = None
    for end in chain(boundaries[0](text), (len(text),)):
        if previous == 0 and end == len(text):
            # No internal boundary at this level. The whole input already failed.
            yield from _split_oversized(
                text, max_tokens, count_tokens, boundaries[1:], overlap_tokens
            )
            return
        candidate = text[start:end].strip()
        size = count(candidate, count_tokens)
        if size > limit and pending is not None:
            yield pending
            start = previous
            candidate = text[start:end].strip()
            size = count(candidate, count_tokens)
        if size > limit:
            yield from _split_oversized(
                candidate, max_tokens, count_tokens, boundaries[1:], overlap_tokens
            )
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
    overlap_tokens: int = 0,
) -> list[Chunk]:
    """Chunk paragraphs from one version. Other block types end the current run.

    Pass settings.chunk_size_tokens, settings.chunk_overlap_tokens and the tokenizer's counter.
    Each split fragment keeps the source spans supplied for its entire block.
    """
    check_limits(max_tokens, start_ordinal)
    if type(overlap_tokens) is not int or not 0 <= overlap_tokens < max_tokens:
        raise ValueError("overlap_tokens must be an integer from zero to max_tokens - 1")

    chunks: list[Chunk] = []
    previous: DocumentBlock | None = None
    current: Chunk | None = None
    tail: tuple[str, DocumentBlock] | None = None

    for block in blocks:
        if previous is not None:
            if (
                block.document_id != previous.document_id
                or block.version_id != previous.version_id
            ):
                raise ValueError("blocks must belong to one document version")
            if block.ordinal <= previous.ordinal:
                raise ValueError("block ordinals must be strictly increasing")
            if block.section_path != previous.section_path or (
                overlap_tokens and block.ordinal != previous.ordinal + 1
            ):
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
                size = count(candidate, count_tokens)
                if size <= max_tokens:
                    current.text, current.token_count = candidate, size
                    if index == 0:
                        current.source_spans.extend(block.source_spans)
                    tail = paragraph, block
                    continue

            size = count(paragraph, count_tokens)
            parts = (
                [(paragraph, size)]
                if size <= max_tokens
                else _split_oversized(
                    paragraph, max_tokens, count_tokens, overlap_tokens=overlap_tokens
                )
            )
            for part, tokens in parts:
                text = part
                spans = block.source_spans
                if overlap_tokens and current is not None and tail is not None:
                    last_text, last_block = tail
                    combined = prepend_overlap(
                        last_text,
                        part,
                        overlap_tokens=overlap_tokens,
                        max_tokens=max_tokens,
                        count_tokens=count_tokens,
                    )
                    if combined is not None:
                        text, tokens = combined
                        if last_block.ordinal != block.ordinal:
                            spans = [*last_block.source_spans, *spans]
                current = Chunk(
                    document_id=block.document_id,
                    version_id=block.version_id,
                    ordinal=start_ordinal + len(chunks),
                    content_type=ChunkContentType.PARAGRAPH,
                    text=text,
                    section_path=block.section_path,
                    source_spans=spans,
                    token_count=tokens,
                )
                chunks.append(current)
                tail = part, block
    return chunks
