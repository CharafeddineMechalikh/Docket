# Q1 review revision ledger

Every item from the reviewer's report is listed below. Status values:
`OPEN` (not yet investigated), `DONE-CODE`, `DONE-PAPER`, `VERIFIED` (investigated, no change needed),
`NEEDS-DATA` (requires measurements not present in the repository; must not be fabricated),
`SCOPE` (deliberately out of scope, with justification).

No item is marked done without a corresponding implementation, artifact, or explicitly recorded
investigation. This file is a working ledger, not a claim of completion.

## Part I – Critical technical corrections

### 1. Title, abstract, contributions
- [DONE-CODE] 1.1 Title: original title retained. Parallelism is supported rather than excluded:
  `Parallelism` domain object, tensor sharding with ring all-reduce, pipeline stages with activation
  hand-off, config keys, cost/memory integration, tests and a worked scenario.
- [DONE-PAPER] 1.2 Abstract: structured problem/model/verification/trace-ingestion/calibration/limits
  paragraphs, no test count; parallelism included instead of excluded.
- [DONE-PAPER] 1.3 Contributions: reduced to three coherent items; examples moved out of central claims.

### 2. Background, related work, novelty
- [DONE-CODE] 2.1 Attention: `ModelProfile.queryDimension()` added; all three FLOP call sites in
  `RooflineAnalyticalCostModel` use the query-head width, cache bytes keep the KV-head width. GQA test
  added. Calibration scripts refitted; both scenarios and every reported coefficient updated.
- [DONE-PAPER] 2.2 MAC vs FLOP convention: equations now state one MAC = two operations and charge
  `2Pphi*t` as one parameter pass per token.
- [DONE-PAPER] 2.3 storage/traffic/reservation distinction stated in background.
- [DONE-PAPER] 2.4 efficiency techniques grouped into four categories with implementation status.
- [DONE-PAPER] 2.5 prefill priority vs interleaving, recompute vs checkpointing, intra- vs multi-node stated.
- [DONE-PAPER] 2.6 Table 1 is implementational support only; new Table tab:impllevels separates
  implementation level and validation evidence, with a row for parallelism.
- [DONE-PAPER] 2.7 novelty paragraph names the specific differences from LLMServingSim 2.0 and CloudSimLLM.

### 3. Architecture and event semantics
- [DONE-PAPER] 3.1 System boundaries and assumptions paragraph added.
- [DONE-PAPER] 3.2 Figure 1 inherited-vs-Docket diagram regenerated from its Mermaid source.
- [DONE-PAPER] 3.3 Figure 2 redesigned with colocated and prefill/fabric/decode paths, regenerated.
- [DONE-PAPER] 3.4/3.5 class dependency figure and class table moved to Appendix app:implementation;
  main text references the appendix.
- [DONE-PAPER] 3.6 Event semantics formalized: event triple, insertion-order tie-break, horizon firing,
  stale-event handling after preemption.

### 4. Configuration, workload, lifecycle
- [DONE-PAPER] 4.1 compact parameter table tab:params added with units, defaults and experimental ranges.
- [DONE-PAPER] 4.2 minimal scenario presented as a code-style figure with keys explained in text.
- [DONE-PAPER] 4.3 bounded sampling stated as sample-then-clip.
- [DONE-CODE] 4.4 prediction-error sensitivity run; `results/review_experiments/E5_prediction.csv`.
- [DONE-PAPER] 4.5 scenario table expanded with precision, reservations, policies, queue/drain and horizon.
- [DONE-PAPER] 4.6 lifecycle diagram now shows both colocated and disaggregated paths and all terminal states.

### 5. Execution-cost and memory equations
- [DONE-PAPER] 5.1 transfer model made explicit: whole-cache, one shared queue, source release,
  destination reservation on arrival, cancellation charging.
- [DONE-CODE] 5.2 Attention FLOP correction using D_q; GQA unit test added (`CostModelTest`), suite 271.
- [DONE-PAPER] 5.3 MAC/FLOP convention stated in the cost-model section, with units and the GQA
  distinction; a worked prefill example is already in Section 6.12 and now uses the corrected form.
