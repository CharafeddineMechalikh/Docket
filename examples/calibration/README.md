# One engine, one device, measured

Every other scenario in this repository is priced by coefficients chosen by hand. This example
replaces them with two figures fitted to a real serving engine on a real device, and checks that
the simulator reproduces the benchmark it was fitted to.

The first device is the laptop CPU that ran the original benchmark; a second capture below fits the
same model on one Tesla T4. Both keep to batch 1 and a short context, because the coefficients are
device-wide and can only be trusted as far as the benchmark and the scenario resemble each other.
Each section states exactly what was measured and what the result does not cover.

```mermaid
flowchart LR
  A[llama.cpp build] --> B[llama-bench sweep]
  B --> C[measurements/*.json]
  C --> D[fit.py]
  D --> E[achieved FLOPS<br/>effective bandwidth]
  E --> F[scenario]
  F --> G[docket run]
  G --> H[measured provenance]
```

## What was measured

| Item | Value |
|---|---|
| Engine | llama.cpp b12014, CPU backend, `llama-bench.exe` |
| Device | Intel Core i7-8550U, 4 physical cores, 4 threads, 1.8 GHz base |
| Memory | 7.84 GiB, no discrete GPU |
| Model | Qwen2.5-0.5B-Instruct, f16 GGUF, 494,032,768 parameters, 988,208,640 bytes |
| Model SHA-256 | `f1ad9d1174ce6ab47b584d522634c47e411b75bffdffd9a4e106e21e882392e5` |
| Date | 2026-10-30 |
| Repetitions | 5 per point, fresh process, machine idle for one minute before the sweep |

The model is small because no GPU is available and a larger one would not run here. Its
dimensions were read from the GGUF header (parameter count, layer count, tensor shapes) and match
Qwen's published `config.json`: 24 layers, hidden width 896, 14 query heads, 2 key-value heads of
width 64, feed-forward width 4,864, vocabulary 151,936, context 32,768.

Commands, run from the repository root after the build and model are in `target/calibration/`:

```bash
target/calibration/llama/llama-bench.exe -m target/calibration/qwen05b-f16.gguf \
    -p 256,512,1024 -n 128 -d 0 -t 4 -r 5 --prio 2 --delay 5 -o json \
    > examples/calibration/measurements/llama-bench-laptop-cpu-2026-10-30.json

target/calibration/llama/llama-bench.exe -m target/calibration/qwen05b-f16.gguf \
    -p 0 -n 128 -d 0,512,2048 -t 4 -r 5 --prio 2 -o json \
    > examples/calibration/measurements/llama-bench-depth-laptop-cpu-2026-10-30.json
```

The raw captures are committed. `fit.py` reads the first one and prints the two coefficients:

```text
prefill   256 tokens :   86.23 tok/s,   2.9688 s
prefill   512 tokens :   88.05 tok/s,   5.8146 s
prefill  1024 tokens :   83.28 tok/s,  12.2956 s
decode depth    0      :   10.21 tok/s
achieved FLOPS            : 8.6811e+10  (0.0868 TFLOPS)
effective bandwidth       : 1.009595e+10  (10.096 GB/s)
```

Prefill is compute-bound, so the achieved throughput is the total prefill work divided by the
total prefill time. Decode at batch 1 is memory-bound, so the bandwidth is the bytes one step
moves (weights plus the cache read and write) divided by the measured time per token. Both are
effective figures: they absorb the backend's kernel efficiency instead of describing a datasheet.

The spread is not negligible. Prefill samples ranged from 83.0 to 89.2 tokens/s and decode from
9.9 to 10.7 tokens/s across the five repetitions, which is normal for a 15 W mobile CPU with no
usable thermal telemetry. The fit uses the mean of the five, not the best sample.

## What the simulator reproduces

`scenarios/laptop-cpu-qwen05b.properties` declares the measured model dimensions, the measured
device coefficients, `cost.model=roofline-calibrated`, and the benchmark as
`cost.calibration.source`. It offers three requests with a 512-token prompt and a 64-token output,
thirty seconds apart, so every request is alone on the device and nothing queues.

| Point | Measured | Simulated | Difference |
|---|---|---|---|
| Prefill 256 tokens | 2.9688 s | 2.9467 s | -0.7% |
| Prefill 512 tokens | 5.8146 s | 5.9584 s | +2.5% |
| Prefill 1024 tokens | 12.2956 s | 12.1765 s | -1.0% |
| Batch-1 decode, context 63 | 0.09795 s | 0.09794 s | 0.0% |
| Batch-1 decode, context 512 | 0.1126 s | 0.09849 s | -12.5% |

The first four rows are inside the fitted range and agree. The last row is outside it and does
not: llama.cpp's attention kernel on this CPU slows down with context far more than the roofline's
bandwidth term predicts, because the model charges the cache read at the same effective bandwidth
as the weights while the CPU backend does not achieve that on strided key-value reads. The
scenario therefore warns on every estimate, and the page says it rather than hiding it.

The console of the committed run:

```text
cost model           : roofline-calibrated, measured, calibrated on llama.cpp b12014, ...
overall provenance   : measured
rep      offered completed  success  ttft p50  ttft p99   e2e p99   tpot p99  goodput  tokens/s energy J
1              3         3   1.0000    5.9584    5.9584   12.1657   0.09853     0.0000      2.1      0.00
```

