#!/usr/bin/env python3
"""Measure the two device coefficients Docket's `roofline-calibrated` model needs, on a CUDA GPU.

It mirrors examples/calibration/fit.py exactly. Docket prices a step as

    seconds = max(flops / achievedFlopsPerSecond, bytes / bandwidthBytesPerSecond)

and the CPU calibration fits the two device-wide coefficients as

    achievedFlopsPerSecond  = sum(prefill flops) / sum(prefill seconds)
    bandwidthBytesPerSecond = decode bytes per token / measured seconds per token

This script measures those two quantities on a GPU with HuggingFace Transformers instead of
llama.cpp, computes the same flop and byte counts from the model's config, and prints a
validation table (measured vs roofline-predicted at each point) plus a ready-to-paste block.

Usage, in a Colab/Kaggle cell (T4, P100, A100 all fit a 0.5B model in fp16):

    !pip -q install "transformers>=4.45"
    # save this file as gpu_benchmark.py, then:
    !python gpu_benchmark.py
    # or with a different model / precision:
    !python gpu_benchmark.py --model Qwen/Qwen2.5-0.5B-Instruct --dtype fp16 \
        --prompt-lengths 256,512,1024 --depths 0,512,2048 --generated 128 \
        --repeats 10 --order shuffled --peak-bandwidth-gbs 320

Paste back the whole "PASTE THIS BACK" block, and attach the JSON file if you can.
Nothing here measures power: the coefficients are for service time only.
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
from datetime import datetime, timezone
from pathlib import Path

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, __version__ as HF_VERSION

DTYPES = {"fp16": torch.float16, "bf16": torch.bfloat16, "fp32": torch.float32}


# ---- Docket's arithmetic, copied from RooflineAnalyticalCostModel / fit.py -------------------
def prefill_flops(parameters: int, layers: int, query_dimension: int, tokens: int, cached: int = 0) -> float:
    """FLOPs for one prefill of `tokens` new tokens with `cached` prefix tokens already in the KV cache.

    Attention arithmetic uses the query-head width; the KV-head width sizes cache storage and
    traffic, which is a separate quantity under grouped-query attention.
    """
    projections = 2.0 * parameters * tokens
    attention = 4.0 * layers * query_dimension * (tokens * cached + tokens * (tokens + 1.0) / 2.0)
    return projections + attention


def decode_bytes(weight_bytes: int, kv_bytes_per_token: int, context_tokens: float, sequences: int = 1) -> float:
    """Bytes one decode step moves: weights + cache read + cache write, activations left at zero."""
    return weight_bytes + kv_bytes_per_token * context_tokens + kv_bytes_per_token * sequences


# ---- Timing helpers -------------------------------------------------------------------------
def time_call(fn, warmup: int, repeats: int) -> tuple[float, list[float]]:
    """Mean wall time over `repeats` CUDA-event-timed calls, after `warmup` untimed ones."""
    for _ in range(warmup):
        fn()
    torch.cuda.synchronize()
    samples = []
    for _ in range(repeats):
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        fn()
        end.record()
        torch.cuda.synchronize()
        samples.append(start.elapsed_time(end) / 1000.0)
    return sum(samples) / len(samples), samples


def measure_prefill(model, vocab: int, tokens: int, device, warmup: int, repeats: int) -> dict:
    # Full forward, including lm_head logits for every position: Docket's 2*P*tokens term counts
    # the projection matrices (and the tied embedding) on every prompt token.
    input_ids = torch.randint(0, vocab, (1, tokens), device=device, dtype=torch.long)

    def call():
        with torch.inference_mode():
            model(input_ids=input_ids, use_cache=False)

    seconds, samples = time_call(call, warmup, repeats)
    return {
        "tokens": tokens,
        "seconds": seconds,
        "samples_s": samples,
        "tokens_per_second": tokens / seconds,
    }


def measure_decode(model, tokenizer, vocab: int, depth: int, generated: int, device,
                   warmup: int, repeats: int) -> dict:
    # depth 0 cannot be an empty tensor, so one dummy token stands in for no prefix, exactly as
    # llama-bench's -d 0 point does. Token values are irrelevant; only sequence length matters.
    prefix = max(depth, 1)
    input_ids = torch.randint(0, vocab, (1, prefix), device=device, dtype=torch.long)

    def call():
        with torch.inference_mode():
            model.generate(
                input_ids=input_ids,
                max_new_tokens=generated,
                do_sample=False,
                use_cache=True,
                pad_token_id=tokenizer.eos_token_id,
            )

    seconds, samples = time_call(call, warmup, repeats)
    return {
        "depth": depth,
        "generated": generated,
        "seconds": seconds,
        "samples_s": samples,
        "tokens_per_second": generated / seconds,
        # llama-bench's mean context over the generated window, as fit.py uses for -d 0
        "mean_context": depth + (generated - 1) / 2.0,
    }


# ---- Report ----------------------------------------------------------------------------------
def pct(predicted: float, measured: float) -> float:
    return 100.0 * (predicted - measured) / measured


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="Qwen/Qwen2.5-0.5B-Instruct")
    ap.add_argument("--dtype", choices=DTYPES, default="fp16")
    ap.add_argument("--prompt-lengths", default="256,512,1024")
    ap.add_argument("--depths", default="0,512,2048")
    ap.add_argument("--generated", type=int, default=128)
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--warmup", type=int, default=2)
    ap.add_argument("--order", choices=("fixed", "shuffled"), default="shuffled",
                    help="shuffling removes warm-up/clock drift from the one-sweep fit")
    ap.add_argument("--peak-bandwidth-gbs", type=float, default=None,
                    help="optional datasheet HBM bandwidth, to flag an overhead-bound fit")
    ap.add_argument("--output", default=None)
    # In a notebook cell, sys.argv can still carry the kernel's own "-f kernel-....json" flag.
    # Ignore anything we do not recognise so the script runs both as `!python gpu_benchmark.py`
    # and when its body is executed directly in a Colab/Kaggle cell.
    args, _unknown = ap.parse_known_args()

    if not torch.cuda.is_available():
        raise SystemExit("No CUDA GPU visible. Run this on Colab (T4) or a Kaggle GPU notebook.")

    torch.manual_seed(0)
    device = torch.device("cuda")
    props = torch.cuda.get_device_properties(0)
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=DTYPES[args.dtype]).to(device).eval()

    cfg = model.config
    parameters = sum(p.numel() for p in model.parameters())  # exact, including tied embeddings
    layers = cfg.num_hidden_layers
    query_heads = cfg.num_attention_heads
    kv_heads = getattr(cfg, "num_key_value_heads", query_heads)
    head_dim = getattr(cfg, "head_dim", cfg.hidden_size // query_heads)
    query_dimension = query_heads * head_dim
    kv_dimension = kv_heads * head_dim
    bytes_per_scalar = 4 if args.dtype == "fp32" else 2
    weight_bytes = parameters * bytes_per_scalar
    kv_bytes_per_token = 2 * layers * kv_dimension * bytes_per_scalar  # K and V
    vocab = model.get_input_embeddings().weight.shape[0]

    lengths = [int(x) for x in args.prompt_lengths.split(",") if x.strip()]
    depths = [int(x) for x in args.depths.split(",") if x.strip()]

    # One shuffled sweep interleaves the points, so an allocation or clock ramp affects no single
    # length. The seed makes the order reproducible and the results are reported back in input order.
    rng = random.Random(0)
    points = [("prefill", n) for n in lengths] + [("decode", d) for d in depths]
    if args.order == "shuffled":
        rng.shuffle(points)
    prefill_by_n, decode_by_d = {}, {}
    for kind, value in points:
        print(f"Measuring {kind} {value}...", flush=True)
        if kind == "prefill":
            prefill_by_n[value] = measure_prefill(model, vocab, value, device, args.warmup, args.repeats)
        else:
            decode_by_d[value] = measure_decode(model, tokenizer, vocab, value, args.generated,
                                                device, args.warmup, args.repeats)
    prefill = [prefill_by_n[n] for n in lengths]
    decode = [decode_by_d[d] for d in depths]

    # Fit exactly as examples/calibration/fit.py does: prefill totals, decode at depth 0.
    total_flops = sum(prefill_flops(parameters, layers, query_dimension, r["tokens"]) for r in prefill)
    total_seconds = sum(r["seconds"] for r in prefill)
    achieved_flops = total_flops / total_seconds
    d0 = next(r for r in decode if r["depth"] == 0)
    bytes_per_token = decode_bytes(weight_bytes, kv_bytes_per_token, d0["mean_context"])
    bandwidth = bytes_per_token / (1.0 / d0["tokens_per_second"])

    validation = []
    for r in prefill:
        predicted = prefill_flops(parameters, layers, query_dimension, r["tokens"]) / achieved_flops
        validation.append({"point": f"prefill {r['tokens']}", "measured_s": r["seconds"],
                           "predicted_s": predicted, "diff_pct": pct(predicted, r["seconds"])})
    for r in decode:
        b = decode_bytes(weight_bytes, kv_bytes_per_token, r["mean_context"])
        predicted = b / bandwidth
        measured = 1.0 / r["tokens_per_second"]
        validation.append({"point": f"decode depth {r['depth']}", "measured_s": measured,
                           "predicted_s": predicted, "diff_pct": pct(predicted, measured)})

    source = (f"Transformers {HF_VERSION} / PyTorch {torch.__version__} on "
              f"{torch.cuda.get_device_name(0)}, model {args.model} {args.dtype}, "
              f"{datetime.now(timezone.utc).date().isoformat()}")

    result = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "engine": f"HuggingFace Transformers {HF_VERSION}, PyTorch {torch.__version__}",
        "device": torch.cuda.get_device_name(0),
        "gpu_memory_gib": round(props.total_memory / 1024**3, 2),
        "model": args.model,
        "precision": args.dtype,
        "model_constants": {
            "parameters": parameters, "layers": layers, "query_heads": query_heads,
            "kv_heads": kv_heads, "head_dimension": head_dim,
            "query_dimension": query_dimension, "kv_dimension": kv_dimension,
            "weight_bytes": weight_bytes, "kv_bytes_per_token": kv_bytes_per_token,
            "vocabulary_size": vocab,
        },
        "settings": {"repeats": args.repeats, "warmup": args.warmup, "generated": args.generated,
                     "order": args.order, "peak_bandwidth_gbs": args.peak_bandwidth_gbs},
        "prefill": prefill,
        "decode": decode,
        "fit": {
            "prefill_flops_total": total_flops, "prefill_seconds_total": total_seconds,
            "achieved_flops": achieved_flops, "achieved_tflops": achieved_flops / 1e12,
            "decode_bytes_per_token": bytes_per_token,
            "effective_bandwidth_bytes_s": bandwidth, "effective_bandwidth_gbs": bandwidth / 1e9,
        },
        "validation": validation,
        "calibration_source": source,
    }

    out = Path(args.output or f"docket-gpu-{args.dtype}-{args.model.split('/')[-1]}.json")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print("\n" + "=" * 72)
    print("PASTE THIS BACK")
    print("=" * 72)
    print(f"GPU:     {result['device']} ({result['gpu_memory_gib']} GiB)")
    print(f"Engine:  {result['engine']}")
    print(f"Model:   {args.model}, {args.dtype}, {parameters:,} parameters, "
          f"{layers} layers, {kv_heads} kv heads x {head_dim}")
    print(f"Settings: {args.repeats} measured reps, {args.warmup} warmup, {args.generated} decode tokens, "
          f"{args.order} order")
    print("\nPrefill measurements (mean seconds +/- sample SD):")
    for r in prefill:
        print(f"  {r['tokens']:>5} tokens : {r['tokens_per_second']:8.2f} tok/s, "
              f"{r['seconds']:8.4f} +/- {statistics.stdev(r['samples_s']):.4f} s")
    print("\nDecode measurements (batch 1):")
    for r in decode:
        print(f"  depth {r['depth']:>4}   : {r['tokens_per_second']:8.2f} tok/s, "
              f"mean context {r['mean_context']:.1f}, "
              f"{r['seconds']:.4f} +/- {statistics.stdev(r['samples_s']):.4f} s")
    print("\nFit:")
    print(f"  achieved FLOPS      : {achieved_flops:.4e}  ({achieved_flops/1e12:.4f} TFLOPS)")
    print(f"  effective bandwidth : {bandwidth:.6e}  ({bandwidth/1e9:.3f} GB/s)")
    if args.peak_bandwidth_gbs:
        fraction = (bandwidth / 1e9) / args.peak_bandwidth_gbs
        print(f"  peak HBM bandwidth  : {args.peak_bandwidth_gbs:.1f} GB/s "
              f"(fit is {100*fraction:.0f}% of peak)")
        if fraction < 0.5:
            print("  WARNING: the decode fit is dominated by engine overhead, not HBM bandwidth;")
            print("           it is an engine-effective rate, not a device bandwidth.")
    print("\nValidation (Docket roofline prediction vs measured):")
    for v in validation:
        print(f"  {v['point']:<20} measured {v['measured_s']:8.4f} s, "
              f"predicted {v['predicted_s']:8.4f} s, {v['diff_pct']:+6.1f}%")
    print("\nScenario snippet:")
    print(f"  model.parameterCount={parameters}")
    print(f"  model.precision={args.dtype}")
    print(f"  device.achievedTFLOPS.{args.dtype}={achieved_flops/1e12:.4f}")
    print(f"  device.memoryBandwidthGBs={bandwidth/1e9:.3f}")
    print(f"  cost.model=roofline-calibrated")
    print(f"  cost.calibration.source={source}")
    print(f"\nRaw JSON: {out.resolve()}")


if __name__ == "__main__":
    main()
