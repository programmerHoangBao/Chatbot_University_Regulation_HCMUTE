# Chunk schema and validation

[Chunk](../../backend/src/hcmute_backend/contracts.py) is the record passed from [chunking](paragraph-chunking.md) to embedding and indexing. Keep the same record and ID when retrying a write.

| Field | Rules |
| --- | --- |
| `chunk_id` | UUID assigned once. New records default to UUIDv7. Saved records carry the allocated ID, including UUIDs from older records. |
| `document_id`, `version_id` | Required UUIDs for the document and the exact PDF version that supplied the text. |
| `ordinal` | Positive integer in document order, unique within a version. |
| `content_type` | `paragraph`, `table`, `formula` or `mixed`. |
| `table_id` | For [table chunks](table-chunking.md), the original page fragment's `block_id`. Splits share this UUID. Optional for compatibility with earlier records. |
| `text` | Nonblank text sent to the embedding model. Preserve meaningful whitespace and Unicode. |
| `source_block_ids` | [Formula chunks](formula-chunking.md) list the raw blocks that supplied the expression, definitions and included context, in reading order. Defaults to empty for older records. |
| `section_path` | Nonblank identifier path from [section assignment](section-hierarchy.md), including `Root` for unsectioned content. |
| `source_spans` | At least one span in reading order. Each contains a one-based physical PDF page, positive inclusive `line_start` and `line_end`, and a nonblank path for the source section. A chunk crossing pages keeps a separate span for each page. |
| `token_count` | Nonnegative integer from the selected embedding tokenizer, within the effective embedding input limit. |
| `embedding`, `embedding_model` | Optional before embedding. A supplied vector is nonempty and finite and requires a nonblank model ID. |

## Before indexing

Pass the complete set of candidate chunks to [validate_chunks_for_indexing](../../backend/src/hcmute_backend/chunk_validation.py) with the effective token budget. The function validates the record fields and source spans, rejects duplicate chunk IDs and duplicate ordinals within a version, and checks that each version in the batch has a consistent document ID. It accepts both in-memory chunks and decoded JSON objects. It revalidates in-memory records and their spans, including edits made during chunking, and returns the checked batch in input order. Each decoded record must contain its saved `chunk_id`.

For the [document processing workflow](../analysis/document-processing-workflow.md), run validation before calling the embedding provider. Use the version's [line map](source-lines.md) to verify that citations resolve to the original PDF. The storage layer must enforce uniqueness across batches and check vector dimensions against the configured embedding model. If a write fails, reuse the validated records and their IDs.

## Offline example

Run from the repository root with the backend environment active. The example uses a small local word counter. Use the configured tokenizer and token budget when preparing real input.

```python
import json
from pathlib import Path

from hcmute_backend.chunk_validation import validate_chunks_for_indexing
from hcmute_backend.contracts import DocumentBlock
from hcmute_backend.paragraph_chunking import chunk_paragraphs

examples = json.loads(Path("backend/examples/service_contracts.json").read_bytes())
block = DocumentBlock.model_validate(examples["document_block"])
chunks = chunk_paragraphs([block], max_tokens=64, count_tokens=lambda text: len(text.split()))
batch = validate_chunks_for_indexing(chunks, max_tokens=64)
saved = [chunk.model_dump(mode="json") for chunk in batch]
retry = validate_chunks_for_indexing(saved, max_tokens=64)
assert [chunk.chunk_id for chunk in retry] == [chunk.chunk_id for chunk in batch]
assert retry == batch
```
