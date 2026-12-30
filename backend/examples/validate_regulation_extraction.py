"""Save offline extraction diagnostics for the supplied regulation PDF."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from contextlib import closing
from hashlib import file_digest
from pathlib import Path

from pypdfium2 import PdfDocument

from hcmute_backend.document import Formula, Table
from hcmute_backend.formula_extraction import extract_formulas
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.scanned_pages import detect_scanned_pages
from hcmute_backend.section_hierarchy import identify_section_hierarchy
from hcmute_backend.source_lines import assign_source_line_numbers
from hcmute_backend.table_extraction import extract_tables

_EXAMPLES = Path(__file__).resolve().parent
_PDF = _EXAMPLES.parents[1] / "data" / "University_Regulation_hcmute.pdf"
# Each pair is the visible number of body rows and columns, in page order.
_TABLE_SHAPES = {
    4: [(15, 5)],
    16: [(9, 5)],
    20: [(6, 2), (6, 2), (5, 2)],
    28: [(3, 2)],
    29: [(4, 2)],
    30: [(2, 2)],
    31: [(4, 12)],
}


def collect_diagnostics() -> dict:
    with _PDF.open("rb") as stream:
        fingerprint = file_digest(stream, "sha256").hexdigest()
    with closing(PdfDocument(_PDF)) as pdf:
        physical_pages = set(range(1, len(pdf) + 1))

    raw = extract_page_text(_PDF, document_id=new_id(), version_id=new_id())
    scan = detect_scanned_pages(raw)
    tables = extract_tables(_PDF, raw)
    result = extract_formulas(_PDF, tables, transcriptions=_EXAMPLES / "regulation-formulas.json")
    document = identify_section_hierarchy(
        result.document, pdf_path=_PDF, transcriptions=_EXAMPLES / "regulation-sections.json"
    )

    shapes = defaultdict(list)
    counts = defaultdict(Counter)
    formula_pages = []
    for item in document.iter_blocks():
        block = item.block
        counts[item.pdf_page][block.content_type.value] += 1
        if isinstance(block, Table):
            shapes[item.pdf_page].append((len(block.rows), len(block.headers)))
        elif isinstance(block, Formula):
            formula_pages.append(item.pdf_page)

    raw_pages = {page.pdf_page: page for page in raw.document.pages}
    processed_pages = {page.pdf_page for page in document.pages}
    scan_by_page = {issue.pdf_page: issue for issue in scan.diagnostics}
    source_lines = Counter()
    unmapped = defaultdict(list)
    structured_spans = []
    line_mapping_error = None
    try:
        numbered = assign_source_line_numbers(document, raw=raw.document)
    except ValueError as exc:
        line_mapping_error = str(exc)
    else:
        for line in numbered.lines:
            source_lines[line.pdf_page] += 1
            for fragment in line.fragments:
                if fragment.block_id is None:
                    unmapped[line.pdf_page].append(fragment.source_index)
        for item, mapped in zip(document.iter_blocks(), numbered.blocks, strict=True):
            if isinstance(item.block, (Table, Formula)):
                structured_spans.append({
                    "pdf_page": item.pdf_page,
                    "source_index": item.block.source_index,
                    "content_type": mapped.content_type.value,
                    "spans": [span.model_dump(mode="json") for span in mapped.source_spans],
                })

    return {
        "pdf": _PDF.name,
        "pdf_sha256": fingerprint,
        "physical_page_count": len(physical_pages),
        "missing_raw_pages": sorted(physical_pages - raw_pages.keys()),
        "missing_processed_pages": sorted(physical_pages - processed_pages),
        "unexpected_pages": sorted((raw_pages.keys() | processed_pages) - physical_pages),
        "line_mapping_error": line_mapping_error,
        "raw_block_count": sum(len(page.blocks) for page in raw_pages.values()),
        "processed_block_count": sum(sum(page.values()) for page in counts.values()),
        "source_line_count": sum(source_lines.values()) if line_mapping_error is None else None,
        "table_shape_mismatches": [
            {
                "pdf_page": page,
                "expected": _TABLE_SHAPES.get(page, []),
                "extracted": shapes.get(page, []),
            }
            for page in sorted(_TABLE_SHAPES.keys() | shapes.keys())
            if _TABLE_SHAPES.get(page, []) != shapes.get(page, [])
        ],
        "expected_formula_pages": [19],
        "extracted_formula_pages": formula_pages,
        "pages": [
            {
                "pdf_page": page,
                "raw_blocks": len(raw_pages[page].blocks),
                "processed_blocks": dict(counts[page]),
                "source_lines": (
                    source_lines[page] if line_mapping_error is None and page in processed_pages
                    else None
                ),
                "unmapped_source_indices": sorted(unmapped[page]) if line_mapping_error is None
                else None,
                "scan": (
                    scan_by_page[page].model_dump(
                        mode="json", include={"reason", "alphanumeric_count", "ocr_status"}
                    )
                    if page in scan_by_page else None
                ),
            }
            for page in sorted(raw_pages)
        ],
        "table_reviews": [issue.model_dump(mode="json") for issue in result.table_reviews],
        "formula_reviews": [issue.model_dump(mode="json") for issue in result.formula_reviews],
        "structured_spans": structured_spans,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Path for the UTF-8 JSON diagnostics")
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(collect_diagnostics(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


if __name__ == "__main__":
    main()
