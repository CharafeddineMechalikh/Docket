# Final addendum

Final changes made after `main(20261119-204329).pdf`:

- **Table 11** is now split into labelled panels (a) aggregate hardware resources and (b) serving
  performance, with the resource-normalised row marked by $\dagger$ and a caption footnote explaining
  that its p99-only latency values are not directly comparable with the other rows' mean/p99 or
  mean/maximum statistics.
- A global convention at the start of Section 6 states that all $\pm$ intervals are 95% confidence
  intervals for seed-level means unless otherwise stated; the baseline table's sample SD is the
  explicit exception.
- The preemption ablation opens by identifying the 36.7 vs 27.0 result as the three-repetition
  mechanism comparison and the 20-seed paired comparison as the stronger evidence.
- Figure 6's caption states the replication count of each panel: five seeds for cache occupancy,
  20 seeds for the arrival sweep and three repetitions for the batch-ceiling sweep.
- Equations 12--20 were audited directly against `RooflineAnalyticalCostModel` and `Parallelism`.
  A new unit test verifies that `T=S=1` reduces exactly to the unsharded equations and that aggregate
  arithmetic is invariant under tensor sharding.

**Final checks:** `mvn test` 283/283; `numerical_check.py` 32/32; `main.pdf` 41 pages and
`supplementary.pdf` 11 pages, both with no undefined references.
