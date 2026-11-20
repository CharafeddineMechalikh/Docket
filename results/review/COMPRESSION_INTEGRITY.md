# Stage 5 — Scientific integrity report

Automated check: `python scripts/revision_tools/compression_regression.py`
(compares `paper/main_before_compression.tex` with `paper/main.tex`).

## Structural checks

| Check | Result |
|---|---|
| Research questions | old {1,2,3,4} = new {1,2,3,4}; none lost |
| Citations | 38 before, 38 after; none lost, none added |
| Equation blocks | 8 before, 8 after; **byte-identical** after label stripping |
| Figures | 8 before, 8 after; unchanged |
| Algorithms | 1 before, 1 after; Algorithm 1 unchanged |
| Tables | 18 before, 16 after: the two removed (notation, reproduction map) were **transferred** to the supplement |
| Labels | `tab:notation`, `tab:reproduce` removed from main; `sup:math` added to supplement; no dangling references (clean LaTeX compile) |
| Broken references | none; both PDFs compile with no undefined references or citations |
| Typography | unchanged: same `\documentclass`, margins, font sizes, `\parskip`, figure widths |

## Quantitative findings verified present in the revised main paper

70.1% maximum APE (measured-value denominator), 13.15% power error, 1.1% CPU fitting MAPE,
12.4% out-of-domain diagnostic, 26.1% T4 fitting residual, 14.4% pooled held-out MAPE,
37.9% profile MAPE, 2,000-row trace windows, 131,072-token Kimi window, 4,096-token output cap,
19,984-token cache pool, 286 tests with 179 unit, 20 repetitions, paired +7.95 ±6.05,
1,635/2,000 goodput (0.8175), request-13 timestamps 5.272752/5.282584/5.393565/7.130791,
request-29 arrival 10.644291 and TPOT 0.042453, 84 ms resource-normalised control versus 271 ms
specialised fleet, 0.9986 control goodput, 107 requests and 6,887 tokens in the external comparator,
173.3 versus 213.5 tokens/s, TTFT p50/p95 0.067/0.100, fitted rates 7.9147 TFLOP/s, 33.384 GB/s,
8.6811e10 FLOP/s and 10.096 GB/s.

No experimental result, seed, repetition count, configuration or statistical interpretation was
changed. No measurement was invented.

## Content transferred to the supplement (verified present)

- Complete notation table and sharding derivation crosswalk (`§Mathematical reference`).
- Command-line flags, exit codes, host/runtime inventory, artifact file list, reproduction map,
  policy class-loading detail, wall-clock cost (`§Implementation structure` subsections).
- Optional-extension descriptions (`§Full simulator comparison matrix`).
- Exact SLO target triples (`§Assumed SLO targets`).
- Power NVML sample counts and spreads (`§Calibration capture detail`).
- Pump retry-bound explanation (`§Detailed scheduling algorithms`).

## Corrections made during compression (not deletions)

1. §5 design principles no longer claim all durations come from formulas; they now distinguish the
   default analytical roofline from the optional profile-calibrated interpolation mode. This resolves
   the inconsistency the review identified.
2. A Unicode minus (U+2212) introduced during editing was replaced with TeX-compatible text.
3. An unescaped underscore in `\code{gpu_benchmark.py}` was corrected.
4. Four token strings checked by `numerical_check.py` were restored to their exact wording after
   condensation; 43/43 checks pass.

## Conclusion consistency

The conclusion still answers RQ1–RQ4 explicitly, keeps the 70.1% result, keeps the "no general
production-serving prediction" boundary, and reduces the duplicated structural-limitation list to one
sentence. No claim was strengthened.
