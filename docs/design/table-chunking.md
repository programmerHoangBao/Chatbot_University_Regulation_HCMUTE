# Chunk tables

[`chunk_tables`](../../backend/src/hcmute_backend/table_chunking.py) uses the sectioned layout for table identity and grid structure, and the [line map](source-lines.md) from that same layout for citations. Pass the original located blocks in increasing order. The function skips other content types.

## Boundaries and citations

- Keep a [table fragment](table-extraction.md) intact when it fits. Otherwise, pack consecutive body rows into each chunk and repeat the caption and header when present. Count the full text, including separators and repeated context. Using the extractor's retrieval text preserves blank columns and values shared across rows.
- Each [chunk](chunk-schema.md) has its own `chunk_id`. All splits of one fragment share its `block_id` as `table_id`. A table spanning several pages keeps the separate IDs, headers and citations of its page fragments.
- Each split retains the document, version, section and all source spans for that fragment, including any gaps between spans. A grid row can cover several physical lines. The line map identifies the fragment as a whole, so citations can include other rows in the same fragment.
- If a row and its context exceed the budget, the function raises `ValueError` with the table ID and one-based body row. Review the source or budget before indexing. An oversized table without reliable row boundaries also requires review.

## Offline example

Continue from the [source numbering example](source-lines.md#offline-example) with `assigned` and `numbered`. This example counts whitespace-separated words. For embedding, use the configured tokenizer's counting function and `settings.chunk_size_tokens`. When interleaving content types, pass a run of tables and set `start_ordinal` to the next available chunk position.

```python
from hcmute_backend.chunk_validation import validate_chunks_for_indexing
from hcmute_backend.table_chunking import chunk_tables

chunks = chunk_tables(
    assigned.iter_blocks(),
    numbered=numbered,
    max_tokens=256,
    count_tokens=lambda text: len(text.split()),
)
batch = validate_chunks_for_indexing(chunks, max_tokens=256)
for chunk in batch:
    print(chunk.ordinal, chunk.table_id, chunk.token_count, chunk.source_spans)
```

On the supplied PDF this produces 13 chunks from nine page fragments. Removing repeated captions and headers recovers all 54 body rows in order. The [extraction review](../analysis/extraction-validation.md) still applies to the underlying text.
