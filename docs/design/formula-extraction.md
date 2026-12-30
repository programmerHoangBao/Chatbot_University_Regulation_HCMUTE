# Extract formulas

[`extract_formulas`](../../backend/src/hcmute_backend/formula_extraction.py) groups a displayed expression and nearby definitions into a [`Formula` block](document-representation.md). It accepts the [page text result](page-text-extraction.md) or the result of [table extraction](table-extraction.md). It recovers reading order internally. Use the table result when available so table cells stay together.

## Offline example

Run this example from the repository root with the backend environment active. Use stored IDs for an existing version. The optional [transcription file](../../backend/examples/regulation-formulas.json) belongs to the [supplied PDF](../analysis/regulation-pdf-inventory.md).

```python
from hcmute_backend.document import Formula
from hcmute_backend.formula_extraction import extract_formulas
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.table_extraction import extract_tables

path = "data/University_Regulation_hcmute.pdf"
raw = extract_page_text(path, document_id=new_id(), version_id=new_id())
tables = extract_tables(path, raw)
result = extract_formulas(
    path, tables, transcriptions="backend/examples/regulation-formulas.json"
)
for item in result.document.iter_blocks():
    if isinstance(item.block, Formula):
        print(item.pdf_page, item.block.text, item.block.definitions)
for issue in result.formula_reviews:
    print(issue.pdf_page, issue.source_index, issue.bbox, issue.reasons)
```

Omit `transcriptions` to inspect the original text. Keep the raw layout for source lookup. A single reclassified line retains its ID and source index. A group receives a new ID and an unused index on its physical page. Its `source_block_ids` identify the original lines in order. The bounding box covers the expression and definitions when all positions are known. On a repeat run, use `previous` for raw extraction and `reuse_source_ids` with the saved layout at each subsequent stage for the same version.

## What to review

The extractor recognizes equations, common mathematical symbols, some LaTeX commands and compact fragments after a formula introduction. It accepts Vietnamese and English definition cues, inline explanations and wrapped lines on the same page. It keeps line breaks between expression fragments. It does not evaluate the expression or infer lost operators, fractions or indices.

Check `reviews`, `table_reviews` and `formula_reviews` before indexing. Compare each flagged location with the original PDF.

| Formula review reason | What to check |
| --- | --- |
| `missing_expression` | Inspect the area after the referenced introduction. The extractor found no expression to group. |
| `fragmented` | Check the order of terms, fraction bar, limits, subscripts and superscripts. |
| `unclear_expression` | Check damaged characters, missing operands and unmatched delimiters. |
| `unclear_definitions` | Check unreadable text or a definition cue with no explanation. |
| `unreliable_page` | The original page extraction already required review, for example because its text is invisible OCR. |
| `transcribed` | Compare the proposed notation and definitions with the page image. The original review reasons still apply. |

Image-only expressions without a text cue can be missed. Check [scan diagnostics](scanned-pages.md) even when there are no formula reviews. Expressions embedded in prose and definitions across page breaks require manual inspection.

## Supplied regulation

On physical PDF page 19 (printed page 17), Điều 12, khoản 1, điểm b, the OCR breaks the fraction into five fragments at source indices 27–31. Indices 32–33 contain the definitions. The introduction at 26 and the next paragraph at 34 remain separate.

The transcription was read from the rendered page. It preserves both sums from `j = 1` to `n` and the definitions of `X_j`, `c_j` and `n`.

$$
\text{ĐTBHK} = \frac{\sum_{j=1}^{n} c_j X_j}{\sum_{j=1}^{n} c_j}
$$

To inspect the scan locally, run `pdftoppm -f 19 -l 19 -singlefile -png -r 160 data/University_Regulation_hcmute.pdf page19`. For a different edition, prepare a separate transcription only after inspecting that PDF. The PDF SHA-256, physical page and every ordered pair of source index and original text must match. Duplicate or unmatched entries raise `ValueError`. Always apply transcriptions to the original page or table result.
