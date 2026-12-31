# Paragraph chunking

[`chunk_paragraphs`](../../backend/src/hcmute_backend/paragraph_chunking.py) takes ordered [`DocumentBlock` records](../../backend/src/hcmute_backend/contracts.py) from one document version. It returns paragraph `Chunk` records for the [document processing workflow](../analysis/document-processing-workflow.md).

## Budget and boundaries

Pass `max_tokens=settings.chunk_size_tokens` from the [backend settings](../../backend/README.md#application-settings) and a synchronous `count_tokens(text)` function for the configured embedding tokenizer. The counter must return a nonnegative integer. Use a local counter where possible since the chunker measures candidate strings, including their separators, as it builds each chunk. The stored `token_count` is the count for the emitted text.

1. Keep adjacent paragraphs in the same section together while they fit. Start a new chunk when the section changes. Headings, tables, formulas and mixed blocks end the current group and are excluded from paragraph output.
2. Treat blank lines within a block as paragraph breaks. Join paragraphs with two newlines. Preserve internal line breaks, punctuation and Vietnamese diacritics.
3. Split an oversized paragraph at sentence endings first. The punctuation rules recognize closing quotes and common abbreviations such as `TP.` and `ThS.`. An oversized sentence falls back to words. An oversized word splits between characters, keeping combining accents with the preceding character. If a single such unit exceeds the budget, the call raises `ValueError` without truncating the text.

## Source references

To enable overlap, pass `overlap_tokens=settings.chunk_overlap_tokens` alongside `max_tokens`. The default argument of zero preserves disjoint chunks. See [chunk overlap](chunk-overlap.md) for the boundary and citation rules.

Each chunk keeps the document, version and section path. Contributing blocks supply their page and line spans in reading order, once per contributing block per chunk. When a block splits, each fragment retains the block's full spans. A block has no character-to-PDF-line map, so a fragment's references can cover additional text. Supply more granular blocks when narrower citations are available.

Input ordinals must increase. Output ordinals start at `start_ordinal` (default 1). When interleaving other content types, process consecutive paragraph groups separately and pass the next available ordinal. Each new chunk gets a UUIDv7 from the existing contract. Retain the returned records when retrying a write.

## Offline example

Run this Python example from the repository root with the backend environment active. It uses the [synthetic service example](../../backend/examples/service_contracts.json) for source metadata and counts whitespace-separated words solely to illustrate the boundaries.

```python
import json
from pathlib import Path

from hcmute_backend.contracts import DocumentBlock
from hcmute_backend.paragraph_chunking import chunk_paragraphs

examples = json.loads(Path("backend/examples/service_contracts.json").read_bytes())
block = DocumentBlock.model_validate(
    examples["document_block"] | {"text": "Nhóm A. Nhóm B. Nhóm C."}
)
chunks = chunk_paragraphs([block], max_tokens=4, count_tokens=lambda text: len(text.split()))
for chunk in chunks:
    print(chunk.ordinal, chunk.token_count, chunk.text)
```

The first chunk contains `Nhóm A. Nhóm B.` (four example tokens). The second contains `Nhóm C.` (two). Both retain the supplied source spans.
