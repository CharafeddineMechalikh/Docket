# Q1 revision report — Docket manuscript

**Input:** `main(20261119-031117).pdf`, 60 pages.
**Output:** `paper/main.pdf`, 43 pages, plus `paper/supplementary.pdf`, 9 pages.
**Date:** 19 November 2026.

The reduction is structural rather than typographic: font sizes, margins and line spacing are unchanged.
Material was moved to the supplement only when it documents implementation or reproduces a result that
the main text still substantiates.

---

## 1. Page-by-page change log

| Original pages | Revision action | New location |
| --- | --- | --- |
| 1 | Abstract rewritten from six labelled paragraphs to one 203-word argument; final sentence narrowed to "auditable framework, not a general predictor". | Main, p. 1 |
| 2 | Introduction compressed: generic scale motivation removed; four contributions merged into three; Stage-1 paragraph reduced to one paragraph. | Main, pp. 1–2 |
| 3–4 | Efficiency, parallelism, serving systems and simulator paragraphs merged into three compact paragraphs; repeated prefill-priority/recompute/fabric explanations deleted; novelty restated as abstraction difference, not higher fidelity. | Main, pp. 2–3 |
| 5 | Table 2 (implementation level) moved to supplement; full feature matrix retained as the single comparison table. | Supplement, tab:impllevels |
| 6 | Table 3 (configuration inventory) moved to supplement and replaced by a short scope paragraph. | Supplement, tab:dimensions |
| 7–9 | Architecture prose shortened; class-level detail already moved to supplement in the previous revision; architecture and workflow figures retained with reduced widths. | Main, pp. 3–4 |
| 10 | Event semantics retained; equal-time cases remain in prose. | Main, p. 4 |
| 11–12 | Parameter table moved to supplement; arrival-pattern and distribution enumeration replaced by one paragraph; smoke-test numerical example deleted; scenario table retained. | Supplement, tab:params |
| 13–14 | Lifecycle retained; first-token convention retained but tied-projective justification moved to the model appendix; preemption semantics now an explicit six-step definition with corrected wording. | Main, pp. 5–7 |
| 15–17 | Roofline scope table retained; cost-assumption repetition removed; Algorithms 1–3 moved to supplement and replaced by short prose. | Supplement, §"Detailed scheduling algorithms" |
| 18–19 | Memory model and cache-occupancy figure retained with shorter caption. | Main, pp. 7–9 |
| 20–21 | Scheduling prose compressed; retry bound and liveness mechanism retained; Algorithm 3 removed; Kimi liveness discussed once. | Main, pp. 8–9 |
| 22–23 | Fleet-utilisation equation corrected to include the outer minimum; attribution prose shortened. | Main, pp. 9–10 |
| 24–25 | Metric table reduced to seven primary/resource rows; provenance table reduced to four axes; optional proxies and detailed dimensions moved to supplement. | Main, pp. 10–11 |
| 26 | Provenance explanation shortened; artifact description reduced to a paragraph; exact schema moved to supplement. | Supplement, §"Artifact dictionary" |
| 27–29 | Policy examples cut from fourteen discussed cases to three representative ones; fidelity factorial table moved to supplement; 20-fixed-replay caveat made explicit; determinism and test-suite text compressed. | Main, pp. 11–12 |
| 30 | Evidence-level table removed and replaced by a terminology paragraph. | Main, p. 12 |
| 31–32 | Baseline table retained; robustness table retained; setup text shortened. | Main, pp. 12–14 |
| 33–35 | Trace figures merged into one common-log four-panel figure; duplicate log figure deleted; horizontal-band explanation removed; trace results and SLO tables retained but captions shortened. | Main, pp. 14–16 |
| 36–37 | Disaggregation table retained and given an explicit resource-normalised companion table; fabric sensitivity retained. | Main, pp. 16–17 |
| 38–41 | Calibration methodology retained; CPU/T4 residual discussion compressed; cross-model grid table and 235% finding kept prominent. | Main, pp. 17–19 |
| 42 | Coefficient sweep shortened; KV-read-fraction and prediction sensitivity retained; finite-horizon wording kept. | Main, p. 19 |
| 43–46 | Rate, batch, chunk, block and preemption tables moved to supplement; figures and key values retained in prose; outcome figure removed because the preemption outcome figure covers the comparison; allocator caveat moved to threats. | Supplement, §"Detailed sweep tables" |
| 47 | Worked example retained in compact form; duplicate arithmetic removed. | Main, p. 20 |
| 48–49 | Findings and validation tables removed; their content condensed into two paragraphs; threats section rewritten from 80 to 30 lines. | Main, p. 20–21 |
| 50 | Conclusion reduced to three paragraphs with no repeated numbers. | Main, p. 21 |
| 51–55 | Minimal scenario, class inventory, artifact dictionary and full reproduction recipe moved to supplement; notation and sharded formulas retained. | Supplement, pp. 1–9 |
| 56–57 | Full reproduction command sequence moved to supplement; main text keeps a short availability statement. | Supplement, p. 7 |
| 58–60 | References unchanged; only citations orphaned by deleted prose were checked and remain supported. | Main, pp. 22–23 |