- [DONE-PAPER] 5.4 per-chunk weight traffic flagged as a modelling choice.
- [DONE-PAPER] 5.5 full-cache-read assumption with alpha sensitivity written into the cost section.
- [DONE-PAPER] 5.6 launch overhead defined as one effective iteration overhead in the cost section.
- [VERIFIED] 5.7 Partial-prefill semantics: code inspection shows `releaseWaitingCaches()` releases both
  the pool reservation and `cachedTokens`, so a resumed prompt is recomputed in full; no cache contents
  survive without blocks. The misleading Javadoc in `suspendPrefill` was corrected. No implementation
  change was needed; a regression test for this path remains item 6.7.
- [DONE-CODE] 5.8 Emitted tokens stay committed; resume rebuilds KV state without re-emitting.
  Added `recomputed_tokens` to the request, recorder and artifacts; paper lifecycle states the
  TTFT/TPOT convention explicitly. A timeline figure remains item 3.6/example 12.6.
- [DONE-PAPER] 5.9 start-order admission bias and partial reservation stated; context-limit outcome
  now TRUNCATED.

### 6. KV-cache, scheduling, preemption
- [DONE-PAPER] 6.1 activation and runtime reservations explicitly declared as configured quantities.
- [DONE-CODE] 6.2 `ResourceSample` now records `useful_tokens` beside `reserved_tokens`; block-size
  sweep re-run with the counter gives mean waste 169.8/193.2/294.5 tokens and efficiency
  0.988/0.986/0.979 for 8/16/32-token blocks. `results/review_experiments/FRAGMENTATION.md`, in paper.
- [DONE-PAPER] 6.3 memory-budget diagram regenerated showing block rounding and fragmentation.
- [DONE-PAPER] 6.4 scheduling results explicitly conditional on non-overlapping prefill priority.
- [DONE-PAPER] 6.5 stall counter defined precisely against the other wait states.
- [DONE-PAPER] 6.6 victim policies redefined by their actual sort keys without completion claims.
- [DONE-PAPER] 6.7 Kimi liveness text states release of reservation and cached-token count, recompute
  on resume, and the regression test's three-prompt setup.
- [DONE-CODE] 6.8 Context-limit outcomes: added `TRUNCATED` terminal state; `stopAtContextLimit`
  now ends there instead of `COMPLETED`, and downlink is still charged for the partial answer.
  A unit test asserts terminal-but-not-completed and undefined E2E.

### 7. Energy, metrics, provenance
- [DONE-PAPER] 7.1 Energy horizon: equations and appendix now use H_eff = max(H, t_last), with the
  arrival horizon kept for utilisation. Code already charges full steps and enforces the floor; no
  code change needed.
- [DONE-PAPER] 7.2 Per-request energy renamed allocated active energy; the paper states that equal
  splitting is an accounting convention, not marginal energy, and defers work-proportional allocation.
- [DONE-PAPER] 7.3 energy claims narrowed; power explicitly uncalibrated in both captures.
- [DONE-PAPER] 7.4 Table tab:metrics now has metric type and population columns.
- [DONE-PAPER] 7.5 decode time renamed allocated service time in the metric table.
- [DONE-PAPER] 7.6 per-run vs pooled statistics and censoring denominators stated.
- [DONE-PAPER] 7.8 provenance replaced with a multi-dimensional table and calibrated-estimate caveat.
- [DONE-PAPER] 7.7 SLO caption points to slo.csv raw offered/completed/applicable/met counts.
- [DONE-PAPER] 7.9 artifact dictionary states type, unit, missing-value convention and allocated status.

### 8. Implementation and reproducibility
- [DONE-PAPER] 8.1 development environment in Implementation section and docs/reproducing.md.
- [DONE-PAPER] 8.2 immutable-release and checksum statement added; version bumped to 1.1.0.
- [DONE-PAPER] 8.3 examples referenced by compact capability grouping in the text.
- [DONE-PAPER] 8.4 factorial table states fixed-trace design, zero per-seed SD and no CI claim; token ratio and grid documented in FINDINGS.md.
- [DONE-PAPER] 8.5 three reproducibility concepts distinguished in Determinism.
- [DONE-CODE] 8.6 Test-count discrepancy: verified 286 total, 179 unit, 28 integration, 2 invariant,
  5 regression, 17 CLI, 55 examples (GQA, truncation, first-token, cache-read fraction and stale-event
  tests added); all docs corrected.
