# Detect scanned pages

Run [`detect_scanned_pages`](../../backend/src/hcmute_backend/scanned_pages.py) on the raw [page text result](page-text-extraction.md) before [recovering reading order](reading-order.md). It identifies pages that need inspection during [document processing](../analysis/document-processing-workflow.md). A short title page or a blank page can also qualify.

## Offline detection

Run this example from the repository root with the backend environment active. Use stored IDs when processing an existing version.

```python
from hcmute_backend.identifiers import new_id
from hcmute_backend.page_text_extraction import extract_page_text
from hcmute_backend.scanned_pages import detect_scanned_pages

extraction = extract_page_text(
    "data/University_Regulation_hcmute.pdf",
    document_id=new_id(),
    version_id=new_id(),
)
scan = detect_scanned_pages(extraction)
for issue in scan.diagnostics:
    print(issue.pdf_page, issue.reason, issue.alphanumeric_count, issue.ocr_status)
```

The [supplied PDF](../analysis/regulation-pdf-inventory.md) produces 32 `invisible_text` entries even though every page contains hundreds of letters and digits. Its hidden text contains OCR errors. With OCR disabled, each entry reports `not_requested`.

Each diagnostic includes the document, version and page UUIDs and the one-based physical PDF page. Existing extraction flags take priority over the character count.

| Reason | Evidence |
| --- | --- |
| `extraction_failed` | The extractor caught an exception while processing this page. |
| `empty` | The page has no extracted blocks. |
| `unreadable` | The extractor flagged unreadable text or uncertain layout. |
| `invisible_text` | The PDF contains hidden text that needs comparison with the scan. |
| `insufficient_text` | The page falls below the minimum count of Unicode letters and numbers. |

`min_text_chars` defaults to 20, a screening threshold intended to catch pages with only a page number or a short label. Set it to a positive integer to tune detection for another document. Spaces and punctuation contribute zero. A page at the threshold passes the count check.

## Optional OCR

Pass `ocr=recognize_page` to `detect_scanned_pages` to run a caller-supplied recognizer. Bind it to the same source PDF and version. It receives a [`DocumentPage`](document-representation.md) once per flagged page in physical order. Render `page.pdf_page` from that PDF and return the recognized text as a string. Configure the language and timeout in the recognizer.

- `recognized` means the returned text passed the decoding and length checks. Compare it with the scan before accepting it.
- `insufficient_text` means OCR returned too few letters and digits. Check for a blank page or incomplete recognition.
- `failed` records an exception, invalid return type or decoding problem. Processing continues with the next candidate.

Use `scan.ocr_text_by_page_id.get(issue.page_id)` to inspect nonblank, decodable OCR output, including short results. The original blocks, coordinates, reviews and failure reasons remain available. Save `scan.model_dump(mode="json", include={"diagnostics"})` for the ingestion report. Verify corrections and source locations before indexing.
