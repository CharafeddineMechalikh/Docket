# E4 — scheduling policy × chunk size

`scripts/review_e4.py` runs the loaded scenario at five seeds for three execution policies
(`replica.executionPolicy`) and four prefill chunk sizes. Raw artifacts are in `raw/e4/`; the
aggregate is `E4_scheduling.csv`.

Policy semantics:
- `prefill-first` (default): start a prefill chunk before a decode iteration when both are ready.
- `decode-first`: start a decode iteration before any waiting prefill.
- `interleaved`: after a prefill chunk, force a decode iteration before the next prefill.

Headline results (5 seeds, mean over repetitions):

| Policy | chunk | completed | goodput | p99 TTFT (s) | refusals |
|---|---:|---:|---:|---:|---:|
| prefill-first | 512 | 35 | 0.593 | 0.718 | 224 |
| decode-first | 512 | 3 | 0.017 | 21.719 | 0 |
| interleaved | 512 | 37 | 0.627 | 0.860 | 0 |

Interpretation: decode-first protects in-flight tokens but starves new admissions, completing only
three requests and pushing p99 TTFT to ~22 s. Interleaving at 512 chunks completes the most requests
with zero cache refusals, at a higher p99 TTFT than prefill-first. This establishes that the
chunk-size result in Section 6.9 is conditional on the scheduler: chunking alone is not harmful, but
chunking under strict prefill priority is. All runs are synthetic, uncalibrated, and use the same
device and workload; the comparison isolates the phase order only.
