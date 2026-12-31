# Chunk formulas with context

Use the sectioned layout and its [source line map](source-lines.md#offline-example). The [formula chunker](../../backend/src/hcmute_backend/formula_chunking.py) emits one chunk per expression, including its ordered definitions and original line breaks. If the expression and definitions together exceed the token budget, it raises `ValueError` identifying the formula for review.

The chunker considers the immediately preceding paragraph first, then the immediately following paragraph. Each must be consecutive in document order, on the same page and in the same section. A paragraph is included whole if the combined text fits. Adjacency approximates relevance. In extracted layouts, one paragraph block can contain only one line of a longer explanation.

Continue from the source numbering example with the configured embedding tokenizer and budget.

```python
from hcmute_backend.formula_chunking import chunk_formulas

chunks = chunk_formulas(
    assigned.iter_blocks(),
    numbered=numbered,
    max_tokens=settings.chunk_size_tokens,
    count_tokens=count_tokens,
)
```

Each chunk links to the original expression and definition blocks through the extractor's ordered `source_block_ids`. Included paragraphs contribute their own IDs and spans. A single raw formula can use its own block ID. Use `start_ordinal` when allocating positions alongside other chunk types. The [extraction review](formula-extraction.md#what-to-review) applies to OCR text and transcriptions.
