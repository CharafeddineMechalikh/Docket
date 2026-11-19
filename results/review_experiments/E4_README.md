# E4 — scheduling policy × chunk size

`scripts/review_e4_20seeds.py` runs the loaded scenario with 20 independent seeds for three
execution policies (`replica.executionPolicy`) and four prefill chunk sizes. Raw artifacts are in
`raw/e4_20/`; the aggregate is `E17_e4_20seeds.csv`, and `E4_scheduling.csv` is a compact mean/CI
view of the same data. The earlier five-seed artifact under `raw/e4/` is retained for provenance but
is not used for the reported comparisons.

Policy semantics:
- `prefill-first` (default): start a prefill chunk before a decode iteration when both are ready.
- `decode-first`: start a decode iteration before any waiting prefill.
- `interleaved`: after a prefill chunk, force a decode iteration before the next prefill.

Headline results at 512-token chunks (20 seeds, mean ± 95% CI half-width on per-seed means):

| Policy | Completed | TTFT p99 (s) | Refusals |
|---|---:|---:|---:|
| prefill-first | 31.90 ± 3.30 | 0.816 ± 0.263 | 329.8 ± 206.0 |
| decode-first | 5.75 ± 0.79 | 23.35 ± 1.08 | 0 |
| interleaved | 33.15 ± 2.16 | 0.968 ± 0.516 | 246.1 ± 143.2 |

Interpretation: decode-first robustly starves admissions, completing about six requests and pushing
p99 TTFT past 23 s. The two non-starving policies overlap at every chunk size; the factorial does not
establish a fine-grained ordering between them. The chunking result in the main manuscript is
conditional on strict prefill priority and non-overlapping execution. All runs are synthetic and
uncalibrated on the same device and workload; the comparison isolates phase order only.
