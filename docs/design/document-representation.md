# Document representation

The [extraction models](../../backend/src/hcmute_backend/document.py) represent one PDF version during steps 2 and 3 of the [document processing workflow](../analysis/document-processing-workflow.md). The [inventory](../analysis/regulation-pdf-inventory.md) shows why physical PDF pages matter. Printed numbers can restart or be absent.

## Source identity and reading order

- `ExtractedDocument` carries the existing document and version UUIDs. Supply at least one page in strictly increasing, one-based `pdf_page` order. A partial extraction can skip pages. Keep an empty `blocks` sequence for an examined page with no readable content.
- Assign each block a positive `source_index` in the extractor's original sequence on that page, before sorting or filtering. Preserve it on subsequent passes. Gaps are valid. Reusing an index on another page is safe.
- `DocumentPage.blocks` holds the current reading order. `iter_blocks()` yields a `LocatedBlock` with a one-based ordinal across the supplied pages. Ordinals can change when a reviewer reorders blocks or combines partial results.
- Each new page and block receives a UUIDv7 once, including pages with no blocks. The nested JSON stores `page_id` and `block_id`. Both `page_id(page)` and `iter_blocks()` return these stored values. Reordering or correcting content leaves them intact.

Save the layout with `model_dump_json()` and reload it with `ExtractedDocument.model_validate_json()`. Older layouts that omit the IDs receive new ones on first load. Save the upgraded layout before referencing those IDs. Supplied UUIDs retain their original values.

For a fresh extraction of the same version, use `fresh.reuse_source_ids(previous)` before saving or emitting references. It matches physical page numbers and original block indices against the saved layout, keeping the fresh content and order. New sources keep their new IDs. Assign unused indices to newly split or merged blocks. A revised PDF receives a new version and its own source IDs.

## Page layout and content

Page `bounds` and block `bbox` use the original unrotated PDF user space. The opposite corners are `(x0, y0)` and `(x1, y1)`, with x increasing right and y increasing up. Keep fractional values and nonzero origins. Convert image pixels or top-left coordinates into this space before populating the boxes. Record display `rotation` separately in clockwise degrees. Omit unknown coordinates or rotation, or use `null`.

Every block retains nonblank Unicode `text`. The optional `section_path` is absent or null before section assignment. Once assigned, it contains a nonblank path or an explicit root label for unsectioned content. The `content_type` selects the additional fields.

| Type | Representation |
| --- | --- |
| `heading` | Keep the title and an optional positive `level` when known. |
| `paragraph` | Preserve the text, including line breaks and Vietnamese diacritics. |
| `table` | Keep one fragment per page with its own source. Optional `headers` and `rows` preserve column order and empty strings for blank cells. Each row has the same width as the headers or, if absent, the first row. |
| `formula` | Keep the expression in `text` and nearby explanations in the ordered `definitions` sequence. The optional `source_block_ids` list identifies the original expression and definition lines in reading order. |

A table may also carry a `caption` and the `source_block_ids` of the original lines it replaces. Entries in `merged_cells` give the one-based `row` and `column` of the upper-left slot and positive `row_span` and `column_span` counts. Count the header as row 1 when present. Store text only in the upper-left slot and leave the other covered slots empty. Spans must fit within the grid and cannot overlap.

After section and line assignment, use the located block's document, version, ordinal, content type and text with the verified section path and source spans required by [DocumentBlock](../../backend/src/hcmute_backend/contracts.py). Keep the layout record for coordinate lookup. A source index or reading ordinal cannot serve as a line number.

## Example

The [synthetic example](../../backend/examples/extracted_document.json) has a heading that precedes the first extracted paragraph in reading order, an empty second page and a formula without coordinates. From the repository root with the backend environment active, run the following in Python.

```python
from pathlib import Path

from hcmute_backend.document import ExtractedDocument

source = Path("backend/examples/extracted_document.json")
document = ExtractedDocument.model_validate_json(source.read_bytes())
for item in document.iter_blocks():
    print(item.ordinal, item.pdf_page, item.block_id, item.block.content_type)
```
