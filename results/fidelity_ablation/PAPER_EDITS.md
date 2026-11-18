# Paper edits implied by the Example 14 robustness check

The manuscript is not kept in this repository (`paper/` is gitignored), so this file is the
carry-over: exact text, numbers and caveats to paste into the paper. The check is an **internal
validation with the authors' own simulator and a different cost model**, not an independent
replication. Everything below is backed by `FINDINGS.md`, `summary.csv`, `pivot.csv` and
`metadata.json` in this directory.

## Change map

| Paper location | What to change |
|---|---|
| Abstract | Replace any unqualified "placement selection is inert" with the bounded claim below. |
| Introduction / contributions | Add the boundary result as a contribution, described as an internal robustness check. |
| Evaluation | Add the subsection "Internal robustness check with Docket" with the 6 × 4 table and protocol. |
| Discussion | State the P1/P2 boundary and the second measurement of the three-way interaction. |
| Metrics / definitions | Use one of the three named goodputs; state that all are synthetic proxies. |
| Reproducibility | Add the 24-cell/20-seed script and the frozen artifact hashes. |
| Limitations | Add the four bullets from "What this does not establish". |
| Tool description (if present) | Add disaggregation, fleets/links, opt-in mechanisms and the quality model. |

## 1. Abstract / contribution sentence (replacement)

> Earlier work reported that placement selection is inert once a static edge tier is available. We
> show that this conclusion is regime-dependent. Replaying the same placement-by-fidelity factorial
> with a serving-aware discrete-event simulator whose cost model replaces the linear
> instruction/payload surrogate with prefill, decode, batching and a key-value cache, placement
> becomes the dominant factor: enabling a fast cloud tier behind a 40 ms hop raises end-to-end
> attainment from 0.013 to 1.000 at baseline overhead and from 0.002 to 0.972 at 3x overhead, while
> the fidelity ladder alone contributes nothing without a feasible placement target. The earlier
> study and this check together locate the boundary: placement is inert when the edge has adequate
> capacity, and decisive when it does not. This check uses the authors' simulator and synthetic
> hardware and is an internal robustness test, not an independent replication.

## 2. New evaluation subsection (paste as a new subsection)

### Internal robustness check with Docket

To test whether our placement conclusion depends on the cost model, we replayed the same
placement-by-fidelity factorial in Docket, a discrete-event LLM-serving simulator developed by the
authors. Docket prices prefill, decode, batching and a paged key-value cache with an analytical
roofline instead of the linear instruction/payload surrogate. **This is an internal validation with
a different cost model, not an independent-platform replication.**

The workload is an agentic stream with two service classes taken from our study: retrieval
(soft real time, 0.80 s end to end) and control reasoning (hard real time, 0.25 s). Four traces
are generated from one seed so that the same requests arrive at the same instants; the overhead
level inflates prompt and answer length by 1x, 1.5x, 2x and 3x, the token analogue of our compute
and payload multipliers. The fleet is a phone-class accelerator, two on-premise servers behind a
local bearer and one cloud card (700 vs 100 TFLOPS) behind a 40 ms WAN. Six arms cross three
placement rules (untuned load balancer, static edge tier, joint scorer) with a reasoning-fidelity
ladder (levels 1, 0.5, 0.25, 0.1; floor 64 tokens; 15% margin) on and off. Each of the 24 cells
runs 20 seeds.

A request counts as served when its final state is `COMPLETED` and it meets its class end-to-end
objective. Docket's `all_slo_met` flag is false for every request because the generated trace
states no per-token objective; it is deliberately not used. Cells report the mean over seeds:

| Overhead | Naive, full fidelity | Ladder only | Static edge + ladder | Static edge, no ladder | Joint, no ladder | Joint + ladder |
|---|---:|---:|---:|---:|---:|---:|
| 1x | 0.015 | 0.013 | 0.013 | 0.015 | 0.887 | **1.000** |
| 1.5x | 0.000 | 0.000 | 0.000 | 0.000 | 0.688 | **1.000** |
| 2x | 0.000 | 0.000 | 0.000 | 0.000 | 0.459 | **0.998** |
| 3x | 0.004 | 0.006 | 0.002 | 0.002 | 0.167 | **0.972** |

