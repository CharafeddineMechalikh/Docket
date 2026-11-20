# Final typesetting and bibliography correction pass

Final state: `paper/main.pdf` **42 pages**, `paper/supplementary.pdf` **16 pages**; clean compile with
no undefined references or citations. All values unchanged.

## Corrections

| Page | Defect | Cause / fix | Verified |
|---|---|---|---|
| 3 | "Performance modelling and simulators" paragraph rendered superimposed | The source paragraph had a single clean copy; the overlap was caused by a `\vspace{-2.0cm}` previously inserted between the two table floats on page 4, which pulled following text onto page 3. Removed the negative vspace; the paragraph now renders as one coherent block. No font-size change. | Rendered page 3 inspected at 150 dpi: clean, no collisions, transition into Section 3 clean. |
| 30 | Table 14 panels detached; "(b) Serving performance" floated beside panel (a); compressed headings | Rebuilt as two vertically stacked, full-width panels: `\par` inserted after each panel label, panel (a) hardware, panel (b) performance. Column headings now carry units: TTFT m/p99 (s), TPOT m/max (s/tok), E2E (s), Tok/s, Energy (J). Caption shortened to recover the 42-page target. Values and $\dagger$ control marker unchanged. | Rendered page 30 inspected: two stacked panels, labels above their tables, all values intact; no overfull table box. |
| 30 | Orphan line "is roughly flat across the three." at top of page | Shortened the preceding disaggregation paragraph by two lines. | Page 30 now starts with the Table 14 caption. |
| 40 | Reference [14] rendered as "KVCache cache in the wild…" (lowercase "cache") | `unsrtnat` downcased unprotected words: the bib entry protected only `{KVCache}`. Wrapped the entire title in double braces so BibTeX preserves the official capitalization. | `pdftotext` of the final PDF now shows "KVCache Cache in the Wild: Characterizing and Optimizing KVCache Cache at a Large Cloud Provider" — matching the USENIX ATC '25 record, including the repeated phrase that is part of the official title. |

## Final verification

- `final_artifact_audit.py`: **73/73** checks against the immutable v1.1.0 artifacts (Tables 6/7/10/14,
  Figures 4/7/8, calibration, worked requests, supplement sections).
- `numerical_check.py`: **43/43**.
- Citations: 38 cited = 38 bibliography entries; RQ1–RQ4 present; release tag/commit consistent.
- Pages 3, 4, 30, 36, 37 and 39–42 inspected as rendered images/text; no clipping or overlapping text.

No experimental result, seed, configuration or scientific claim was changed.

**Status: final; generate the submission version from these sources.**
