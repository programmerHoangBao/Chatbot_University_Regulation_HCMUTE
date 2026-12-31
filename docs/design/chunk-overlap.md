# Chunk overlap

When a paragraph chunk fills, the next chunk can begin with a suffix of the previous chunk's last new paragraph or fragment. Each copied suffix starts at a whitespace-delimited word. Its source block supplies the PDF citations, including when the overlap crosses a page within the same section. A split within one source block carries its spans once.

Pass the configured limits to the [paragraph chunker](paragraph-chunking.md).

```python
chunks = chunk_paragraphs(
    numbered.blocks,
    max_tokens=settings.chunk_size_tokens,
    overlap_tokens=settings.chunk_overlap_tokens,
    count_tokens=count_tokens,
)
```

The chunker measures the suffix against the overlap limit and the complete text, including the blank-line separator, against the chunk limit. An oversized paragraph reserves room for overlap when splitting at sentence and word boundaries. A word can use the full chunk budget. The amount repeated can be smaller than the configured limit, including zero when the next passage needs the space.

For example, with a four-word budget and a two-word overlap, the paragraphs `a b c d` and `e f` produce `a b c d` and `c d\n\ne f` using a whitespace counter. The second chunk cites both paragraphs.

A section change, a gap in input ordinals, or an intervening heading, table, formula or mixed block ends the overlap. Table chunks keep their existing headers and formula chunks keep their existing explanatory context. Only newly consumed paragraph text can supply overlap for the next chunk.
