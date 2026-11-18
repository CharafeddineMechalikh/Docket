# Example 14: fidelity and placement as two serving decisions on one tiered fleet

## Intention

An agent changes the shape of an LLM request twice: tool results lengthen the prompt, and the
planner's reasoning lengthens the answer. Both growths eat the same end-to-end budget. A serving
operator has two levers that are usually studied apart:

- **placement** — which machine answers, from a phone through an on-premise server to a cloud card
  behind a wide-area hop;
- **fidelity** — how much of the requested reasoning trace the request is actually granted before
  the deadline forces a shorter answer.

This example crosses the two on one workload and asks whether they are independent. It is the
serving-layer counterpart of the placement-by-fidelity factorial in the paper's P2 study: the same
three placement rules crossed with a fidelity ladder on and off, at four levels of agentic
overhead. P2 used a linear instruction/payload surrogate; Docket replaces it with prefill, decode,
batching, a paged KV cache and two network hops. The question is whether P2's conclusion that
placement selection is inert survives that change of cost model.

It does not: placement dominates here, and the two studies together bound the claim. The full
write-up and the 24-cell table are in
[results/fidelity_ablation/FINDINGS.md](../../results/fidelity_ablation/FINDINGS.md).

## What was run

One generated agentic trace, four overhead levels, six arms, twenty seeds per cell. The four CSV
files under `data/` are drawn from one seed: the same requests arrive at the same instants and only
the work per request changes. The overhead level inflates prompt and answer the way the two P2
multipliers inflate instructions and payload.

| Class | Share | E2E objective | TTFT objective | Base prompt | Base answer |
|---|---:|---:|---:|---:|---:|
| `rag-inference` | 60% | 0.80 s | 0.30 s | lognormal, 1,500 tokens | lognormal, 460 tokens |
| `control-reasoning` | 40% | 0.25 s | 0.10 s | lognormal, 380 tokens | lognormal, 190 tokens |

Each class also carries the cost of three control messages: 96 prompt tokens and 24 answer tokens
per message, added at every overhead. The arrival stream is a Poisson process at 1.6 requests per
second over a 300-second window, fixed across levels. Every figure is **synthetic**: the trace is
written by `make_agentic_trace.py`, the model is an invented 1B decoder, and the cost model is the
uncalibrated analytical roofline.

The fleet is one phone-class accelerator, two on-premise servers behind a local bearer, and one
cloud card behind a 40 ms WAN, with per-machine batch ceilings of 2, 32 and 64:

```mermaid
flowchart LR
  A[agentic request] --> B{placement rule}
  B -->|naive| C[least-predicted-work]
  B -->|static edge| D[phone + on-premise only]
  B -->|joint| E[score includes WAN and budget]
  C --> F{fidelity ladder on?}
  D --> F
  E --> F
  F -->|yes| G[1, 0.5, 0.25, 0.1 of the trace, floor 64 tokens]
  F -->|no| H[full trace]
```

The ladder keeps a 15% margin against prediction error. It is a built-in policy
(`policy.fidelity=deadline-ladder`); the placement rules are the built-in `least-predicted-work`
and two scenario-local policies, `JointTierBudgetRouting` and `EdgeTierOnlyRouting`.

| Arm | Placement | Ladder |
|---|---|---|
| `ex14-naive` | untuned load balancer | off |
| `ex14-fidelity` | untuned load balancer | on |
| `ex14-edge-nofid` | static edge tier | off |
| `ex14-static-edge` | static edge tier | on |
| `ex14-joint-nofid` | joint scorer | off |
| `ex14-joint` | joint scorer | on |

`EdgeTierOnlyRouting` refuses requests whose context the edge tier cannot hold. It is a
data-sovereignty baseline, **not** a capacity-matched edge tier; P2's static edge arm has ample
capacity, which is one reason the two studies differ.

## Measured results

