# Second round of review experiments

All numbers were produced from the released build by `scripts/review_experiments_2.py`
(rounds E9--E12) and `scripts/ParallelismProbe.java` (E13). Raw per-repetition and per-request
artifacts stay under `raw/`. Every row is a simulator run, not a hand calculation.

| File | Question |
| --- | --- |
| `E9_victim.csv` | Do the three victim-selection policies differ under overload? Five repetitions of the loaded scenario, one per policy. |
| `E10_alpha.csv` | How sensitive is the loaded-scenario result to the full-cache-read assumption? `cost.kvReadFraction` in {0.25, 0.5, 0.75, 1.0}, three repetitions. |
| `E11_transfer.csv` | Does the disaggregation result survive a slower KV fabric? Fabric capacity 1--400 Gb/s and latency 0.5--20 ms on the identical-profile 1+3 deployment, three repetitions. |
| `E12_baseline_dispersion.csv` | Mean, SD and median for every baseline-table metric over three repetitions, so the table can print dispersion. |
| `E13_parallelism.csv` | Step time, request flops and bytes, communication, per-device weights and KV, and cache capacity for one decode step at tensor sizes 1/2/4 and pipeline stages 1/2, computed by the released cost model. |
| `E14_statistical_20seeds.csv` | 20 independent seeds for the baseline, rate-60, batch-16, chunk-128 and both disaggregated deployments, with per-seed mean, SD and 95% CI (`scripts/review_statistical_20seeds.py`). |
| `E15_rate_sweep_20seeds.csv` | All six arrival rates over 20 seeds; updates the rate table and drives the error-bar figure (`scripts/review_rate_sweep.py`). |

`scripts/plot_statistical_figures.py` builds three reviewer-requested figure variants from these
artifacts: the rate sweep with 95% confidence bars, the trace-latency CDFs with per-curve sample
counts in the legend, and a supplementary all-log trace-shape panel.

Two results are worth reading in full rather than as a single number.

* The victim rule is second order here. Newest-first and lowest-priority give identical outcomes
  because the workload has one service class and therefore no priority spread; longest-context
  completes 1.2 more requests on average but recomputes 38% more tokens. The recompute ratio is
  `recomputed_tokens / (input_tokens + recomputed_tokens)` summed over all request rows.
* KV fabric bandwidth matters at the extreme: at 1 Gb/s only 389 of 2,000 requests finish and mean
  TTFT is 109 s, while at 10 Gb/s and above 1,443--1,444 finish and mean TTFT is 0.18--0.26 s.
  Fabric latency is second order over the tested range.
