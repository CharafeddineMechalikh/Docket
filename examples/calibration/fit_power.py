#!/usr/bin/env python3
"""Fit prefill and decode power from measured GPU energy, and check both on held-out runs.

Docket executes a step as either a prefill or a decode iteration, so a device can carry one power
for each. Each figure is total joules over total seconds:

    prefillPowerWatts = sum(prefill joules) / sum(prefill seconds)
    decodePowerWatts  = sum(decode joules)  / sum(decode seconds)
    activePowerWatts  = sum(joules) / sum(seconds), over the same requests

A request is one prefill and n - 1 decode iterations, for n = 16, 128 and 512 output tokens.
The fit uses Llama-3.1-8B from one measurement set. The errors are on other models and on other
boards, using the measured durations, so they contain power error only.

It also fits the two H100 roofline coefficients used by scenarios/h100-vllm-llama31-8b.properties,
from the batch-1 rows of the same fit set.

Usage:
    python examples/calibration/fit_power.py
"""

import csv
from pathlib import Path

ROWS = list(csv.DictReader(
    (Path(__file__).resolve().parent / "measurements/vllm-gpu-power-2026-11.csv").open()))
OUTPUT_TOKENS = (16, 128, 512)
FIT_SET = "gpu-energy-boards"

# Llama-3.1-8B, from the publisher's config.json.
PARAMETERS = 8_030_261_248
LAYERS = 32
QUERY_DIMENSION = 4096
KV_BYTES_PER_TOKEN = 2 * LAYERS * 8 * 128 * 2


def configurations():
    found = {}
    for row in ROWS:
        key = (row["set"], row["gpu"], row["model"], int(row["batch"]), int(row["prompt_tokens"]))
        found.setdefault(key, {})[row["phase"]] = (float(row["seconds_per_unit"]),
                                                   float(row["joules_per_unit"]))
    return found


def requests(configs):
    """Yields prefill seconds, decode seconds, prefill joules, decode joules, output tokens."""
    for phases in configs:
        for n in OUTPUT_TOKENS:
            (ps, pj), (ds, dj) = phases["prefill"], phases["decode"]
            yield ps, (n - 1) * ds, pj, (n - 1) * dj, n


def fit(configs):
    ps, ds, pj, dj, _ = (sum(column) for column in zip(*requests(configs)))
    return {"active": (pj + dj) / (ps + ds), "prefill": pj / ps, "decode": dj / ds}


def mean_error(configs, prefill, decode, tokens=None):
    errors = [abs((prefill * ps + decode * ds) / (pj + dj) - 1)
              for ps, ds, pj, dj, n in requests(configs) if tokens in (None, n)]
    return 100 * sum(errors) / len(errors)


def main():
    configs = configurations()
    for gpu in ("a100", "h100", "h200"):
        watts = fit([v for k, v in configs.items() if k[0] == FIT_SET and k[1] == gpu])
        print(f"{gpu}: active {watts['active']:.1f} W, prefill {watts['prefill']:.1f} W, "
              f"decode {watts['decode']:.1f} W")
        idle = [float(row["idle_watts"]) for row in ROWS
                if row["set"] == FIT_SET and row["gpu"] == gpu and row["phase"] == "prefill"]
        print(f"  idle {sum(idle) / len(idle):.1f} W")
        held_out = {
            "other models": [v for k, v in configs.items()
                             if k[0] != FIT_SET and k[1] == gpu and k[2] != "llama31-8b"],
            "other boards": [v for k, v in configs.items()
                             if k[0] != FIT_SET and k[1] == gpu and k[2] == "llama31-8b"]}
        for name, group in held_out.items():
            for tokens in (None,) + OUTPUT_TOKENS:
                one = mean_error(group, watts["active"], watts["active"], tokens)
                two = mean_error(group, watts["prefill"], watts["decode"], tokens)
                print(f"  {name}, {tokens or 'all'} output tokens: "
                      f"one power {one:.1f}%, two powers {two:.1f}%")
    h100 = {k[4]: v for k, v in configs.items() if k[0] == FIT_SET and k[1] == "h100" and k[3] == 1}
    tokens = 2048
    flops = 2 * PARAMETERS * tokens + 4 * LAYERS * QUERY_DIMENSION * tokens * (tokens + 1) / 2
    # 512 output tokens: the cache read by the 511 iterations averages prompt + 255 tokens.
    moved = sum(2 * PARAMETERS + KV_BYTES_PER_TOKEN * (prompt + 256) for prompt in h100)
    seconds = sum(phases["decode"][0] for phases in h100.values())
    print(f"h100 achieved throughput: {flops / h100[tokens]['prefill'][0] / 1e12:.4f} TFLOPS")
    print(f"h100 effective bandwidth: {moved / seconds / 1e9:.3f} GB/s")


if __name__ == "__main__":
    main()
