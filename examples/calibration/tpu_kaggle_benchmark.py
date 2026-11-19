#!/usr/bin/env python3
"""Kaggle TPU benchmark for Docket's analytical cost model.

Runs on a Kaggle TPU VM (v3-8 / v4-8) with torch_xla:

    !pip -q install "transformers>=4.45"
    !python tpu_kaggle_benchmark.py

This is a timing study only. TPUs do not expose a reliable board-power counter through NVML, so no
power or energy numbers are fabricated; the JSON says power is unavailable. The script measures:

1. BATCH x CONTEXT GRID. Prefill forwards for batch 1/2/4/8 at prompt lengths 256/512/1024, and
   decode steps at contexts 64/512/2048. Every call is followed by xm.mark_step() and
   xm.wait_device_ops(), so the wall clock covers the compiled XLA execution rather than graph
   capture. Each shape is compiled once in a discarded warm-up pass, then timed in a second pass.

2. MATCHED STATIC-BATCH REPLAY. Poisson arrivals at 60/min, 512-token prompts, 64-token answers,
   batch ceiling 8, 30 s horizon. The server waits until eight requests are queued, prefills them
   in one XLA step, then runs 63 decode steps, recording arrival, first-token and completion
   instants. First token is at prefill completion, matching the paper's convention.

Outputs (./kaggle_out/):
    tpu_batch_context_grid.json   all samples, fitted coefficients, residual statistics
    tpu_e2e_replay.json           summary and per-request records
    tpu_e2e_requests.csv          per-request timestamps in a Docket-shaped CSV
    tpu_matched_scenario.properties  Docket scenario with the same workload and fitted device
"""
from __future__ import annotations

import csv
import json
import math
import random
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import torch

try:
    import torch_xla
    import torch_xla.core.xla_model as xm
except ImportError as exc:  # pragma: no cover - only reachable outside a TPU VM
    raise SystemExit("torch_xla is required. Run this on a Kaggle TPU VM.") from exc

from transformers import AutoModelForCausalLM, AutoTokenizer, __version__ as HF_VERSION

MODEL_ID = "Qwen/Qwen2.5-0.5B-Instruct"
DTYPE = torch.bfloat16          # TPU's native reduced precision
DTYPE_NAME = "bf16"
BATCHES = (1, 2, 4, 8)
PROMPTS = (256, 512, 1024)
CONTEXTS = (64, 512, 2048)
STEPS = 16
TIMED_PASSES = 3

E2E_ARRIVALS_PER_MIN = 60
E2E_PROMPT = 512
E2E_OUTPUT = 64
E2E_BATCH = 8
E2E_HORIZON_S = 30.0
E2E_SEED = 1

OUT = Path("kaggle_out")


def sync():
    """Close the XLA graph and wait until the device has really finished it."""
    xm.mark_step()
    xm.wait_device_ops()


# ---------------------------------------------------------------------------------------------
# Docket's arithmetic (same as RooflineAnalyticalCostModel and fit.py)
# ---------------------------------------------------------------------------------------------
def prefill_flops(parameters, layers, query_dim, batch, tokens, cached=0):
    return (2.0 * parameters * batch * tokens
            + 4.0 * layers * query_dim * batch * (tokens * cached + tokens * (tokens + 1) / 2.0))


def decode_flops(parameters, layers, query_dim, batch, context):
    return 2.0 * parameters * batch + 4.0 * layers * query_dim * batch * context


def prefill_bytes(weight_bytes, kv_bytes, batch, tokens, cached=0):
    return weight_bytes + kv_bytes * batch * (cached + tokens)


def decode_bytes(weight_bytes, kv_bytes, batch, context):
    return weight_bytes + kv_bytes * batch * context + kv_bytes * batch


def roofline(flops, byte_count, achieved_flops, bandwidth):
    return max(flops / achieved_flops, byte_count / bandwidth)


