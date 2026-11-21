# Final wording correction

Final PDF: `paper/main.pdf` **42 pages**; clean compile, no undefined references or citations.

## Correction

Page 24 (statistical methodology), the residual malformed phrase "independent streams rather than
distinct $-s$ values" was replaced with the reviewer's wording:

> "the repetition index changes the random stream while retaining one base seed; the runs are not
> generated from 20 independently selected base seeds (see Section 5.2)."

This now matches the corrected Table 10 caption on page 26 and does not describe the repetitions as
independently selected base seeds. Verified in the rendered page 24 text.

## Already in place (no further change needed)

Table 14's deployment labels were already shortened in the previous production pass to exactly the
suggested forms: `Colocated (4)`, `Disaggregated (identical)`, `Disaggregated (specialised)`,
`Aggregate control†`. The earlier "spe-/cialised" hyphenation is gone; the rendered page 30 was
re-inspected at 150 dpi. The full names remain in the caption and surrounding discussion.

## Verification

- `numerical_check.py`: **43/43**; `final_artifact_audit.py`: **73/73** against v1.1.0 artifacts.
- Citations 38/38; RQ1–RQ4 present; manuscript date 21 November 2026.

No numerical value or scientific claim changed. **Status: frozen for submission.**
