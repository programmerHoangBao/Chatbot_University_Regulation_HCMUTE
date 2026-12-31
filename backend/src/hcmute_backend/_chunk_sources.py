"""Resolve a located block in its source-numbered layout."""

from .contracts import DocumentBlock
from .document import LocatedBlock
from .source_lines import LineNumberingResult


def numbered_source(item: LocatedBlock, numbered: LineNumberingResult) -> DocumentBlock:
    if item.ordinal > len(numbered.blocks):
        raise ValueError(f"missing source for block {item.block_id}")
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
        raise ValueError(f"mismatched source for block {item.block_id}")
    return source
