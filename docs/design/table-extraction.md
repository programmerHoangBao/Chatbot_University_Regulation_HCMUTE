# Extract tables

Run [`extract_tables`](../../backend/src/hcmute_backend/table_extraction.py) on the same PDF and raw [page text result](page-text-extraction.md) before [recovering reading order](reading-order.md). The [backend setup](../../backend/README.md) installs PDFium for grayscale rendering and NumPy and headless OpenCV for finding grid lines, including those printed inside scans. Run this offline step serially in a worker process. It needs no model or API credentials.

## Example

From the repository root with the backend environment active, run the following for a new version. Use the stored document and version IDs for an existing version.

```python
from hcmute_backend.document import Table
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.reading_order import recover_reading_order
from hcmute_backend.table_extraction import extract_tables

path = "data/University_Regulation_hcmute.pdf"
raw = extract_page_text(path, document_id=new_id(), version_id=new_id())
result = extract_tables(path, raw)
ordered = recover_reading_order(result.document)
for item in ordered.iter_blocks():
    if isinstance(item.block, Table):
        print(item.pdf_page, item.block.bbox, item.block.text)
print(result.reviews, result.table_reviews)
```

Keep both layouts. On a repeat run of the same version, pass the previous raw document to `extract_page_text` as `previous`. Then use `result.document.reuse_source_ids(previous_tables)` with the saved table layout to recover the table IDs for unchanged sources.

## Reading a table

- The [grid detector](../../backend/src/hcmute_backend/_table_grid.py) looks for connected horizontal and vertical rules enclosing at least two rows and two columns. It checks each segment separately to recognize rectangular merged cells. Borderless, very faint, skewed or closely spaced grids can go undetected.
- PDFMiner glyph positions split lines that cross internal column boundaries. The first grid row supplies `headers`. Subsequent `rows` retain blanks and [merged cell spans](document-representation.md). Review that assumption for headerless tables. A nearby numbered caption can occupy one or two lines above the grid.
- Each table gets an unused page-local source index. Its `bbox` covers the grid in original PDF coordinates. Use `source_block_ids` to find the original lines, including any caption. The new block replaces those lines once. Other blocks retain their IDs.
- The retrieval `text` contains the caption when present, then the header and one pipe-separated line per row. Shared values repeat down their column so each affected row retains its meaning. Only the upper-left slot stores the value in the structured grid.

## Review before indexing

Check the original `reviews` and [scan diagnostics](scanned-pages.md) even when `table_reviews` is empty. A grid provides structure only. For example, on PDF page 20 the hidden text reads `> r4g` where the image shows `> 149`. Compare the text with the original image before accepting regulatory values.

A table review identifies the physical page and the grid bounds when available. Inspect incomplete or inconsistent borders (`ambiguous_grid`), lines extending beyond a table (`crossing_text`), grids with no readable text (`missing_text`) and page processing failures (`processing_failed`). The affected source lines remain available for correction.

## Checks against the supplied PDF

The [inventory](../analysis/regulation-pdf-inventory.md) identifies seven logical tables. The extractor found nine page fragments and accounted for 346 original blocks in those fragments. All 32 pages retained their invisible-text warnings.

| PDF page | Body rows | Columns | Visual check |
| --- | ---: | ---: | --- |
| 4 | 15 | 5 | The first two headings share one source line but occupy different cells. |
| 16 | 9 | 5 | The semester classifications have vertical spans of 8, 7 and 2 rows. |
| 20 | 6, 6, 5 | 2 each | Each grid retains its own caption and scale. |
| 28–30 | 3, 4, 2 | 2 each | Repeated headers and blank continuation labels on pages 29 and 30 remain on their own pages. |
| 31 | 4 | 12 | The minimum-score label spans 11 columns. Ten shared scores span two rows each. |
