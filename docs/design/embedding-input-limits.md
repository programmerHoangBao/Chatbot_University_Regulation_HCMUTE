# Validate embedding input length

[`validate_embedding_input`](../../backend/src/hcmute_backend/embedding_inputs.py) checks one document passage or query at a time. Pass a token counter for the intended text representation. The function measures the original text and returns the count for inputs up to and including 2,048 tokens. If an input is blank or oversized, it raises `EmbeddingInputError` with a correction. Oversize errors report the count and the limit. The function leaves the input text as supplied.

Use an exact counter when available. A local estimate must account for possible undercounting before it can be used to enforce a hard limit. Whitespace counts are suitable for synthetic tests.

For document batches, [chunk metadata validation](chunk-metadata-validation.md) applies the smaller of the caller's budget and 2,048. Give it the token counter to verify the text against the stored counts. Without a counter, it checks the stored counts against that limit.
