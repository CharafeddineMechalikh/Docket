#!/usr/bin/env python3
"""Kaggle T4 benchmark with NO external model library: torch-only dynamic batching.

WHY
---
Kaggle images keep breaking on torch/transformers/vLLM version combinations
(``_chunk_or_narrow_cat``, ``Config() got an unexpected keyword argument 'deprecated'``).
This script imports ONLY torch. It defines a decoder-only transformer with the same operator
shape as Qwen2.5-0.5B-Instruct (layers/heads/head-dim/FFN/vocab), seeded random weights, and runs
a real dynamic continuous-batching serving loop with explicit KV cache on the GPU.

This is a CONTROLLED HARDWARE BENCHMARK of the serving arithmetic, not a production engine and
not a pretrained model. It measures the same per-step work Docket prices, so it is a clean
component-level comparator for the analytical cost model. Any manuscript claim must say exactly
that it is a random-weight Qwen-shaped model on a T4, not vLLM/SGLang.

KAGGLE
------
    !python kaggle_torch_only_benchmark.py

No installs, no kernel restart. Outputs under ./kaggle_out/:
    workload.csv, torch_requests.csv, torch_summary.json
"""
from __future__ import annotations

import csv
import json
import math
import os
import random
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

# ---- model shape (Qwen2.5-0.5B-Instruct; use DOCKET_TINY=1 for a fast smoke test) --------
TINY = os.environ.get("DOCKET_TINY", "0") == "1"
LAYERS = int(os.environ.get("DOCKET_LAYERS", "2" if TINY else "24"))
HIDDEN = int(os.environ.get("DOCKET_HIDDEN", "64" if TINY else "896"))
HEADS = int(os.environ.get("DOCKET_HEADS", "4" if TINY else "14"))
KV_HEADS = int(os.environ.get("DOCKET_KV_HEADS", "2" if TINY else "2"))
HEAD_DIM = int(os.environ.get("DOCKET_HEAD_DIM", "16" if TINY else "64"))
FFN = int(os.environ.get("DOCKET_FFN", "128" if TINY else "4864"))
VOCAB = int(os.environ.get("DOCKET_VOCAB", "1000" if TINY else "151936"))
ROPE_BASE = 10000.0

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DTYPE = torch.float16 if DEVICE == "cuda" else torch.float32
SEED = int(os.environ.get("DOCKET_SEED", "1"))
N = int(os.environ.get("DOCKET_N", "120"))
RATE = float(os.environ.get("DOCKET_RATE", "240"))
HORIZON = float(os.environ.get("DOCKET_HORIZON", "30.0"))
P_MIN, P_MODE, P_MAX = (int(x) for x in os.environ.get("DOCKET_PROMPT", "128,256,512").split(","))
O_MIN, O_MODE, O_MAX = (int(x) for x in os.environ.get("DOCKET_OUTPUT", "32,64,96").split(","))
MAX_BATCH = int(os.environ.get("DOCKET_MAX_BATCH", "8"))
WALL_LIMIT_S = float(os.environ.get("DOCKET_WALL_LIMIT", "900"))
OUT = Path(os.environ.get("DOCKET_OUT", "kaggle_out"))


# ---- model -------------------------------------------------------------------------------
def rotate_half(x):
    a, b = x.chunk(2, dim=-1)
    return torch.cat((-b, a), dim=-1)


def rope_cos_sin(positions, dim):
    freqs = 1.0 / (ROPE_BASE ** (torch.arange(0, dim, 2, device=positions.device).float() / dim))
    ang = positions.float().unsqueeze(-1) * freqs
    cos = torch.cat([ang.cos(), ang.cos()], dim=-1).unsqueeze(1)
    sin = torch.cat([ang.sin(), ang.sin()], dim=-1).unsqueeze(1)
    return cos, sin


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.norm1 = nn.RMSNorm(HIDDEN)
        self.q = nn.Linear(HIDDEN, HEADS * HEAD_DIM, bias=False)
        self.k = nn.Linear(HIDDEN, KV_HEADS * HEAD_DIM, bias=False)
        self.v = nn.Linear(HIDDEN, KV_HEADS * HEAD_DIM, bias=False)
        self.o = nn.Linear(HEADS * HEAD_DIM, HIDDEN, bias=False)
        self.norm2 = nn.RMSNorm(HIDDEN)
        self.gate = nn.Linear(HIDDEN, FFN, bias=False)
        self.up = nn.Linear(HIDDEN, FFN, bias=False)
        self.down = nn.Linear(FFN, HIDDEN, bias=False)
        self.scale = 1.0 / math.sqrt(HEAD_DIM)

    def forward(self, x, pos, past_k, past_v, valid):
        B, T, _ = x.shape
        h = self.norm1(x)
        q = self.q(h).view(B, HEADS, T, HEAD_DIM)
        k = self.k(h).view(B, KV_HEADS, T, HEAD_DIM)
        v = self.v(h).view(B, KV_HEADS, T, HEAD_DIM)
        cos, sin = rope_cos_sin(pos, HEAD_DIM)
        q = q * cos + rotate_half(q) * sin
        k = k * cos + rotate_half(k) * sin
        k_all = torch.cat([past_k, k], dim=2) if past_k is not None else k
        v_all = torch.cat([past_v, v], dim=2) if past_v is not None else v
        rep = HEADS // KV_HEADS
        # k_all / v_all hold KV_HEADS heads and are what we cache for the next step.
        k_rep = k_all.repeat_interleave(rep, dim=1)
        v_rep = v_all.repeat_interleave(rep, dim=1)
        total = k_all.shape[2]
        causal = torch.ones(total, total, dtype=torch.bool, device=x.device).tril()
        mask = causal[None, None, -T:, :].expand(B, 1, T, total)
        if valid is not None:
            mask = mask & valid[:, None, None, :].bool()
        attn = F.scaled_dot_product_attention(q, k_rep, v_rep, attn_mask=mask)
        x = x + self.o(attn.transpose(1, 2).reshape(B, T, -1))
        g = self.gate(self.norm2(x))
        x = x + self.down(F.silu(g) * self.up(self.norm2(x)))
        return x, k_all, v_all


