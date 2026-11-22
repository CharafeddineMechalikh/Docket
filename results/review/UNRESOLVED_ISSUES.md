# Unresolved issues and pending items

Items below require decisions, new measurements, or actions outside this revision pass. None was
silently resolved by changing a reported value.

## P1 — Independent-seed and independent-trace replication (R1) — PENDING NEW MEASUREMENTS

The statistical estimand has been clarified in the manuscript, but the preferred experiment was not
run. Required to close: (i) rerun principal configurations under at least several independently
selected base seeds; (ii) sample multiple independent arrival traces from the source datasets rather
than replaying four fixed windows; (iii) report those results separately from index-salted repetitions.
No such data exists in the repository (all 1,061 request files use seed 1). Until then the intervals
remain conditional run-to-run intervals.

## P2 — Consolidated archival release (R8) — PENDING MAINTAINER ACTION

The manuscript cites immutable tag `v1.1.0` → `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`. A clean
checkout at that tag fails to build, and two calibration artifacts carrying reported numbers
(`t4-cross-model-grid-2026-11-19.csv`, `E18_profile_comparison.csv`) were only added at commit
`9e39256158d0ac84bb3a361da3f1dcd54882fc16`. The manuscript now states this explicitly. Required to
close: create a single tag at a commit where the complete submission artifact set is present and the
build succeeds, then rerun the clean-checkout audit and archive the passing log and checksums.

## P3 — Figure/table visual checks at final journal resolution — AUTHOR CHECK

Page-by-page requests in the review (Figure 1 inheritance arrows; Figure 2 state completeness;
Figure 3 per-panel n; Figure 4 axis units and synthetic control label; Figure 5 grayscale symbols;
Tables 1, 3, 6–19 metadata and denominators) were checked against source data where scripted, but
final visual verification at the journal's column width remains an author task. No data-changing
issue was found in the checks performed.

## P4 — Competitor metadata audit (p. 3, Table 1) — AUTHOR CHECK

Verification of citation metadata, DOIs, venue/year and capability claims against primary papers and
public repositories is a manual check; the manuscript retains the "not verified ≠ unsupported"
caveat and the 20 November 2026 check date.

## P5 — Stale review documentation — HOUSEKEEPING

`examples/serving_validation/README.md` and `kaggle_dynamic_batching.py` still contain "not yet run"
status lines that contradict the committed `kaggle_out/` artifacts now cited in the manuscript;
`results/review/FINAL_SUBMISSION_CHECKLIST.md` lists an older tag/commit. These are not part of the
submission PDF but should be corrected in the repository before release. No reported number is affected.

## Non-issues confirmed

- Figure 8 now matches the 20-repetition data (31.9/24.0, offered 58.95); no further action.
- 14.4% vs 37.9% attribution and the 24-point partition are explicit; no further action.
- The 70.1% APE retains the measured-duration denominator and the explanatory ~235% ratio.
- Three disaggregation comparisons, the Kimi liveness matrix, the sharding T=S=1 reduction, the
  fidelity fixed-replay qualification and the threats-to-validity section are intact.
