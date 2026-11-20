# Final minor corrections — submission version

Final PDF: `paper/main.pdf` **42 pages**; supplement **16 pages**. Clean compile, no undefined
references or citations. No experimental value changed.

## Corrections

| Page | Issue | Fix |
|---|---|---|
| 26 (Table 10 caption) | Malformed phrase "not 20 distinct $-s$ values" | Replaced with "The 20 runs are index-salted repetitions of one base seed, rather than runs generated from 20 independently selected base seeds". The caption continues to state that request rows within a run are dependent and that fixed-arrival replays do not create independent arrival streams. |
| 30 (Table 14, panel b) | Compressed header; ambiguous units; deployment names wrapping | Rebuilt the performance header as two rows: grouped labels "TTFT (s)" and "TPOT (s/token)" with sub-columns mean/p99 and mean/max; explicit "Tokens/s" and "Energy (J)". All numeric columns right-aligned; deployment column widened and inter-column spacing reduced so two of four names now fit on one line. Increased vertical separation between panels. Values, goodput denominator and the synthetic control marker are unchanged. |

Numerically the table is unchanged: offered 1,464.67 for all rows; completed 1,440.33 / 1,444.00 /
1,459.67 / 1,462.67; goodput 0.9834 / 0.9859 / 0.9966 / 0.9986 = completed ÷ offered.

## Verification

- `numerical_check.py`: **43/43** (one token updated to match the new Table 14 caption wording).
- `final_artifact_audit.py`: **73/73** against the committed v1.1.0 artifacts.
- Citations 38/38; RQ1–RQ4 present; page 3 rendered paragraph clean; page 30 inspected at 150 dpi
  after the change (two stacked panels, grouped units, no clipping or overfull table box).

**Status: final, ready to package for submission.**
