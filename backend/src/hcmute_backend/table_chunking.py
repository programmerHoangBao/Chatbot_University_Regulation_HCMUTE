"""Pack complete table rows with their caption, headers and PDF references."""

from collections.abc import Iterable, Iterator

from ._chunking import TokenCounter, check_limits, count
from .contracts import Chunk, ChunkContentType, DocumentBlock
from .document import LocatedBlock, Table
from .source_lines import LineNumberingResult


def _parts(
    table: Table, max_tokens: int, count_tokens: TokenCounter
) -> Iterator[tuple[str, int]]:
    context = [table.caption] if table.caption else []
    if table.headers:
        context.append(" | ".join(table.headers))
    lines = table.text.split("\n")
    if lines[:len(context)] != context:
        raise ValueError(f"table {table.block_id} text does not match its caption or headers")

    size = count(table.text, count_tokens)
    if size <= max_tokens:
        yield table.text, size
        return

    # Extraction already repeats vertically merged values in the retrieval text.
    # Only split when its lines correspond to the known grid boundaries.
    rows = lines[len(context):]
    if not rows or len(rows) != len(table.rows):
        raise ValueError(f"table {table.block_id} needs verified row boundaries to split")

    prefix = "".join(line + "\n" for line in context)
    current = None
    for position, row in enumerate(rows, start=1):
        candidate = prefix + row if current is None else current + "\n" + row
        tokens = count(candidate, count_tokens)
        if tokens > max_tokens and current is not None:
            yield current, size
            candidate = prefix + row
            tokens = count(candidate, count_tokens)
        if tokens > max_tokens:
            raise ValueError(
                f"table {table.block_id} row {position} with context exceeds max_tokens"
            )
        current, size = candidate, tokens
    if current is not None:
        yield current, size


def _source(item: LocatedBlock, numbered: LineNumberingResult) -> DocumentBlock:
    if item.ordinal > len(numbered.blocks):
        raise ValueError(f"missing source for table {item.block_id}")
    source = numbered.blocks[item.ordinal - 1]
    if (
        source.ordinal != item.ordinal
        or source.document_id != item.document_id
        or source.version_id != item.version_id
        or source.content_type != item.block.content_type
        or source.text != item.block.text
        or source.section_path != item.block.section_path
        or any(
            span.pdf_page != item.pdf_page or span.section_path != source.section_path
            for span in source.source_spans
        )
    ):
        raise ValueError(f"mismatched source for table {item.block_id}")
    return source


def chunk_tables(
    blocks: Iterable[LocatedBlock],
    *,
    numbered: LineNumberingResult,
    max_tokens: int,
    count_tokens: TokenCounter,
    start_ordinal: int = 1,
) -> list[Chunk]:
    """Chunk table fragments from a sectioned layout and its source line map."""
    check_limits(max_tokens, start_ordinal)
    owners = {
        (line.page_id, fragment.ordinal, fragment.block_id)
        for line in numbered.lines
        for fragment in line.fragments
        if fragment.block_id is not None
    }
    chunks: list[Chunk] = []
    previous = 0
    for item in blocks:
        table = item.block
        if not isinstance(table, Table):
            continue
        if item.ordinal <= previous:
            raise ValueError("table ordinals must be strictly increasing")
        previous = item.ordinal
        if (
            item.document_id != numbered.document_id
            or item.version_id != numbered.version_id
            or (item.page_id, item.ordinal, item.block_id) not in owners
        ):
            raise ValueError(f"table {item.block_id} does not belong to this line map")
        source = _source(item, numbered)
        for text, tokens in _parts(table, max_tokens, count_tokens):
            chunks.append(
                Chunk(
                    document_id=item.document_id,
                    version_id=item.version_id,
                    ordinal=start_ordinal + len(chunks),
                    content_type=ChunkContentType.TABLE,
                    table_id=item.block_id,
                    text=text,
                    section_path=source.section_path,
                    source_spans=source.source_spans,
                    token_count=tokens,
                )
            )
    return chunks
