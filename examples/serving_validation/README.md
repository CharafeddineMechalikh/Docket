# External continuous-batching comparator (Kaggle T4)

## Status

**Code only — not yet run.** This directory contains a reproducible benchmark that can be run on
a Kaggle T4 to obtain the comparison the manuscript currently does not have. No number produced
by it has been copied into the paper. Do not write a reviewer response claiming validation until
the outputs are committed and `compare_to_docket.py` has been run.

## What it measures

`kaggle_continuous_batching.py` replays one deterministic synthetic workload through **vLLM's
asynchronous engine** (a production continuous-batching serving engine) on one Kaggle T4. It
streams each request to capture the first-token and completion instants, and writes a
Docket-shaped `vllm_requests.csv`.

The workload is generated locally with seed 1: Poisson arrivals at `DOCKET_RATE` requests/min
over `DOCKET_HORIZON` seconds, triangular prompt and output lengths. Prompts are repeated token
ids passed to vLLM as `prompt_token_ids`, so prompt length is exact and content is irrelevant to
serving cost. `ignore_eos=True` forces the requested output length so completion is comparable.

This addresses the specific gap in the review: the existing T4 script uses a **matched static-batch
Transformers loop**, not a continuous-batching engine, and the paper explicitly says no vLLM or
SGLang comparison is claimed.

## Run in Kaggle

Create a GPU notebook with a T4. **On a Python 3.13 image** use three cells:

```python
# Cell 1 — matched torch/vLLM pair (use %pip, not !pip)
%pip install --upgrade "torch==2.8.0" "transformers>=4.45" "vllm"
```

Restart the kernel (`Runtime > Restart`), then:

```python
# Cell 2
!python kaggle_continuous_batching.py
```

The old pin `vllm==0.6.6.post1` has no Python 3.13 wheel. If pip leaves a newer vLLM next to an
older torch, vLLM's import-time `env_override` patches `torch._config.Config` and the notebook
fails with `TypeError: Config() got an unexpected keyword argument 'deprecated'`. Upgrading torch
to 2.8+ **together with** vLLM, then restarting the kernel, fixes it. The script now prints a
preflight version line and raises a clear install message if the import still fails.

On a **Python 3.11/3.12** image the older pin still works:

```python
%pip install "vllm==0.6.6.post1" "transformers>=4.45"
```

T4 is compute capability 7.5 (Turing); `enforce_eager=True` avoids CUDA-graph capture problems.
Engine and sampling arguments are filtered against the installed vLLM version's accepted fields,
so removed keys (e.g. `disable_log_stats`) are dropped rather than causing a `TypeError`.

Outputs (under `kaggle_out/`):

| File | Contents |
|---|---|
| `workload.csv` | `request_id, arrival_s, prompt_tokens, output_tokens` |
| `vllm_requests.csv` | per-request arrival, submit, first-token, completion; TTFT/E2E/TPOT; token counts |
| `vllm_summary.json` | versions, GPU, environment, completion and aggregate latency/throughput |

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

devices=t4
device.t4.type=accelerator
device.t4.memoryGiB=16
device.t4.memoryBandwidthGBs=33.384
device.t4.achievedTFLOPS.fp16=7.9147
device.t4.idlePowerWatts=10.571
device.t4.activePowerWatts=46.15
device.t4.kernelLaunchOverheadMs=0.02
device.t4.provenance=measured

replicas.count=1
replica.maxBatchSize=64
replica.maxPrefillChunkTokens=512
replica.tokensPerBlock=16

workload.pattern=trace
workload.traceFile=kaggle_out/workload_docket.csv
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
  --vllm kaggle_out/vllm_requests.csv \
  --out results/serving_validation/comparison.csv
```

The script prints and saves completions, TTFT p50/p95, TPOT mean, E2E p95 and throughput for both
arms with signed relative differences. Sample counts accompany every conditional latency.

## Interpretation rules (important)

1. The Docket coefficients above were fitted to a **static-batch Transformers** loop, not to
   vLLM. A difference therefore conflates backend behaviour with the cost model. It is a
   mechanism comparison, not evidence that Docket predicts vLLM latency.
2. To make a predictive claim, first fit Docket's coefficients from vLLM step timings. This
   script does not yet measure those timings; adding a vLLM step-time microbenchmark is a
   separate extension.
3. The workload is synthetic and the trace has fixed arrivals. Repeating the run with the same
   seed is a deterministic replay, not an independent workload sample.
4. vLLM's scheduler, chunked-prefill policy and KV-cache management differ from Docket's
   prefill-priority serial loop. The comparison isolates observable serving behaviour, not
   internal state equivalence.
5. Record the exact vLLM version, GPU and timestamp from `vllm_summary.json` in any manuscript
   table derived from this benchmark.

## Not yet done

- SGLang arm (optional; would require a second pinned install and a separate output directory).
- vLLM step-time microbenchmark for calibrating Docket's coefficients to vLLM.
- Any manuscript claim based on these outputs.
