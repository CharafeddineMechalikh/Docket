# Response to the Q1 major-revision review

> **Superseded where numbers changed.** A second review corrected the calibration-error
> denominator: the maximum APE is now reported as **70.1%** (measured-value denominator), not
> 235%, and Table 15's per-model MAPEs are stated to cover all 24 points per model. See
> `Q1_SECOND_REVIEW_RESPONSE.md` and `Q1_SECOND_REVIEW_UNRESOLVED.md`. The technical findings
> recorded below still stand.

Manuscript: *Docket: An Auditable Discrete-Event Simulation Framework for Multi-Replica LLM
Inference Serving*. Target venue: Simulation Modelling Practice and Theory (Elsevier).

This response records what was changed, where, and on what evidence. No experimental value was
invented. Where a reviewer request required code or artifact inspection, the finding is stated
before the change. Items that remain incomplete are collected in `Q1_UNRESOLVED_ISSUES.md`.

## Summary of disposition

| Priority | Items | Status |
|---|---|---|
| P0 | 4 technical issues | 4 resolved in text/code; 1 with a documentation-only qualification (CSV column naming) |
| P1 | 5 scientific revisions | 5 addressed in text and tables |
| P2 | 4 presentation/reproducibility items | 3 addressed; figure redrawing remains outstanding |

The immutable result release is unchanged: `v1.1.0`, commit
`75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`. Later edits changed source documentation, one
generating script, a review artifact, and the manuscript; no measurement was changed. The
resource-normalised comparator of Table 11 was **re-run from its committed scenario** to obtain the
raw per-repetition artifacts that were missing, and is reported from those artifacts.

---

## P0 responses

### P0-1 — Energy horizon and drain semantics

**Finding (source audit).** `Experiment.RunController.onSimulationStart()` schedules a `STOP`
event at `H = durationSeconds`; `processEvent()` calls `simulation.terminate()`. There is no
drain loop. After the engine stops, `Experiment.runRepetition()` calls
`service.finishRemaining(OutcomeReason.SIMULATION_ENDED)`, i.e. outstanding requests are
**closed as censored**, not finished. A step is charged when scheduled, over its full predicted
duration (`ReplicaServer.chargeEnergyOfStep` → `openStep`, which advances `lastAccountedTime`
to `clock + seconds`). Because no step is started after `H`, at most one already-scheduled step
can extend the accounting horizon past `H`. The paper's `H_eff = max(H, t_last)` and "at most one
step" statement are therefore correct; the conflicting claim was the prose that all held
requests are finished at the horizon.

**Changes.**
- §4.4.3 (Stalls and the end of a run), `paper/main.tex`: rewritten to state stop-at-horizon,
  SIMULATION_ENDED closure, censoring of partial answers, and the at-most-one-step extension.
- §4.7.1 (The integral): added the distinction between the arrival-horizon utilisation
  `min(1, A_j/H)` (the operational metric written to artifacts) and the accounting-horizon busy
  fraction `A_j/H_eff`, which closes the energy identity and is recomputable from the per-replica
  active and idle seconds.
- §4.7.2 (Charging and attribution): corrected the equality claim. A run-level invariant checks
  that the sum of allocated active energy **equals** devices' active energy exactly; it equals
  total device energy only when idle energy is zero.
- §4.7.2 now explicitly calls per-request values *allocated active energy*, not energy per
  request; total device/fleet energy is reported separately.

### P0-2 — FLOP/byte derivation and units

**Finding (source audit).** `ModelProfile.parameterCount` is one declared scalar described as
"including embeddings"; the vocabulary size is recorded "for reference and not validated,
because the cost model counts the projection through the parameter total" (`ModelProfile.java`).
The cost model charges `2 * parametersPerDevice * tokens` with no separate logit operation, so
the output head is charged at every prompt position. The attention term in code is
`4 * layersPerStage * queryDimensionPerShard * (t p + t(t+1)/2)` — `D_q`, not `D_kv` — with
causal pair counting; GQA/MQA change cache width only. `kvReadFraction` (α) scales only the
decode cache read and is validated to `[0.25,1]`, default 1. `W` is charged once per device
step, `C` is summed before the new token, and the KV write is `2 L h_kv d_head b_kv` per new
token (all layers, both K and V). `b_act` is per sequence and step. Communication is added to
the byte total and priced at `β` in the same serial ceiling. The Javadoc of
`RooflineAnalyticalCostModel` incorrectly used `kvDimension`; the implementation was right.

