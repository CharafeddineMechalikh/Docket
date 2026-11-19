#!/usr/bin/env python3
"""Kaggle T4 MULTI-MODEL benchmark for Docket's analytical cost model.

Runs four dense decoder-only models below 8B parameters on a T4:
    Qwen2.5-0.5B-Instruct, Qwen2.5-1.5B-Instruct, Qwen2.5-3B-Instruct,
    Phi-3-mini-4k-instruct (3.8B).
Run in a Kaggle GPU notebook:

    !pip -q install "transformers>=4.45"
    !python t4_kaggle_experiments.py

To run a subset, set os.environ["DOCKET_MODELS"] = "qwen05b,phi3mini" before main().

1. BATCH/CONTEXT GRID. For batch sizes 1,2,4,8; prompt lengths 256,512,1024; and decode
   contexts 64,512,2048, measure prefill and single-token decode step times with CUDA events
   (10 repetitions per point). Fits the two roofline coefficients on the batch-1 points and
   reports residuals by batch and context. This is the calibration grid the reviewer asked for.

2. MATCHED END-TO-END REPLAY. A real HuggingFace Transformers static-batch serving loop on a
   fixed workload (512-token prompts, 64-token answers, Poisson arrivals at 60/min, batch
   ceiling 8, 30 s horizon). Records per-request arrival, first-token and completion instants,
   TTFT, TPOT, E2E, throughput, completion ratio and batch-size evolution in a Docket-shaped
   requests.csv, so the simulator can be replayed on the identical workload and compared.

In a Kaggle GPU notebook (T4), run in one cell:

    !pip -q install "transformers>=4.45"
    !python t4_kaggle_experiments.py

or paste the whole file into a cell and call main(). Outputs are written to ./kaggle_out/.
Nothing here fabricates data: every number comes from torch.cuda.Event timings or NVML samples.
"""
from __future__ import annotations

import csv
import ctypes
import gc
import json
import math
import os
import random
import statistics
import threading
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, __version__ as HF_VERSION

# Four dense decoder-only models below 8B parameters, all of which fit a 14.6 GiB T4 in fp16.
# Select a subset in the notebook with: os.environ["DOCKET_MODELS"] = "qwen05b,phi3mini"
MODELS = (
    ("Qwen/Qwen2.5-0.5B-Instruct", "qwen05b"),
    ("Qwen/Qwen2.5-1.5B-Instruct", "qwen15b"),
    ("Qwen/Qwen2.5-3B-Instruct", "qwen3b"),
    ("microsoft/Phi-3-mini-4k-instruct", "phi3mini"),
)
SELECTED = tuple(
    (model_id, short) for model_id, short in MODELS
    if not os.environ.get("DOCKET_MODELS") or short in os.environ["DOCKET_MODELS"].split(",")
)
DTYPE = torch.float16
DTYPE_NAME = "fp16"
# Full grid by default. If a large model still runs close to the 14.6 GiB T4 limit, narrow it
# from the notebook, e.g. os.environ["DOCKET_BATCHES"] = "1,2,4".
BATCHES = tuple(int(x) for x in os.environ.get("DOCKET_BATCHES", "1,2,4,8").split(","))
PROMPTS = tuple(int(x) for x in os.environ.get("DOCKET_PROMPTS", "256,512,1024").split(","))
CONTEXTS = tuple(int(x) for x in os.environ.get("DOCKET_CONTEXTS", "64,512,2048").split(","))
REPEATS = 10
WARMUP = 2
DECODE_STEPS = 16
# Drive a representative load before sampling clocks/power or timing the grid. Thermal and clock
# ramp-up otherwise dominate the first batch-1 fits and make two captures disagree by ~2x.
WARMUP_SECONDS = float(os.environ.get("DOCKET_WARMUP_SECONDS", "10"))

E2E_ARRIVALS_PER_MIN = 60
E2E_PROMPT = 512
E2E_OUTPUT = 64
E2E_BATCH = 8
E2E_HORIZON_S = 30.0
E2E_SEED = 1

OUT = Path("kaggle_out")


