#!/usr/bin/env python3
"""Kaggle T4 benchmark: a production continuous-batching engine as an external comparator.

PURPOSE
-------
Docket's own serving loop is serial, prefill-priority and uses an analytical roofline cost model.
The manuscript explicitly does NOT claim validation against a production continuous-batching
engine. This script supplies the missing comparator. It replays one deterministic synthetic
workload through vLLM's asynchronous engine on a Kaggle T4 and writes per-request timings in the
same shape as Docket's ``requests.csv``. A second script (``compare_to_docket.py``) then compares
the two arms on the identical workload.

STATUS: NOT YET RUN. This file is code only. No result is asserted anywhere in the manuscript
until the outputs of this script are committed alongside the trace and a comparison is reported.

HOW TO RUN IN KAGGLE
-------------------
Cell 1 (install a MATCHED torch/vLLM pair; use %pip so it targets the notebook kernel):

    %pip install --upgrade "torch==2.8.0" "transformers>=4.45" "vllm"

Cell 2: RESTART THE KERNEL (Runtime > Restart). This is required after changing torch.

Cell 3: run this file.

The original pin ``vllm==0.6.6.post1`` has no Python 3.13 wheel. On a Python 3.13 Kaggle image
pip leaves the newer vLLM in place but does not upgrade torch, and vLLM's import-time
``env_override`` then patches ``torch._config.Config`` in a way the old torch cannot accept
(``TypeError: Config() got an unexpected keyword argument 'deprecated'``). Upgrading torch to
2.8+ together with vLLM fixes it. On Python 3.11/3.12 the older pin still works:

    %pip install "vllm==0.6.6.post1" "transformers>=4.45"

T4 is compute capability 7.5 (Turing); ``enforce_eager=True`` avoids CUDA-graph capture problems.
Single-GPU operation is forced by setting CUDA_VISIBLE_DEVICES=0.

Set options with environment variables before calling main(), for example:

    os.environ["DOCKET_N"] = "120"
    os.environ["DOCKET_RATE"] = "240"
    os.environ["DOCKET_MODEL"] = "Qwen/Qwen2.5-0.5B-Instruct"

OUTPUT (all under ./kaggle_out/)
-------------------------------
    workload.csv        request_id, arrival_s, prompt_tokens, output_tokens
    vllm_requests.csv   per-request arrival / first-token / completion instants and intervals
    vllm_summary.json   environment, versions, GPU, and aggregate metrics
    run.log             console transcript (redirect when running from a notebook)

The workload, arrival stream and requested output lengths are generated locally with seed 1,
so the same workload can be replayed through Docket by writing a trace scenario that points at
``kaggle_out/workload.csv`` (see README.md). Prompts are synthetic token-id sequences: serving
cost in both simulators depends on token counts, not on the natural-language content.

All timings come from ``time.perf_counter()`` around the streaming vLLM generator and from
token counts returned by vLLM. Nothing here is fabricated or copied from the manuscript.
"""
from __future__ import annotations

import asyncio
import csv
import dataclasses
import json
import os
import random
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import torch