---

## 2. Technical discrepancies found and resolved

| # | Issue | Resolution |
| --- | --- | --- |
| 1 | Fleet utilisation equation lacked the outer minimum while implementation caps the ratio at one and steps may cross the horizon. | Equation and appendix now use `min(1, sum_j A_j/(NH))`; prose states this matches the implementation and matters for multi-device horizon crossing. |
| 2 | Page 43 claimed mean TTFT 983 ms was "past the two-second target"; 0.983 s < 2 s. Original result file shows p99 3,807 ms. | Text now says p99 TTFT 3.81 s exceeds 2 s while mean is 0.983 s. |
| 3 | Pipeline parallelism could be read as a full overlapped pipeline schedule. | Related work and appendix now call it analytical layer partitioning with charged hand-off; stage concurrency, bubbles and overlap explicitly excluded. |
| 4 | Preemption text said "discards decoded tokens", conflicting with output preservation. | Replaced with "discards KV-cache state while preserving emitted output"; added an explicit six-step definition separating the liveness release pass. |
| 5 | Resource-normalised disaggregation comparator was only in prose. | Added companion table with aggregate compute, bandwidth, memory and power for all deployments and the normalised boundary check. |
| 6 | Notation table duplicated `b_w` and `b_kv`. | Duplicate row removed; notation grouped by role. |
| 7 | Sharded formulas needed reduction check at T=S=1. | Appendix states the reduction and aggregate-work invariance; detailed probe moved to supplement with its six configurations. |
| 8 | Fidelity factorial's 20 repetitions could be read as stochastic samples. | Main text now states they are deterministic fixed-arrival replays, not independent workload samples. |
| 9 | Calibration point categories could be mixed in aggregate scores. | Fitting, in-domain, held-out and out-of-domain roles retained in the CPU/T4 tables and cross-model discussion; 235% error kept. |
| 10 | Test count and release commands. | `mvn test` re-run: 283 tests pass. Reproduction commands and config-file paths checked in the supplement. |

---

## 3. Tables and figures changed