def free_gpu_memory():
    """Release cached allocator blocks before loading the next model."""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()


def warm_up_gpu(model, vocab, device):
    """Drive a representative load so clocks and thermals settle before any timing."""
    prefill_ids = torch.randint(0, vocab, (4, 1024), device=device, dtype=torch.long)
    decode_ids = torch.randint(0, vocab, (8, 2048), device=device, dtype=torch.long)
    end = time.monotonic() + WARMUP_SECONDS
    iterations = 0
    while time.monotonic() < end or iterations == 0:
        with torch.inference_mode():
            model(input_ids=prefill_ids, use_cache=False)
            out = model(input_ids=decode_ids, use_cache=True)
            past = out.past_key_values
            token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
            for _ in range(8):
                out = model(input_ids=token, past_key_values=past, use_cache=True)
                past = out.past_key_values
                token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
        del past, token, out
        iterations += 1
    torch.cuda.synchronize()
    free_gpu_memory()
    return {"seconds": WARMUP_SECONDS, "iterations": iterations}


# ---------------------------------------------------------------------------------------------
# NVML board power on a background thread. Kaggle needs the explicit library load.
# ---------------------------------------------------------------------------------------------
class PowerSampler:
    def __init__(self):
        self.samples: list[tuple[float, float]] = []
        self.stop = threading.Event()
        self.thread: threading.Thread | None = None
        self.ok = False
        try:
            path = "/usr/local/nvidia/lib64/libnvidia-ml.so.1"
            self.nvml = ctypes.CDLL(path, mode=ctypes.RTLD_GLOBAL)
            self.nvml.nvmlInit()
            handle = ctypes.c_void_p()
            self.nvml.nvmlDeviceGetHandleByIndex(0, ctypes.byref(handle))
            self.handle = handle
            self.ok = True
        except Exception as exc:  # pragma: no cover - depends on Kaggle image
            print("NVML unavailable:", exc)

    def _watts(self) -> float:
        value = ctypes.c_uint()
        self.nvml.nvmlDeviceGetPowerUsage(self.handle, ctypes.byref(value))
        return value.value / 1000.0

    def start(self):
        if not self.ok:
            return self

        def loop():
            while not self.stop.is_set():
                try:
                    self.samples.append((time.monotonic(), self._watts()))
                except Exception:
                    break
                time.sleep(0.02)

        self.thread = threading.Thread(target=loop, daemon=True)
        self.thread.start()
        return self

    def stop_and_report(self):
        if not self.ok:
            return {}
        self.stop.set()
        if self.thread:
            self.thread.join(timeout=2)
        watts = [w for _, w in self.samples]
        return {
            "samples": len(watts),
            "mean_watts": statistics.fmean(watts),
            "sd_watts": statistics.stdev(watts) if len(watts) > 1 else 0.0,
            "min_watts": min(watts),
            "max_watts": max(watts),
        }

    def device_info(self):
        """Clock, temperature and power limit, so two captures can be compared fairly."""
        if not self.ok:
            return {}

        def query(function, argument=None):
            value = ctypes.c_uint()
            try:
                if argument is None:
                    function(self.handle, ctypes.byref(value))
                else:
                    function(self.handle, argument, ctypes.byref(value))
                return value.value
            except Exception:
                return None

        return {
            "graphics_clock_mhz": query(self.nvml.nvmlDeviceGetClockInfo, 0),
            "memory_clock_mhz": query(self.nvml.nvmlDeviceGetClockInfo, 2),
            "temperature_c": query(self.nvml.nvmlDeviceGetTemperature, 0),
            "power_limit_mw": query(self.nvml.nvmlDeviceGetPowerManagementLimit),
        }


# ---------------------------------------------------------------------------------------------
# Docket's analytical model, copied from RooflineAnalyticalCostModel and fit.py.
# ---------------------------------------------------------------------------------------------
def prefill_flops(parameters, layers, query_dim, batch, tokens, cached=0):
    return (2.0 * parameters * batch * tokens
            + 4.0 * layers * query_dim * batch * (tokens * cached + tokens * (tokens + 1) / 2.0))