class Model(nn.Module):
    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(VOCAB, HIDDEN)
        self.blocks = nn.ModuleList([Block() for _ in range(LAYERS)])
        self.norm = nn.RMSNorm(HIDDEN)
        self.head = nn.Linear(HIDDEN, VOCAB, bias=False)

    def forward(self, ids, pos, caches, valid):
        x = self.embed(ids)
        new_caches = []
        for i, block in enumerate(self.blocks):
            past_k = caches[i][0] if caches else None
            past_v = caches[i][1] if caches else None
            x, k, v = block(x, pos, past_k, past_v, valid)
            new_caches.append((k, v))
        return self.head(self.norm(x)), new_caches


# ---- workload and serving loop -------------------------------------------------------------
def triangular(rng, lo, mode, hi):
    return max(lo, min(hi, round((rng.uniform(0, 1) + rng.uniform(0, 1)) / 2 * (hi - lo) + lo)))


def make_workload():
    rng = random.Random(SEED)
    out, t = [], 0.0
    for i in range(1, N + 1):
        t += rng.expovariate(RATE / 60.0)
        if t > HORIZON:
            break
        out.append({
            "request_id": f"torch-{i:04d}",
            "arrival_s": round(t, 9),
            "prompt_tokens": triangular(rng, P_MIN, P_MODE, P_MAX),
            "output_tokens": triangular(rng, O_MIN, O_MODE, O_MAX),
        })
    for r in out:
        r["prompt_ids"] = [min(1000, VOCAB - 1)] * r["prompt_tokens"]
    return out


def save_workload(requests):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "workload.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=["request_id", "arrival_s", "prompt_tokens", "output_tokens"])
        w.writeheader()
        for r in requests:
            w.writerow({k: r[k] for k in w.fieldnames})


def prefill(model, prompt_ids):
    ids = torch.tensor([prompt_ids], dtype=torch.long, device=DEVICE)
    pos = torch.arange(len(prompt_ids), device=DEVICE).unsqueeze(0)
    valid = torch.ones(1, len(prompt_ids), dtype=torch.bool, device=DEVICE)
    with torch.inference_mode():
        logits, caches = model(ids, pos, None, valid)
    return int(torch.argmax(logits[0, -1]).item()), caches, len(prompt_ids)


def decode_step(model, batch):
    lens = [r["past_len"] for r in batch]
    max_old = max(lens)
    pads = [max_old - n for n in lens]
    # Build one padded cache per layer, left-padded with zeros.
    padded = []
    for li in range(len(batch[0]["caches"])):
        ks, vs = [], []
        for req, pad in zip(batch, pads):
            k, v = req["caches"][li]
            if pad:
                z = torch.zeros((1, KV_HEADS, pad, HEAD_DIM), dtype=k.dtype, device=k.device)
                k, v = torch.cat([z, k], dim=2), torch.cat([z, v], dim=2)
            ks.append(k)
            vs.append(v)
        padded.append((torch.cat(ks, dim=0), torch.cat(vs, dim=0)))
    ids = torch.tensor([[r["generated_ids"][-1]] for r in batch], dtype=torch.long, device=DEVICE)
    pos = torch.tensor([[r["past_len"]] for r in batch], dtype=torch.long, device=DEVICE)
    valid = torch.zeros(len(batch), max_old + 1, dtype=torch.bool, device=DEVICE)
    for i, pad in enumerate(pads):
        valid[i, pad:] = True
    with torch.inference_mode():
        logits, new_caches = model(ids, pos, padded, valid)
    next_ids = torch.argmax(logits[:, -1, :], dim=-1).tolist()
    for i, (req, pad) in enumerate(zip(batch, pads)):
        req["caches"] = [(k[i:i + 1, :, pad:, :], v[i:i + 1, :, pad:, :]) for k, v in new_caches]
        req["past_len"] += 1
        req["generated_ids"].append(next_ids[i])