A request counts as served when its final state is `COMPLETED` **and** it meets its end-to-end
class objective. The generated trace states a first-token and an end-to-end target but no token-time
target, so that check is not applicable; the two stated targets decide the service-level columns.
Each cell is the mean over 20 seeds, so these are attainment ratios, not latency predictions.

| Overhead | naive, full fidelity | ladder only | static edge + ladder | static edge, no ladder | joint, no ladder | joint + ladder |
|---|---:|---:|---:|---:|---:|---:|
| 1x | 0.015 | 0.013 | 0.013 | 0.015 | 0.887 | **1.000** |
| 1.5x | 0.000 | 0.000 | 0.000 | 0.000 | 0.688 | **1.000** |
| 2x | 0.000 | 0.000 | 0.000 | 0.000 | 0.459 | **0.998** |
| 3x | 0.004 | 0.006 | 0.002 | 0.002 | 0.167 | **0.972** |

Reading the grid:

- **Placement is not inert in this regime.** The joint rule sends work to the cloud card when the
  on-premise machines cannot hold the context, and 40 ms of WAN is cheap against a 0.80 s retrieval
  deadline. Removing that option costs 97–99 points at every overhead. P2 found the joint scorer
  worth exactly zero once a static edge tier was available; Docket is the heterogeneous case where
  it has room to move.
- **The ladder is conditional, not free.** At 3x it takes joint placement from 0.167 to 0.972, a
  gain of 80.5 points, but attached to the naive balancer or the static edge tier it buys nothing.
  The ladder rescues a policy that already has somewhere feasible to put the shrunken request. This
  is a second measurement of P2's `placement × ladder × overhead` interaction (partial η² = 0.692).
- **Fidelity is priced, not free.** Under the joint policy the mean generated-token ratio falls from
  0.90 at 1x to 0.42 at 3x: about 58% of the requested reasoning is shed. Docket charges the
  shorter answer in its `token_weighted_goodput` column. The three goodput columns are synthetic
  proxies, not measured answer accuracy; the fidelity and generated-token columns stay the
  informative signals here because the scenario uses the default linear quality curve.

This is the heterogeneous regime of P1's capacity experiment: a cloud card seven times the edge
server (700 vs 100 TFLOPS) behind a fast hop. P1 measured +65.7 points there and −3.6 to −19.6 when
the edge was adequate. P2's 30-device fleet is the second case. Neither study covers the other's
regime; this check is the boundary evidence.

## Running it

The quick replay runs the six arms at overhead 1x, three repetitions each, into `results/`:

```bash
mvn -q test-compile
examples/14-fidelity-aware-edge-routing/run.sh [output root]
```

The full factorial (24 cells × 20 seeds) is driven from the repository root:

```powershell
mvn -q -DskipTests package
javac -cp target/docket-1.0.1.jar -d target/ex14-classes `
  examples/14-fidelity-aware-edge-routing/src/main/java/com/mechalikh/docket/examples/fidelityedge/*.java
powershell -File scripts/run_ex14.ps1
python results/fidelity_ablation/aggregate.py
```

The aggregate rewrites `summary.csv`, `pivot.csv`, `metadata.json` and `FINDINGS.md` under
`results/fidelity_ablation/`. `make_arm_scenarios.py` and `make_agentic_trace.py` regenerate the
inputs with their committed seeds.

## Limits

- Docket is the authors' simulator. This is an internal robustness check with a different cost
  model, **not** an independent-platform replication. The paper reports it as such.
- The hardware is invented (round-number capacities, synthetic roofline) and the trace is generated,
  not recorded from a production agent. Arrival burstiness is synthetic. No figure here predicts a
  real phone or GPU.
- The static edge arm's refusal rule is a sovereignty constraint, not an equal-capacity baseline;
  the cloud arm is the only one that can place a long context.
- The fidelity level is a budget the orchestrator granted, not a measured answer quality. The
  `quality.*` curves are post-hoc evaluation views and never change a routing or admission decision.
- The WAN is one store-and-forward bearer with a fixed 40 ms propagation; it is not a measured
  internet path, and the two pools share one simulated site.