def residuals(points, achieved_flops, bandwidth, constants):
    def summarize(rows):
        errors = [100.0 * (r["predicted_s"] - r["measured_s"]) / r["measured_s"] for r in rows]
        absolute = [abs(e) for e in errors]
        return {
            "n": len(errors),
            "mape_percent": statistics.fmean(absolute),
            "median_ape_percent": statistics.median(absolute),
            "max_ape_percent": max(absolute),
            "bias_percent": statistics.fmean(errors),
        }

    p, layers, q = constants["parameters"], constants["layers"], constants["query_dimension"]
    w, kv = constants["weight_bytes"], constants["kv_bytes_per_token"]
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

    return {
        "all": summarize(points),
        "prefill": summarize([r for r in points if r["kind"] == "prefill"]),
        "decode": summarize([r for r in points if r["kind"] == "decode"]),
        "by_batch": {
            str(b): summarize([r for r in points if r["batch"] == b]) for b in BATCHES
        },
        "by_context": {
            str(c): summarize([r for r in points if r["kind"] == "decode" and r["context"] == c])
            for c in CONTEXTS
        },
    }


# ---------------------------------------------------------------------------------------------
# XLA timing helpers
# ---------------------------------------------------------------------------------------------
def timed_forward(model, ids, past=None):
    """Times one XLA forward. The first call on a new shape compiles; callers warm up first."""
    with torch.inference_mode():
        if past is None:
            start = time.perf_counter()
            out = model(input_ids=ids, use_cache=False)
            sync()
            elapsed = time.perf_counter() - start
        else:
            start = time.perf_counter()
            out = model(input_ids=ids, past_key_values=past, use_cache=True)
            sync()
            elapsed = time.perf_counter() - start
    return out, elapsed


def measure_prefill(model, vocab, batch, tokens, device):
    ids = torch.randint(0, vocab, (batch, tokens), device=device, dtype=torch.long)
    for _ in range(2):
        timed_forward(model, ids)
    samples = [timed_forward(model, ids)[1] for _ in range(TIMED_PASSES)]
    return {"seconds": statistics.fmean(samples), "samples_s": samples}


def measure_decode(model, vocab, batch, context, device, steps=STEPS):
    """Times one decode step at each of `steps` growing contexts.

    Each step has a different KV-cache shape, so XLA compiles it once. A discarded warm-up pass
    triggers those compilations; the timed pass then executes the cached graphs.
    """
    timed: list[float] = []

    for _pass in range(TIMED_PASSES + 1):
        ids = torch.randint(0, vocab, (batch, context), device=device, dtype=torch.long)
        with torch.inference_mode():
            prefilled = model(input_ids=ids, use_cache=True)
            sync()
        past = prefilled.past_key_values
        token = prefilled.logits[:, -1, :].argmax(dim=-1, keepdim=True)
        sync()
        this_pass = []
        for _step in range(steps):
            with torch.inference_mode():
                start = time.perf_counter()
                out = model(input_ids=token, past_key_values=past, use_cache=True)
                sync()
                this_pass.append(time.perf_counter() - start)
                past = out.past_key_values
                token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
                sync()
        if _pass > 0:
            timed.extend(this_pass)
        del past
    return {"seconds": statistics.fmean(timed), "samples_s": timed, "steps": steps}


# ---------------------------------------------------------------------------------------------
# Experiment 1: grid
# ---------------------------------------------------------------------------------------------
def grid_experiment(model, vocab, device):
    points = []
    for batch in BATCHES:
        for tokens in PROMPTS:
            result = measure_prefill(model, vocab, batch, tokens, device)
            points.append({
                "kind": "prefill", "batch": batch, "tokens": tokens, "context": 0,
                "measured_s": result["seconds"], "samples_s": result["samples_s"],
            })
        for context in CONTEXTS:
            result = measure_decode(model, vocab, batch, context, device)
            points.append({
                "kind": "decode", "batch": batch, "tokens": 1, "context": context,
                "measured_s": result["seconds"], "samples_s": result["samples_s"],
            })
    return points


# ---------------------------------------------------------------------------------------------
# Experiment 2: static-batch serving loop
# ---------------------------------------------------------------------------------------------
def percentile(values, q):
    ordered = sorted(values)
    k = (len(ordered) - 1) * q / 100.0
    lo, hi = math.floor(k), math.ceil(k)
    return ordered[lo] if lo == hi else ordered[lo] * (hi - k) + ordered[hi] * (k - lo)


