# Validate chunk metadata

Before embedding, pass the batch, configured tokenizer and [numbered source layouts](source-lines.md). Include one layout for each document version in the batch.

```python
from hcmute_backend.chunk_validation import validate_chunks_for_indexing

batch = validate_chunks_for_indexing(
    chunks,
    max_tokens=settings.chunk_size_tokens,
    count_tokens=count_tokens,
    source_maps=[numbered],
)
```

- The actual count must match the stored count and fit the effective token budget. The [embedding input ceiling](embedding-input-limits.md) also applies when the caller supplies a larger budget. Chunk IDs must be unique across the batch, and ordinals must be unique within each version.
- Citations must appear in PDF page and starting line order. Each cited line must resolve to a retained source in the chunk's section and match its content type. Formula chunks may also cite explanatory paragraphs. Shared PDF lines can contain several source blocks.
- A table chunk must identify its table fragment and cite all its raw sources. A formula chunk must supply the original block IDs for the expression, definitions and included context. The citations must resolve to those IDs and cover the complete extracted formula.

Validation raises `ValueError` on the first rejection and returns the complete batch in input order on success. Use the chunk ID and error details to identify the record for review. Passing only `max_tokens` supports existing callers that need [schema and batch checks](chunk-schema.md). Provide both the tokenizer and the line maps when preparing chunks for embedding. The line maps establish where citations resolve. They cannot verify transcription accuracy or that a paragraph excerpt includes every relevant sentence.
