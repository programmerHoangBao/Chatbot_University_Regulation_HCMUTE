# Assign source line numbers

[`assign_source_line_numbers`](../../backend/src/hcmute_backend/source_lines.py) produces [DocumentBlock and SourceSpan records](../../backend/src/hcmute_backend/contracts.py) for chunking and a line map for looking up original PDF coordinates. Keep both outputs with the raw layout for the cited version.

## Numbering convention

For PDFs without printed line numbers, the backend uses this layout convention for [FR-003](../requirements/srs-functional-requirements.md).

1. Start at 1 on each physical PDF page. Process the original [page text](page-text-extraction.md) before grouping or filtering. Blank pages have no lines.
2. Count each row from [reading order](reading-order.md) once. Rows follow the page's display rotation and columns. Fragments on the same row share a number and keep their individual boxes. The original source index breaks layout ties. UUIDs, processed ordinals and the formatting of retrieval text have no effect on numbering.
3. Map each retained block to its source ID. For [tables](table-extraction.md) and [formulas](formula-extraction.md), resolve all `source_block_ids`, including captions and definitions. A caption can lie outside the table grid.
4. Coalesce consecutive line numbers into inclusive spans. Keep gaps as separate spans. Each span retains the physical page and the block's [section path](section-hierarchy.md).

An omitted running header still occupies its original row. Its fragment has null `block_id` and `ordinal`. Each retained fragment links its original `source_block_id` and `source_index` to the processed `block_id` and document-wide `ordinal`. The `bbox` stays in [unrotated PDF coordinates](document-representation.md). On a shared line, filter by the processed block to locate only its boxes.

## Offline example

Run from the repository root with the backend environment active. For an existing version, reuse its stored IDs and raw layout.

```python
from hcmute_backend.formula_extraction import extract_formulas
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.section_hierarchy import identify_section_hierarchy
from hcmute_backend.source_lines import assign_source_line_numbers
from hcmute_backend.table_extraction import extract_tables

path = "data/University_Regulation_hcmute.pdf"
raw = extract_page_text(path, document_id=new_id(), version_id=new_id())
tables = extract_tables(path, raw)
result = extract_formulas(
    path, tables, transcriptions="backend/examples/regulation-formulas.json"
)
assigned = identify_section_hierarchy(
    result.document, pdf_path=path, transcriptions="backend/examples/regulation-sections.json"
)
numbered = assign_source_line_numbers(assigned, raw=raw.document)
formula = next(block for block in numbered.blocks if block.content_type == "formula")
print(formula.source_spans)
for line in numbered.lines:
    for fragment in line.fragments:
        if fragment.ordinal == formula.ordinal:
            print(line.pdf_page, line.line_number, fragment.source_index, fragment.bbox)
```

Pass `numbered.blocks` to downstream processing such as [paragraph chunking](paragraph-chunking.md). Save the result with `model_dump_json()` and reload with `LineNumberingResult.model_validate_json()`. Retain the map when upgrading the extractor since different layout rules can change row boundaries.

## Verification on the supplied PDF

The [32-page scan](../analysis/regulation-pdf-inventory.md) yields 1,550 original fragments on 1,297 layout lines and 1,207 processed blocks. The nine table blocks retain 346 source fragments. On page 19, sources 28 and 29 share a row, so the seven formula and definition fragments occupy six lines.

| Physical PDF page | Content | Inclusive lines |
| --- | --- | --- |
| 3 | First regulation article heading | 13 |
| 4 | Table 1 and caption | 22–40 |
| 16 | Table 2 and caption | 16–31 |
| 19 | Formula and definitions | 27–32 |
| 20 | Tables 3, 4 and 5 | 17–24, 25–32, 33–39 |
| 28, 29, 30 | Appendix 1 table by page | 14–41, 1–39, 1–22 |
| 31 | Appendix 2 table | 20–49 |

The raw input must supply one positioned text line per fragment. Missing coordinates, multiline raw fragments, mismatched versions or pages, unresolved or reused source IDs and missing section paths raise `ValueError`. Correct the input before publishing citations. Review scan and extraction warnings separately. The map locates OCR text and cannot establish its accuracy.
