# Validate extraction output

CURHCMUTE_038 compares the extraction of the [university regulation PDF](../../data/University_Regulation_hcmute.pdf) with its scan images. The [PDF inventory](regulation-pdf-inventory.md) identifies the edition. The [saved JSON diagnostics](../../backend/examples/regulation-extraction-diagnostics.json) identify the file by SHA-256 and record coverage, scan warnings, table and formula reviews, unmapped source indices and citation spans.

**Review required before indexing.** The automated checks account for all 32 physical pages, 1,550 raw text blocks, 1,297 source lines and 1,207 processed blocks. Every extracted raw block maps to output. The visible scan still contains text and numeric values that the embedded OCR dropped or misread. Each page retains an invisible-text warning. OCR was disabled for this run.

## Sample comparison

The page column uses physical PDF numbers. Printed page numbers are included where useful to disambiguate citations. Line numbers refer to the [layout line map](../design/source-lines.md) and restart on each page. Table dimensions count body rows and columns. The review covers selected paragraphs on six pages, all nine table fragments, the displayed formula and their source locations.

| PDF page and lines | Sample | Scan comparison |
| --- | --- | --- |
| 1, lines 1–7 and 43–45 | Letterhead, edition and decision articles 1–2 | The two-column letterhead precedes the decision. The scan shows decision `3116/QĐ-ĐHSPKT`, dated 22 August 2025. The number and handwritten day and month are unreadable in the OCR. Article 2 remains present, with `2021` rendered as `202l`. |
| 4 (printed 2), lines 22–40 | Bảng 1 | The caption, five columns and 15 body rows are present. A sampled full-time bachelor's row keeps `4,0`, `8,0` and `120` in the correct columns. The VLVH bachelor's credit count `120` appears as `t20`. |
| 5 (printed 3), lines 5–31 | Điều 3, khoản 1 | The `2`–`4` credit range and six activity bullets remain identifiable in OCR. The scan distinguishes `d)` and `đ)`. Both read `d)` in the text, while the reviewed paths distinguish the points on lines 20 and 27. |
| 13 (printed 11), lines 29–30 and 40–42, through 14 (printed 12), lines 2–7 | Điều 9, khoản 8 and khoản 10 | The wrapped reference to Điều 4 stays under Điều 9, khoản 8, điểm a. Khoản 10 continues onto the next PDF page and ends before Điều 10. The OCR includes an extra `x'` on page 14 line 3 between continuation lines. |
| 16 (printed 14), lines 16–31 | Bảng 2 | Nine grade rows, five columns and the two separate pass/fail bands match the layout. The B+ row reads `8,0–8,4` and `3,5` in the scan. Extraction returns `8,0 - 9,4` and `?sJ)J`. Several other grade conversions also contain damaged digits or punctuation. |
| 19 (printed 17), lines 27–32 | ĐTBHK formula and definitions | The raw extraction splits the fraction into fragments and loses its mathematical structure. The reviewed transcription matches both sums from `j = 1` to `n`, the numerator `c_j X_j`, the denominator `c_j` and all three definitions. Its seven original fragments map to six lines under Điều 12, khoản 1, điểm b. The next paragraph starts at line 33. |
| 20 (printed 18), lines 17–24, 25–32 and 33–39 | Bảng 3, 4 and 5 | The tables are separate and in scan order, with six, six and five body rows respectively. Bảng 3 and 4 retain their sampled bands with some OCR spelling and decimal punctuation damage. In Bảng 5 the first boundary survives as `<36`. The last boundary reads `> 149` in the scan and `> r4g` in the extraction. |
| 28 (printed 1), lines 8–9 and 14–41 | Appendix 1 title and Bảng P1, groups 01–03 | The opening of the title `Quy định về thời gian` is incomplete in the OCR where the seal overlaps it. The caption, two columns and first three rows are present. Row 03 ends at the page break. |
| 29, lines 1–39 | Bảng P1, continuation of 03 and groups 04–06 | The repeated header and unlabeled continuation row are present. The first description extends group 03 on page 28. |
| 30, lines 1–22 | Bảng P1, continuation of 06 and group 07 | The repeated header, continuation of group 06 and group 07 are present. The page-local blocks retain the continuation text on its original pages. When interpreting the logical table, attach each unlabeled row to its preceding group. |
| 31, lines 20–49 | Bảng P2 | The 12-column table, minimum-score row and shared language thresholds are present. The TOEIC 2-skill values `500` and `450` remain distinct. The shared `790` is present for both applicable rows in retrieval text. The Japanese value `J4` appears as `l4` and the Russian value `TPKI-1` as `TPKI4- I`. |
| 32, lines 8–12 and 14–27 | Appendix 3 title and research requirements | The title loses `Quy` before `định` and the start of `Chương` where the seal crosses the text. The accessible body retains the numbered requirements and their lettered points, with OCR damage. |

The sample shows **missing or unreadable characters** in the decision metadata and appendix titles, and **incorrect numeric or letter values** in table cells. Every page, table fragment and displayed formula in the reviewed inventory is represented. The table detector reported no structural issues, and the scan comparison still found damaged cells. The text findings cover the sampled cells and paragraphs.

## Reproduce the diagnostics

From the repository root with the backend environment active, run:

```powershell
python -X utf8 backend/examples/validate_regulation_extraction.py backend/examples/regulation-extraction-diagnostics.json
```

The command uses the tracked [offline validation script](../../backend/examples/validate_regulation_extraction.py), the supplied PDF and its reviewed section and formula transcriptions. It checks physical page coverage, compares the detected table shapes with the visible inventory, and records page warnings and unmapped original sources. Empty mismatch lists describe structural coverage. Read the sampled comparisons above to assess text fidelity. Source indices and physical line numbers are saved in place of newly generated run IDs.

Render a sample page for independent review:

```powershell
pdftoppm -f 16 -l 16 -singlefile -png -scale-to 1450 data/University_Regulation_hcmute.pdf page-16
```

Compare the rendered page with the block text, table cells and source boxes from the offline examples in [source line numbering](../design/source-lines.md) and [formula extraction](../design/formula-extraction.md). Resolve the recorded OCR defects before indexing the affected content.
