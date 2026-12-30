# Recover reading order

Run [`recover_reading_order`](../../backend/src/hcmute_backend/reading_order.py) on one [extracted document](document-representation.md) before assigning sections or citation lines. Keep the [raw extraction](page-text-extraction.md) for review and for reusing source IDs on a later pass.

```python
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.reading_order import recover_reading_order

result = extract_page_text(
    "data/University_Regulation_hcmute.pdf",
    document_id=new_id(),
    version_id=new_id(),
)
ordered = recover_reading_order(result.document)
for page in ordered.pages:
    print(page.pdf_page, [block.source_index for block in page.blocks])
```

The returned document preserves physical pages, including empty pages. Each retained block keeps its ID, source index, text, type and original coordinates. `iter_blocks()` assigns ordinals in the recovered order. Review `result.reviews` alongside the page images.

## Layout rules

Use `layout_rows(page)` to iterate the positioned blocks by column and row before header suppression. Each tuple contains the fragments of one row in display order. The iterator skips blocks without coordinates. Reading order still keeps unpositioned blocks in their supplied slots.

- Compare boxes in display orientation, treating unknown rotation as zero. Use the width of the positioned content when page bounds are missing. Blocks without boxes keep their supplied slots.
- Read top to bottom. Sort non-overlapping horizontal fragments of a line from left to right, allowing for uneven baselines. The original source index breaks coordinate ties.
- Look for vertical gaps at least 2% of the page width with substantial text on both sides over a shared height. Read the left column before the right and repeat within each region. A spanning row or a centered line on its own separates regions. Narrow labels and small cells alone give insufficient evidence for a column break.
- Suppress a running header only when at least three physical pages share a matching isolated paragraph line in the top 8% of the page. All four edges must agree within 1% of the corresponding page dimension. Comparison uses Unicode NFC and collapsed whitespace, preserving case, accents and digits. The line needs at least three letters and a gap of at least its own height before the body. Keep typed headings, tables, formulas, page numbers and candidates on pages with incomplete layout.

## Checks against the supplied scans

The [inventory](../analysis/regulation-pdf-inventory.md) identifies the PDF and its page types. These checks use one-based PDF pages and source indices from the embedded text layer.

| PDF page | Observed order |
| --- | --- |
| 1 | Left letterhead and decision number (`1, 2, 3, 6`), right letterhead and date (`4, 5, 7`), then the title (`8`). |
| 2 | Articles 3 and 4 precede the recipients (`8–11`) and the signature area. |
| 4 | The caption (`22`) precedes the table. Point b (`23`) follows its last row (`87–90`) and continues at `91`. |
| 5 | Point e reads `30, 33, 31, 34` before the next numbered heading (`32`). |
| 9 | The contract list ends before Chapter II and Article 7. |
| 18 | The opening lines read `2, 5, 3, 6, 4` before point b (`7`). |
| 19 | The formula fragments (`27–31`) remain between the introduction and the definitions (`32–33`). |
| 20 | The three captions and their score or credit rows retain their sequence. |
| 29 | The appendix table headings remain available, followed by the continuation and groups 04–06. |

All 1,550 blocks on 32 pages were retained. No running header met the removal criteria. The hidden OCR still needs visual review, especially around seals, tables and the fraction on page 19. This step orders existing blocks. Table cells and formula structure require separate extraction.