def serve(model, workload):
    start = time.perf_counter()
    waiting, running, finished = [dict(r) for r in workload], [], []
    while waiting or running:
        if time.perf_counter() - start > WALL_LIMIT_S:
            print("wall limit reached; returning partial results")
            break
        now = time.perf_counter() - start
        admitted = [r for r in waiting if r["arrival_s"] <= now]
        waiting = [r for r in waiting if r["arrival_s"] > now]
        for req in admitted:
            first, caches, plen = prefill(model, req["prompt_ids"])
            req.update(caches=caches, past_len=plen, generated_ids=[first],
                       first_t=time.perf_counter() - start, submit_t=now)
            running.append(req)
        if running:
            batch = running[:MAX_BATCH]
            decode_step(model, batch)
            done = {r["request_id"] for r in batch if len(r["generated_ids"]) >= r["output_tokens"]}
            for req in batch:
                if req["request_id"] in done:
                    req["last_t"] = time.perf_counter() - start
                    finished.append(req)
            running = [r for r in running if r["request_id"] not in done]
        else:
            time.sleep(0.002)
    return finished


def percentile(values, q):
    if not values:
        return float("nan")
    v = sorted(values)
    k = (len(v) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


def write_outputs(workload, finished, env):
    fields = ["request_id", "arrival_s", "submit_s", "first_token_s", "last_token_s",
              "ttft_s", "e2e_s", "tpot_s", "prompt_tokens", "output_tokens_requested",
              "output_tokens_generated", "completed"]
    with (OUT / "torch_requests.csv").open("w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=fields)
        w.writeheader()
        for r in finished:
            g = len(r["generated_ids"])
            w.writerow({
                "request_id": r["request_id"], "arrival_s": r["arrival_s"],
                "submit_s": round(r["submit_t"], 9),
                "first_token_s": round(r["first_t"], 9),
                "last_token_s": round(r["last_t"], 9),
                "ttft_s": round(r["first_t"] - r["arrival_s"], 9),
                "e2e_s": round(r["last_t"] - r["arrival_s"], 9),
                "tpot_s": round((r["last_t"] - r["first_t"]) / max(1, g - 1), 9),
                "prompt_tokens": r["prompt_tokens"],
                "output_tokens_requested": r["output_tokens"],
                "output_tokens_generated": g,
                "completed": g >= r["output_tokens"],
            })
    ttft = [r["first_t"] - r["arrival_s"] for r in finished]
    e2e = [r["last_t"] - r["arrival_s"] for r in finished]
    tpot = [(r["last_t"] - r["first_t"]) / max(1, len(r["generated_ids"]) - 1) for r in finished]
    gen = sum(len(r["generated_ids"]) for r in finished)
    span = max([r["last_t"] for r in finished] or [0])
    summary = {
        **env, "requests_offered": len(workload), "requests_completed": len(finished),
        "success_ratio": len(finished) / len(workload) if workload else 0.0,
        "ttft_p50_s": percentile(ttft, 0.5) if ttft else None,
        "ttft_p95_s": percentile(ttft, 0.95) if ttft else None,
        "e2e_p95_s": percentile(e2e, 0.95) if e2e else None,
        "tpot_mean_s": statistics.fmean(tpot) if tpot else None,
        "tokens_generated": gen, "tokens_per_second": gen / span if span else None,
    }
    with (OUT / "torch_summary.json").open("w", encoding="utf-8") as h:
        json.dump(summary, h, indent=2)
    print(json.dumps({k: summary[k] for k in
                      ("requests_offered", "requests_completed", "ttft_p95_s",
                       "e2e_p95_s", "tpot_mean_s", "tokens_per_second")}, indent=2))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(SEED)
    print("device:", DEVICE, "| dtype:", DTYPE, "| layers:", LAYERS, "| hidden:", HIDDEN)
    workload = make_workload()
    save_workload(workload)
    model = Model().to(DEVICE).to(DTYPE).eval()
    env = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "device": DEVICE, "gpu": torch.cuda.get_device_name(0) if DEVICE == "cuda" else "cpu",
        "torch_version": torch.__version__, "seed": SEED,
        "model_shape": {"layers": LAYERS, "hidden": HIDDEN, "heads": HEADS,
                        "kv_heads": KV_HEADS, "head_dim": HEAD_DIM, "ffn": FFN, "vocab": VOCAB},
        "weights": "seeded random (NOT pretrained)", "engine": "torch-only dynamic batching",
        "n": N, "rate_per_min": RATE, "horizon_s": HORIZON, "max_batch": MAX_BATCH,
    }
    finished = serve(model, workload)
    write_outputs(workload, finished, env)


if __name__ == "__main__":
    main()
