# Regulation PDF inventory

CURHCMUTE_029 records the source files and page checks for the [document processing workflow](document-processing-workflow.md). The repository contains one regulation PDF with **32 scanned pages, seven tables and one displayed formula**.

## Source and edition

| Field | Observed value |
| --- | --- |
| Source file | [`data/University_Regulation_hcmute.pdf`](../../data/University_Regulation_hcmute.pdf) |
| Title | Quy chế đào tạo trình độ đại học |
| Issuer | Trường Đại học Sư phạm Kỹ thuật Thành phố Hồ Chí Minh |
| Edition | Decision `3116/QĐ-ĐHSPKT`, dated 22 August 2025. The PDF gives no separate revision label. |
| Edition evidence | The handwritten number and date on PDF page 1 recur on pages 3, 28, 31 and 32. The 2021 admission cohort in Điều 2 of the decision identifies applicability. |
| Contents | Vietnamese issuing decision (pages 1–2), regulation with five chapters and 24 articles (3–27), and three appendices (28–30, 31, 32). |
| File properties | 32 A4 portrait pages, 27,713,824 bytes |
| SHA-256 | `604ca10460ab92f3b329e3cc3572cff6c148fad4a40b243ff50e095eee34d8a9` |

Điều 3 of the decision on PDF page 2 identifies the earlier decision `3811/QĐ-ĐHSPKT` of 31 December 2024 as replaced. The repository contains no separate PDF for that edition.

## Extraction checks

| Content | PDF pages (1-based) | What to verify |
| --- | --- | --- |
| Scanned content | **1–32** | Each page has one full-page image and a nonempty invisible text layer. Review all pages against the scans. A missing-text check alone would flag none. |
| Tables | **4, 16, 20, 28–31** | Keep each caption with its header and rows. Page 20 contains three separate tables. Pages 28–30 share a single table with two split rows. |
| Displayed formula | **19** | In Điều 12, khoản 1, điểm b, keep the ĐTBHK fraction with its definitions. The numerator sums `c_j X_j` and the denominator sums `c_j`, both from `j = 1` to `n`. |
| Handwritten edition details, seals and signature | **1–3, 28, 31–32** | Read the number and date from the image. Separate the seal and signature from the surrounding printed text. |

The table and formula flags below describe visible structures. References to tables, grade ranges, percentages, comparisons and calculations described in prose do not count as separate tables or equations.

## Page map

Use the **PDF page** for source references. Printed page numbers appear at the top of pages 4–27 and restart at the foot of page 28. A dash means no visible page number, table or formula in that column. All rows refer to scans.

| PDF page | Printed page | Source | Table | Formula | Extraction check |
| ---: | ---: | --- | --- | --- | --- |
| 1 | — | Decision, Điều 1–2 | — | — | Read the two-column letterhead before the title, legal bases and articles. |
| 2 | — | Decision, Điều 3–4 | — | — | Retain the short text above the recipients and signed, stamped block. |
| 3 | — | Chương I, Điều 1–2 | — | — | Start a new article sequence under the stamped regulation title. |
| 4 | 2 | Điều 2 | Bảng 1 | — | Keep the two program groups, duration columns, decimal commas and minimum credits aligned. |
| 5 | 3 | Điều 3 | — | — | Preserve nested activity lists and distinguish the points marked d and đ. |
| 6 | 4 | Điều 3–4 | — | — | Keep credit-hour ranges with their units and the new article at the foot. |
| 7 | 5 | Điều 4–6 | — | — | Associate the opening points with Điều 4 and carry Điều 6 forward. |
| 8 | 6 | Điều 6 | — | — | Keep the supporting document list under khoản 5. |
| 9 | 7 | Điều 6–7 | — | — | Close the contract list before the Chương II heading. |
| 10 | 8 | Điều 7–8 | — | — | Attach the first point to Điều 7 and preserve semester labels in Điều 8. |
| 11 | 9 | Điều 9 | — | — | Keep credit limits and exceptions under khoản 4. |
| 12 | 10 | Điều 9 | — | — | Keep class-size ranges paired with the corresponding course types. |
| 13 | 11 | Điều 9 | — | — | Continue the practical class list and carry the last sentence onto page 14. |
| 14 | 12 | Điều 9–10 | — | — | End khoản 10 of Điều 9 before the teaching provisions. |
| 15 | 13 | Chương III, Điều 11 | — | — | Preserve assessment bullets, weights and the start of khoản 2. |
| 16 | 14 | Điều 11 | Bảng 2 | — | Keep the weighting rule above the table. Preserve grade signs and merged pass/fail cells under both semester headings. |
| 17 | 15 | Điều 11 | — | — | Keep the codes P, I, X and R paired with their definitions. |
| 18 | 16 | Điều 11 | — | — | Preserve the deadline list and the sentence continuing on page 19. |
| 19 | 17 | Điều 11–12 | — | ĐTBHK | Keep both summation bounds, subscripts and the definitions of `X_j`, `c_j` and `n`. |
| 20 | 18 | Điều 12 | Bảng 3, 4, 5 | — | Separate the two grading scales from the credit bands. Preserve `< 36` and `> 149` in Bảng 5. |
| 21 | 19 | Điều 13–14 | — | — | Keep the thresholds for the two training systems under distinct articles. |
| 22 | 20 | Điều 14–16 | — | — | Keep the lead-in to the graduation conditions with the list on page 23. |
| 23 | 21 | Điều 16 | — | — | Retain the references to Phụ lục 2 and Phụ lục 3 with their respective points. |
| 24 | 22 | Chương IV, Điều 17 | — | — | Preserve the chapter boundary and the nested leave conditions. |
| 25 | 23 | Điều 18 | — | — | Separate the similarly worded program and institution transfer lists. |
| 26 | 24 | Điều 19–21 | — | — | Distinguish exchange, concurrent study and further study provisions. |
| 27 | 25 | Điều 21–24 | — | — | Start Chương V at Điều 23 and retain the final short article. |
| 28 | 1 | Phụ lục 1 | Bảng P1 | — | Capture the priority-group header and rows 01–03. Row 03 continues on page 29. |
| 29 | — | Phụ lục 1 | Bảng P1 | — | Skip the repeated header when joining row 03. Keep rows 04–06 and carry row 06 forward. |
| 30 | — | Phụ lục 1 | Bảng P1 | — | Join the text beside the blank group label to row 06 and finish with row 07. |
| 31 | — | Phụ lục 2 | Bảng P2 | — | Preserve all 12 columns, the minimum-score heading, shared language scores and blank cells. |
| 32 | — | Phụ lục 3 | — | — | Separate the stamped heading from the numbered research requirements and lettered list. |

## How to recheck the inventory

1. List tracked PDFs with `git ls-files -- ':(icase)*.pdf'` and compare the source fingerprint with `Get-FileHash -Algorithm SHA256 data/University_Regulation_hcmute.pdf` in PowerShell. Review any new or changed file before reusing this map.
2. Check the page count with `pdfinfo`. For each page, compare the image bounds with the page bounds and inspect the text layer. Here, `pdfplumber` found a page-sized image and extractable text on every page, and `pypdf` reported invisible text rendering mode (`3 Tr`).
3. Render every page with `pdftoppm` and compare the visible structures with the map. For example, the text layer misreads “BỘ GIÁO DỤC VÀ ĐÀO TẠO” on page 1 as “eo crAo DUC vA DAo rAo” and loses the fraction layout on page 19.
