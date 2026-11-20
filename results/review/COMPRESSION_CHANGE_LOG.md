# Compression change log — page-by-page reduction report

Baseline: `paper/main_before_compression.tex` (49-page PDF).
Revised: `paper/main.tex` (43-page PDF). Supplementary: 12 → 15 pages.
No typography changed: same class, margins, font sizes, line spacing, figure widths.

## Page-count trace

| Stage | Sections edited | Pages after | Saving |
|---|---|---:|---:|
| 0 | baseline | 49 | — |
| 1 | Appendix A: notation table + crosswalk to supplement | 48 | −1 |
| 2 | Background and related work: condensed mechanics, systems, simulators, Table 1 caption; optional extensions to supplement | 47 | −1 |
| 3 | Implementation: CLI/exit codes/host/artifact list/reproduction map/policy loading/cost of run to supplement | 46 | −1 |
| 4 | Model: cost-model lead-in and scope consolidated, inventory prose tightened, retry bound moved | 46 | 0 |
| 5 | Evaluation: trace, SLO, disaggregation, calibration, cross-model, comparator, offered-load, preemption prose condensed | 44 | −2 |
| 6 | Conclusion + remaining sweep/viability prose condensed | 43 | −1 |
| **Total** | | **43** | **−6** |

The author-approved target was 43 pages; the review's aspirational 42 would have required removing the
sharded equations from the main appendix, which I did not do (see unresolved report).

## Every substantive modification

| # | Original location | Type | Content | Destination | Scientific justification | Saving |
|---|---|---|---|---|---|---:|
| 1 | App. A, notation table | transferred | 22-row symbol/unit table | Supplement §Mathematical reference | Table remains available; main appendix keeps equations | ~0.4 p |
| 2 | App. A, byte-convention prose | condensed | 10 lines → 4 | — | Per-device/send convention retained | ~0.2 p |
| 3 | App. A, partition/runtime prose | condensed | 19 lines → 6 | detail in supplement | Divisibility, T=S=1, no-pipeline statement retained | ~0.4 p |
| 4 | §2 transformer mechanics | condensed | 24 → 13 lines | — | Equations are in §4; storage/traffic/reservation distinction kept | ~0.2 p |
| 5 | §2 efficiency/serving/simulators | condensed | 45 → 30 lines | — | Comparative form; all citations preserved | ~0.3 p |
| 6 | Table 1 caption | condensed | 14 → 8 lines | — | Check-mark and "not verified" semantics preserved | ~0.1 p |
| 7 | §2 validation/novelty/optional extensions | merged + moved | 30 → 8 lines | supplement full comparison matrix | Optional-extension descriptions transferred, not deleted | ~0.4 p |
| 8 | §5 first paragraph | condensed | CLI flags, exit codes, host inventory removed | supplement §Command-line and runtime detail | Software manual detail not needed in main | ~0.5 p |
| 9 | §5 design principles | **corrected** | formula-only wording → declared cost model (analytical or profile-calibrated) | — | Resolves the real contradiction between §5 and §4.2.3 | — |
| 10 | §5 code availability | condensed | 10 → 7 lines | — | Tag/commit/repo retained | ~0.1 p |
| 11 | §5 artifact manifest + reproduction table | condensed + moved | table removed from main | supplement §Artifact files and reproduction map | Schema detail already in supplement; map transferred | ~0.4 p |
| 12 | §5 policies | condensed | 30 → 10 lines | class-loading detail to supplement | Interface semantics and oracle flag retained | ~0.4 p |
| 13 | §5 "Cost of a run" | moved | whole subsection | supplement §Command-line and runtime detail | Wall-clock detail transferred | ~0.2 p |
| 14 | §4.2.3 roofline lead-in | condensed | 18 → 9 lines | — | Equation, units, effective coefficients, serial overhead retained | ~0.2 p |
| 15 | §4.2.3 scope paragraph | condensed | 8 → 4 lines | — | Table 3 carries the limitations | ~0.1 p |
| 16 | §4.2.3 inventory prose | condensed | 21 → 13 lines | — | P proxy, output-head approximation, GQA, one-pass rule retained | ~0.2 p |
| 17 | §4.4 retry bound | moved | 5 lines | supplement §Detailed scheduling algorithms | Algorithm 1 unchanged | ~0.1 p |
| 18 | §6.4 trace paragraph | condensed | 17 → 7 lines | — | Four windows, cap caveat, README pointer retained | ~0.2 p |
| 19 | §6.4 liveness prose | condensed | 7 → 3 lines | — | Table 10 carries the counts | ~0.1 p |
| 20 | §6.5 SLO prose | condensed | 17 → 8 lines | target values to supplement new §Assumed SLO targets | Assumption statement and all results retained | ~0.2 p |
| 21 | §6.6 disaggregation interpretation | condensed | 18 → 7 lines | — | Three estimands and control caveat retained | ~0.2 p |
| 22 | §6.7 calibration fitting prose | merged | 30 → 10 lines | — | Fit/held-out/out-of-domain labels and all rates retained | ~0.4 p |
| 23 | §6.7 CPU residual discussion | condensed | 12 → 3 lines | — | 1.1% MAPE, 12.4% diagnostic retained | ~0.2 p |
| 24 | §6.7 T4/power prose | condensed | 32 → 11 lines | sample counts/SDs to supplement §Calibration capture detail | 26.1% fitting residual, 13.15% power error retained | ~0.4 p |
| 25 | §6.7 cross-model + comparator | condensed | 40 → 22 lines | — | 70.1% APE, 14.4% partition, all comparator numbers retained | ~0.3 p |
| 26 | §6.9 offered-load prose | condensed | 17 → 10 lines | — | All numbers retained | ~0.1 p |
| 27 | §6.11 preemption prose | condensed | 36 → 10 lines | — | +7.95 ±6.05, completion counts retained | ~0.4 p |
| 28 | §6.12 second worked row | condensed | 9 → 4 lines | — | Exact timestamps and TPOT retained | ~0.1 p |
| 29 | §7 validity prose | condensed | 8 → 4 lines | — | Sargent framing retained | ~0.1 p |
| 30 | Conclusion | condensed | 34 → 18 lines | — | Four RQ answers and bounded claim retained | ~0.3 p |

## Protected content verified unchanged

Eight equations blocks (byte-identical), Algorithm 1, all eight figures, all four RQs, all 38 citations,
Table 5 (prefill traffic sensitivity), the four 2,000-row traces, and every principal number
(see `COMPRESSION_INTEGRITY.md`).