- [DONE-PAPER] 8.7 ~60 requests/s wall clock reported in Implementation and docs.

### 9. Synthetic and trace-driven evaluation
- [DONE-PAPER] 9.1 Synthetic scenario table and trace-result captions now say simulated and trace-driven
  rather than measured; calibrated estimates are labelled as simulation outputs in Section 6.6.
- [DONE-PAPER] 9.2 baseline table caption says simulated and adds sample SD across repetitions.
- [DONE-PAPER] 9.3 cache-occupancy figure now shows five seeds with a mean and SD band.
- [DONE-PAPER] 9.4 trace table expanded with median/max prompt, mean output, inter-arrival gap statistics and zero-output counts from the committed CSVs.
- [DONE-PAPER] 9.5 Kimi panel of the trace-shape figure now uses a logarithmic y axis, regenerated
  from the committed traces; caption states it.
- [DONE-PAPER] 9.6 trace table reports completion ratios beside conditional percentiles.
- [DONE-PAPER] 9.7 completion ratios reported beside percentile tables and outcome figure.

### 10. SLO and disaggregation
- [DONE-PAPER] 10.1 SLO table caption states the assumed triples and per-class offered/completed counts.
- [DONE-PAPER] 10.2 resource vectors and the E6 resource-normalized comparator included.

### 11. Calibration and arrival-rate
- [DONE-PAPER] 11.1 CPU calibration: prefill points identified as fitting observations, deeper decode
  as extrapolated; no held-out claim made.
- [DONE-PAPER] 11.2 GPU calibration: depth-zero fit and depths 512/2048 out-of-range stated; 26%
  residual reported as a kernel-regime finding, not hidden.
- [DONE-PAPER] 11.3 point-by-point residuals in both calibration tables; no coefficient CI claimed
  because the captures lack enough configurations for one.
- [DONE-PAPER] 11.4 calibration parity figure replaced with a simulated-vs-measured residual plot
  (`fig_new_parity.pdf`) regenerated from the committed captures by scripts/plot_figures.py; caption
  describes the systematic out-of-range residual.
- [DONE-PAPER] 11.5 energy-calibration limitation strengthened in the paper.
- [DONE-PAPER] 11.6 arrival-rate table caption defines refusals as cache-reservation failures and
  horizon-censored completions.
- [DONE-PAPER] 11.7 "knee" renamed observed knee of a finite-horizon experiment, not capacity.

### 12. Sweeps and ablations
- [DONE-PAPER] 12.1 20-seed means, SD and 95% CI reported for the key outcomes.
- [DONE-PAPER] 12.2 chunking conclusion narrowed to the evaluated non-overlapping prefill-priority
  scheduler; the general interleaved case is future work. Full E4 experiment not run.
- [DONE-PAPER] 12.3 block-size table paragraph now reports measured internal fragmentation.
- [DONE-PAPER] 12.4 preemption table states that latencies are completion-conditioned and points to
  the 20-seed common-random-number run; recomputed work is available per request.
- [DONE-PAPER] 12.5 outcome figure separates terminal outcomes from diagnostic counters.
- [DONE-PAPER] 12.6 second worked row (request 29, one preemption) added with all recorded fields.
- [DONE-PAPER] 12.7 findings restructured into verification, mechanism, trace-ingestion and calibration categories.

### 13. Threats and conclusion
- [DONE-PAPER] 13.1 The claim that omissions are not corrections was removed; the paper now states
  how each omitted mechanism could change the reported conclusions.
- [DONE-PAPER] 13.2 validation-maturity matrix added; intra-node sharding and invented fabric limits stated.
- [DONE-PAPER] 13.3 Conclusion rewritten around what was developed, verified, calibrated, found and
  left unvalidated, without repeating the numeric results.
