"""Build token-bounded chunks around expressions and their definitions."""

from collections import defaultdict
from collections.abc import Iterable
from uuid import UUID

from ._chunk_sources import numbered_source
from ._chunking import TokenCounter, check_limits, count
from .contracts import Chunk, ChunkContentType
from .document import Formula, LocatedBlock, Paragraph
from .source_lines import LineNumberingResult


def chunk_formulas(
    blocks: Iterable[LocatedBlock],
    *,
    numbered: LineNumberingResult,
    max_tokens: int,
    count_tokens: TokenCounter,
    start_ordinal: int = 1,
) -> list[Chunk]:
    """Use adjacent paragraphs from the same page and section when they fit."""
    check_limits(max_tokens, start_ordinal)
    items = list(blocks)
    for index, item in enumerate(items):
        if (item.document_id, item.version_id) != (numbered.document_id, numbered.version_id):
            raise ValueError("blocks must belong to the numbered document version")
        if index and items[index - 1].ordinal >= item.ordinal:
            raise ValueError("block ordinals must be strictly increasing")

    raw_ids: dict[tuple[UUID, int, UUID], set[UUID]] = defaultdict(set)
    for line in numbered.lines:
        for fragment in line.fragments:
            if fragment.block_id is not None and fragment.ordinal is not None:
                key = (line.page_id, fragment.ordinal, fragment.block_id)
                raw_ids[key].add(fragment.source_block_id)

    chunks = []
    for index, item in enumerate(items):
        formula = item.block
        if not isinstance(formula, Formula):
            continue
        text = "\n".join((formula.text, *formula.definitions))
        tokens = count(text, count_tokens)
        if tokens > max_tokens:
            raise ValueError(f"formula {item.block_id} with its definitions exceeds max_tokens")
        contributors = [item]
        for offset in (-1, 1):
            neighbor_index = index + offset
            if not 0 <= neighbor_index < len(items):
                continue
            neighbor = items[neighbor_index]
            if (
                neighbor.ordinal != item.ordinal + offset
                or neighbor.page_id != item.page_id
                or neighbor.block.section_path != formula.section_path
                or not isinstance(neighbor.block, Paragraph)
            ):
                continue
            preceding = offset == -1
            parts = (neighbor.block.text, text) if preceding else (text, neighbor.block.text)
            candidate = "\n\n".join(parts)
            size = count(candidate, count_tokens)
            if size <= max_tokens:
                text, tokens = candidate, size
                if preceding:
                    contributors.insert(0, neighbor)
                else:
                    contributors.append(neighbor)

        source_ids = []
        spans = []
        for contributor in contributors:
            source = numbered_source(contributor, numbered)
            ids = (contributor.block_id,)
            if contributor is item and formula.source_block_ids:
                ids = formula.source_block_ids
            key = (contributor.page_id, contributor.ordinal, contributor.block_id)
            if raw_ids.get(key) != set(ids):
                raise ValueError(f"mismatched source block IDs for {contributor.block_id}")
            source_ids.extend(ids)
            spans.extend(source.source_spans)
        chunks.append(
            Chunk(
                document_id=item.document_id,
                version_id=item.version_id,
                ordinal=start_ordinal + len(chunks),
                content_type=ChunkContentType.FORMULA,
                text=text,
                section_path=formula.section_path,
                source_spans=spans,
                source_block_ids=source_ids,
                token_count=tokens,
            )
        )
    return chunks
