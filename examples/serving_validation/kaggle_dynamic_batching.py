#!/usr/bin/env python3
"""Kaggle T4 external comparator WITHOUT vLLM: a dynamic-batching serving loop in PyTorch.

WHY THIS EXISTS
---------------
The vLLM variant is fragile on Kaggle images (torch/vLLM version mismatch, Turing support).
This script needs only torch + transformers, which already work on a Kaggle T4 in the repository's
calibration script. It implements a real serving loop on measured hardware:

  * requests arrive on a fixed deterministic Poisson schedule;
  * newly arrived prompts are prefilled, producing the first token;
  * all running sequences sharing the device are decoded together in ONE forward pass with a
    padded KV cache (dynamic / continuous batching);
  * completed sequences leave the batch; new arrivals join at the next scheduling point.

Every timestamp comes from time.perf_counter() around real model forward passes. It is a
reference continuous-batching loop, NOT a production engine (no paged attention, no scheduler
policy, one vendor backend), and the manuscript must say so if these results are ever reported.

STATUS: NOT YET RUN. No result from this script has been placed in the manuscript.

KAGGLE
------
    %pip install "transformers>=4.44" "accelerate"
    !python kaggle_dynamic_batching.py

No kernel restart is needed for transformers-only installs. Outputs go to ./kaggle_out/:
    workload.csv, dynamic_requests.csv, dynamic_summary.json
"""
from __future__ import annotations

