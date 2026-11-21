# Final freeze confirmation

Date: 21 November 2026. Target venue: *Simulation Modelling Practice and Theory* (Elsevier).

## 1. Final artifacts

| Artifact | State |
|---|---|
| `paper/main.pdf` | **42 pages**, clean compile (no LaTeX errors, no undefined references or citations) |
| `paper/supplementary.pdf` | **16 pages**, clean compile |
| `paper/main.tex`, `paper/supplementary.tex`, `paper/references.bib` | compiled sources, on disk |

No experiments, tables, figures, equations, seeds, configurations, citation metadata, or limitations
were changed in this final cycle. The only edits were presentation-level (Table 14 label/spacing in
the previous production pass) and statistical-wording corrections already recorded in
`FINAL_WORDING_CORRECTION.md`.

## 2. Last directive executed (Table 14(b), page 30)

The two disaggregated deployment labels in the performance panel were shortened to
`Disagg. (identical)` and `Disagg. (specialised)` (matching panel (a)). To keep them on single lines
and remove the last overfull table box, the performance panel uses `\scriptsize`, a 2.7 cm
deployment column and 1 pt column separation. Rendered page 30 confirms:

- all four labels on single lines, no "spe-/cialised" split;
- grouped headers `TTFT` (mean (s), p99 (s)) and `TPOT` (mean (s/token), max (s/token)), plus
  `E2E (s)`, `Tok/s`, `Energy (J)`;
- all numeric columns right-aligned, no clipped values, no overfull hbox in the table region;
- **values unchanged**: offered 1,464.67 all rows; completed 1,440.33 / 1,444.00 / 1,459.67 /
  1,462.67; goodput 0.9834 / 0.9859 / 0.9966 / 0.9986 = completed ÷ offered.

## 3. Full render inspection

Rendered pages 24, 26, 29, 30, 31 and 40–42 were visually inspected:

- p. 24: corrected confidence-interval wording retained ("changes the random stream while retaining
  one base seed; the runs are not generated from 20 independently selected base seeds").
- p. 26: corrected Table 10 caption retained; Tables 11–12 clean.
- p. 29: separation / specialisation / synthetic aggregate-resource control distinctions intact;
  Figure 4 panel labels legible.
- p. 30: Table 14 as above.
- p. 31: Figure 5 four-panel plot labels legible in the typeset PDF; Table 15 marks the +26.1% T4
  residual as a **fitting** residual, not independent validation.
- pp. 40–42: references [9]–[38] consistently formatted; reference [14] retains the official
  "KVCache Cache … KVCache Cache" title with protected capitalization.

No page-break, equation-rendering, figure-legibility or reference-formatting regression found.

## 4. Automated verification

- `numerical_check.py`: **43/43 passed**.
- `final_artifact_audit.py`: **73/73 passed** against the committed v1.1.0 artifacts.
- `final_integrity.py`: 38 cited = 38 bibliography entries; missing/uncited empty; RQ1–RQ4 present;
  horizon wording present; release tag/commit present in main and supplement.

## 5. Release / version consistency

- The manuscript cites immutable result release **tag `v1.1.0` → commit
  `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`** (main.tex §6.1 and conclusion; supplementary §inventory).
- Verified by `git for-each-ref`: annotated tag `v1.1.0` dereferences exactly to
  `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`; commit subject "Consolidate reviewer-requested figure
  groups and finalize 43-page manuscript".
- The released scenario files (`git ls-tree` of that commit) match the working-tree scenario files
  referenced by the manuscript, and the supplement inventory matches the release contents.
- The manuscript's later git tags (v1.1.1, v1.1.2, v1.2.0) track manuscript-state commits; the
  **results** release remains deliberately pinned to v1.1.0 as stated in the paper.

## 6. Freeze

All directives completed: label fix applied, full PDF re-rendered and inspected, release consistency
confirmed. **The manuscript and its immutable v1.1.0 result release are frozen for submission.**
No further cosmetic editing.
