#!/usr/bin/env python3
"""Run the reviewer's feasible experiments (E2, E3, E5, E7) and aggregate artifacts.

All runs use the committed scenarios unchanged; every manipulated factor is applied
as a -D override. Raw artifacts go under results/review_experiments/raw/.
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "review_experiments" / "raw"
OUT = ROOT / "results" / "review_experiments"

LOADED = "scenarios/loaded-7b-memory-pressure.properties"
MAIN = "com.mechalikh.docket.cli.Main"
CP = "target/classes;target/lib/*"


def run(name: str, overrides: list[str], reps: int = 3) -> Path:
    dest = RAW / name
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", str(reps), "-s", "1", "-o", str(dest)]
    cmd += ["-D" + o for o in overrides]
    cmd += [LOADED]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name} failed: {result.stderr[:500]}")
    summary = dest / "loaded-7b-memory-pressure" / "summary.csv"
    (dest / "summary.csv").write_bytes(summary.read_bytes())
    return dest / "summary.csv"


def read_summary(p: Path) -> dict:
    with p.open(newline="", encoding="utf-8") as f:
        return next(csv.DictReader(f))


def mean_sd_ci(values: list[float]) -> tuple[float, float, float]:
    m = statistics.mean(values)
    sd = statistics.stdev(values) if len(values) > 1 else 0.0
    ci = 1.96 * sd / math.sqrt(len(values)) if len(values) > 1 else 0.0
    return m, sd, ci


def e2() -> None:
    factors = {
        "tflops": ["device.achievedTFLOPS.fp16=60", "device.achievedTFLOPS.fp16=100", "device.achievedTFLOPS.fp16=140"],
        "bandwidth": ["device.memoryBandwidthGBs=420", "device.memoryBandwidthGBs=700", "device.memoryBandwidthGBs=980"],
        "launch": ["device.kernelLaunchOverheadMs=0.25", "device.kernelLaunchOverheadMs=0.5", "device.kernelLaunchOverheadMs=1.0"],
        "preemption": ["replica.allowPreemption=false", "replica.allowPreemption=true"],
    }
    rows = []
    for factor, variants in factors.items():
        for i, override in enumerate(variants):
            name = f"e2/{factor}_{i}"
            s = read_summary(run(name, [override]))
            rows.append({
                "factor": factor, "variant": override,
                "goodput": s.get("goodput", ""), "ttft_p99": s.get("ttft_s_p99", ""),
                "completed": s.get("requests_completed", ""), "preemptions": s.get("preemptions", ""),
                "cache_refusals": s.get("cache_refusals", ""), "mean_batch": s.get("mean_batch", ""),
            })
    write_csv(OUT / "E2_sensitivity.csv", rows)


def e3() -> None:
    rows = []
    for label, overrides in [("preemption_on", ["replica.allowPreemption=true"]),
                             ("preemption_off", ["replica.allowPreemption=false"])]:
        p = read_summary(run(f"e3/{label}", overrides, reps=20))
        rows.append({"arm": label, "seed": "1", "reps": 20,
                     "completed": p.get("requests_completed", ""), "goodput": p.get("goodput", ""),
                     "ttft_p99": p.get("ttft_s_p99", ""), "utilisation": p.get("device_utilisation", "")})
    write_csv(OUT / "E3_statistical.csv", rows)


def e5() -> None:
    variants = {
        "oracle": ["workload.prediction=oracle"],
        "constant": ["workload.prediction=constant", "workload.predictionConstant=128"],
        "bias_0p5": ["workload.prediction=biased-factor", "workload.predictionFactor=0.5"],
        "bias_0p75": ["workload.prediction=biased-factor", "workload.predictionFactor=0.75"],
        "bias_1p25": ["workload.prediction=biased-factor", "workload.predictionFactor=1.25"],
        "bias_1p5": ["workload.prediction=biased-factor", "workload.predictionFactor=1.5"],
    }
    rows = []
    for label, overrides in variants.items():
        s = read_summary(run(f"e5/{label}", overrides))
        rows.append({"arm": label, "goodput": s.get("goodput", ""),
                     "completed": s.get("requests_completed", ""),
                     "cache_refusals": s.get("cache_refusals", ""),
                     "preemptions": s.get("preemptions", ""), "ttft_p99": s.get("ttft_s_p99", "")})
    write_csv(OUT / "E5_prediction.csv", rows)


def e7() -> None:
    variants = {"block_8": ["replica.tokensPerBlock=8"],
                "block_16": ["replica.tokensPerBlock=16"],
                "block_32": ["replica.tokensPerBlock=32"]}
    rows = []
    for label, overrides in variants.items():
        s = read_summary(run(f"e7/{label}", overrides))
        rows.append({"arm": label, "peak_cache": s.get("peak_cache_occupancy", ""),
                     "cache_refusals": s.get("cache_refusals", ""),
                     "preemptions": s.get("preemptions", ""),
                     "completed": s.get("requests_completed", "")})
    write_csv(OUT / "E7_fragmentation.csv", rows)


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["e2", "e3", "e5", "e7"])
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    funcs = {"e2": e2, "e3": e3, "e5": e5, "e7": e7}
    for key, fn in funcs.items():
        if args.only and key != args.only:
            continue
        print(f"running {key}", flush=True)
        fn()
    print("done", flush=True)


if __name__ == "__main__":
    main()