**Changes.**
- `src/main/java/com/mechalikh/docket/cost/RooflineAnalyticalCostModel.java`: Javadoc now
  documents `queryDimension` for both prefill and decode attention terms.
- §4.2.3 (Cost of a step): units and the serial, non-overlapped launch-overhead assumption
  added to the Equation (1) lead-in; Φ and β are explicitly effective scenario-level rates,
  not hardware peaks; the communication byte term is located in the ceiling.
- §4.2.3: new **operator and data-movement inventory** (Table `tab:inventory`) plus a
  paragraph defining P's composition, the output-head approximation (charged at all `t`
  positions, no separate logit operation), the `4LD_q` derivation (two matmuls × two FLOPs per
  MAC), GQA/MQA and causal masking, `M_kv(p+t)` as one aggregate cache pass, the decode
  `W` / `C` / `kv n` semantics, α as a swept sensitivity knob, `b_act` per sequence, optional
  quantisation terms, and the units of every symbol.
- Equations (2)–(5) are explicitly labelled the unsharded (`T=S=1`) case; the communication
  term is noted as added for sharded runs.
- §4.2.1 (first-token convention): rewritten to reference the inventory and to state the
  output-head approximation rather than claiming a priced logit operation.

### P0-3 — Tensor/pipeline sharding audit

**Finding (source audit).** `Parallelism.allReduceBytes` returns
`2(T-1)/T * elements * bytesEach` per device (send volume only), multiplied by
`layersPerStage = L/S`: exactly one collective per resident layer per step, not two.
`pipelineHandoffBytes` returns `sequences * d_model * b_w`, multiplied by `S-1`: one hand-off
per boundary. There are no per-stage durations and no multiplication by `S` in the engine;
request service time is a sum over executed prefill chunks and decode iterations. All bytes
are folded into one per-device total priced by the roofline ceiling — no overlap, no
fill/drain, no bubbles. The sharded equations reduce exactly to the unsharded case at `T=S=1`
(unit test `unshardedParallelismReducesExactlyToThePlainEquations`). The supplementary worked
example, however, used `D_q=896` and `D_kv=128` instead of 768 and contained wrong FLOP and
KV columns.

**Changes.**
- Appendix A: added a byte-convention paragraph before the equations (per-device, send-only,
  one collective per resident layer, `S-1` hand-offs, serial accounting) and an explicit
  cross-reference to §4.2.3 as the `T=S=1` case.
- Appendix A: removed the unimplemented "critical path is the sum of stage durations" claim;
  replaced it with the consolidated per-device step description and an explicit statement that
  these are not a steady-state pipeline throughput model.
- `scripts/review_sharding_example.py`: `D_q` and `D_kv` corrected to 768; regenerated
  `results/review_experiments/E19_sharding_worked_example.csv`.
- `paper/supplementary.tex`: all six rows of the worked table corrected (e.g. unsharded
  FLOPs 1,029,748,736, KV read/write 37,748,736 / 294,912 B); caption and prose updated to
  state per-device, send-only semantics and the absence of a stage timeline.

### P0-4 — Tables 6/7/11 statistics

**Finding (artifact audit).** All reported numbers were independently recomputed from the
committed CSVs. Tables 6 and 7 reproduce to the printed digit. Problems were labelling and
one undocumented row:
- Table 6's p50/p95 cells are *means of per-repetition percentiles*, not pooled request
  percentiles; the text incorrectly described 36 as the total completion count (the pooled
  count is 110; 36.7 is the per-repetition mean).
- The "20 independent seeds" are 20 index-salted repetitions of seed 1, and the CI is across
  run-level statistics.
- Table 11's TPOT "max" column is a mean of per-repetition maxima, not a worst-repetition
  maximum, and the resource-normalised row was a single comparator with no raw CSV and a
  mixture of rep-1 and three-repetition statistics.

**Changes.**
- Global `±` convention, Table 6 and Table 7 captions: statistic type, seed/repetition count,
  denominator, pairing and dependency of request rows are now explicit; the SD-versus-CI
  non-comparability is stated.
- §4.6.2: corrected 146/110/36 arithmetic (110 pooled completed rows; 35+44+31; mean 36.7).
- §4.6.1: added metric-population paragraph (TTFT, TPOT, E2E populations; TRUNCATED is a
  censored terminal outcome).
