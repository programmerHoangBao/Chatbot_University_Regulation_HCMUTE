# Page text extraction

[`extract_page_text`](../../backend/src/hcmute_backend/page_text_extraction.py) reads the embedded text layer of a local PDF for step 2 of the [document processing workflow](../analysis/document-processing-workflow.md). It returns the [document layout](document-representation.md) and a list of physical pages to review.

## Reading the result

Each physical page keeps its one-based PDF number, media box and display rotation. Each nonblank text line starts as a `Paragraph` with a bounding box in original, unrotated PDF coordinates. The extractor groups adjacent glyphs in source order and assigns `source_index` before skipping blank lines. It keeps decoded Vietnamese characters and combining marks together without normalizing the text. Reading order, paragraph boundaries, block classification and citation line numbers still require later processing.

An isolated variable above the start of a definition can look like vertical text. When the last upright character in a vertical run fits the next horizontal line, the extractor regroups those glyphs horizontally. Check source indices before reusing an older layout affected by this correction.

Check `result.reviews` before using the text. Each entry identifies a `pdf_page` in the returned document version.

| Reason | Action |
| --- | --- |
| `empty` | No nonblank text was extracted. Check for a blank page or image-only content. |
| `unreadable` | Check for decoding errors, text with no letters or digits, missing layout or a page processing failure. Inspect any blocks returned with the flag. |
| `invisible_text` | Compare the hidden text with the visible page. OCR can misread Vietnamese accents, numbers and symbols. |

An empty or failed page retains its position and page ID. A caught page-processing exception sets `extraction_failed` to `true` on its `unreadable` review. Older reviews default to `false` because they did not record this distinction. File errors, extraction restrictions and failures to enumerate pages abort extraction. A document with no pages raises `ValueError`.

The [regulation inventory](../analysis/regulation-pdf-inventory.md) records inaccurate hidden OCR on all 32 pages of the supplied PDF. Extraction preserves what the file encodes. It cannot restore characters missing from that layer. Review the page images before indexing.

## Offline example

From the repository root with the backend environment active, run this example for a new document version. For an existing version, supply its stored identifiers. Pass the saved layout as `previous` when repeating extraction for that version to retain matching page and block IDs.

```python
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text

result = extract_page_text(
    "data/University_Regulation_hcmute.pdf",
    document_id=new_id(),
    version_id=new_id(),
)
reviews = {item.pdf_page: item.reason for item in result.reviews}
for page in result.document.pages:
    text = "\n".join(block.text for block in page.blocks)
    print(page.pdf_page, len(text), reviews.get(page.pdf_page))
```
