# External continuous-batching comparator (Kaggle T4)

## Status

**Code only — not yet run for the manuscript.** The Kaggle comparator has been run once by the
author; no number from it has been copied into the paper. Do not write a reviewer response claiming
validation until the outputs are committed and the comparison below has been run.

## The easy way: one command

After copying the Kaggle `kaggle_out/` folder into the repository root, run exactly:

```bash
python examples/serving_validation/run_full_comparison.py --kaggle-out kaggle_out
```

That single command (1) converts `workload.csv` to Docket's trace schema, (2) compiles and runs
Docket on the identical trace, and (3) prints and saves the comparison to
`results/serving_validation/comparison.csv`. No manual path editing. If Java/Maven are already
built, add `--skip-build`.

To get `kaggle_out/` out of Kaggle: in the notebook run `!zip -r kaggle_out.zip kaggle_out`,
download `kaggle_out.zip` from the Output panel, and unzip it at the repository root.

## What it measures

`kaggle_torch_only_benchmark.py` is the **recommended** comparator. It imports **only torch** — no
transformers, no vLLM — so it cannot fail on Kaggle version mismatches. It defines a decoder-only
transformer with the operator shape of Qwen2.5-0.5B-Instruct (layers/heads/head-dim/FFN/vocab,
seeded random weights) and runs a real dynamic continuous-batching serving loop on the GPU. It is
a controlled hardware benchmark of the same per-step arithmetic Docket prices, **not** a
production engine and **not** a pretrained model. Set `DOCKET_TINY=1` for a fast smoke test.

The older `kaggle_dynamic_batching.py` (torch + transformers) also failed on a Kaggle Python 3.13
image: its `transformers` expected `torch._utils._chunk_or_narrow_cat`, which the installed torch
lacks. It is deprecated. The vLLM variant is deprecated for the reasons given below.

For reference, the earlier `kaggle_dynamic_batching.py` loop with HF Transformers was:


1. requests arrive on a fixed deterministic Poisson schedule;
2. newly arrived prompts are prefilled with a real forward pass, producing the first token;
3. every running sequence is decoded in **one** shared forward pass, with per-sequence KV caches
   padded to a common length and an explicit attention mask and position ids;
4. completed sequences leave the batch and new arrivals join at the next scheduling point.

All timings are `time.perf_counter()` around real model forward passes. This is a **reference
dynamic-batching loop, not a production engine**: no paged attention, no scheduler policy, one
backend, greedy decoding. Manuscript claims must say exactly that.

The earlier `kaggle_continuous_batching.py` (vLLM) is **deprecated**: on Kaggle Python 3.13 the
torch/vLLM version mismatch makes it fail at import, and newer vLLM drops reliable Turing support.
It is kept for reference only.

The workload is generated locally with seed 1: Poisson arrivals at `DOCKET_RATE` requests/min
over `DOCKET_HORIZON` seconds, triangular prompt and output lengths. Prompts are repeated token ids,
so prompt length is exact and content is irrelevant to serving cost.

## Run in Kaggle

Create a GPU notebook with a T4 and run one cell:

```python
!python kaggle_torch_only_benchmark.py
```

No installs, no kernel restart. Lower the cost with env vars before running, e.g.
`os.environ["DOCKET_N"] = "60"`. Outputs (under `kaggle_out/`):

| File | Contents |
|---|---|
| `workload.csv` | `request_id, arrival_s, prompt_tokens, output_tokens` |
| `torch_requests.csv` | per-request arrival, submit, first-token, completion; TTFT/E2E/TPOT; token counts |
| `torch_summary.json` | versions, GPU, model shape, completion and aggregate latency/throughput |

The script was smoke-tested locally on CPU with `DOCKET_TINY=1`: four requests with unequal
prompt lengths (5/6/6/6) prefilled and decoded together in a shared batch completed with exactly
the requested token counts, and `torch_requests.csv` / `torch_summary.json` were written correctly.

Copy `kaggle_out/` back to the local machine before running the comparison.