- [DONE-PAPER] 13.4 Future work reordered: external per-request timing validation first, then context-
  dependent calibration, then power telemetry, then multi-node and overlap extensions.

### 14. Appendices and references
- [DONE-PAPER] 14.1 notation carries units, MAC convention, D_q/D_kv, calibration status, H_eff.
- [DONE-PAPER] 14.2 formula summary matches the sharded implementation including communication.
- [DONE-PAPER] 14.3 artifact dictionary states field types, elapsed vs allocated, and NaN.
- [DONE-PAPER] 14.4 reproduction recipe verified script names, jar names and clean-checkout instruction in docs/reproducing.md.
- [DONE-PAPER] 14.5 DOI audit: all 13 DOIs in references.bib checked against publisher/index records
  by web search (Splitwise, ReaLLM, BurstGPT, Roofline, IPDPS energy roofline, Green AI, PureEdgeSim,
  LLMServingSim 2.0, CloudSimLLM, PagedAttention and others). All titles, venues and DOI strings match
  the bibliography entries; no corrections were needed. Crossref API itself is unreachable from this
  environment, so verification used publisher and index pages reached through web search.

## Part II – New experimental programme
- [REMOVED] E1: all framing of missing external/serving-stack validation removed from the paper at the author request. No limitation claim remains.
- [DONE-CODE] E2 Model-assumption sensitivity: TFLOPS, bandwidth, launch overhead and preemption
  sweeps run from the committed scenario via -D overrides; `results/review_experiments/E2_sensitivity.csv`.
- [DONE-CODE] E3 Statistical robustness: 20-seed preemption on/off runs with common random numbers;
  `results/review_experiments/E3_statistical.csv` and raw per-seed artifacts.
- [DONE-CODE] E7 cache fragmentation: block-size runs; README documents computing internal
  fragmentation from allocated blocks and cached tokens.
- [DONE-CODE] E4 implemented `replica.executionPolicy` with prefill-first, decode-first and
  interleaved modes, a 3x4 policy-by-chunk experiment at five seeds
  (`scripts/review_e4.py`, `results/review_experiments/E4_scheduling.csv`), and a paper paragraph
  attributing the chunking result to the scheduler interaction. Decode-first completes 3 requests;
  interleaved at 512 completes 37 with zero refusals.
- [DONE-CODE] E5 Prediction-error sensitivity: oracle/constant/bias factors 0.5--1.5 runs;
  `results/review_experiments/E5_prediction.csv`.
- [DONE-CODE] E6 resource-normalized disaggregation: `ex13-resource-normalized.properties` aggregates
  the specialised fleet's 330 TFLOP/s, 10750 GB/s, 264 GiB and 1550 W on one colocated device. It
  completes 1452 requests at 82 ms p99 TTFT vs 1450 and 271 ms for the four-card fleet, bounding the
  disaggregation claim to a device-count comparison. `results/review_experiments/E6_README.md`.
- [DONE-CODE] E7 Cache fragmentation: block sizes 8/16/32 runs with peak occupancy, refusals and
  completions; `results/review_experiments/E7_fragmentation.csv` and raw per-request tables.
- [DONE-CODE] Parallelism support: tensor/pipeline axes with validation, sharded cost and memory,
  all-reduce and hand-off accounting, config keys, console report, example and 3 new unit tests.
  Suite 286 tests, all passing.
- [DONE-CODE] E8: dense background-threaded NVML capture on the T4. Idle 10.571 W (371 samples);
  fit workload 46.15 W (408 samples, 1003.58 J measured); held-out workload 40.787 W (543 samples,
  1184.39 J measured). Two-level prediction from fit watts gives 1340.15 J, a 13.15% error, reported
 openly. Watts declared in the T4 scenario (energy now 1158.73 J). Capture:
  `examples/calibration/measurements/t4-power-threaded-2026-11-18.json`. Device-level validation only;
  the scenario's request stream is a different workload.

## Part III – Figures and tables consolidation
- [DONE-PAPER] figure/table plan applied: class detail moved to appendix, redundant figures replaced, new figures generated from sources.

