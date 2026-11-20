# Final freeze report

Final PDFs: `paper/main.pdf` **42 pages**, `paper/supplementary.pdf` **16 pages**.
Compiled with the existing journal template; no undefined references or citations, no LaTeX errors.

## 1. Event-horizon behaviour confirmed against the implementation

Source inspected: `src/main/java/com/mechalikh/docket/experiment/Experiment.java` (RunController and
`runRepetition`), `src/main/java/com/mechalikh/docket/engine/ReplicaServer.java` (`chargeEnergyOfStep`,
`openStep`, `onIterationDone`), and `com.mechalikh.pureedgesim.simulationengine.PureEdgeSim` from
`target/lib/pureedgesim-6.1.jar` (`start`, `terminate`, inspected with `javap -c`).

| Review question | Verified behaviour |
|---|---|
| Does the engine process a step-completion event after H? | **No.** `RunController.processEvent(STOP)` calls `simulation.terminate()`; `terminate()` sets `isRunning=false`, and `PureEdgeSim.start()` checks that flag after each tick, so no event is dispatched after H. |
| Is the request marked terminal at H? | **Yes.** After `simulation.start()` returns, `runRepetition()` calls `service.finishRemaining(OutcomeReason.SIMULATION_ENDED)`; every still-held request becomes terminal with that reason. |
| If a completion event is subsequently processed, is it ignored as stale? | There is no subsequent dispatch after H. Within the run, stale events are ignored by state guards: `onPrefillChunkDone` checks `PREFILLING` and `onIterationDone` skips requests not in `DECODING`. |
| Can a token be emitted after H? | **No.** No event is processed after H, and all remaining requests are terminal, so the token-emission guard cannot pass. |
| Is the full step duration charged even when the request is censored at H? | **Yes.** `chargeEnergyOfStep` calls `openStep(seconds)` and `power.recordActive(seconds)` at scheduling time; `lastAccountedTime = max(lastAccountedTime, clock + seconds)`. The charge is independent of whether the step's completion is later dispatched. |
| Can the accounting horizon exceed H by more than one step? | **No.** No new step starts after H; the only overrun is the one step already in flight at H, so `t_last − H` is zero or one step duration. |

The ambiguous sentence on page 6 ("Events scheduled beyond the horizon are fired when the clock
reaches them…") was replaced with a description matching this behaviour: the step is charged when
scheduled, the controller sets the engine's running flag false so no event after H is dispatched,
outstanding requests are closed as censored, no further token is emitted, and no terminal request
changes state. The within-run stale-event guard is retained. Page 17's account was already correct
and is unchanged.

## 2. Figure 2 (page 14)

Minor graphical adjustments only, via `scripts/revision_tools/redraw_figures_1_2.py`:
- lifecycle state labels retained at a legible size;
- memory-budget segments widened so `runtime` and `activation` are clearly separated (now 2.3 / 1.8 /
  1.8 / 4.0 data units);
- panel titles enlarged to 11 pt and labels to 9.5 pt;
- ordinary preemption remains a solid arrow to "PREEMPTED -> QUEUED (discard KV, recompute)";
  suspended-prefill release remains a dashed grey arrow to "SUSPENDED PREFILL -> QUEUED (liveness
  cache release)".
No scientific information was removed; the caption is unchanged. The figure was inspected as a
standalone PNG and as rendered page 14 of the final PDF.

## 3. Page 4 table spacing

The vertical gap between Tables 1 and 2 was reduced with a local `\vspace{-2.0cm}` between the two
float environments, and the Table 2 header "Timing abstraction" was shortened to "Timing" to avoid an
awkward line break. Captions and all evidence qualifications are unchanged. Both tables render on
page 4 with correct numbering (Table 1 = mechanisms, Table 2 = timing/evidence).

## 4. Final integrity checks

- Cross-references: clean compile; no undefined references after the split into two tables.
- Citations: 38 cited keys = 38 bibliography entries; none missing, none uncited.
- Research questions: RQ1–RQ4 present and answered.
- `numerical_check.py`: **43/43 passed**.
- Figure files: all eight embedded images present; only Figure 2 was redrawn.
- Supplement: mathematical reference, configuration detail, artifact dictionary, reproduction recipe,
  comparison matrix and both worked rows present; commit `75a3d6dd…` matches the main text.
- Overfull boxes: only pre-existing minor paragraph overruns (<17 pt); no clipping of tables,
  figures or equations observed on inspected pages.

## 5. Modification summary

| Location | Change |
|---|---|
| §3 event semantics (p. 6) | Replaced the ambiguous post-horizon sentence with code-verified wording |
| Figure 2 (p. 14) | Minor graphical polish; runtime/activation separated; larger labels; recovery paths unchanged |
| Page 4 | Reduced inter-table gap; shortened Table 2 header |
| Scripts | `redraw_figures_1_2.py` updated; `final_integrity.py` added |

No equation, numerical result, seed, repetition count, experimental interpretation, calibration claim
or stated limitation was changed.

**Status: frozen at 42 pages. No further revision recommended.**
