# Final implementation-ready revision — 50-page version

Deliverable: one self-contained PDF, `paper/main.pdf`, **50 pages**, clean compile, no undefined
references. This document records only the remaining corrections for the 50-page version, the exact
replacement text applied, and an execution checklist. Previously resolved issues (R1–R8 of the prior
review, Figure 8, calibration attribution, disaggregation hierarchy) are not reopened.

## 1. Reproducible archival release — RESOLVED

**Problem:** the paper cited `v1.1.0`/`75a3d6dd…` while the cross-model calibration grid and profile
comparison were added later, and a clean checkout at `v1.1.0` failed to build.

**Action:** created consolidated immutable tag **`v1.3.0`** at commit
`2aee0ac357facdbaf00220d18efdc2a1762384d1`, containing the source, scripts, scenarios, calibration
captures, trace files, experiment outputs and plotting scripts. Clean-checkout `mvn clean package` at
that commit **succeeds** (exit 0); all five key artifacts are present and checksummed.

**Exact replacement** (`main.tex`, code availability):
> The consolidated immutable release is tag (\code{v1.3.0}), commit
> (\code{2aee0ac357facdbaf00220d18efdc2a1762384d1}); it contains the exact source, scripts, scenarios,
> calibration captures, trace files, experiment artifacts and plotting scripts used by this manuscript.
> Toolchain versions and checksums are recorded in the reproducibility package; the default branch is
> not the archival reference. A clean-checkout build at this commit succeeds, and the reproduction
> manifest maps every reported figure and table to its generating script and input artifact.

Conclusion and supplement release citations updated to the same tag/commit. Audit scripts now verify
the tag name. Logs/checksums: `results/reproduction_audit_v130/`.

## 2. Broken cross-reference — RESOLVED

`Table~\\ref{tab:robust}` (double-escaped, rendered as literal "reftab:robust") replaced with
`Table~\ref{tab:robust}`. Rendered PDF page 22 now shows "Table 6 is the principal 20-repetition
reference" (auto-renumbered after earlier table removals). PDF-wide check for literal `reftab`: none.

## 3. Sharding appendix location — RESOLVED

One unambiguous structure established:
- Main Appendix A: notation and **unsharded** formula summary only; points to Appendix S.
- Supplementary Appendix S (`Mathematical reference`): complete sharded derivations, per-rank
  communication, divisibility, T=S=1 reduction, worked example.

Exact replacement (`main.tex` Appendix A):
> Appendix A is the notation and unsharded formula summary: the symbols and the unsharded equations
> used by the main results (defined in Section~\ref{sec:cost}). The complete sharded derivations,
> including the per-rank communication convention, divisibility constraints, the $T=S=1$ reduction and
> the explicitly non-overlapped stage accounting, are in the supplementary mathematical reference
> (Section S, `Mathematical reference`). Nothing used by the reported experiments is removed from the
> scientific record.

The contradictory sentence in `supplementary.tex` ("sharded equations remain in Appendix A of the
main paper") was replaced with a pointer to Appendix S. Verified in rendered pages 36 and S.

## 4. Dynamic comparator framing + differences table — RESOLVED

Added `tab:dynamic-comparator` (batching, prefill policy, decode policy, timing source, metrics, and
what is held constant). Reframed: behavioural reference between two execution abstractions, not
prediction validation, not vLLM/SGLang; static-batch observations remain the timing evidence. The
duplicated "so … so" phrase was fixed. Statistical conclusions remain conditional (no abstract-level
"workload robustness" claim; sensitivity language already qualified).

## 5. Reference [14] — VERIFIED, NO CHANGE

Checked against the canonical USENIX ATC'25 record: the official title is
"KVCache Cache in the Wild: Characterizing and Optimizing KVCache Cache at a Large Cloud Provider" —
the repeated "Cache" and capitalisation are canonical (protected with outer braces in the `.bib`).
It was not "corrected" because doing so would make it wrong.

## 6. Figure legibility — AUTHOR CHECK (not data-changing)

No plot data was altered. The reviewer's medium-priority request to enlarge actual plot areas in
Figures 4–8 remains an author production check at final journal resolution; source scripts and CSVs
are in the release map (`results/review/REPRODUCTION_MAP.md`). This is recorded, not silently ignored.

## Verification and checklist

- [x] One PDF, 50 pages; no separate supplement.
- [x] Every research question answered (RQ1–RQ4 present).
- [x] All table/figure citations resolve; literal `reftab` gone; no undefined references.
- [x] Appendix A / Appendix S structure unambiguous and cross-references correct.
- [x] Release v1.3.0 / 2aee0ac… clean-checkout build succeeds; artifacts checksummed.
- [x] Comparator framed with explicit differences table and non-validation status.
- [x] Reference [14] verified canonical.
- [x] `numerical_check.py` 43/43; `final_artifact_audit.py` 73/73; citations 38/38; horizon wording; release tag in main+supp.
- [x] No numerical value, seed, equation, CI or scientific claim changed.
- [ ] Final visual inspection at journal column width (Figures 4–8, Tables) — author task.
