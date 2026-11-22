# Figure/table reproduction map and clean-checkout audit

## Figure → script map (figures included in `paper/main.pdf`)

| Figure | Generating script | Inputs |
|---|---|---|
| 1 `fig_arch_bw.pdf` | `scripts/revision_tools/redraw_figures_1_2.py` | architecture source + `paper/figures/*.mmd` |
| 2 `fig_model_mermaid.png` | `paper/figures/fig_model_lifecycle.mmd`, `fig_model_memory.mmd` via `@mermaid-js/mermaid-cli` 12.2.0 (Edge), assembled with PIL | Mermaid sources in `paper/figures/` |
| 3 `fig_trace_combined.pdf` | `scripts/revision_tools/merge_trace_figures.py` | `examples/real-traces/data/*.csv`, committed replay outputs |
| 4 `fig_disaggregation.pdf` | `scripts/revision_tools/plot_figure_groups.py` | `E20_disagg_ratio.csv`, fabric-sweep summaries |
| 5 `fig_calibration_all.pdf` | `scripts/revision_tools/rebuild_calibration_figure.py` | `examples/calibration/measurements/*.json|csv` |
| 6 `fig_system_behaviour.pdf` | `scripts/revision_tools/rebuild_system_figure.py`, `plot_figure_groups.py` | rate/batch sweep summaries |
| 7 `fig_chunk_sched_block.pdf` | `scripts/revision_tools/rebuild_chunk_figure.py` | `E17_e4_20seeds.csv`, chunk/block sweep summaries |
| 8 `fig_outcomes_split.pdf` | `scripts/plot_review_figures.py` (`outcome_breakdown()`) | `results/review_experiments/raw/e3/{preemption_on,preemption_off}/loaded-7b-memory-pressure/summary.csv` |

Figure 8 was regenerated this revision after fixing the generator to average all 20 repetition rows
instead of plotting row 1. Labels are computed from the data with half-up rounding; none was hand-edited.

## Table → artifact map (principal quantitative tables)

| Table | Source artifact |
|---|---|
| 10 (20-repetition robustness) | `results/review_experiments/E14_statistical_20seeds.csv` |
| 11 (trace windows) | `examples/real-traces/data/*.csv`, `manifest.json` |
| 12 (assumed SLOs) | Qwen replay scenario + committed replay summary |
| 14 (disaggregation) | `results/review_experiments/E20_disagg_ratio.csv` |
| 15 (T4/CPU residuals) | `examples/calibration/measurements/hf-transformers-t4-2026-11-18.json` |
| 16 (per-checkpoint grid) | `examples/calibration/measurements/t4-multi-model-summary-2026-11-19.csv` |
| New calibration summary | `results/review_experiments/E18_profile_comparison.csv` + `t4-cross-model-grid-2026-11-19.csv` |
| 17 (fidelity factorial) | `results/fidelity_ablation/pivot.csv`, `summary.csv`, `metadata.json` |

## Clean-checkout audit at the immutable tag

Command: `git worktree add --detach <tmp> v1.1.0` (resolves to `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`),
then `mvn -q clean package`. Log: `results/reproduction_audit/clean_checkout_build.log`;
commit record: `clean_checkout_commit.txt`; checksums: `artifact_checksums.sha256`.

**Result: the clean-checkout build FAILS at `v1.1.0`** (exit 1) — example policy sources under
`examples/11-access-link-offloading/` and `examples/12-replica-consolidation/` reference
`com.mechalikh.docket.policy` classes absent at that commit. The current worktree compiles cleanly
(`mvn -o compile` exit 0 at `7c0db73`), so the fixes are in later commits.

**Missing artifacts at `v1.1.0`** (added later at `9e39256158d0ac84bb3a361da3f1dcd54882fc16`):
- `examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv`
- `results/review_experiments/E18_profile_comparison.csv`

Both carry reported numbers (14.4%, 37.9%, 70.1%). The manuscript's code-availability paragraph was
corrected to state this fact rather than claiming all artifacts are in `v1.1.0`; a consolidated archival
tag remains **pending** (see `UNRESOLVED_ISSUES.md`).