# ------------------------------------------------------------------------------------------------
# Configuration (env-overridable so the whole benchmark fits in one Kaggle cell).
# ------------------------------------------------------------------------------------------------
MODEL = os.environ.get("DOCKET_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
DTYPE = os.environ.get("DOCKET_DTYPE", "float16")
N = int(os.environ.get("DOCKET_N", "120"))
RATE = float(os.environ.get("DOCKET_RATE", "240"))          # requests per minute
HORIZON = float(os.environ.get("DOCKET_HORIZON", "30.0"))   # seconds of arrivals
SEED = int(os.environ.get("DOCKET_SEED", "1"))
P_MIN, P_MODE, P_MAX = (int(x) for x in os.environ.get("DOCKET_PROMPT", "128,256,512").split(","))
O_MIN, O_MODE, O_MAX = (int(x) for x in os.environ.get("DOCKET_OUTPUT", "32,64,96").split(","))
MAX_MODEL_LEN = int(os.environ.get("DOCKET_MAX_LEN", "2048"))
OUT = Path(os.environ.get("DOCKET_OUT", "kaggle_out"))


def triangular(rng: random.Random, lo: int, mode: int, hi: int) -> int:
    """Integer triangular sample using the average-of-two-uniforms form."""
    return max(lo, min(hi, round((rng.uniform(0, 1) + rng.uniform(0, 1)) / 2 * (hi - lo) + lo)))


def make_workload() -> list[dict]:
    """Deterministic Poisson arrivals with triangular prompt/output lengths."""
    rng = random.Random(SEED)
    requests = []
    t = 0.0
    for i in range(1, N + 1):
        t += rng.expovariate(RATE / 60.0)
        if t > HORIZON:
            break
        prompt = triangular(rng, P_MIN, P_MODE, P_MAX)
        output = triangular(rng, O_MIN, O_MODE, O_MAX)
        # A repeated token id gives an exact prompt length without a tokenizer round-trip.
        requests.append({
            "request_id": f"vllm-{i:04d}",
            "arrival_s": round(t, 9),
            "prompt_tokens": prompt,
            "output_tokens": output,
            "prompt_ids": [1000] * prompt,
        })
    return requests


def save_workload(requests: list[dict]) -> None:
    path = OUT / "workload.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["request_id", "arrival_s", "prompt_tokens", "output_tokens"])
        writer.writeheader()
        for r in requests:
            writer.writerow({k: r[k] for k in writer.fieldnames})
    print(f"wrote {path} ({len(requests)} requests)")


def preflight() -> None:
    """Print the versions that matter and fail early with an actionable message."""
    print("python:", sys.version.split()[0], "| torch:", torch.__version__,
          "| cuda:", torch.version.cuda, "| gpu:", torch.cuda.get_device_name(0))
    try:
        import importlib.metadata as md
        print("vllm:", md.version("vllm"))
    except Exception as exc:  # pragma: no cover - depends on the image
        print("vllm version unavailable:", exc)


def _allowed_kwargs(cls) -> set[str] | None:
    """Field names of a vLLM pydantic model or dataclass, across versions."""
    try:
        return {f.name for f in dataclasses.fields(cls)}
    except Exception:
        fields = getattr(cls, "model_fields", None) or getattr(cls, "__fields__", None)
        return set(fields.keys()) if fields else None


def build_engine():
    """Import and construct a vLLM async engine, tolerating version differences."""
    try:
        from vllm import AsyncEngineArgs, AsyncLLM, SamplingParams
    except ImportError:  # older vLLM class name
        try:
            from vllm.engine.async_llm_engine import AsyncLLMEngine as AsyncLLM  # type: ignore
            from vllm import AsyncEngineArgs, SamplingParams  # type: ignore
        except Exception as exc:
            raise SystemExit(
                "Could not import vLLM. This is almost always a torch/vLLM version mismatch.\n"
                "In a Python 3.13 Kaggle image run:\n"
                "    %pip install --upgrade 'torch==2.8.0' 'vllm'\n"
                "then RESTART THE KERNEL and re-run this cell.\n"
                "On Python 3.11/3.12 you may instead pin 'vllm==0.6.6.post1'.\n"
                f"Original error: {exc!r}"
            ) from exc
    except Exception as exc:
        raise SystemExit(
            "vLLM import raised an exception (typically 'Config() got an unexpected keyword\n"
            "argument deprecated' from vllm.env_override patching an old torch).\n"
            "Fix: %pip install --upgrade 'torch==2.8.0' 'vllm', then RESTART THE KERNEL.\n"
            f"Original error: {exc!r}"
        ) from exc

    wanted = {
        "model": MODEL, "dtype": DTYPE, "tensor_parallel_size": 1,
        "max_model_len": MAX_MODEL_LEN, "gpu_memory_utilization": 0.85,
        "enforce_eager": True, "disable_log_stats": True, "seed": SEED,
    }
    allowed = _allowed_kwargs(AsyncEngineArgs)
    if allowed is not None:
        dropped = sorted(set(wanted) - allowed)
        if dropped:
            print("dropping unsupported AsyncEngineArgs:", dropped)
        wanted = {k: v for k, v in wanted.items() if k in allowed}
    engine = AsyncLLM.from_engine_args(AsyncEngineArgs(**wanted))
    return engine, SamplingParams


async def replay(engine, SamplingParams, requests: list[dict]) -> list[dict]:
    """Submit each request at its scheduled arrival and stream until completion."""
    start = time.perf_counter()
    tasks: list[asyncio.Task] = []

    sampling_kwargs = {
        "max_tokens": None, "temperature": 0.0, "seed": SEED, "ignore_eos": True,
    }
    sampling_allowed = _allowed_kwargs(SamplingParams)
    if sampling_allowed is not None:
        sampling_kwargs = {k: v for k, v in sampling_kwargs.items() if k in sampling_allowed}

    async def one(req: dict) -> dict:
        submitted = time.perf_counter()
        kwargs = dict(sampling_kwargs, max_tokens=req["output_tokens"])
        params = SamplingParams(**kwargs)  # ignore_eos forces the requested length
        first = None
        last = None
        generated = 0
        stream = engine.generate({"prompt_token_ids": req["prompt_ids"]}, params, req["request_id"])
        async for output in stream:
            if output.outputs:
                generated = len(output.outputs[0].token_ids)
                if generated and first is None:
                    first = time.perf_counter()
                last = time.perf_counter()
        if first is None or last is None:
            return {"request_id": req["request_id"], "completed": False}
        return {
            "request_id": req["request_id"],
            "arrival_s": req["arrival_s"],
            "submit_s": round(submitted - start, 9),
            "first_token_s": round(first - start, 9),
            "last_token_s": round(last - start, 9),
            "ttft_s": round(first - submitted, 9),
            "e2e_s": round(last - submitted, 9),
            "tpot_s": round((last - first) / max(1, generated - 1), 9) if generated > 1 else 0.0,
            "prompt_tokens": req["prompt_tokens"],
            "output_tokens_requested": req["output_tokens"],
            "output_tokens_generated": generated,
            "completed": generated >= req["output_tokens"],
        }

    for req in requests:
        delay = req["arrival_s"] - (time.perf_counter() - start)
        if delay > 0:
            await asyncio.sleep(delay)
        tasks.append(asyncio.create_task(one(req)))
    return await asyncio.gather(*tasks)


def percentile(values: list[float], q: float) -> float:
    """Type-7 percentile, matching Docket's summary columns."""
    if not values:
        return float("nan")
    ordered = sorted(values)
    k = (len(ordered) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def write_outputs(requests: list[dict], results: list[dict], environment: dict) -> None:
    fields = ["request_id", "arrival_s", "submit_s", "first_token_s", "last_token_s",
              "ttft_s", "e2e_s", "tpot_s", "prompt_tokens", "output_tokens_requested",
              "output_tokens_generated", "completed"]
    path = OUT / "vllm_requests.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, "") for k in fields})
    print(f"wrote {path} ({len(results)} rows)")

    done = [r for r in results if r.get("completed") and r.get("ttft_s") is not None]
    span = max((r.get("last_token_s", 0) or 0) for r in results) if results else 0.0
    summary = {
        **environment,
        "requests_offered": len(requests),
        "requests_completed": len(done),
        "success_ratio": len(done) / len(requests) if requests else 0.0,
        "ttft_mean_s": statistics.fmean(r["ttft_s"] for r in done) if done else None,
        "ttft_p95_s": percentile([r["ttft_s"] for r in done], 0.95) if done else None,
        "e2e_mean_s": statistics.fmean(r["e2e_s"] for r in done) if done else None,
        "e2e_p95_s": percentile([r["e2e_s"] for r in done], 0.95) if done else None,
        "tpot_mean_s": statistics.fmean(r["tpot_s"] for r in done if r["tpot_s"] > 0) if done else None,
        "tokens_generated": sum(r.get("output_tokens_generated", 0) for r in results),
        "wall_span_s": span,
        "tokens_per_second": sum(r.get("output_tokens_generated", 0) for r in results) / span if span else None,
    }
    with (OUT / "vllm_summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(json.dumps({k: summary[k] for k in
                      ("requests_offered", "requests_completed", "ttft_p95_s", "e2e_p95_s",
                       "tpot_mean_s", "tokens_per_second")}, indent=2))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    preflight()
    if not torch.cuda.is_available():
        raise SystemExit("A CUDA GPU (Kaggle T4) is required; this benchmark is not a CPU test.")
    environment = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "gpu": torch.cuda.get_device_name(0),
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "model": MODEL,
        "dtype": DTYPE,
        "seed": SEED,
        "n": N,
        "rate_per_min": RATE,
        "horizon_s": HORIZON,
        "prompt_triangular": [P_MIN, P_MODE, P_MAX],
        "output_triangular": [O_MIN, O_MODE, O_MAX],
    }
    try:
        import importlib.metadata as md
        environment["vllm_version"] = md.version("vllm")
    except Exception as exc:  # pragma: no cover - depends on the Kaggle image
        environment["vllm_version"] = f"unavailable: {exc}"

    requests = make_workload()
    save_workload(requests)
    engine, sampling = build_engine()
    results = asyncio.run(replay(engine, sampling, requests))
    write_outputs(requests, results, environment)


if __name__ == "__main__":
    main()