## Replay the identical workload through Docket

Convert the Kaggle workload to Docket's trace schema and point a scenario at it:

```python
import csv
rows = list(csv.DictReader(open("kaggle_out/workload.csv")))
with open("kaggle_out/workload_docket.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["arrival_time_s", "model_id", "input_tokens", "output_tokens",
                "service_class", "session_id"])
    for r in rows:
        w.writerow([r["arrival_s"], "qwen05b", r["prompt_tokens"], r["output_tokens"],
                    "default", ""])
```

Minimal scenario (`examples/serving_validation/scenarios/docket-vllm-workload.properties`):

```properties
experiment.name=docket-vllm-workload
experiment.durationSeconds=35
experiment.seed=1
experiment.repetitions=1
experiment.outputDir=target/experiments
metrics.samplingIntervalSeconds=0

model.id=qwen05b
model.name=Qwen2.5-0.5B-Instruct
model.architecture=dense-transformer
model.parameterCount=494M
model.layers=24
model.hiddenDimension=896
model.attentionHeads=14
model.kvHeads=2
model.headDimension=64
model.maxContextTokens=2048
model.precision=fp16
model.provenance=literature

device.id=t4
device.type=accelerator
device.memoryGiB=16
device.unusableMemoryFraction=0.05
device.memoryBandwidthGBs=33.384
device.achievedTFLOPS.fp16=7.9147
device.idlePowerWatts=10.571
device.activePowerWatts=46.15
device.kernelLaunchOverheadMs=0.02
device.provenance=measured

replicas.count=1
replica.maxBatchSize=8
replica.maxPrefillChunkTokens=512
replica.tokensPerBlock=16

workload.pattern=trace
workload.traceFile=workload_docket.csv   # overridden on the command line by run_full_comparison.py
workload.prediction=trace-observed
workload.serviceClass=default

policy.admission=unlimited
policy.routing=least-queued
policy.scheduling=fcfs

cost.model=roofline-calibrated
cost.calibration.source=Transformers static-batch T4 capture (2026-11-18); NOT vLLM
```

Then:

```bash
mvn -q test-compile
java -cp "target/classes;target/lib/*" com.mechalikh.docket.cli.Main \
  -o target/serving-validation \
  examples/serving_validation/scenarios/docket-vllm-workload.properties
```

## Compare

```bash
python examples/serving_validation/compare_to_docket.py \
  --docket target/serving-validation/docket-vllm-workload/rep01/requests.csv \
  --vllm kaggle_out/torch_requests.csv \
  --out results/serving_validation/comparison.csv
```

(The `--vllm` flag is just the comparator path; it accepts `torch_requests.csv` unchanged.)

The script prints and saves completions, TTFT p50/p95, TPOT mean, E2E p95 and throughput for both
arms with signed relative differences. Sample counts accompany every conditional latency.

## Interpretation rules (important)

1. The Docket coefficients above were fitted to a **static-batch Transformers** loop, while the
   comparator here uses a **dynamic-batching Transformers loop with manually padded KV caches**.
   A difference therefore conflates batching policy with the cost model. It is a mechanism
   comparison, not evidence that Docket predicts a production engine.
2. The comparator is a reference loop, **not** vLLM or SGLang. Do not describe it as a production
   serving-engine validation in the manuscript.
3. The workload is synthetic and the trace has fixed arrivals. Repeating the run with the same
   seed is a deterministic replay, not an independent workload sample.
4. The comparator's greedy decoding, manual KV padding and prefill-priority scheduling differ
   from Docket's analytical cost model in ways beyond batching; the comparison isolates observable
   serving behaviour, not internal state equivalence.
5. Record the exact torch version, GPU, model shape and timestamp from `torch_summary.json` in
   any manuscript table derived from this benchmark.

## Not yet done

- A production engine comparator (vLLM/SGLang) that installs reliably on the target image.
- A step-time microbenchmark for fitting Docket's coefficients to the dynamic loop.
- Any manuscript claim based on these outputs.