def decode_flops(parameters, layers, query_dim, batch, context):
    return 2.0 * parameters * batch + 4.0 * layers * query_dim * batch * context


def prefill_bytes(weight_bytes, kv_bytes, batch, tokens, cached=0):
    return weight_bytes + kv_bytes * batch * (cached + tokens)


def decode_bytes(weight_bytes, kv_bytes, batch, context):
    # One new key and value per sequence is written; the whole context is read.
    return weight_bytes + kv_bytes * batch * context + kv_bytes * batch


def roofline(flops, byte_count, achieved_flops, bandwidth, overhead=0.0):
    return max(flops / achieved_flops, byte_count / bandwidth) + overhead


def residual_table(points, achieved_flops, bandwidth, overhead=0.0):
    def summarize(rows):
        if not rows:
            return {"n": 0}
        errors = [100.0 * (r["predicted_s"] - r["measured_s"]) / r["measured_s"] for r in rows]
        absolute = [abs(e) for e in errors]
        return {
            "n": len(errors),
            "mape_percent": statistics.fmean(absolute),
            "median_ape_percent": statistics.median(absolute),
            "max_ape_percent": max(absolute),
            "bias_percent": statistics.fmean(errors),
        }

    # Per-context breakdown only makes sense for the decode subset; when this helper is called
    # on prefill-only points the decode list is empty, so skip those keys instead of fmean([]).
    decode_points = [p for p in points if p["kind"] == "decode"]
    return {
        "all": summarize(points),
        "by_batch": {
            str(b): summarize([p for p in points if p["batch"] == b]) for b in BATCHES
        },
        "by_context": {
            str(c): summarize([p for p in decode_points if p["batch"] == 1 and p["context"] == c])
            for c in CONTEXTS
            if any(p["context"] == c for p in decode_points)
        },
    }


# ---------------------------------------------------------------------------------------------
# Timing helpers
# ---------------------------------------------------------------------------------------------
def elapsed_ms(start, end):
    torch.cuda.synchronize()
    return start.elapsed_time(end)


def time_prefill(model, vocab, batch, tokens, device, repeats=REPEATS):
    ids = torch.randint(0, vocab, (batch, tokens), device=device, dtype=torch.long)
    for _ in range(WARMUP):
        with torch.inference_mode():
            model(input_ids=ids, use_cache=False)
    torch.cuda.synchronize()
    samples = []
    for _ in range(repeats):
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        with torch.inference_mode():
            model(input_ids=ids, use_cache=False)
        end.record()
        samples.append(elapsed_ms(start, end) / 1000.0)
    return {"seconds": statistics.fmean(samples), "samples_s": samples}


def time_decode_steps(model, vocab, batch, context, device, repeats=REPEATS, steps=DECODE_STEPS):
    """Time `steps` individual one-token decode forwards after a single untimed prefill."""
    ids = torch.randint(0, vocab, (batch, max(context, 1)), device=device, dtype=torch.long)
    samples: list[float] = []
    for _ in range(repeats):
        with torch.inference_mode():
            out = model(input_ids=ids, use_cache=True)
            past = out.past_key_values
            token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
            for _step in range(steps):
                start = torch.cuda.Event(enable_timing=True)
                end = torch.cuda.Event(enable_timing=True)
                start.record()
                out = model(input_ids=token, past_key_values=past, use_cache=True)
                end.record()
                samples.append(elapsed_ms(start, end) / 1000.0)
                past = out.past_key_values
                token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
        del past, token, out
    free_gpu_memory()
    return {"seconds": statistics.fmean(samples), "samples_s": samples, "steps": steps}


# ---------------------------------------------------------------------------------------------
# Experiment 1: batch x context grid
# ---------------------------------------------------------------------------------------------
def grid_experiment(model, tokenizer, vocab, constants, device, power):
    points = []
    for batch in BATCHES:
        for tokens in PROMPTS:
            measurement = time_prefill(model, vocab, batch, tokens, device)
            points.append({
                "kind": "prefill", "batch": batch, "tokens": tokens, "context": 0,
                "measured_s": measurement["seconds"],
                "samples_s": measurement["samples_s"],
                "predicted_s": None,
            })
        for context in CONTEXTS:
            measurement = time_decode_steps(model, vocab, batch, context, device)
            points.append({
                "kind": "decode", "batch": batch, "tokens": 1, "context": context,
                "measured_s": measurement["seconds"],
                "samples_s": measurement["samples_s"],
                "predicted_s": None,
            })
    return points


