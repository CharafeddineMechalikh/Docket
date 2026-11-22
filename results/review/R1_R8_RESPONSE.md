# Point-by-point response — R1 to R8

Deliverable: one self-contained PDF, `paper/main.pdf` (**50 pages**), no separate supplement.

## R1 — Statistical interpretation of repetitions (CRITICAL) — ADDRESSED IN TEXT; NEW DATA PENDING

The reviewer is correct that distinct index-salted streams do not establish independent sampling.
A repository-wide audit found **no** committed run with a different base seed (all 1,061 request
files and all 52 scenario files use seed 1) and no independently sampled arrival traces beyond the
four fixed public windows. Independent-seed/trace replication therefore requires new measurements and
is marked **pending** in `UNRESOLVED_ISSUES.md`.

Applied the reviewer's "if infeasible" option: the statistical methodology now states that intervals
quantify variation under the declared index-salting procedure, are conditional run-to-run variability,
and are **not** uncertainty across independently sampled workloads or workload-general confidence
limits. Fixed-trace replays remain explicitly distinguished. No numerical value changed.

## R2 — Calibration metric attribution (CRITICAL) — RESOLVED

Computed from `E18_profile_comparison.csv` over its 60 held-out rows: roofline MAPE 14.4387%, median
8.8864%, max APE 70.1113%; profile-interpolation MAPE 37.8725%, median 37.0613%, max APE 88.449%.
Added a consolidated calibration table (`tab:calibration-summary`) stating prediction model,
population, sample count, MAPE, median and max APE for both models on the same 60-point population and
for the per-checkpoint 24-point descriptive summaries. Added the explicit sentence that 14.4% is the
roofline on 60 held-out points, 37.9% is profile interpolation on the same population, and the
24-point per-checkpoint table is a different, non-interchangeable partition. No value changed.

## R3 — Sparse calibration surface / prefill mismatch — RESOLVED

The +26.1% 512-token T4 prefill residual is now described as an in-sample discrepancy indicating
model-form error; the fitted coefficient is an effective rate for the measured domain, not a device
constant or evidence of uniform scaling. A piecewise/operator-regime model is named as future work
requiring a separate held-out evaluation.

## R4 — Disaggregation conditional claims — RESOLVED

The three comparisons are explicit (identical profiles = separation; specialised = separation plus a
different resource vector; aggregate control = artificial boundary, not realizable). Added an explicit
statement that the experiments do not establish an intrinsic advantage at equal aggregate resources,
that the benefit depends on allocation and sufficient transfer bandwidth, and that the observed
1–10 Gb/s transition is specific to this workload/devices/cache footprint, not a universal threshold.

## R5 — Dynamic-serving comparison — RESOLVED

The dynamic comparator paragraph now states that scheduling and cost model change simultaneously, so
the gap cannot be attributed to Docket's timing error alone; it is a behavioural reference between
distinct execution abstractions, not prediction-accuracy validation. Predictive claims are reserved
for matched static-batch step observations; the comparator uses neither vLLM nor SGLang.

## R6 — Energy validation narrow — RESOLVED

The held-out check is narrowed to the two-level board-power approximation for one T4/workload pair.
Device board energy, fleet energy and per-request allocated active energy are declared distinct; the
request-level value is an allocation convention, not marginal/causal energy, and the held-out check
does not validate that rule. Sample counts remain in the supplement.

## R7 — Sensitivity vs structural robustness — RESOLVED

Replaced "robust" with: the direction persists over the tested parameter range while model structure
and other assumptions are fixed; parameter sensitivity within the declared model family, not evidence
of robustness to omitted mechanisms or other stacks. Also removed "robust starvation" in the chunk
sweep. Swept ranges, fixed assumptions and evidence class are stated per result.

## R8 — Reproducibility audit — PARTIALLY RESOLVED; RELEASE TAG ACTION REQUIRED

Created `results/review/REPRODUCTION_MAP.md` (figure/table → script → input) and archived a clean-checkout
attempt at `v1.1.0` in `results/reproduction_audit/`.

Findings: (a) `mvn clean package` at `v1.1.0` FAILS because example policies there reference classes
added later; (b) the cross-model grid CSV and `E18_profile_comparison.csv` are **absent** from `v1.1.0`
and were added at `9e39256158d0ac84bb3a361da3f1dcd54882fc16`; the current tree compiles cleanly.
The manuscript's code-availability paragraph was corrected to state this fact rather than claiming the
full artifact set is in `v1.1.0`. A consolidated archival tag and a successful clean-checkout log are
**pending** — see `UNRESOLVED_ISSUES.md`.
