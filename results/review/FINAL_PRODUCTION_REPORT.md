# Final production pass

Final PDFs: `paper/main.pdf` **42 pages**, `paper/supplementary.pdf` **16 pages**. Clean compile; no
undefined references or citations. No experimental value changed.

## Corrections

| Location | Fix |
|---|---|
| Page 1 date | Updated from 19 to 21 November 2026, matching the related-work check date. |
| Page 30, Table 14 | Deployment labels shortened to single-line forms (`Colocated (4)`, `Disaggregated (identical)`, `Disaggregated (specialised)`, `Aggregate control†`) so the awkward "spe-/cialised" break is gone. Increased vertical separation between the two panels (1.0 em). Performance header rebuilt with explicit grouped subheaders: `TTFT` → `mean (s)`, `p99 (s)`; `TPOT` → `mean (s/token)`, `max (s/token)`; plus `E2E (s)`, `Tok/s`, `Energy (J)`. All numeric columns right-aligned. |
| Verification tokens | Updated `numerical_check.py` token for the shortened control label. |

Values are unchanged: offered 1,464.67 for all four rows; completed 1,440.33 / 1,444.00 / 1,459.67 /
1,462.67; goodput 0.9834 / 0.9859 / 0.9966 / 0.9986 = completed ÷ offered.

## Verification

- `numerical_check.py`: **43/43**; `final_artifact_audit.py`: **73/73** against v1.1.0 artifacts.
- Citations: 38 cited = 38 bibliography entries; RQ1–RQ4 present.
- Page 30 rendered and inspected at 150 dpi: two stacked panels, explicit units, no clipped values.
- Reference [14] retains the official USENIX capitalization.

**Status: frozen for submission.**