def fit_and_evaluate(points, constants):
    """Fit on batch-1 prefill and batch-1 decode at context 64, then evaluate the full grid."""
    p = constants["parameters"]
    layers = constants["layers"]
    q = constants["query_dimension"]
    w = constants["weight_bytes"]
    kv = constants["kv_bytes_per_token"]

    fit_prefill = [r for r in points if r["kind"] == "prefill" and r["batch"] == 1]
    achieved_flops = sum(prefill_flops(p, layers, q, 1, r["tokens"]) for r in fit_prefill) / sum(
        r["measured_s"] for r in fit_prefill)
    fit_decode = next(r for r in points if r["kind"] == "decode" and r["batch"] == 1
                      and r["context"] == CONTEXTS[0])
    bandwidth = decode_bytes(w, kv, 1, fit_decode["context"]) / fit_decode["measured_s"]

    for r in points:
        if r["kind"] == "prefill":
            flops = prefill_flops(p, layers, q, r["batch"], r["tokens"])
            bytes_ = prefill_bytes(w, kv, r["batch"], r["tokens"])
        else:
            flops = decode_flops(p, layers, q, r["batch"], r["context"])
            bytes_ = decode_bytes(w, kv, r["batch"], r["context"])
        r["flops"] = flops
        r["bytes"] = bytes_
        r["predicted_s"] = roofline(flops, bytes_, achieved_flops, bandwidth)

    # residual_table already returns {"all": summary, "by_batch": ..., "by_context": ...}.
    # Return it directly; callers use residual["all"]["mape_percent"] etc.
    return achieved_flops, bandwidth, residual_table(points, achieved_flops, bandwidth)