Placement is not inert in this regime. The joint rule routes to the cloud card when the on-premise
machines cannot hold the context, and a 40 ms hop is cheap relative to the 0.80 s retrieval
deadline; removing that option costs 97–99 points at every overhead. The fidelity ladder is
conditional: at 3x it takes joint placement from 0.167 to 0.972 (+80.5 points), but attaching it to
the untuned balancer or the static edge tier buys nothing. Fidelity is priced rather than free: the
mean generated-token ratio under the joint policy falls from 0.90 at 1x to 0.42 at 3x, so about
58% of the requested reasoning is shed under the highest overhead.

## 3. Discussion paragraph (replacement or addition)

> The two studies bound each other's claim. Our component ablation used a 30-device fleet in which
> the edge tier had ample capacity, and placement selection was worth zero once that tier was
> available. Docket's fleet is the opposite regime: a cloud card seven times the edge server behind
> a fast hop. There, placement dominates. This is also the heterogeneous case of our earlier
> capacity experiment, which found an architecture benefit of +65.7 points when the edge was weak
> and the cloud fast, and −3.6 to −19.6 points when the edge was adequate. The two results are
> consistent under a single boundary: placement matters exactly when local capacity cannot hold the
> request. Docket provides a second measurement of the three-way placement × ladder × overhead
> interaction (partial η² = 0.692 in our ANOVA) under a different cost model, in a regime where the
> placement factor has room to move. Neither study alone covers both regimes.

## 4. Metrics / definitions paragraph

> We report attainment as the share of requests that complete within their class end-to-end
> objective. Where a quality-weighted summary is used, the three Docket columns must be
> distinguished: `quality_weighted_goodput` credits the granted fidelity share,
> `token_weighted_goodput` credits the fraction of requested tokens actually generated, and
> `model_quality_weighted_goodput` applies a configurable post-hoc quality curve. All three are
> synthetic proxies, not measurements of answer accuracy, and none changes a routing or admission
> decision. In the Example 14 grid a zero token-time objective makes every SLO conjunction false,
> so all three goodput columns are zero; the attainment and generated-token columns are the
> informative ones.

## 5. Reproducibility statement (addition)

> The check is regenerated from the committed scenarios by `scripts/run_ex14.ps1` (24 cells, 20
> seeds each, 480 runs) and `results/fidelity_ablation/aggregate.py`. The design, synthetic
> provenance, non-replication status and SHA-256 hashes of `summary.csv` and `pivot.csv` are frozen
> in `results/fidelity_ablation/metadata.json`; a quick three-repetition replay is provided by
> `examples/14-fidelity-aware-edge-routing/run.sh`. All device coefficients, the model and the
> agentic trace are marked `synthetic` in the artifacts.

## 6. Limitations (add to the threats-to-validity list)

- The hardware is invented (round-number capacities, synthetic roofline); the figures are not
  predictions about a real phone or GPU.
- The trace is generated by `make_agentic_trace.py`, not recorded from a production agent, so
  arrival burstiness is synthetic.
- Docket is the authors' simulator. The result is an internal validation with a different cost
  model, not an independent replication.
- The static edge arm refuses requests whose context the edge tier cannot hold; it is a
  data-sovereignty baseline, not a capacity-matched edge tier, which is one reason our static edge
  arm has room to differ.

## 7. Tool description (only if the paper describes Docket itself)

Add to the feature list: heterogeneous fleets with per-machine batch limits; a client-to-site
store-and-forward bearer per device; prefill/decode disaggregation onto separate pools with a
queued KV hand-off; opt-in prompt-prefix reuse, speculative decoding and quantized-kernel
arithmetic; a configurable post-hoc quality model with measured-curve loading; and a provenance
label on every number. Keep the caveat that the cost model is uncalibrated except for the
laptop-CPU service-time fit, and that no GPU figure is a hardware prediction.

## Assets to cite

- Table: `results/fidelity_ablation/pivot.csv` (the six-arm grid above).
- Per-cell dispersion, energy, cloud share, mean fidelity and token ratio: `summary.csv` — already
  computed by `aggregate.py`, currently unreported in the paper; use it for error bars or for the
  mechanism sentence about where the joint policy sends work.
- Design, provenance and hashes: `metadata.json`.
- Full narrative and caveats: `FINDINGS.md` and `examples/14-fidelity-aware-edge-routing/README.md`.