import csv
import inspect
import json
import os
import random
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = os.environ.get("DOCKET_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
DTYPE = os.environ.get("DOCKET_DTYPE", "float16")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
N = int(os.environ.get("DOCKET_N", "120"))
RATE = float(os.environ.get("DOCKET_RATE", "240"))
HORIZON = float(os.environ.get("DOCKET_HORIZON", "30.0"))
SEED = int(os.environ.get("DOCKET_SEED", "1"))
P_MIN, P_MODE, P_MAX = (int(x) for x in os.environ.get("DOCKET_PROMPT", "128,256,512").split(","))
O_MIN, O_MODE, O_MAX = (int(x) for x in os.environ.get("DOCKET_OUTPUT", "32,64,96").split(","))
MAX_BATCH = int(os.environ.get("DOCKET_MAX_BATCH", "8"))
MAX_MODEL_LEN = int(os.environ.get("DOCKET_MAX_LEN", "2048"))
WALL_LIMIT_S = float(os.environ.get("DOCKET_WALL_LIMIT", "900"))
OUT = Path(os.environ.get("DOCKET_OUT", "kaggle_out"))


def triangular(rng, lo, mode, hi):
    return max(lo, min(hi, round((rng.uniform(0, 1) + rng.uniform(0, 1)) / 2 * (hi - lo) + lo)))


def make_workload():
    rng = random.Random(SEED)
    requests, t = [], 0.0
    for i in range(1, N + 1):
        t += rng.expovariate(RATE / 60.0)
        if t > HORIZON:
            break
        prompt = triangular(rng, P_MIN, P_MODE, P_MAX)
        output = triangular(rng, O_MIN, O_MODE, O_MAX)
        requests.append({
            "request_id": f"dyn-{i:04d}",
            "arrival_s": round(t, 9),
            "prompt_tokens": prompt,
            "output_tokens": output,
        })
    return requests


def save_workload(requests):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "workload.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["request_id", "arrival_s", "prompt_tokens", "output_tokens"])
        writer.writeheader()
        for r in requests:
            writer.writerow({k: r[k] for k in writer.fieldnames})
    print(f"wrote {path} ({len(requests)} requests)")


def to_legacy(past):
    """Normalise any HF cache to a tuple-of-(k,v) so manual padding works across versions."""
    if past is None:
        return None
    if isinstance(past, tuple):
        out = []
        for layer in past:
            if isinstance(layer, (tuple, list)):
                out.append((layer[0], layer[1]))
            else:
                out.append((layer.keys, layer.values))
        return tuple(out)
    to_old = getattr(past, "to_legacy_cache", None)
    if callable(to_old):
        return to_old()
    # Newer DynamicCache is non-subscriptable but exposes .layers (CacheLayer) or key/value caches.
    layers = getattr(past, "layers", None)
    if layers is not None:
        out = []
        for layer in layers:
            k = getattr(layer, "keys", None)
            v = getattr(layer, "values", None)
            if k is None:
                k = getattr(layer, "key", None)
            if v is None:
                v = getattr(layer, "value", None)
            if k is None or v is None:
                raise TypeError(f"unrecognised cache layer: {type(layer)}")
            out.append((k, v))
        return tuple(out)
    keys = getattr(past, "key_cache", None)
    values = getattr(past, "value_cache", None)
    if keys is not None and values is not None:
        return tuple((k, v) for k, v in zip(keys, values))
    raise TypeError(f"cannot convert cache of type {type(past)} to legacy tuple")


def from_legacy(past):
    """Convert back to the model's preferred cache object when available."""
    if past is None:
        return None
    if isinstance(past, tuple):
        try:
            from transformers.cache_utils import DynamicCache
            # Build a real cache object: recent transformers asks it for get_query_offset(),
            # which a raw legacy tuple does not have.
            make = getattr(DynamicCache, "from_legacy_cache", None)
            if callable(make):
                return make(past)
            cache = DynamicCache()
            for layer_idx, (k, v) in enumerate(past):
                cache.update(k, v, layer_idx=layer_idx)
            return cache
        except Exception:
            return past  # older models accept the legacy tuple directly
    return past


def prefill(model, prompt_ids):
    """One prompt -> first greedy token and its KV cache."""
    ids = torch.tensor([prompt_ids], dtype=torch.long, device=DEVICE)
    with torch.inference_mode():
        out = model(input_ids=ids, use_cache=True, return_dict=True)
    first = int(torch.argmax(out.logits[0, -1, :]).item())
    return first, to_legacy(out.past_key_values)


def decode_step(model, batch):
    """One decode iteration for several sequences with different cache lengths."""
    old_lens = [r["past_len"] for r in batch]
    max_old = max(old_lens)
    pads = [max_old - n for n in old_lens]

    padded = []
    for layer_idx in range(len(batch[0]["past"])):
        klist, vlist = [], []
        for req, pad in zip(batch, pads):
            k, v = req["past"][layer_idx]
            if pad:
                zeros = torch.zeros((1, k.shape[1], pad, k.shape[3]), dtype=k.dtype, device=k.device)
                k = torch.cat([zeros, k], dim=2)
                v = torch.cat([zeros, v], dim=2)
            klist.append(k)
            vlist.append(v)
        padded.append((torch.cat(klist, dim=0), torch.cat(vlist, dim=0)))

    input_ids = torch.tensor([[r["generated_ids"][-1]] for r in batch], dtype=torch.long, device=DEVICE)
    attention = torch.zeros((len(batch), max_old + 1), dtype=torch.long, device=DEVICE)
    positions = torch.tensor([[r["past_len"]] for r in batch], dtype=torch.long, device=DEVICE)
    cache_pos = torch.tensor([max_old], dtype=torch.long, device=DEVICE)
    for i, pad in enumerate(pads):
        attention[i, pad:] = 1

    forward_kwargs = {
        "input_ids": input_ids,
        "past_key_values": from_legacy(tuple(padded)),
        "attention_mask": attention,
        "use_cache": True,
        "return_dict": True,
    }
    # Model families differ: Qwen2 accepts cache_position, GPT2 does not.
    accepted = getattr(model, "_docket_forward_params", None)
    if accepted is None:
        accepted = set(inspect.signature(model.forward).parameters)
        model._docket_forward_params = accepted
    if "position_ids" in accepted:
        forward_kwargs["position_ids"] = positions
    if "cache_position" in accepted:
        forward_kwargs["cache_position"] = cache_pos
    with torch.inference_mode():
        out = model(**forward_kwargs)
    next_ids = torch.argmax(out.logits[:, -1, :], dim=-1).tolist()
    new_past = to_legacy(out.past_key_values)
    for i, (req, pad) in enumerate(zip(batch, pads)):
        req["past"] = tuple((k[i:i + 1, :, pad:, :], v[i:i + 1, :, pad:, :]) for k, v in new_past)
        req["past_len"] += 1
        req["generated_ids"].append(next_ids[i])


def serve(model, workload):
    """Prefill priority, then one shared decode step over the running set."""
    start = time.perf_counter()
    waiting = [dict(r) for r in workload]
    running = []
    finished = []
    while waiting or running:
        if time.perf_counter() - start > WALL_LIMIT_S:
            print("wall limit reached; returning partial results")
            break
        now = time.perf_counter() - start
        admitted = [r for r in waiting if r["arrival_s"] <= now]
        waiting = [r for r in waiting if r["arrival_s"] > now]
        for req in admitted:
            first, past = prefill(model, req["prompt_ids"])
            req.update(past=past, past_len=len(req["prompt_ids"]),
                       generated_ids=[first], first_t=time.perf_counter() - start,
                       submit_t=now)
            running.append(req)
        if running:
            batch = running[:MAX_BATCH]
            decode_step(model, batch)
            done_ids = {r["request_id"] for r in batch if len(r["generated_ids"]) >= r["output_tokens"]}
            for req in batch:
                if req["request_id"] in done_ids:
                    req["last_t"] = time.perf_counter() - start
                    finished.append(req)
            running = [r for r in running if r["request_id"] not in done_ids]
        else:
            time.sleep(0.002)
    return finished


def percentile(values, q):
    if not values:
        return float("nan")
    ordered = sorted(values)
    k = (len(ordered) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def write_outputs(workload, finished, environment):
    fields = ["request_id", "arrival_s", "submit_s", "first_token_s", "last_token_s",
              "ttft_s", "e2e_s", "tpot_s", "prompt_tokens", "output_tokens_requested",
              "output_tokens_generated", "completed"]
    with (OUT / "dynamic_requests.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for r in finished:
            generated = len(r["generated_ids"])
            writer.writerow({
                "request_id": r["request_id"],
                "arrival_s": r["arrival_s"],
                "submit_s": round(r["submit_t"], 9),
                "first_token_s": round(r["first_t"], 9),
                "last_token_s": round(r["last_t"], 9),
                "ttft_s": round(r["first_t"] - r["arrival_s"], 9),
                "e2e_s": round(r["last_t"] - r["arrival_s"], 9),
                "tpot_s": round((r["last_t"] - r["first_t"]) / max(1, generated - 1), 9),
                "prompt_tokens": r["prompt_tokens"],
                "output_tokens_requested": r["output_tokens"],
                "output_tokens_generated": generated,
                "completed": generated >= r["output_tokens"],
            })
    ttft = [r["first_t"] - r["arrival_s"] for r in finished]
    e2e = [r["last_t"] - r["arrival_s"] for r in finished]
    tpot = [(r["last_t"] - r["first_t"]) / max(1, len(r["generated_ids"]) - 1) for r in finished]
    gen = sum(len(r["generated_ids"]) for r in finished)
    span = max([r["last_t"] for r in finished] or [0])
    summary = {
        **environment,
        "requests_offered": len(workload),
        "requests_completed": len(finished),
        "success_ratio": len(finished) / len(workload) if workload else 0.0,
        "ttft_p50_s": percentile(ttft, 0.5) if ttft else None,
        "ttft_p95_s": percentile(ttft, 0.95) if ttft else None,
        "e2e_p95_s": percentile(e2e, 0.95) if e2e else None,
        "tpot_mean_s": statistics.fmean(tpot) if tpot else None,
        "tokens_generated": gen,
        "tokens_per_second": gen / span if span else None,
    }
    with (OUT / "dynamic_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(json.dumps({k: summary[k] for k in
                      ("requests_offered", "requests_completed", "ttft_p95_s",
                       "e2e_p95_s", "tpot_mean_s", "tokens_per_second")}, indent=2))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("device:", DEVICE, "| torch:", torch.__version__, "| model:", MODEL)
    workload = make_workload()
    # attach exact token ids so prompt length is deterministic without a tokenizer round-trip
    for r in workload:
        r["prompt_ids"] = [1000] * r["prompt_tokens"]
    save_workload(workload)
    environment = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "device": DEVICE,
        "gpu": torch.cuda.get_device_name(0) if DEVICE == "cuda" else "cpu",
        "torch_version": torch.__version__,
        "transformers_version": __import__("transformers").__version__,
        "model": MODEL, "dtype": DTYPE, "seed": SEED,
        "n": N, "rate_per_min": RATE, "horizon_s": HORIZON,
        "max_batch": MAX_BATCH,
        "prompt_triangular": [P_MIN, P_MODE, P_MAX],
        "output_triangular": [O_MIN, O_MODE, O_MAX],
        "engine": "pytorch-transformers-dynamic-batching (NOT a production engine)",
    }
    try:
        import importlib.metadata as md
        environment["transformers_version"] = md.version("transformers")
    except Exception:
        pass
    model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=getattr(torch, DTYPE),
                                                 low_cpu_mem_usage=True)
    model.to(DEVICE).eval()
    finished = serve(model, workload)
    write_outputs(workload, finished, environment)


if __name__ == "__main__":
    main()