# ---------------------------------------------------------------------------------------------
# Experiment 2: matched end-to-end static-batch serving loop
# ---------------------------------------------------------------------------------------------
def e2e_replay(model, tokenizer, vocab, device):
    rng = random.Random(E2E_SEED)
    arrivals = []
    t = 0.0
    while True:
        t += rng.expovariate(E2E_ARRIVALS_PER_MIN / 60.0)
        if t >= E2E_HORIZON_S:
            break
        arrivals.append(t)

    records = []
    batch_sizes = []
    clock = 0.0
    next_id = 0
    queue = arrivals[:]
    completed = 0

    while queue:
        # Admit a batch of arrivals that are already waiting at the server clock.
        admit = []
        while queue and len(admit) < E2E_BATCH and queue[0] <= clock + 1e-9:
            admit.append(queue.pop(0))
        if not admit:
            clock = queue[0]
            continue
        batch = admit
        batch_sizes.append(len(batch))

        ids = torch.randint(0, vocab, (len(batch), E2E_PROMPT), device=device, dtype=torch.long)
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        with torch.inference_mode():
            prefilled = model(input_ids=ids, use_cache=True)
        end.record()
        prefill_seconds = elapsed_ms(start, end) / 1000.0
        clock += prefill_seconds

        # Docket's convention: the prefill's last position produces the first token's logit, so the
        # first token time is prefill completion and only N-1 decode steps are charged.
        state = [{"id": next_id + i, "arrival": arrival, "prefill_done": clock,
                  "first_token": clock, "last_token": clock, "tokens": 1}
                 for i, arrival in enumerate(batch)]
        next_id += len(batch)

        past = prefilled.past_key_values
        token = prefilled.logits[:, -1, :].argmax(dim=-1, keepdim=True)
        for _ in range(E2E_OUTPUT - 1):
            start = torch.cuda.Event(enable_timing=True)
            end = torch.cuda.Event(enable_timing=True)
            start.record()
            with torch.inference_mode():
                out = model(input_ids=token, past_key_values=past, use_cache=True)
            end.record()
            clock += elapsed_ms(start, end) / 1000.0
            past = out.past_key_values
            token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
            for row in state:
                row["tokens"] += 1
                if row["first_token"] is None:
                    row["first_token"] = clock
                row["last_token"] = clock

        for row in state:
            row["e2e"] = row["last_token"] - row["arrival"]
            row["ttft"] = row["first_token"] - row["arrival"]
            row["tpot"] = ((row["last_token"] - row["first_token"]) / (E2E_OUTPUT - 1)
                           if E2E_OUTPUT > 1 else 0.0)
            records.append(row)
        completed += len(state)
        del past, prefilled, token, out, state
        free_gpu_memory()

    generated = completed * E2E_OUTPUT
    return {
        "policy": "static-batch, prefill then decode, no preemption (real Transformers loop)",
        "workload": {
            "arrival_process": "poisson", "rate_per_minute": E2E_ARRIVALS_PER_MIN,
            "prompt_tokens": E2E_PROMPT, "output_tokens": E2E_OUTPUT,
            "batch_ceiling": E2E_BATCH, "horizon_s": E2E_HORIZON_S, "seed": E2E_SEED,
        },
        "records": records,
        "summary": {
            "offered": len(arrivals), "completed": completed,
            "completion_ratio": completed / len(arrivals) if arrivals else 0.0,
            "tokens_generated": generated,
            "throughput_tokens_per_s": generated / clock if clock else 0.0,
            "simulated_duration_s": clock,
            "ttft_mean_s": statistics.fmean(r["ttft"] for r in records),
            "ttft_p99_s": percentile([r["ttft"] for r in records], 99),
            "e2e_mean_s": statistics.fmean(r["e2e"] for r in records),
            "e2e_p99_s": percentile([r["e2e"] for r in records], 99),
            "tpot_mean_s": statistics.fmean(r["tpot"] for r in records),
            "batch_mean": statistics.fmean(batch_sizes),
            "batch_peak": max(batch_sizes),
            "batch_sizes": batch_sizes,
        },
    }


def percentile(values, q):
    ordered = sorted(values)
    k = (len(ordered) - 1) * q / 100.0
    lo = math.floor(k)
    hi = math.ceil(k)
    return ordered[lo] if lo == hi else ordered[lo] * (hi - k) + ordered[hi] * (k - lo)


def write_e2e_csv(e2e, short):
    OUT.mkdir(exist_ok=True)
    path = OUT / f"{short}_e2e_requests.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["request_id", "arrival_s", "prefill_done_s", "first_token_s",
                         "last_token_s", "ttft_s", "tpot_s", "e2e_s", "output_tokens"])
        for r in e2e["records"]:
            writer.writerow([r["id"]] + [f"{r[key]:.6f}" for key in
                                          ("arrival", "prefill_done", "first_token",
                                           "last_token", "ttft", "tpot", "e2e")]
                            + [r["tokens"]])
    print("wrote", path.resolve())


