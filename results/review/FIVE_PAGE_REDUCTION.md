# Five-page reduction — 59 → 54 pages

Single self-contained PDF throughout. No separate supplementary document created or referenced as an
external file. Final `paper/main.pdf`: **54 pages**, clean compile, no undefined references or citations.

## Edits executed (in the requested order)

| # | Area | Action | Lines before → after |
|---|---|---|---|
| 1 | Section 4.6 (metrics, SLOs, provenance) | Replaced five subsections with the supplied compact text; retained `tab:metrics` (Table 7) and `tab:provenance` (Table 8) and all five safeguarded distinctions (pooled vs run-level, elapsed vs allocated, success vs goodput, input provenance vs output evidence, measured coefficients vs direct measurement). | 198 → 86 |
| 2 | Section 5 / 5.1 (implementation, policies) | Applied the supplied replacement text. Code-availability paragraph retained **verbatim** (GPL-3.0, URL, tag `v1.1.0`, full commit hash). Artifact manifest based on per-request records as source of truth. Fidelity caveat, 0.167→0.972 at 3× result and deterministic-replay qualification retained. | 69 → 49 |
| 3 | Worked request + Section 7 | Applied the supplied worked-request opening; kept the explicit first-chunk arithmetic and compressed the rest. Section 7 prose replaced with the four-dimension summary; validity table retained; 70.1% error (measured-value denominator), trace-vs-latency distinction, fixed-arrival qualification and static-batch comparator caveat all kept; Sargent citation preserved. | ~90 → ~52 |
| 4 | Appendix comparison tables | Removed the duplicate timing/evidence table (`tab:comparison-evidence-detail`) and the methodological-dimensions table; compressed the optional-extensions prose; kept one compact validation-evidence table and the per-mechanism detail; preserved "not verified ≠ absent". | ~70 → ~6 |
| 5 | Appendix inventory / reproduction | Replaced the 12-item repository inventory with one paragraph; replaced the command-by-command reproduction block with a concise pointer to `docs/reproducing.md` while keeping the test count, script names and release identifier. | ~35 → ~14 |

## Page accounting

| Area | Target | Actual |
|---|---|---|
| Section 4.6 | 1.0–1.25 pages | ~1.5 |
| Section 5 / 5.1 | 0.5 page | ~0.5 |
| Worked request / Section 7 | 0.5 page | ~0.5 |
| Appendix tables and duplicated comparisons | 2.5–3.0 pages | ~2.5 |
| **Total** | **~5 pages** | **5 pages (59 → 54)** |

## Verification

- `numerical_check.py`: **43/43**; `final_artifact_audit.py`: **73/73**; citations **38 cited = 38 bib**, none missing or uncited; RQ1–RQ4 present; release commit present in main and appendix; horizon wording intact.
- `figure_diff.py`: all figure files unchanged (Figure 2 remains the Mermaid-rendered version).
- Clean compile: no LaTeX errors, no undefined references.
- Rendered pages 13, 17, 35 and 40 inspected: tables, algorithms, equations and conclusion legible; no clipped text or orphan headings. An earlier LaTeX underscore error in a `\code{}` command was found and fixed before this check.
- Two integrity regressions introduced during editing (dropped citations and RQ label formatting in the earlier pass) were caught and corrected; none remain.

## Preservation checklist

All items in the review's non-removable list are intact: event-ordering and stale-event semantics;
first-token convention; Equations (1)–(8) and traffic assumptions; three distinct preemption/recovery
cases; configured vs measured memory; arrival vs accounting horizon; pooled vs run-level statistics;
success vs goodput; input provenance vs output evidence; four trace reconciliations and Kimi liveness;
calibration results and the 70.1% APE with measured-value denominator; static-batch comparator limits;
20-repetition deterministic-replay qualification; validity discussion, code availability, release
identifier and references.

**Status: one 54-page PDF, ready for submission.**
