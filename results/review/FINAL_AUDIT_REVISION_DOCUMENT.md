# Second-generation revision document — final pre-submission audit

Manuscript: *Docket: An Auditable Discrete-Event Simulation Framework for Multi-Replica LLM
Inference Serving*. Reviewed PDF: 48 pages; current compiled PDF: **49 pages** (one analytical
sensitivity table added). Immutable result release: `v1.1.0` /
`75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.

This document replaces the earlier revision reports as the working guide. It does not repeat
resolved issues as open items, verifies the ten original corrections against the current
manuscript, records newly found problems, and gives the implementation agent a final acceptance
checklist.

---

## 1. Disposition

The reviewer's recommendation is now "suitable for a final pre-submission revision, subject to
remaining technical checks". The work below is deliberately narrow: no modelling framework was
reopened and no experimental result was changed. One analytical illustration was added from the
committed equations; all other edits are clarification, labelling or documentation.

| Area | Status |
|---|---|
| Ten original major issues | 10 verified against manuscript/artifacts |
| High-priority remaining items | numerical prefill illustration, sharding verification and figure redrawing all addressed |
| Medium remaining items | statistical labelling, Table 1 density and overfull tables addressed |
| Low remaining item | reference [14] verified as correct canonical title |
| External comparator | Kaggle continuous-batching benchmark code written; **not yet run** |
| Still author-supplied | institutional affiliation and Elsevier formatting |

---

## 2. Verification of the ten original corrections

Each row records where the correction now appears and the source that was checked. "Verified"
means the manuscript wording and the underlying artifact/code agree.

| # | Issue | Verification source | Where fixed | Status |
|---|---|---|---|---|
| 1 | Prefill KV traffic assumption | `RooflineAnalyticalCostModel.prefillBytes` (single `kv(p+t)` term; α only in decode) | Background p.3; Table 4; §4.2.3 | Verified: labelled one-pass/strong-reuse lower bound |
| 2 | 235% vs 70.1% | `E18_profile_comparison.csv`: measured 0.180625622 s, predicted 0.053986588 s → APE 70.111%, alternative ratio 234.6% | Abstract; §6.7; threats; conclusion | Verified: 70.1% everywhere with measured denominator |
| 3 | Activation traffic notation | `prefillBytes` adds term once; `decodeBytes` multiplies by `sequences()`; term is 0 in all scenarios | Table 4; §4.2.3; §4.7 | Verified: `b_act` vs `n b_act`; reservation `a` separated |
| 4 | FLOP accounting | `prefillFlops` charges `2·parametersPerDevice·tokens`; P is one declared scalar | Background; Table 3; §4.2.3 | Verified: declared uniform parameter-pass proxy |
| 5 | Request 13 timestamps | `baseline-dispersion/loaded/.../rep01/requests.csv`, `request_id=13`: arrival 5.272751859, prefill start **5.282583538**, first token 5.393564561, last token 7.130791158 | §6.14 | Verified: 5.282584 s; queueing 0.009832 s reconciles |
| 6 | Request 29 timestamps | same CSV, `request_id=29`: arrival 10.644290692; TTFT 0.277652302; TPOT 0.042453273 | §6.14 | Verified: arrival 10.644291 s used consistently; TPOT 0.042453 |
| 7 | Statistical reporting | `E14`, `E16`, `E18` CSVs; repetition-level aggregation scripts | §6 opening; Tables 6,7,11 captions | Verified: N, estimand, CI/SD type, pairing, population stated |
| 8 | Disaggregation estimands | Example 13 summaries; E6 raw comparator (3 reps) | §6.6 lead; Table 11 | Verified: 3 estimands; control relabelled "Aggregate-capacity control" |
| 9 | Table 1 | cited publications; no pinned repo commits | Table 1 two panels + dated evidence protocol | Verified: stale "last five columns" paragraph removed |
| 10 | Sharding assumptions | `Parallelism.validate`, `parametersPerDevice`, `allReduceBytes`, `pipelineHandoffBytes`, `communicationBytes` | Appendix A; supplement | Verified: divisibility and per-device send-byte convention stated |

### Supporting recomputations performed in this round

- MAPE reconciliation: pooled 60 held-out points = 14.4387% (roofline) / 37.8725% (profile);
  per-model MAPE over **all 24 points** = 15.7 / 11.6 / 12.6% (Table 15); over the 20 held-out
  points = 16.8 / 12.6 / 14.0%. These are different partitions, now named in §6.7.
- Worked chunks independently reproduced: `t=512,p=0` → 72.3885 ms; `t=269,p=512` → 38.5925 ms,
  matching the manuscript's 0.072389 s and 0.038592 s. No arithmetic defect was present.
- Sharding equations independently checked term by term against the code (below).

---

## 3. Sharding equation crosswalk (independent verification)

All expressions are **per device**; the aggregate is `T×S` times the per-device work before
communication, and fabric bytes are `T` times the per-rank send volume.

| Appendix term | Code expression (`Parallelism` / `RooflineAnalyticalCostModel`) | Match |
|---|---|---|
| `Pφ/(TS)` | `activeParameters()/deviceCount()`, `deviceCount()=T*S` | Yes |
| `L/S` | `layersPerStage() = layers/pipelineStages` | Yes |
| `D_q/T` | `queryDimensionPerShard() = queryDimension()/tensorSize` | Yes |
| `D_kv/(TS)` cache | `kvBytesPerToken()/deviceCount()` | Yes |
| `2(T−1)/T · x d_model b_w · L/S` | `allReduceBytes(d_model*x, b_w)` × `layersPerStage`; `allReduceBytes = 2(T−1)/T · elements · bytesEach`, T=1 → 0 | Yes |
| `(S−1) · x d_model b_w` | `pipelineHandoffBytes(x, model) = x·d_model·b_w`, × `max(0,S−1)`, S=1 → 0 | Yes |
| `max(F/Φ,B/β)+δ` | `max(flops/flopsPerSecond, bytes/bandwidth) + kernelLaunchOverhead` | Yes |
| Divisibility | `d_model%T=0`, `L%S=0`, `h_kv%T=0`; rejects, does not round | Yes |
| T=S=1 reduction | unit test `unshardedParallelismReducesExactlyToThePlainEquations` | Yes |

No parameter-partition or byte-multiplier discrepancy was found. One source comment still referred
to a non-existent "traffic multiplier"; it was corrected to state that the unfused count is charged.

---

## 4. Changes made in this final round

1. **§4.2.3, new Table `tab:prefill-traffic`**: analytical three-rule sensitivity illustration for
   chunk sizes 128/512/2048 with `p=512`. Rule A (implemented one-pass) 20.5 / 73.8 / 303.2 ms;
   rule B (quarter of query reads) 33.9 / 94.0 / 610.4 ms; rule C (all query reads) 75.3 / 314.7 /
   2376.9 ms. Spread 3.7×→7.8×. Explicitly labelled as an evaluation of the equations, not new
   measurements, with no Section 6 result depending on it. This answers the reviewer's high-priority
   request without changing the model or requiring reruns.
2. **Statistical captions**: Table 6 now states that the three repetitions are independent generated
   Poisson arrival streams; the liveness and SLO tables state that their cells are single fixed-arrival
   replays with no uncertainty interval.
3. **`RooflineAnalyticalCostModel.java`**: corrected the stale "traffic multiplier" comment.
4. **Reference [14] verification**: the canonical USENIX ATC '25 title is *"KVCache Cache in the
   Wild: Characterizing and Optimizing KVCache Cache at a Large Cloud Provider"* (verified against
   the USENIX proceedings page and the author's institutional page). The apparent duplication is the
   published title, **not a bibliography error**; no change was made.

Verification after these edits: `main.pdf` 49 pages, clean LaTeX log; 43/43 numerical checks;
286/286 Java tests remain valid (no Java behaviour changed).

---

## 5. Newly identified problems

These were not in the previous review; they are recorded so they are not silently lost.

1. **`numerical_check.py` is token-fragile.** It asserts exact phrases in `main.tex`; the 235%→70.1%
   and Table-1 relabelling each broke two checks until the tokens were updated. It is a useful guard,
   but a phrase edit can produce a false failure. Action: keep it, but treat failures as "verify the
   phrase changed intentionally", not as a scientific regression.
2. **Wide tables still overrun the text block — fixed.** The trace table was reset to `\scriptsize`
   with shorter headers and 2 pt column separation, and Table 11's deployment column is now a
   wrapping `p{3.6cm}` column. The ~121 pt and ~45 pt overfull boxes are gone; only sub-17 pt
   paragraph overruns remain.
3. **The new sensitivity table is analytical, not experimental.** If an editor reads it as a measured
   comparison, the bounded-claims narrative is undermined. Its caption and lead-in state this twice;
   preserve that wording in any later edit.
4. **Figure 4 contained stale numbers.** `plot_figure_groups.py` hardcoded 0.082 s / 0.661 s for the
   artificial control, which contradicted corrected Table 11 (0.0837 s / 0.35 s). The script now reads
   all four rows from the committed `summary.csv` files; this was a genuine data-provenance defect.
5. **Figure 8's offered denominator was wrong in the prose.** The 20 paired repetitions have 58.95
   offered, not the 68.3 of the three-repetition baseline; the prose now says so explicitly.

---

## 6. Remaining issues and exact actions

### High — figure artwork — done
Figures 4, 6, 7 and 8 were regenerated from the committed data:
- `scripts/revision_tools/plot_figure_groups.py:disaggregation()` now reads the four deployment
  summaries from committed `summary.csv` files (fixing stale hardcoded values), plots the control
  with distinct diamond markers, annotates completion counts, and uses 10 pt fonts.
- `scripts/revision_tools/rebuild_system_figure.py` now uses a 6.6×10.6 in canvas, 10 pt fonts,
  N in each panel title, CI/SD legend wording and numeric annotations.
- `scripts/revision_tools/rebuild_chunk_figure.py` now uses an 11.5×3.4 in canvas, 10 pt fonts,
  N per panel and unobstructed legends.
- `scripts/plot_review_figures.py:outcome_breakdown()` now labels bars with counts and the offered
  denominator, and states 20 paired repetitions.
All four PDFs and PNGs were visually inspected at final size.

### Medium — Table 1 density — done
Panel (b) now has four short columns; the validation-evidence descriptions moved to a dedicated
table in the supplementary "Comparison dimensions beyond feature presence" section.

### Medium — venue formatting and affiliation — author action
No affiliation, postal address or Elsevier style exists in the repository. These must be supplied
by the author; they were deliberately not fabricated.

### Low — no production serving-engine comparison — code provided, not run
The vLLM variant (`kaggle_continuous_batching.py`) failed on a Kaggle Python 3.13 image with
`TypeError: Config() got an unexpected keyword argument 'deprecated'` from vLLM's import-time
`env_override` patching an older torch. It is deprecated. The working replacement is
`kaggle_dynamic_batching.py`: a self-contained dynamic continuous-batching loop in pure
torch + transformers with manually padded per-request KV caches, which needs no fragile install.
It was smoke-tested locally on CPU with a tiny random model (three unequal prompts, three decode
steps, correct token counts and KV lengths, CSVs written). `compare_to_docket.py` accepts its
`dynamic_requests.csv` unchanged. **No result has been generated or claimed.** The comparator is a
reference loop, not vLLM/SGLang, and the README states that Docket's coefficients were fitted to a
static-batch Transformers loop, so differences conflate batching policy with the cost model.

### Replacement text still needed (figure captions)
Use these when regenerating the figures:

> Fig. 6 caption: "System response under synthetic load. (a) Cache-block occupancy over five
> repetitions, mean and one SD (descriptive). (b) Success ratio and p99 TTFT over twenty
> index-salted repetitions; points are run means, bars are 95% CI. (c) Effective batch size and
> goodput over three repetitions; the dotted line is the cache-imposed limit. N is stated per panel."

> Fig. 8 caption: "Completed against not-completed requests at the arrival horizon, mean over 20
> paired repetitions with common random numbers. Bars are labelled with counts; the offered mean is
> 58.95 (the 68.3 of the three-repetition baseline is a different experiment). Reservation failures
> and preemptions are diagnostic events, not components of this split."

---

## 7. Final acceptance checklist for the implementation agent

- [ ] Ten original issues verified against the current manuscript (Section 2 table); none reopened.
- [ ] APE denominator is 70.1% in abstract, §6.7, threats and conclusion; 235% appears only as an
      explicitly explained alternative ratio.
- [ ] Pooled 14.4% MAPE and Table 15 per-model MAPEs are named as different partitions.
- [ ] Worked requests 13 and 29 match the committed CSV rows to the displayed precision.
- [ ] Prefill traffic is labelled one-pass/strong-reuse; the analytical sensitivity table is
      labelled as non-experimental.
- [ ] `b_act` is one per prefill step and `n b_act` per decode step; reservation `a` is never called traffic.
- [ ] `2Pφt` is called a uniform parameter-pass proxy wherever it is introduced.
- [ ] Sharding crosswalk matches code; T=S=1 reduction test present; divisibility conditions stated.
- [ ] Every table caption states N, horizon, statistic, denominator, pairing and metric population;
      fixed-trace replays are not called independent workload samples.
- [ ] Disaggregation control is labelled "Aggregate-capacity control" and called non-realizable.
- [ ] Table 1 has two panels, a dated evidence protocol, and no stale "last five columns" claim.
- [ ] Reference [14] retained as the canonical USENIX title (verified, not an error).
- [x] Figures 4, 6, 7 and 8 regenerated with larger fonts, N labels and numeric annotations.
- [x] Wide tables reset so the large overfull boxes are gone (remaining paragraph overruns < 17 pt).
- [x] `mvn test` 286/286; `numerical_check.py` 43/43; both PDFs rebuild with no undefined refs.
- [x] Kaggle continuous-batching comparator code written and smoke-tested; results explicitly pending.
- [ ] If the Kaggle comparator is run: commit `kaggle_out/`, run `compare_to_docket.py`, and update the
      manuscript only after the comparison exists.
- [ ] Affiliation, venue formatting and the immutable release/commit are added at submission.
- [x] No new experiment added solely to lengthen the paper.
