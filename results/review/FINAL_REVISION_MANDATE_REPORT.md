# Final revision report — Docket 42-page manuscript

**Input:** `main(20261119-101112).pdf` (42 pages).
**Output:** `paper/main.pdf` (42 pages), `paper/supplementary.pdf` (10 pages).
**Immutable release:** tag `v1.1.0`, commit `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.
**Test suite:** `mvn test` — 282 tests, 0 failures.

No fonts, margins or line spacing were reduced to hold the page count. The revision is structural and
scientific; the page count remains 42.

---

## 1. Page-by-page change log

| Original pages | Change | Final location |
| --- | --- | --- |
| 1 | Abstract already concise; checked final qualification and cross-references. | Main p. 1 |
| 2 | Introduction unchanged except contribution wording checked against evidence. | Main pp. 1–2 |
| 3–4 | Related work compressed earlier; here checked that parallelism is called analytical partitioning, not full pipeline execution. | Main pp. 2–3 |
| 5 | Figure 1 verified: complete number, caption and explanation of panels (a) architecture delta and (b) workflow; regenerated in grayscale. | Main p. 3 |
| 6–7 | Decode byte equation changed to `W + alpha*kv*C + kv*n + A*n`, matching Appendix; duplicate cache-traffic prose removed. | Main pp. 5–6 |
| 8–10 | Preemption semantics reconciled: ordinary running-victim preemption vs queued-cache release pass; explicit population and trigger distinction added. | Main pp. 6–8 |
| 11 | Fleet-utilisation equation checked against implementation; outer minimum retained and horizon distinction stated in appendix. | Main p. 9 and Appendix |
| 12 | Code-availability paragraph now gives exact immutable tag and commit; future-tense tagging promise removed. | Main p. 10 |
| 13–16 | Experimental energy discussion removed from the energy model; energy results remain only in evaluation. | Evaluation |
| 17–18 | Paired 20-seed preemption CI added: +7.95 completions, 95% CI ±6.05 from common-random-number seed pairs. | Main p. 14 |
| 19–20 | Kimi liveness finding given a compact before/after table; regression test name shortened in prose. | Main p. 16 |
| 21–22 | Trace distribution figure and latency CDF merged into one two-panel figure; duplicate panel deleted. | Main pp. 13–14 |
| 23–24 | Disaggregation tables merged into one deployment/resource/performance table. | Main p. 15 |
| 25–27 | Calibration tables merged into one CPU/T4 residual table with fit / in-domain / held-out / out-of-domain status. | Main p. 17 |
| 28 | Cross-model calibration figure rebuilt with four panels: CPU parity, T4 residuals, cross-model batch MAPE, board-power check. | Main p. 18 |
| 29–30 | Chunk/block figure rebuilt as three panels: scheduling×chunk interaction, TTFT p99, block size/efficiency. | Main p. 20 |
| 31 | Roofline schematic moved to supplementary; conceptual text retained. | Supplement §8 |
| 32–34 | Table 1 simplified earlier; Table 2 compressed; Tables 3–5 retained as model, metric and provenance matrices. | Main pp. 4, 10–11 |
| 35–36 | Provenance wording changed from `provenance: measured` to measured **input provenance** with `output_evidence=calibrated-simulation`. | Main p. 17 |
| 37–38 | Statistical prose now distinguishes pooled percentiles, per-seed percentiles and CIs. | Main pp. 12–14 |
| 39–40 | Threats section kept concise; calibration limits, fabric limits and analytical sharding stated once. | Main p. 21 |
| 41–42 | Conclusion reduced earlier; no repeated numerical results. | Main p. 22 |
| Supplement | Complete inventories, artifact dictionaries, reproduction commands, raw-trace procedure, benchmark capture, all sweep tables, sharding probe and worked preemption example cited from the main text. | Supplement pp. 1–10 |

---

## 2. Table and figure change log

| Change | Items |
| --- | --- |
| Merged | `tab:disagg` + `tab:disagg-resources` → one deployment/resource/performance table; `tab:calibration` + `tab:calibration-gpu` → one CPU/T4 residual table with status; trace-shape + trace-CDF figures → one two-panel figure |
| Removed from main | Roofline schematic (moved to supplement); duplicate trace panel; earlier standalone outcome-mix figure |
| Rebuilt | `fig_calibration_all` (CPU parity, T4 residuals, cross-model MAPE by batch, board-power check); `fig_chunk_sched_block` (scheduling×chunk, tail latency, block efficiency); `fig_arch_combined`, `fig_model_semantics`, `fig_system_behaviour`, `fig_disaggregation`, Figure 14 all in grayscale |
| Retained | 15 tables and 8 figures, matching the mandate; notation and worked example retained in main/configuration and full worked preemption example in supplement |
| Black-and-white compliance | Combined figures regenerated with `.convert("L")`; all plots use grayscale, distinct line styles/markers, hatching and vector PDF output |

---

## 3. Technical discrepancy report

| # | Issue found | Resolution |
| --- | --- | --- |
| 1 | Decode byte equation lacked `alpha` while appendix used it. | Main equation now `W + alpha*kv*C + kv*n + A*n`; text states default `alpha=1` and the appendix uses the same term. |
| 2 | Fleet-utilisation definition mixed `H` and `H_eff` across equation, prose and appendix. | `E_j` uses `H_eff`; `U_fleet` uses arrival horizon `H` with an outer minimum; appendix states the distinction explicitly. |
| 3 | `provenance: measured` could be read as output evidence. | Replaced with measured input provenance and `output_evidence=calibrated-simulation`. |
| 4 | Release was described with future tense. | Exact tag `v1.1.0` and commit `75a3d6dd…` now published in the paper and supplement. |
| 5 | Ordinary preemption and queued-cache release were not clearly separated. | Added a paragraph defining victim population, trigger and state effect for each; both preserve output and discard KV state only. |
| 6 | No paired confidence interval for the common-random-number preemption comparison. | Added mean paired difference +7.95 completions, 95% CI ±6.05 from 20 seed pairs. |
| 7 | Liveness defect described but not illustrated quantitatively. | Added before/after table: 5/600 completions, 13 stuck at 8 replicas, 2 stuck at 32 replicas before; all windows complete after. |
| 8 | Experimental energy numbers appeared in the model section. | Removed; energy results remain in evaluation only. |
| 9 | Figure 1 panel labels/caption needed verification. | Combined figure has (a)/(b) labels and a shared caption explaining both panels; B&W regenerated. |
| 10 | Calibration figure did not show all required evidence. | Rebuilt with CPU, T4, cross-model and board-power panels. |
| 11 | Figure 6 had a yellow background inherited from older source PNGs. | Rebuilt directly from committed E14 samples, E15 rate CSV and batch-sweep values on a white grayscale background. |

---

## 4. Numerical consistency report

`python scripts/revision_tools/numerical_check.py` — **all 14 checks passed**:

- 20-seed baseline mean 31.9 completions and CI 3.30 match `E14_statistical_20seeds.csv`.
- Rate-60 mean 22.25 and rate-480 TTFT p99 5.214 match `E15_rate_sweep_20seeds.csv`.
- Cross-model coefficients (7.493 / 69.546 / 14.519) and MAPE values match `t4-multi-model-summary-2026-11-19.csv`.
- Batch-8 MAPE 21.245% for qwen3b matches `t4-multi-model-residuals-2026-11-19.csv`.
- Board-power error 13.15% matches `t4-power-threaded-2026-11-18.json`.
- Paper contains the 235% error, exact commit hash, input/output provenance terms and paired-difference result.

---

## 5. Release and reproduction

- Immutable code release: `git tag v1.1.0` → `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.
- Build: `mvn -q package`; tests: `mvn -q test` (282 tests).
- Sweeps: `bash scripts/run_sweeps.sh`; figures: `python scripts/plot_sweeps.py`.
- Trace replays: `bash examples/real-traces/run_replays.sh`.
- Calibration: `python examples/calibration/fit.py`, `examples/calibration/run.sh`, and the Kaggle GPU/TPU scripts in `examples/calibration/`.
- Full command list and artifact inventory: `paper/supplementary.tex`, Section 3 and Section 9.

---

## 6. Final Q1-style self-review

**Addressed.** All submission-blocking reference, equation, provenance, release and numerical issues are
closed. The evidence hierarchy distinguishes fitting, in-domain, held-out and out-of-domain observations.
The 235% batch-eight error is prominent. Fleet equations, paired CIs, liveness before/after evidence and
resource-normalised disaggregation are now explicit. The paper is 42 pages with 15 purposeful tables and
8 black-and-white figures.

**Remaining limitations, stated openly.** Hardware evidence is component-level; the static-batch
Transformers replay is not a production continuous-batching stack; the roofline remains a two-coefficient
fit; disaggregation is intra-node over a configured fabric; sharding prices communication analytically
without concurrent stage execution; the trace windows are 2,000-row cuts with assumed SLO objectives; and
the edge substrate is architectural rather than experimentally demonstrated. These are limitations of the
evidence, not omissions hidden by the revision.