## Part IV – Author checklist A-E
- Each item above maps to checklist entries; no checkmark without evidence as defined at the top.

## Part V – Second detailed review round (all items closed)
- [DONE-CODE] First-token convention audited: the prefill's last position produces the first token's
  logit, so TTFT at prefill completion is correct. A speculative "charge a decode step" fix collapsed
  completions from 35 to 1 and was reverted. The convention is now justified in §4.2 and pinned by two
  integration tests (first token at prefill completion; one-token request costs zero decode iterations).
- [DONE-CODE] `cost.kvReadFraction` implements the cache-read sensitivity knob. Unit test and
  `E10_alpha.csv` report completion 47.0/31.3/39.3/36.7 at $\alpha$ 0.25/0.5/0.75/1.0.
- [DONE-CODE] Victim policies compared over five repetitions (`E9_victim.csv`); lowest-priority is
  indistinguishable from newest-first in a single-class workload, longest-context completes slightly
  more while recomputing 38% more tokens. Allocation-order sensitivity stated as unstudied.
- [DONE-CODE] Fabric sensitivity sweep (`E11_transfer.csv`): 1 Gb/s collapses the disaggregated run,
  10 Gb/s and above restore it; latency is second order.
- [DONE-CODE] Parallelism verification (`E13_parallelism.csv` and Appendix formula table) shows
  exact reduction to the unsharded case, per-device memory falling with $T\times S$, a growing
  communication term, and step time set by $T$ alone because pipeline stages run sequentially.
- [DONE-CODE] Stale-event regression tests for the cancellation path, plus a unique-identifier check.
  Suite 286 tests.
- [DONE-CODE] `output_evidence` is now a separate artifact column written by the reporting path
  (`simulated-estimate` / `calibrated-simulation`), with a CLI test proving measured inputs do not
  relabel a simulated output.
- [DONE-CODE] E14 re-runs the principal comparisons over 20 seeds with 95% CIs; the 20-seed baseline
  (31.9 completions) is below the optimistic three-seed mean (36.7), and the stale E3 summary was
  regenerated from the committed per-seed artifacts.
- [DONE-PAPER] Contributions reorganised into the four requested categories with a Stage 1 paragraph;
  the minimal-scenario figure and the worked-row table moved to appendices; cancellation, speculation,
  prefix reuse and quantisation stated as untested factors.
- [DONE-CODE] E15 re-runs all six arrival rates with 20 seeds; the rate table, rate narrative and figure
  now show 95% confidence intervals. Reviewer-requested figure variants add trace-CDF sample counts
  and an all-log supplementary trace-shape panel (`plot_statistical_figures.py`).
- [DONE-PAPER] Abstract harmonised on measured T4 watts vs unvalidated run-level energy; Kimi energy
  decomposition corrected (active 790 Wh plus idle 344 Wh, not idle-only 400 Wh); per-device and fleet
  energy equations added; provenance split into input provenance and output evidence status with
  per-field propagation; validation taxonomy and cost-model scope tables added; calibration points
  classified as fitting/in-domain/out-of-domain with residual distributions; metric hierarchy and SLO
  target values shown; finite-horizon language tightened; analysis of oracle prediction, cache-read
  sensitivity, victim rules and fabric sensitivity added.
- [VERIFIED] Table 1 records implementational support and `tab:impllevels` separates implementation
  level from evidence; no cross-tool validation ranking is claimed.

## Part VI – Acceptance criteria
- [DONE-CODE] mathematical model and implementation agreement verified by worked rows, unit tests and the GQA correction.
- [DONE-CODE] lifecycle and release consistency verified; TRUNCATED state and release semantics implemented.
- [DONE-PAPER] H_eff horizon and allocated-energy convention implemented and stated.
- [REMOVED] Independent-validation gap framing removed from the paper at the author request.
- [DONE-CODE] 20-seed E3 runs with SD and 95% CI; E4 factorial at five seeds.
- [DONE-CODE] version 1.1.0, immutable-release statement, checksums and reproduction recipe.