`overall provenance : measured` is the point of the example. The same profiles priced by
`roofline-analytical` report `synthetic`, which the unit tests pin.

## Power

The energy model needs the power the machine draws when the replica is idle and when it is busy.
The plan is to measure both from the battery discharge rate with the laptop unplugged, so the
figure would be whole-system: CPU, screen and everything else. That is the right unit for a
single-device deployment and the wrong unit for a GPU server, where the device is one card among
many.

`measure_power.py` records both points:

```bash
python examples/calibration/measure_power.py idle --seconds 60
python examples/calibration/measure_power.py load --seconds 90
```

No whole-system capture is available for the laptop: it runs on AC and the script refuses to record
a discharge rate while `PowerOnline` is true. Its two power figures remain zero and its energy column
is zero; this example calibrates service time only.

The GPU capture has device-level power, sampled on a background thread so the cadence is the same in
both phases (`measurements/t4-power-threaded-2026-11-18.json`). Idle is 10.571 W (371 samples, SD
0.472). A fit workload of six 128-token generations from 512-token prompts drew 46.15 W (408 samples,
SD 5.191) over 21.746 s, giving 1003.58 J measured. A different held-out workload of four 256-token
generations from 256-token prompts drew 40.787 W (543 samples, SD 1.732) over 29.039 s, giving 1184.39
J measured. Applying the two-level model with the fit workload's active watts predicts 1340.15 J for
the held-out workload, a **13.15% overestimate**: the active level is not constant across workloads,
and the model's single active wattage cannot express that. The error is reported rather than fitted
away. The fit watts are declared in `t4-gpu-qwen05b.properties`, whose energy column is now nonzero.
These are GPU board Watts, not whole-system Watts, so they fit the `device` abstraction but cannot be
compared with a battery discharge figure. The validation is at the device-power level; it does not
validate Docket's predicted energy for the scenario's request stream, which is a different workload.

## A second capture on one GPU

`examples/calibration/gpu_benchmark.py` measures the same two coefficients with HuggingFace
Transformers on a CUDA GPU. It ran on Kaggle with a T4x2 allocation but used `cuda:0` only, so the
result describes **one Tesla T4** (14.56 GiB). The model is the same Qwen2.5-0.5B-Instruct in fp16;
the engine is Transformers 5.20.2 with PyTorch 2.11.0+cu130; the date is 2026-11-18. Two runs, one
with 5 repetitions in fixed order and one with 10 in shuffled order, produced the same pattern, so
the residuals below are systematic rather than warm-up noise. The raw capture is in
`measurements/hf-transformers-t4-2026-11-18.json`.

| Item | Value |
|---|---|
| Prefill 256 / 512 / 1024 tokens | 7,128 / 9,892 / 7,134 tokens/s |
| Decode batch 1, depth 0 / 512 / 2048 | 33.76 / 32.98 / 30.32 tokens/s |
| Achieved throughput | 7.9147 TFLOPS |
| Effective bandwidth | 33.384 GB/s (about one tenth of the T4's ~320 GB/s HBM) |

`scenarios/t4-gpu-qwen05b.properties` declares those coefficients, `cost.model=roofline-calibrated`
and the benchmark in `cost.calibration.source`; its console prints `overall provenance : measured`.
The committed run offers three 512-token prompts with 64-token answers, thirty seconds apart.

| Point | Measured | Simulated | Difference |
|---|---:|---:|---:|
| Prefill 256 tokens | 0.0359 s | 0.0323 s | −10.0% |
| Prefill 512 tokens | 0.0518 s | 0.0653 s | **+26.1%** |
| Prefill 1024 tokens | 0.1435 s | 0.1335 s | −6.9% |
| Batch-1 decode, depth 0 | 0.0296 s | 0.0296 s | +0.1% |
| Batch-1 decode, depth 512 | 0.0303 s | 0.0298 s | −1.6% |
| Batch-1 decode, depth 2048 | 0.0330 s | 0.0304 s | −8.0% |

The decode side reproduces within two percent inside the fitted range and degrades by eight percent
outside it, as the CPU fit does. Prefill does not: at 512 tokens the backend reaches about 10.0
TFLOPS while 256 and 1024 tokens reach 7.1 and 7.4, a kernel regime the single roofline coefficient
cannot express. The capture reports that 26% residual instead of fitting it away, and the scenario
keeps the 512-token point as the dressed workload so the artifact carries the caveat.

## Limits

- One engine, one device, one model per capture. The coefficients are effective figures for each
  combination; applying them to another model, backend or card is an assumption the calibrated model
  warns about.
- Batch 1 and short context. Both scenarios keep to the fitted regime, and the tables above show
  what happens when they do not.
- The GPU bandwidth is an **engine-effective** rate, about one tenth of the T4's datasheet HBM
  bandwidth. It absorbs the Python decode loop's per-token overhead and must not be read as a device
  bandwidth or used to price another engine, another batch size or a wider context.
- Kaggle offered two T4s; only `cuda:0` was used. The figure describes one card, not the pair.
- Power coefficients stay at zero in both scenarios: the laptop runs on AC and the notebook had no
  telemetry, so neither capture calibrates energy.
- The model is a 0.5B decoder. Nothing in the fit depends on model size, but the fitted throughput
  includes the backend's efficiency at this size, and that efficiency is not constant.
