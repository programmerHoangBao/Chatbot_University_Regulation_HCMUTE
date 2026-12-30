# Identify section hierarchy

[`identify_section_hierarchy`](../../backend/src/hcmute_backend/section_hierarchy.py) attaches a nonblank `section_path` to every block in an [extracted document](document-representation.md). Run it in [reading order](reading-order.md) after grouping [tables](table-extraction.md) and [formulas](formula-extraction.md). Keep the extraction reviews and raw layout alongside the result.

## Offline example

Run from the repository root with the backend environment active. Use existing document and version IDs when reprocessing a saved version.

```python
from hcmute_backend.document import Formula, Table
from hcmute_backend.formula_extraction import extract_formulas
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.section_hierarchy import identify_section_hierarchy
from hcmute_backend.table_extraction import extract_tables

path = "data/University_Regulation_hcmute.pdf"
raw = extract_page_text(path, document_id=new_id(), version_id=new_id())
tables = extract_tables(path, raw)
result = extract_formulas(
    path, tables, transcriptions="backend/examples/regulation-formulas.json"
)
assigned = identify_section_hierarchy(
    result.document,
    pdf_path=path,
    transcriptions="backend/examples/regulation-sections.json",
)
for item in assigned.iter_blocks():
    if isinstance(item.block, (Table, Formula)):
        print(item.pdf_page, item.block.source_index, item.block.section_path)
```

For automatic recognition alone, call `identify_section_hierarchy(result.document)`. Both forms return a new layout with the same page and block IDs, order, source indices, coordinates, text and block types. A paragraph containing both a marker and substantive text stays available for [paragraph chunking](paragraph-chunking.md). Use the path with verified line spans when constructing [service records](../../backend/src/hcmute_backend/contracts.py).

## How paths are assigned

- Each heading starts its own path. The next heading at the same or a higher level replaces that part of the path and its descendants. Other blocks inherit the active path. Table cells and formulas never introduce headings.
- Paths use ` > ` between identifiers. Content before the first heading receives `Root`. Context carries across consecutive pages, including empty pages. A gap in physical page numbers clears it because an omitted page could contain a heading.
- The Vietnamese order is `Chương`, `Mục`, `Tiểu mục`, `Điều`, `Khoản`, `Điểm`. The issuing decision and each appendix start independent paths. English labels include `Chapter`, `Article`, `Section`, `Subsection` and `Appendix`. Missing levels are omitted.
- When both headings have explicit levels, those levels determine nesting. For named markers in raw text, the identifier determines the level. Other typed headings use the normalized title and default to the top level when no level is supplied.
- Recognition uses NFC and collapsed whitespace on a copy of the text. It checks the start of each block and allows common OCR variants. A reference such as `Điều 4 của Quy chế này` leaves the current path intact. Numbered clauses need an active parent. Lettered points need a clause or equivalent level. Dotted numbers need a matching parent and heading evidence.

## Checks against the supplied scans

The [inventory](../analysis/regulation-pdf-inventory.md) identifies the source edition. The [reviewed markers](../../backend/examples/regulation-sections.json) supply 16 corrections and four resets. For example, the scan on page 5 distinguishes `d)` from `đ)` where the hidden text repeats `d)`. A null marker clears the path at the recipients on page 2 and the letterheads on pages 28, 31 and 32.

The optional file must match the PDF SHA-256 and each original paragraph's physical page, source index and exact text. Duplicate locations, unmatched sources and unrecognized markers raise `ValueError`. Prepare new entries only after checking the corresponding scan.

| PDF page | Source index | Expected path with reviewed markers |
| --- | --- | --- |
| 1 | 47 | Quyết định > Điều 1 |
| 3 | 18 | Chương I > Điều 1 |
| 4 | 93 | Chương I > Điều 2 > Khoản 8 > Điểm a |
| 9 | 12 | Chương II |
| 13 | 31 | Chương II > Điều 9 > Khoản 8 > Điểm a |
| 19 | 45 | Chương III > Điều 12 > Khoản 1 > Điểm b |
| 27 | 25 | Chương V > Điều 24 |
| 28–30 | 52, 44, 27 | Phụ lục 1 |
| 31 | 111 | Phụ lục 2 |
| 32 | 23 | Phụ lục 3 > Khoản 2 > Điểm d |

These paths describe the nearest preceding structure. For example, all three tables on page 20 follow point b of clause 5 even though clause 4 references the first two. Review damaged markers and ambiguous references against the images before indexing. The section pass leaves the underlying OCR and extraction warnings unchanged.