def e2e_replay(model, vocab, device):
    rng = random.Random(E2E_SEED)
    arrivals = []
    t = 0.0
    while True:
        t += rng.expovariate(E2E_ARRIVALS_PER_MIN / 60.0)
        if t >= E2E_HORIZON_S:
            break
        arrivals.append(t)

    records: list[dict] = []
    batches: list[int] = []
    queue = arrivals[:]
    clock = 0.0
    next_id = 0

    while len(queue) >= E2E_BATCH:
        batch = [queue.pop(0) for _ in range(E2E_BATCH)]
        batches.append(len(batch))

        ids = torch.randint(0, vocab, (len(batch), E2E_PROMPT), device=device, dtype=torch.long)
        with torch.inference_mode():
            start = time.perf_counter()
            prefilled = model(input_ids=ids, use_cache=True)
            sync()
            prefill_seconds = time.perf_counter() - start
        clock += prefill_seconds

        state = [{"id": next_id + i, "arrival": arrival,
                  "prefill_done": clock, "first_token": clock,
                  "last_token": clock, "tokens": 1}
                 for i, arrival in enumerate(batch)]
        next_id += len(batch)
        past = prefilled.past_key_values
        token = prefilled.logits[:, -1, :].argmax(dim=-1, keepdim=True)

        for _ in range(E2E_OUTPUT - 1):
            with torch.inference_mode():
                start = time.perf_counter()
                out = model(input_ids=token, past_key_values=past, use_cache=True)
                sync()
                clock += time.perf_counter() - start
                past = out.past_key_values
                token = out.logits[:, -1, :].argmax(dim=-1, keepdim=True)
                sync()
            for row in state:
                row["tokens"] += 1
                row["last_token"] = clock

        for row in state:
            row["e2e"] = row["last_token"] - row["arrival"]
            row["ttft"] = row["first_token"] - row["arrival"]
            row["tpot"] = (row["last_token"] - row["first_token"]) / (E2E_OUTPUT - 1)
            records.append(row)
        del past

    completed = len(records)
    generated = completed * E2E_OUTPUT
    return {
        "policy": "XLA-compiled static-batch, prefill then decode, no preemption",
        "note": "server waits for a full batch of 8; leftover arrivals below 8 are not served",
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
            "batch_mean": statistics.fmean(batches),
            "batch_peak": max(batches),
        },
    }


