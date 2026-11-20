# Response to the second Q1 major-revision review

Manuscript: *Docket: An Auditable Discrete-Event Simulation Framework for Multi-Replica LLM
Inference Serving* (47-page PDF reviewed; revised PDF now 48 pages).

This response addresses the ten submission-blocking items M1--M10 and the page-level map. Every
number below was recomputed from the committed artifacts; nothing was fabricated. The immutable
result release remains `v1.1.0` / `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`. Items not completed
are listed in `Q1_SECOND_REVIEW_UNRESOLVED.md`.

## Source-of-truth checks performed

- `results/review_experiments/raw/baseline-dispersion/loaded/.../rep01/requests.csv`, rows with
  `request_id` 13 and 29 (full-precision timestamps copied).
- `results/review_experiments/E18_profile_comparison.csv` (72 rows, 60 with `held_out=True`),
  recomputed per-model and pooled MAPE and maximum APE.
- `examples/calibration/measurements/t4-multi-model-residuals-2026-11-19.csv` (24 rows/model),
  confirming that Table 15's MAPE/median/max are computed over all 24 points per model.
- `src/main/java/com/mechalikh/docket/domain/Parallelism.java` and `ModelProfile.java` for the
  divisibility conditions, and `RooflineAnalyticalCostModel.java` for the byte paths.

---

## M1 -- Prefill KV traffic under-specified

**Finding.** The code charges one aggregate `kv(p+t)` pass per prefill chunk; `kvReadFraction`
is applied only in decode (`CostModelTest` pins that prefill is not scaled by α). The FLOP term
counts `t·p + t(t+1)/2` query--key pairs, so the byte term implies strong reuse of each prior
K/V element across the queries of a chunk.

**Action taken (option A).** Kept the formula and labelled it explicitly as a **one-pass /
strong-reuse approximation and a lower bound on off-chip KV traffic** in §2 (background), the
operator inventory (Table 4), and the equation discussion in §4.2.3. The text now states that
actual traffic depends on tiling, on-chip reuse and the attention kernel, that no separate
`α_pre` knob exists in the implementation (so the assumption is declared, not fitted), and that
the chunk-size sweep is the available sensitivity evidence. No equation was changed, so no
experiment was rerun and no reported number was altered.

## M2 -- Calibration error denominator inconsistent

