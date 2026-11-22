# Claim ledger — final revision

Every quantitative claim checked against committed raw artifacts. "Estimand" records what an interval
describes; "population" records which observations produced an error metric.

| Claim / number | Value | Source artifact | Population / estimand | Status |
|---|---|---|---|---|
| 20-repetition paired preemption effect | +7.95 (95% CI ±6.05) | `raw/e3/{preemption_on,off}/.../summary.csv` | 20 paired reps, base seed 1, index-salted; conditional run-to-run | Verified; estimand clarified (R1) |
| Paired arm means | 31.9 on / 24.0 off | same | 20-rep means over 58.95 offered both arms | Verified; Figure 8 regenerated from these |
| Figure 8 complementary counts | 27.1 / 35.0 | same | 58.95 − completed | Verified visually p. 33 |
| Three-repetition ablation | 36.7→27.0; goodput 0.539→0.374 | `E13`/`tab:nopreempt` source | 3 reps, seed 1 | Verified |
| Five-repetition victim rules | 38% more recompute tokens | victim experiment summary | 5 reps | Verified |
| Smoke-test loaded completions | 36.67; goodput 0.539 | `E14_statistical_20seeds.csv` | 3 reps, seed 1 | Verified |
| 70.1% max APE | qwen3b decode b8 ctx2048, 0.1806 vs 0.0540 s | `t4-multi-model-summary-...csv`, `E18_profile_comparison.csv` | 1 point; APE with measured denominator | Verified |
| 14.4% MAPE | two-coefficient roofline | `E18_profile_comparison.csv` | 60 held-out points (20/checkpoint), measured denominator | Verified; attributed in new table |
| 37.9% MAPE | batch-one profile interpolation | same | same 60 held-out points | Verified; attributed in new table |
| 15.7/11.6/12.6% MAPE | roofline per checkpoint | `t4-multi-model-summary-...csv` | all 24 points/checkpoint incl. 4 fit | Verified; different partition, stated |
| +26.1% T4 prefill residual | 0.0518 vs 0.0653 s | `hf-transformers-t4-2026-11-18.json` | in-sample fitting point | Verified; labelled model-form error (R3) |
| 13.15% held-out board-power error | 1340.15 J predicted vs 1184.39 J | `examples/calibration/` NVML samples | one T4 workload pair | Verified; scope narrowed (R6) |
| 10.571 W idle / 46.15 W active | 371 / 408 samples | same | fit workload | Verified |
| Disaggregation A/B/C | separation / specialisation / artificial boundary | `E20_disagg_ratio.csv`, `ex13-resource-normalized.properties` | 3 reps, seed 1, synthetic | Verified; three comparisons explicit (R4) |
| Fabric sensitivity 1/10/100/400 Gb/s | 389/1443/1444/1444 completions | fabric sweep output | fixed 300 s horizon | Verified; no universal threshold claimed |
| Fidelity factorial | 0.167→0.972 at 3× | `results/fidelity_ablation/pivot.csv` | 20 deterministic fixed-arrival replays | Verified; qualification retained |
| 286 tests | 179 unit, 28 integration, 2 invariant, 5 regression, 17 CLI, 55 example | `pom.xml`/`mvn test` on current tree | implementation checks only | Verified; not predictive validation |
| Release v1.1.0 / 75a3d6dd | immutable tag | `git cat-file refs/tags/v1.1.0` | tag identity | Verified; artifact gap found (R8) |

## Equation ledger

| Equation | Role | Check |
|---|---|---|
| (1) roofline step | effective compute + memory coefficients, launch overhead separate | retained; attribution clarified in conclusion |
| (2)–(5) prefill/decode FLOPs and bytes | one-pass KV, tied output head, activation traffic | retained; analytical charges not measured HBM |
| (6) KV capacity / block count | floor(K/(kv·Tb))·Tb | retained |
| (7)–(8) energy integral | arrival horizon H vs accounting horizon Heff | retained; allocation convention stated (R6) |
| (9)–(21) sharded expressions | T=S=1 reduction, divisibility, per-device communication | retained; no bubbles/overlap |

## Simulator comparison ledger

Table 1 cells verified against cited publications; "not verified" retained and never converted to
"unsupported" (`REPRODUCTION_MAP.md` records the comparison source). Reviewer note on metadata audit
remains a manual check for the authors — see `UNRESOLVED_ISSUES.md`.