def write_e2e_csv(e2e):
    OUT.mkdir(exist_ok=True)
    path = OUT / "tpu_e2e_requests.csv"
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
def main():
    OUT.mkdir(exist_ok=True)
    device = xm.xla_device()
    torch.manual_seed(0)

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, torch_dtype=DTYPE, attn_implementation="eager").to(device).eval()
    cfg = model.config
    parameters = sum(p.numel() for p in model.parameters())
    layers = cfg.num_hidden_layers
    q_heads = cfg.num_attention_heads
    kv_heads = getattr(cfg, "num_key_value_heads", q_heads)
    head_dim = getattr(cfg, "head_dim", cfg.hidden_size // q_heads)
    bytes_each = 2
    constants = {
        "parameters": parameters, "layers": layers, "query_heads": q_heads,
        "kv_heads": kv_heads, "head_dim": head_dim,
        "query_dimension": q_heads * head_dim, "kv_dimension": kv_heads * head_dim,
        "weight_bytes": parameters * bytes_each,
        "kv_bytes_per_token": 2 * layers * kv_heads * head_dim * bytes_each,
    }
    vocab = model.get_input_embeddings().weight.shape[0]

    print("TPU device:", device)
    print("torch_xla:", getattr(torch_xla, "__version__", "unknown"))
    print("Engine: Transformers", HF_VERSION, "PyTorch", torch.__version__)
    print("Model:", MODEL_ID, DTYPE_NAME, f"{parameters:,} parameters")

    print("\n=== Experiment 1: TPU batch x context grid ===")
    points = grid_experiment(model, vocab, device)

    fit_prefill = [r for r in points if r["kind"] == "prefill" and r["batch"] == 1]
    achieved_flops = sum(prefill_flops(constants["parameters"], layers,
                                       constants["query_dimension"], 1, r["tokens"])
                         for r in fit_prefill) / sum(r["measured_s"] for r in fit_prefill)
    fit_decode = next(r for r in points if r["kind"] == "decode" and r["batch"] == 1
                      and r["context"] == CONTEXTS[0])
    bandwidth = decode_bytes(constants["weight_bytes"], constants["kv_bytes_per_token"],
                             1, fit_decode["context"]) / fit_decode["measured_s"]
    stats_ = residuals(points, achieved_flops, bandwidth, constants)

    print(f"fitted achieved TFLOP/s : {achieved_flops / 1e12:.4f}")
    print(f"fitted effective GB/s   : {bandwidth / 1e9:.3f}")
    print(f"residuals (all): MAPE {stats_['all']['mape_percent']:.1f}%, "
          f"median {stats_['all']['median_ape_percent']:.1f}%, "
          f"max {stats_['all']['max_ape_percent']:.1f}%, "
          f"bias {stats_['all']['bias_percent']:+.1f}%")
    for batch in BATCHES:
        r = stats_["by_batch"][str(batch)]
        print(f"  batch {batch}: MAPE {r['mape_percent']:.1f}% over {r['n']} points")

    grid = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "engine": f"HuggingFace Transformers {HF_VERSION}, PyTorch {torch.__version__}, "
                  f"torch_xla {getattr(torch_xla, '__version__', 'unknown')}",
        "device": str(device),
        "tpu_type": __import__("os").environ.get("TPU_NAME", "unknown"),
        "model": MODEL_ID,
        "precision": DTYPE_NAME,
        "power": {"available": False,
                  "note": "TPU board power is not exposed through a Kaggle-accessible NVML-style API"},
        "constants": constants,
        "settings": {"batches": BATCHES, "prompts": PROMPTS, "contexts": CONTEXTS,
                     "decode_steps": STEPS, "timed_passes": TIMED_PASSES,
                     "sync": "xm.mark_step + xm.wait_device_ops"},
        "fit": {"achieved_flops": achieved_flops,
                "effective_bandwidth_bytes_s": bandwidth},
        "residuals": stats_,
        "points": points,
    }
    grid_path = OUT / "tpu_batch_context_grid.json"
    grid_path.write_text(json.dumps(grid, indent=2), encoding="utf-8")
    print("wrote", grid_path.resolve())

    print("\n=== Experiment 2: matched static-batch replay ===")
    e2e = e2e_replay(model, vocab, device)
    write_e2e_csv(e2e)
    e2e_path = OUT / "tpu_e2e_replay.json"
    e2e_path.write_text(json.dumps(e2e, indent=2), encoding="utf-8")
    print("wrote", e2e_path.resolve())
    print("summary:", json.dumps(e2e["summary"], indent=2))

    scenario = OUT / "tpu_matched_scenario.properties"
    scenario.write_text(
        "experiment.durationSeconds=30\nexperiment.seed=1\nexperiment.repetitions=20\n"
        "model.id=qwen05b\nmodel.parameterCount=494032768\nmodel.layers=24\n"
        "model.hiddenDimension=896\nmodel.attentionHeads=14\nmodel.kvHeads=2\n"
        "model.headDimension=64\nmodel.maxContextTokens=2048\nmodel.precision=bf16\n"
        "device.id=tpu\ndevice.memoryBandwidthGBs=%.3f\ndevice.achievedTFLOPS.bf16=%.4f\n"
        "replicas.count=1\nreplica.maxBatchSize=8\nreplica.maxPrefillChunkTokens=512\n"
        "workload.pattern=poisson\nworkload.ratePerMinute=60\n"
        "workload.inputDistribution.name=constant\nworkload.inputDistribution.value=512\n"
        "workload.outputDistribution.name=constant\nworkload.outputDistribution.value=64\n"
        "workload.maxOutputTokens=64\nworkload.prediction=oracle\n"
        "cost.model=roofline-calibrated\n"
        "cost.calibration.source=Transformers XLA on Kaggle TPU, matched replay 2026\n"
        % (bandwidth / 1e9, achieved_flops / 1e12),
        encoding="utf-8")
    print("wrote", scenario.resolve())
    print("\nDone. Attach kaggle_out/tpu_*.json and tpu_e2e_requests.csv to the revision.")


if __name__ == "__main__":
    main()