# ---------------------------------------------------------------------------------------------
def benchmark_model(model_id, short, device, props):
    """Runs both experiments for one model and returns a row for the combined summary."""
    print("\n" + "=" * 78)
    print(f"MODEL {short}: {model_id}")
    print("=" * 78)
    free_gpu_memory()  # no previous model's cached blocks may survive into this load
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = AutoModelForCausalLM.from_pretrained(
        model_id, torch_dtype=DTYPE, low_cpu_mem_usage=True).to(device).eval()
    cfg = model.config
    parameters = sum(p.numel() for p in model.parameters())
    layers = cfg.num_hidden_layers
    q_heads = cfg.num_attention_heads
    kv_heads = getattr(cfg, "num_key_value_heads", q_heads)
    head_dim = getattr(cfg, "head_dim", cfg.hidden_size // q_heads)
    context_limit = int(getattr(cfg, "max_position_embeddings", 4096))
    bytes_each = 2
    constants = {
        "parameters": parameters, "layers": layers, "query_heads": q_heads,
        "kv_heads": kv_heads, "head_dim": head_dim,
        "query_dimension": q_heads * head_dim, "kv_dimension": kv_heads * head_dim,
        "weight_bytes": parameters * bytes_each,
        "kv_bytes_per_token": 2 * layers * kv_heads * head_dim * bytes_each,
    }
    vocab = model.get_input_embeddings().weight.shape[0]
    print(f"  {parameters:,} parameters, {layers} layers, {q_heads} query heads, "
          f"{kv_heads} KV heads, context {context_limit}")

    print(f"  --- warming up for {WARMUP_SECONDS:.0f} s ---")
    warmup = warm_up_gpu(model, vocab, device)
    power = PowerSampler().start()
    device_state = power.device_info()
    time.sleep(3.0)
    idle = power.stop_and_report()
    power = PowerSampler().start()

    print("  --- batch x context grid ---")
    points = grid_experiment(model, tokenizer, vocab, constants, device, power)
    active = power.stop_and_report()
    achieved_flops, bandwidth, residual = fit_and_evaluate(points, constants)
    print(f"  fit: {achieved_flops / 1e12:.4f} TFLOP/s, {bandwidth / 1e9:.3f} GB/s")
    print(f"  residuals: MAPE {residual['all']['mape_percent']:.1f}%, "
          f"median {residual['all']['median_ape_percent']:.1f}%, "
          f"max {residual['all']['max_ape_percent']:.1f}%, "
          f"bias {residual['all']['bias_percent']:+.1f}%")

    grid = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "engine": f"HuggingFace Transformers {HF_VERSION}, PyTorch {torch.__version__}",
        "device": torch.cuda.get_device_name(0),
        "gpu_memory_gib": round(props.total_memory / 1024 ** 3, 2),
        "model": model_id, "short_name": short, "precision": DTYPE_NAME,
        "constants": constants,
        "settings": {"batches": BATCHES, "prompts": PROMPTS, "contexts": CONTEXTS,
                     "repeats": REPEATS, "decode_steps_per_sample": DECODE_STEPS},
        "warmup": warmup,
        "device_state_after_warmup": device_state,
        "fit": {"achieved_flops": achieved_flops,
                "effective_bandwidth_bytes_s": bandwidth},
        "power": {"idle": idle, "active": active},
        "residuals": residual,
        "points": points,
    }
    grid_path = OUT / f"{short}_batch_context_grid.json"
    grid_path.write_text(json.dumps(grid, indent=2), encoding="utf-8")
    print("  wrote", grid_path.resolve())
    # Console JSON: everything except the raw per-point sample arrays, which stay in the file.
    console_grid = {k: v for k, v in grid.items() if k != "points"}
    console_grid["points"] = [
        {k: v for k, v in p.items() if k != "samples_s"} for p in points
    ]
    print(f"\n--- GRID_JSON {short} ---")
    print(json.dumps(console_grid, indent=2))
    print(f"--- END GRID_JSON {short} ---\n")

    print("  --- matched end-to-end replay ---")
    e2e = e2e_replay(model, tokenizer, vocab, device)
    write_e2e_csv(e2e, short)
    e2e_path = OUT / f"{short}_e2e_replay.json"
    e2e_path.write_text(json.dumps(e2e, indent=2), encoding="utf-8")
    print("  wrote", e2e_path.resolve())
    print(f"\n--- E2E_JSON {short} ---")
    print(json.dumps(e2e, indent=2))
    print(f"--- END E2E_JSON {short} ---\n")

    scenario = OUT / f"{short}_matched_scenario.properties"
    scenario.write_text(
        "experiment.durationSeconds=30\nexperiment.seed=1\nexperiment.repetitions=20\n"
        f"model.id={short}\nmodel.parameterCount={parameters}\n"
        f"model.layers={layers}\nmodel.hiddenDimension={cfg.hidden_size}\n"
        f"model.attentionHeads={q_heads}\nmodel.kvHeads={kv_heads}\n"
        f"model.headDimension={head_dim}\nmodel.maxContextTokens={context_limit}\n"
        f"model.precision={DTYPE_NAME}\n"
        "device.id=t4\ndevice.memoryBandwidthGBs=%.3f\ndevice.achievedTFLOPS.fp16=%.4f\n"
        "replicas.count=1\nreplica.maxBatchSize=8\nreplica.maxPrefillChunkTokens=512\n"
        "workload.pattern=poisson\nworkload.ratePerMinute=60\n"
        "workload.inputDistribution.name=constant\nworkload.inputDistribution.value=512\n"
        "workload.outputDistribution.name=constant\nworkload.outputDistribution.value=64\n"
        "workload.maxOutputTokens=64\nworkload.prediction=oracle\n"
        "cost.model=roofline-calibrated\n"
        f"cost.calibration.source=Transformers on Kaggle T4, {short}, matched replay 2026\n"
        % (bandwidth / 1e9, achieved_flops / 1e12),
        encoding="utf-8")
    print("  wrote", scenario.resolve())

    summary = e2e["summary"]
    row = [short, model_id, parameters, f"{achieved_flops / 1e12:.4f}",
           f"{bandwidth / 1e9:.3f}", f"{residual['all']['mape_percent']:.2f}",
           f"{residual['all']['median_ape_percent']:.2f}",
           f"{residual['all']['max_ape_percent']:.2f}",
           f"{residual['all']['bias_percent']:+.2f}",
           summary["offered"], summary["completed"],
           f"{summary['ttft_mean_s']:.6f}", f"{summary['ttft_p99_s']:.6f}",
           f"{summary['e2e_mean_s']:.6f}", f"{summary['tpot_mean_s']:.6f}",
           f"{summary['throughput_tokens_per_s']:.3f}"]

    print(f"\n--- MODEL_RESULT_JSON {short} ---")
    print(json.dumps({"short": short, "model": model_id, "status": "ok",
                      "parameters": parameters,
                      "fit": {"achieved_tflops": achieved_flops / 1e12,
                              "effective_gbs": bandwidth / 1e9},
                      "residuals": residual["all"],
                      "e2e": summary}, indent=2))
    print(f"--- END MODEL_RESULT_JSON {short} ---\n")

    del model, tokenizer
    free_gpu_memory()
    return row