| Change | Items |
| --- | --- |
| Moved to supplement | tab:impllevels, tab:dimensions, tab:params, tab:ex14, tab:taxonomy, tab:parallel-check, tab:findings, tab:validation, tab:rate, tab:batch, tab:chunk, tab:block, tab:nopreempt, Algorithms 1–3, class inventory, artifact dictionary, reproduction recipe, minimal scenario |
| Removed from main | duplicate common-log trace figure (`fig_new_trace_shape_log` retained as the main trace figure), standalone outcome-mix figure (`fig_new_sweep_outcomes`), evidence-level table, evaluation-summary subsection |
| Redesigned / merged | Architecture + workflow merged into `fig_arch_combined`; lifecycle + memory merged into `fig_model_semantics`; fitted roofline + parity merged into `fig_calibration_combined`; cache + rate + batch merged into `fig_system_behaviour`; new `fig_chunk_block` and `fig_disaggregation` panels generated from committed CSVs; Figure 14 (outcome breakdown) regenerated in grayscale with hatching; all panels use black, white and grey with distinct markers and line styles |
| Retained in main | simulator comparison, baseline, robustness, trace characteristics, trace results, SLO, disaggregation and resource table, CPU/T4/multi-model calibration, notation, worked example |

---

## 4. Numerical consistency report

| Quantity | Value checked against source | Status |
| --- | --- | --- |
| Test count | 283 (`mvn test`) | consistent |
| Fitted T4 coefficients (0.5B) | 7.493 TFLOP/s, 30.091 GB/s | from `t4-multi-model-summary-2026-11-19.csv` |
| Fitted T4 coefficients (1.5B) | 11.830 TFLOP/s, 69.546 GB/s | same |
| Fitted T4 coefficients (3B) | 14.519 TFLOP/s, 125.515 GB/s | same |
| Cross-model MAPE | 15.7 / 11.6 / 12.6 % | same |
| Worst batch-8/context-2048 error | 0.1806 s vs 0.0540 s, 235 % | same |
| Batch-ceiling p99 TTFT | 3.807 s > 2 s objective | original sweep result |
| Rate sweep | 20 seeds, six rates | `E15_rate_sweep_20seeds.csv` |
| Disaggregation | 1,452/1,450 completions; resource-normalised colocated wins on latency | `E6_README.md` |
| Trace reconciliation | 2,000/2,000 rows, zero arrival error | committed replay verification |
| Fidelity factorial | 24 cells, 20 deterministic replays per cell | `results/fidelity_ablation/` |

---

## 5. Claims narrowed or removed

- The abstract no longer presents Docket as a general predictor of production serving performance.
- Contributions were reduced from four to three and no longer enumerate every option.
- "GPU validation" is always qualified as T4/Transformers/checkpoint/batch/context specific.
- Pipeline and tensor parallelism are described as analytical cost extensions, not measured collective or overlapped execution.
- Disaggregation claims are separated into phase separation, specialisation and resource-normalised boundary check.
- The edge substrate is described as an architectural capability, not a demonstrated advantage.
- Fidelity is described as an optional internal mechanism experiment with post-hoc quality proxies.
- The fidelity repetitions are described as deterministic replays rather than stochastic samples.
- Per-request energy remains explicitly allocated active energy, not marginal or matched energy.

---

## 6. Final Q1-style self-review

**Strengths.** The manuscript now has a clear evidence hierarchy, a single scientifically honest calibration narrative, and a coherent evaluation built around cache pressure, scheduling, trace ingestion, calibration limits and disaggregation. The 235% batch-eight error is presented as a central finding. The 20-seed experiments and resource-normalised comparison address the earlier statistical and comparability concerns. Forty-five pages with nine supplementary pages keeps all audit material available.

**Remaining weaknesses.**
1. Hardware evidence is still component-level: step times and board power, not matched request-level energy or production serving latency.
2. The static-batch Transformers replay is a controlled comparator, not a full continuous-batching serving stack.
3. The roofline remains a two-coefficient fit and cannot express kernel-regime changes without context- and batch-dependent curves.
4. Disaggregation remains intra-node with a configured fabric; multi-node transfer and topology are future work.
5. Tensor/pipeline parallelism prices declared communication but does not simulate collectives or pipeline stages concurrently.
6. The four public traces are two-thousand-row windows with assumed SLOs where the trace carries none.
7. The edge/fog substrate is available in the architecture but is not demonstrated as a performance advantage in the experiments.

These limitations are stated in the threats section and are not hidden by the compression.