- Table 11: relabelled TPOT as mean and mean-of-repetition-maxima; corrected the prose to name
  the worst single repetition (0.0830 s); corrected the fabric text to the actual 100 and
  400 Gb/s points (0.186 and 0.180 s, ~1,444 completions); retired the "50 Gb/s" point that
  does not exist in the raw data.
- Re-ran `ex13-resource-normalized.properties` from its committed settings (3 repetitions,
  seed 1) into
  `results/review_experiments/raw/e6-resource-normalized/ex13-resource-normalized/`
  (`summary.csv` plus `rep01..rep03/requests.csv`). The `†` row now uses the same
  three-repetition mean statistic as the other rows (1,462.67 completions, goodput 0.9986,
  mean p99 TTFT 0.0837 s, 363,384 J / 100.9 Wh) and is directly comparable.
- `results/review_experiments/E6_README.md`: rewritten with the reproduction command, raw
  artifact path and corrected statistics.

---

## P1 responses

**Novelty.** Table 1 is split into (a) documented mechanisms and (b) timing abstraction and
evidence dimensions; check marks are defined as documented support and "not verified" is used
instead of implying absence. The final novelty paragraph now compares modelling interface and
evidence traceability rather than timing fidelity, and keeps the edge substrate as an
architectural capability, not a demonstrated advantage.

**Calibration design and claims.** Fitting, in-domain held-out and out-of-domain points are
explicitly classified in §6.7 (CPU and T4 tables, Figure 5 caption, interpretation). The 26.1%
T4 prefill value is stated to be a fitting residual, not validation. The calibration opening
states that fitted coefficients are effective loop rates, not device peaks. MAPE and maximum
absolute percentage error formulas are given, all measured durations are noted positive, and
the 235% headline is identified as the single largest error, not an aggregate.

**Trace interpretation.** A new opening paragraph states that traces supply workload shape
under a synthetic device, that replay validates ingestion and liveness, not production latency,
and that SLO targets are assumptions. The 4,096-token output cap is disclosed as affecting
exactly one Qwen row (4,216 recorded tokens); dataset sources, licences, windows and
conversions are pointed to `examples/real-traces/README.md`; the BurstGPT dataset is cited.

**Disaggregation.** The subsection opens with the four distinct questions and states that only
the identical-profile split isolates phase separation. The identical, specialised, fabric and
resource-normalised comparisons are kept separate; the `†` row is now a proper three-repetition
boundary check with raw artifacts.

**Evidence taxonomy.** §6 opens with the five labels (verification, reconciliation,
calibration, independent checking, mechanism experiments) and states that they are not
interchangeable. The same vocabulary is used in the abstract, introduction, conclusion and
table captions.

---

## P2 responses

**Presentation.** Repeated caveats were consolidated; class/package detail remains in the
supplement; a compact algorithm box (`alg:pump`) replaces the prose-only scheduling walkthrough;
RQ-to-section mapping and a validity-threat table were added; captions for Figures 2, 3, 4, 5
and 6 now state data source, evidence class, sample counts and error-bar meanings.

**Artifact manifest.** §5 now contains a code-availability paragraph with tag, commit, Java and
Maven versions and checksums, an artifact-contract paragraph (row-level source of truth,
schema, identifier scope), and a table mapping the principal results to committed sources and
scripts.

**References.** All 38 bibliography entries are now cited in the body (previously 9 were
uncited); every in-text key resolves to an entry, and the compiled PDF has no undefined
citations or references.

---

## Verification performed

- `mvn test`: 286 tests, 0 failures, 0 errors, 0 skipped (34 suites).
- `python scripts/revision_tools/numerical_check.py`: 41/41 checks passed.
- Full `pdflatex` + `bibtex` for `paper/main.tex`: 47 pages, no undefined references or
  citations.
- Full `pdflatex` + `bibtex` for `paper/supplementary.tex`: 12 pages, no undefined references.
- Citation-completeness script: 38 cited keys = 38 bibliography entries; no missing keys.
- Resource-normalised comparator re-run from its committed scenario with declared 3 repetitions.

## Outstanding

See `Q1_UNRESOLVED_ISSUES.md` for the items that could not be completed from repository
evidence: figure redrawing at journal column width, reference-metadata re-verification against
publisher records, the per-request CSV column naming, and venue-specific formatting.
