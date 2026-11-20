# Final scientific consistency report

Verification of the review's technical checks A–F against the 42-page manuscript.

## A. Arrival horizon versus early arrival termination

- §4.1.2 now states that stopping arrivals early ends the input stream, not the simulation, and is not
  a drain of admitted work, with a cross-reference to §4.4.3.
- §4.4.3 states that at H the controller stops the engine, outstanding requests are closed as
  `SIMULATION_ENDED` (censored), no new step starts after H, and H_eff can exceed H by at most the one
  step already in flight.
- Consistent: no automatic drain is implied anywhere.

## B. First-token accounting and output projection

- §4.2.1 states the first token is emitted at prefill completion, no decode iteration is charged for
  it, a one-token output incurs zero decode iterations, and TTFT/TPOT follow that convention.
- §4.2.3 and the operator inventory state that P is one declared count including embeddings and the
  tied output head, charged at every prompt position, explicitly a uniform parameter-pass proxy and
  not an exact operator-level FLOP count.
- Equations and inventory unchanged by this pass.

## C. Calibration populations

- §6.7 states APE = 100|t_hat − t|/t with measured denominator and positive measurements.
- Table 15's MAPE/median/max are over **all 24 points per checkpoint**; the 14.4% pooled figure is the
  MAPE over the **20 held-out points per model (60 total)** — "a different partition".
- The 70.1% maximum APE is the 3B checkpoint at batch 8, context 2048 (0.1806 s measured, 0.0540 s
  predicted); the ~235% ratio is explicitly labelled an explanatory comparison with the prediction
  as denominator.
- Fitting observations, in-domain held-out, out-of-domain diagnostics, interpolation, extrapolation
  and cross-model transfer are named separately and not used interchangeably.

## D. Energy accounting

- E_j = P_a,j A_j + P_i,j I_j with A_j + I_j = H_eff; arrival-horizon utilisation and accounting-horizon
  busy fraction are distinguished.
- The equal-share allocation rule and its 100/10,000-token example appear once.
- The invariant is stated precisely: allocated per-request active energy sums to device **active**
  energy, which is total device energy less idle energy; equality with total energy holds only when
  the device never idles.
- Idle energy is deployment-level; per-request values are labelled *allocated active energy*, never
  marginal energy.

## E. Statistical comparisons

- §6 opening defines five evidence labels and states that fixed-trace replays do not create independent
  arrival streams.
- Table captions state N (3, 5, 20), CI vs SD, denominators, pairing and metric populations.
- The paired preemption result (+7.95, CI ±6.05) is described as 20 paired repetitions with common
  random numbers, not 20 independent workload samples.

## F. Disaggregation

- Three estimands remain distinguished: fixed device count with identical profiles, specialised
  resource vector, and the artificial aggregate-capacity control.
- The control is labelled "Aggregate-capacity control" and called a synthetic, not physically
  realizable, device; §7 and the conclusion preserve the resource-vector and fabric qualifications.
- The store-and-forward fabric and fixed device count are contrasted with a fixed resource budget.

## Integrity

- No experimental result, seed, repetition count, configuration, equation or citation was changed.
- Figures: 8/8 includes and captions identical; image bytes unchanged (figure_diff.py).
- The sharded equations and working-row details were transferred to the supplement verbatim.
- Both PDFs compile with no undefined references or citations.

## Note on the 42-page target

The target was met by transferring Appendix A and a worked row to the supplement, not by typography
changes or deletion of results. The supplement grew from 15 to 16 pages and contains every
transferred item. The journal-adjusted author/affiliation block remains author-supplied.