def main():
    if not torch.cuda.is_available():
        raise SystemExit("No CUDA GPU. Run this in a Kaggle GPU notebook with T4 enabled.")
    OUT.mkdir(exist_ok=True)
    torch.manual_seed(0)
    device = torch.device("cuda")
    props = torch.cuda.get_device_properties(0)
    print(f"Device: {torch.cuda.get_device_name(0)}, {props.total_memory / 1024**3:.1f} GiB")
    print(f"Engine: Transformers {HF_VERSION}, PyTorch {torch.__version__}")
    print(f"Models: {', '.join(short for _, short in SELECTED)}")

    header = ["short", "model", "parameters", "achieved_tflops", "effective_gbs",
              "mape_percent", "median_ape_percent", "max_ape_percent", "bias_percent",
              "offered", "completed", "ttft_mean_s", "ttft_p99_s", "e2e_mean_s",
              "tpot_mean_s", "throughput_tokens_per_s"]
    summary_path = OUT / "all_models_summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        handle.flush()
        for model_id, short in SELECTED:
            try:
                row = benchmark_model(model_id, short, device, props)
            except Exception as exc:
                print(f"MODEL {short} FAILED: {type(exc).__name__}: {exc}")
                traceback.print_exc()
                row = [short, model_id, "ERROR", type(exc).__name__, str(exc)[:200]]
                print(f"\n--- MODEL_RESULT_JSON {short} ---")
                print(json.dumps({"short": short, "model": model_id, "status": "failed",
                                  "error": f"{type(exc).__name__}: {exc}"}, indent=2))
                print(f"--- END MODEL_RESULT_JSON {short} ---\n")
            writer.writerow(row)
            handle.flush()  # never leave a file with only a header after a mid-run failure
            free_gpu_memory()  # barrier between every model, success or failure

    print("\nwrote", summary_path.resolve())
    print("Done. Attach kaggle_out/* to the revision.")


if __name__ == "__main__":
    main()
