# Stage 1 — Structural audit and page-reduction plan

Baseline: `paper/main.tex` preserved as `paper/main_before_compression.tex`;
`paper/supplementary.tex` preserved as `paper/supplementary_before_compression.tex`.
Baseline compiled PDF: 49 pages. Target: ~43 pages (author-approved).

No typography will change: same document class, margins, font sizes, line spacing, figure widths.

## Redundancy map (what is said more than once)

| Message | Where it currently appears | Keep authoritative statement at | Elsewhere |
|---|---|---|---|
| Trace replay ≠ production latency | Abstract, §1, §2, §4.5, §6 setup, §6.4, Fig 3 caption, §7, conclusion | §6 opening evidence taxonomy | one cross-reference each |
| Analytical, not cycle-accurate | §2, §4.2.3 scope table, §5 design principles, §7, conclusion | §4.2.3 scope | trim §2, §5, conclusion |
| Synthetic mechanism experiments | Abstract, §1 RQ map, §6 setup, each sweep, conclusion | §6 opening | remove per-sweep restatements |
| Batch-one coefficients do not transfer | Abstract, §1, §6.7 three times, §7, conclusion | §6.7 cross-model paragraph | one sentence in conclusion |
| Provenance / evidence status split | §4.6.4 (long), artifact contract §4.6.5, §6 setup | §4.6.4 | shorten setup restatement |
| Energy horizon / allocated energy | §4.7.1–4.7.2, §4.6.1 metric table, §7 | §4.7 | keep metric table row only |
| Statistical conventions (N, CI, paired) | §6 opening, Tables 6/7/11 captions, §6.8–6.11 prose | §6 opening + captions | delete per-experiment restatements |

## Planned edits by section

### A. Appendix A — target −1 page
- Move the full notation table (lines ~2540–2562) and the long explanatory crosswalk to the supplement as a new "Mathematical reference" section.
- **Keep in main**: the sharded equations (align block), the per-device/send-only byte convention, divisibility conditions, and the T=S=1 reduction sentence, in a compact form (~12 lines of prose instead of ~28).
- No equation is deleted; only location changes. Cross-reference added from §4.2.3.

### B. Background and related work — target −1 page
- Condense transformer-mechanics paragraph: keep prefill/decode, KV storage vs traffic, activation reservation vs traffic; defer equations to §4.
- Condense efficiency-techniques and serving-systems paragraphs into comparative "introduced / Docket models / difference" form.
- Shorten Table 1 caption and the paragraph after it; move the "optional extensions" paragraph to the supplement's full comparison matrix.
- Replace "A complete experiment is twenty-one lines" with a statement pointing to the committed minimal scenario file.

### C. Model — target −0.5 page
- Consolidate the cost-model lead-in: one statement of the ceiling rule, one scope sentence, then Table 3; remove duplicated caveats around Tables 3/4.
- Keep Table 5 (prefill traffic sensitivity) in main — it answers a prior blocking objection.
- Shorten memory-model examples and repeated reservation warnings; keep Eq. (6), block rounding and the three admission guards.
- Keep Algorithm 1 and the ordinary-preemption vs liveness-release distinction verbatim.
- Keep first-token convention in §4.2.1 as the single authoritative location; previously added cross-references stay.

### D. Implementation and reproducibility — target −1 page
- Keep: Java/PureEdgeSim boundary, design principles (with the analytical/profile fix), policy extension points, determinism, invariants, immutable release.
- Move to supplement: CLI flag list, exit-code taxonomy, host/runtime inventory, artifact-file list with column counts, reproduction map table. All already exist in the supplement's artifact dictionary (§2) and reproduction recipe (§3); extend those rather than duplicate.
- Fix the analytical vs profile-calibrated contradiction in the design-principles paragraph.

### E. Evaluation — target −2 pages
- Keep every table, figure and number. Cut narrative only.
- §6.4 trace replays: one sentence for ingestion/reconciliation/liveness distinction, drop repeated "not latency" clauses.
- §6.5 SLO: keep assumption statement, move target-value detail to supplement.
- §6.6 disaggregation: keep three estimands and Table 11; shorten per-statistic interpretation.
- §6.7 calibration: keep 1.1% CPU MAPE, T4 residuals, 13.15% power, 70.1% max APE with measured denominator, 14.4% pooled vs 24-point partition; consolidate fitting-procedure prose.
- §6.8–6.11: use the five-step structure (question / configuration / result / interpretation / limitation) and delete repeated CI/independent-repetition explanations.
- Keep the newly added bounded dynamic-batching comparator paragraph (it is real measured evidence), but shorten it by ~3 lines.

### F. Conclusion — target −0.5 page
- Four components only: contribution, established, not established, next steps.
- Keep RQ1–RQ4 answers as one sentence each.
- Remove the second listing of structural limitations; keep one compact limitations sentence.

## Protected items (must appear unchanged or with identical values)

Four RQs; Eqs. roofline, prefill/decode FLOP and byte, pool, energy/fleet, sharded set; Algorithm 1;
Tables 1, 3–13 including Table 5; Figs. 1–8; four 2,000-row traces; CPU 1.1% / −12.4%,
T4 +26.1% fitting residual, 13.15% power error, 70.1% max APE, 14.4% pooled MAPE;
20-repetition CIs and paired +7.95 ±6.05; disaggregation 84 ms control vs 271 ms specialised;
all 38 bibliography entries.

## Risk register

1. Moving Appendix A equations could re-open an earlier reviewer demand for an in-paper crosswalk — mitigated by keeping compact equations.
2. Caption metadata (N, CI/SD, denominator, pairing) is compliance, not repetition — preserved.
3. `main(5).pdf` may predate the new comparator paragraph; if so the baseline page accounting shifts by ~0.4 page.
