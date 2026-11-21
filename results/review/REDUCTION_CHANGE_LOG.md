# Reduction pass — change log and scientific-integrity checklist

## Outcome and recalculated target

Starting point: 58-page single PDF (42-page main + 16-page appendix). Final: **59-page single PDF**.

Per the decision recorded after measurement, the original 17-page target was recalculated: it derived
15 of its 17 pages from externalizing the supplement, which the **CRITICAL CORRECTION** forbids. With
all evidence retained in one PDF, prose compression and table relocation were measured to save **zero**
pages (float reflow absorbs the freed space; only 4/59 pages are sparse). The realistic floor under
the four simultaneous constraints is ~55–59 pages; this pass lands at 59.

## Page-number mapping (original 58-page → revised 59-page PDF)

| Item | Original | Revised |
|---|---|---|
| Introduction / related work | 1–3 | 1–3 |
| Architecture | 4–5 | 4–5 |
| Core model / cost equations | 6–15 | 6–15 |
| Implementation | 22–23 | 21–22 |
| Evaluation | 24–37 | 23–37 |
| Appendix ("Supplementary material" divider) | 40 | 39 |
| Mathematical reference | 53 | 54 |
| References | 56–58 | 56–59 |

Table numbering shifted down after removals (LaTeX renumbering is automatic and all `\ref`s resolve).

## Tables

| Operation | Tables | Detail |
|---|---|---|
| Merged | 1 + 2 | One compact simulator comparison (execution, batching/KV, disaggregation, energy, calibration, provenance). Per-mechanism matrix moved to appendix as `tab:comparison-mechanisms`; timing/evidence detail as `tab:comparison-evidence-detail`. "Not verified" retained, never converted to "unsupported". |
| Merged | 4 + 5 | One cost-model table (component, FLOP/byte accounting, implemented assumption, main limitation). Original `tab:inventory` environment removed; both labels retained on merged table. |
| Moved to appendix | 6 | Three-rule KV traffic table; 3.7×–7.8× observation retained in main text. |
| Moved to appendix | 9 (smoke test) | All 19 rows preserved; main text keeps narrative + pointer. |
| Condensed | 11 (traces) | Four columns (trace, rows, rate, max prompt); full 10-column table preserved as `tab:traces-full` in appendix. |
| Moved to appendix | 12 (Kimi liveness) | Full before/after matrix preserved; finding retained in main text. |
| Consolidated (appendix) | validation + implementation levels + taxonomy | Four overlapping evidence tables reduced to one `tab:validation`/`tab:impllevels` table; taxonomy folded into prose. |
| Kept | 3, 7, 8, 10, 13, 14, 15, 16, 17 | Per plan; wording of 7 and 8 not further changed to avoid new risk. |

No experimental value in any table was altered.

## Figures

- Figure 2 was already regenerated from Mermaid sources in the previous stage; unchanged here.
- No figure was redrawn approximately; all figure data and captions preserved (verified by `figure_diff.py`).

## Condensed sections

- **Introduction**: RQs merged into one paragraph (all four kept, with evidence boundaries and section
  pointers); contributions reduced to three numbered statements; roadmap reduced to one sentence;
  opening tightened. The two scale citations and the "no general prediction" qualification restored
  after an integrity check caught their removal.
- **Related work**: four paragraphs tightened (~30%), all citations preserved.
- **Methodology**: duplicate operator-inventory table removed; KV-traffic prose compressed while
  preserving the 3.7×–7.8× conditional conclusion.
- **Appendix**: four overlapping evidence tables consolidated; taxonomy table replaced by prose.

## Scientific-integrity checklist

| Check | Status |
|---|---|
| Main/appendix kept in one self-contained PDF (no separate supplement) | PASS |
| No experimental observation, numerical result, CI or denominator altered | PASS — `numerical_check.py` 43/43, `final_artifact_audit.py` 73/73 |
| All four research questions present and answered | PASS — RQ1–RQ4; `final_integrity.py` |
| Equations (1)–(8) and mathematical assumptions preserved | PASS — equation refs unchanged; formula appendix intact |
| Calibration and validation evidence kept distinct | PASS — evidence taxonomy, fit vs held-out vs out-of-domain labels |
| 70.1% maximum APE with measured-value denominator | PASS — `numerical_check.py` token |
| Three preemption / partial-prefill / liveness cases distinct | PASS — no methodology text changed |
| Censoring and conditional-latency qualifications | PASS |
| Input provenance vs output evidence status | PASS — Table 8 unchanged |
| Figures regenerated from committed data, not redrawn | PASS — `figure_diff.py` |
| All table/figure/equation/section references valid | PASS — clean compile, no undefined references |
| All references and citations preserved | PASS — 38 cited = 38 bibliography entries |
| Threats to validity explicit | PASS — Section 7 unchanged |
| No text made unreadable to save space | PASS — no font/margin/line-spacing changes |

## Verification

- `main.pdf`: 59 pages, clean compile, no undefined references or citations.
- Pages 1, 4, 8, 14, 39, 54, 56 visually inspected after the edits.
- All scientific checks green: 43/43 numerical, 73/73 artifact audit, 38/38 citations, RQ1–RQ4.

**Status:** one self-contained PDF, recalculated page target, scientific content unchanged.
