# Final scientific revision — 49-page PDF

Single self-contained PDF: `paper/main.pdf`, **49 pages**, clean compile, no undefined references.
No experiment was added or rerun; no scientific value was changed except correcting Figure 8 to the
data that was already reported.

## Priority 1 — Figure 8 discrepancy (resolved)

The reviewer was correct. `scripts/plot_review_figures.py` used `rows(p)[0]`, plotting only the first
repetition of each arm (35 / 5 completed) instead of the 20-repetition means.

- Root cause identified in the generator, not in the data: the committed E3 summaries contain 20
  repetitions per arm, with means 31.9 (preemption on) and 23.95 → 24.0 (off), both over 58.95 offered.
- Fixed the generator to compute `st.mean()` over all 20 rows; added half-up decimal rounding for the
  displayed one-decimal values and exact two-decimal formatting for the offered count.
- Regenerated `fig_outcomes_split.pdf/.png` from the raw CSVs; no labels were hand-edited.
- Rendered page 33 inspected: figure now shows **31.9 / 27.1** and **24.0 / 35.0**, offered **58.95**
  in both arms — consistent with the text, the +7.95 paired effect and the 95% CI ±6.05. Caption and
  paragraph use the same estimand.

## Priority 2 — scientific wording

- Abstract: now explicitly separates (i) the two named calibration captures (llama.cpp mobile CPU;
  static-batch Transformers loop on one T4), (ii) the separate held-out cross-model transfer study,
  (iii) the static-batch reference (not production continuous batching), and (iv) the synthetic
  uncalibrated mechanism experiments. The 70.1% result is retained with the measured-duration denominator.
- Conclusion RQ3: "phase separation removes decode interference only under identical profiles" replaced
  with the conditional statement — benefit observed under the tested resource configurations, depending
  on relative prefill/decode capacities and assumed fabric costs.
- Conclusion RQ1: the roofline is described as effective compute-throughput and effective
  memory-bandwidth coefficients, with launch overhead charged separately; a final sentence states that
  launch overhead, power, memory reservations and other scenario quantities are separate parameters.
- Verified unchanged: workload reconciliation vs latency validation; lower energy vs energy efficiency
  (fewer completions); fidelity/quality-weighted goodput as a post-hoc proxy.

## Priority 3 — experimental designs

Page 33 restructured into three labelled paragraphs: three-repetition exploratory ablation,
five-repetition victim-policy comparison, and twenty-repetition paired comparison (31.9 vs 24.0,
58.95 offered, +7.95, CI ±6.05). All values checked against the committed E3/E14 artifacts.

## Priority 4 — supplementary structure

- Removed three placeholder "Detailed sweep tables" headings; replaced with accurate titles
  ("Configuration parameters and experimental ranges", "Evidence basis and implementation level").
  The empty heading was replaced by a short evaluation-summary paragraph.
- "Additional tables from the main manuscript" → "Fidelity factorial and analytical verification".
- Table 16 (evidence basis): added the explicit caveat that implementation completeness is not
  predictive validity and that post-hoc quality views are not validated answer accuracy.
- Table 17 (fidelity factorial): rebuilt with a two-level header grouping the six arms by placement
  strategy (least-predicted work, edge-only, joint tier/budget) with ladder off/on within each group.
  All 24 cell values and the deterministic-replay qualification are retained.
- Confirmed intact: sharding verification table, T=S=1 reduction, Kimi liveness matrix with its
  distinct-cut and deterministic-replay warnings.

## Priority 5 — moderate summarization

Consolidated the repeated event-ordering / stale-event / tie-breaking explanations on pp. 4–5 into
one formal paragraph (event tuple, insertion-order tie-breaking, horizon rule, stale-event guard,
equal-time cases). The page count did not drop below 49 because freed space reflowed into floats; per
the instruction not to force the target, no further cutting was done.

## Verification

- `numerical_check.py` **43/43**; `final_artifact_audit.py` **73/73**; citations **38 = 38**;
  RQ1–RQ4; horizon wording; release commit in main and appendix; no LaTeX errors or undefined refs.
- `figure_diff.py` reports only the previously documented Figure 2 Mermaid replacement.
- Pages 1, 33, 34 and 40 visually inspected; abstract, corrected Figure 8, conclusion and the
  re-headed supplementary tables are legible with no clipping or orphan headings.

**Status: one corrected 49-page PDF, ready for submission.**