**Finding, from `E18_profile_comparison.csv`.** Worst point: `qwen3b`, decode, batch 8, context
2048; measured 0.180625622 s, predicted 0.053986588 s. APE with measured denominator =
**70.111%** (Table 15's max). With the prediction as denominator the ratio is **234.6%** -- the
source of the old "235%".

Pooled MAPE over the 60 held-out points is **14.4387%** (roofline) and **37.87%** (profile),
matching the earlier 14.4%/37.9% text. Table 15's per-model MAPEs (15.7/11.6/12.6%) are over
**all 24 points** per model, not the 20 held-out points (which would be 16.8/12.6/14.0%). These
are different partitions.

**Changes.** Abstract, §6.7 cross-model grid, threats and conclusion now report 70.1% as the
maximum APE with the measured-value denominator; the 235% ratio is retained only as an explicit
explanatory comparison with the prediction in the denominator. A paragraph defines APE, states
that all measured durations are positive, and names the two partitions so the 14.4% and Table 15
figures are reconciled. `numerical_check.py` was updated to require the new wording.

## M3 -- Activation traffic notation conflict

**Finding.** Code: `prefillBytes` adds the per-sequence activation-traffic term **once**;
`decodeBytes` adds it `n` times. My previous Table 4 incorrectly showed `b_act·x` for prefill.

**Change.** Table 4 now shows `b_act` for one prefill step and `n b_act` for a decode step, in a
dedicated device-memory column; the FLOP column's `x` is explicitly limited to `t` (prefill) and
`n` (decode). The text repeats that the term is zero in every reported scenario, so the
correction is non-numerical.

## M4 -- Parameter-FLOP proxy

**Finding.** P is one declared scalar (embeddings and tied head included); there is no logit
operation. The text already disclosed the output-head overcharge, but called the arithmetic
"standard dense accounting".

**Changes.** The background paragraph and the cost-model scope table now call `2Pφt` a declared
**uniform parameter-pass proxy**, not an operator-level instruction count; the scope table's
limitation column states that embeddings and the tied output head are charged at every position
and that no operator-level split exists. No implementation change, so no recalibration needed.

## M5 -- Worked-example timestamps

**Finding.** The committed row for request 13 has `prefill_start_time_s = 5.282583538`; the
manuscript printed 5.286584 s. Request 29 has a single arrival `10.644290692` s, rounded
inconsistently as 10.644290 and 10.644291.

**Changes.** Request 13 now uses 5.282584 s (arrival 5.272752, first token 5.393565, last token
7.130791), so queueing 0.009832 s = 5.282584 − 5.272752 and TTFT 0.120813 s = queueing +
prefill 0.110981 s. Request 29 uses 10.644291 s throughout and its TPOT is corrected from
0.042452 to 0.042453 s ((22.469233 − 10.921943)/272). A sentence states that timestamps come
directly from the committed row and that the identities hold to the displayed precision.

## M6 -- Statistical estimands and designs

The previous round already made N, statistic type, horizon, denominators and paired/unpaired
design explicit in Tables 6, 7 and 11 and the global `±` convention. This round adds the missing
statement that **fixed-trace replays do not create independent arrival traces** (§6 opening):
uncertainty there concerns only other sampled fields, not the fixed arrivals.

## M7 -- Disaggregation causal qualification

The disaggregation lead now names the three estimands explicitly (fixed-profile phase separation,
phase specialisation with a changed resource vector, and the artificial aggregate-capacity
control), and states that the control is not a physically realizable accelerator and that the
evidence does not establish an intrinsic advantage at equal aggregate capacity. Table 11's
`†` row is now labelled **"Aggregate-capacity control"** in both panels. Fabric text was already
corrected to the actual 100 and 400 Gb/s points in the previous round.

## M8 -- Table 1 structure and text

The table was already split into (a) documented mechanisms and (b) timing/evidence dimensions.
This round removes the stale "last five columns" paragraph (the optional extensions are not
columns of the main table) and states that the final row of each panel identifies Docket
separately from the chronologically published simulators. A dated evidence protocol was added
to the caption: source type, no pinned repository version, "not verified" retained where the
cited source did not permit confirmation, check date 20 November 2026.

## M9 -- Sharding divisibility and communication units

Appendix A now states the supported partition constraints: `d_model mod T = 0`, `L mod S = 0`,
`h_kv mod T = 0` (with `h_q mod T` implied by the hidden-dimension condition), and that uneven
partitions are **rejected, not rounded**. The per-device/send-only convention and the aggregate
conversion were already stated; the worked example in the supplement is per device.

## M10 -- Related-work evidence basis

Addressed together with M8 through the dated comparison protocol and "not verified" semantics.
Full bibliographic re-verification against publisher/Crossref records remains outstanding and is
listed in the unresolved report.

## Additional page-level fixes

- Transformer-mechanics paragraph (p. 3) rewritten to separate resident storage, device-memory
  traffic and interconnect traffic, and to label the prefill reuse assumption and FLOP proxy.
- Algorithm 1's victim branch now says the victim is requeued with a recompute target, not
  immediately resumed.
- §4.7.2 now gives the equal-share formula `P_a d / n` with a two-sequence context example.

## Verification

- `mvn test`: 286/286 passing (run previously on this tree; no Java behaviour changed).
- `python scripts/revision_tools/numerical_check.py`: **43/43** passing (two tokens added for
  the corrected terminology).
- `paper/main.pdf`: 48 pages, full `pdflatex`+`bibtex` rebuild, no undefined references or
  citations.
- `paper/supplementary.pdf`: 12 pages, clean rebuild.
- Worked-request arithmetic and calibration percentages recomputed from committed CSVs as above.

## Outstanding

Figure redrawing at publication scale, CSV column renaming for energy, publisher metadata
re-verification, affiliation/Elsevier formatting, and the absence of a production serving-engine
comparison remain unresolved; see `Q1_SECOND_REVIEW_UNRESOLVED.md`.
