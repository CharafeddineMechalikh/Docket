#!/usr/bin/env python3
"""Simulator cost and scaling: wall-clock time and peak memory of the engine itself.

Runs the light scenario at a fixed arrival rate, choosing the simulated duration so
that rate * duration / 60 equals the target request count, and records the wall
clock, the peak resident memory of the JVM, and the work counters (offered,
completed, decode iterations, prefill steps) from summary.csv. Simulation speed
and simulated serving latency are separate performance dimensions: only the
former is measured here.
"""
import csv
import os
import subprocess
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
RAW = OUT / "raw" / "scaling"
CP = os.pathsep.join(["target/classes", "target/lib/*"])
MAIN = "com.mechalikh.docket.cli.Main"
SCENARIO = "scenarios/single-gpu-poisson.properties"
RATE = 480  # arrivals per minute

DEFAULT_CONFIGS = [(2000, 1), (10000, 1), (25000, 1), (10000, 4)]


def configs_from(argv):
    """Reads request:replica pairs from the command line, or returns the default sweep."""
    if not argv:
        return DEFAULT_CONFIGS
    return [tuple(int(part) for part in arg.split(":")) for arg in argv]


def run(requests, replicas):
    out = RAW / f"n{requests}_r{replicas}"
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    duration = requests * 60.0 / RATE
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "1", "-o", str(out),
           "-D", f"experiment.durationSeconds={duration:.1f}",
           "-D", f"workload.ratePerMinute={RATE}",
           "-D", f"replicas.count={replicas}",
           str(ROOT / SCENARIO)]
    start = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    peak = 0
    ps = psutil.Process(proc.pid)
    while proc.poll() is None:
        try:
            # The launcher may hand the VM to a child process, so the whole tree is summed.
            tree = [ps] + ps.children(recursive=True)
            peak = max(peak, sum(p.memory_info().rss for p in tree))
        except psutil.Error:
            pass
        time.sleep(0.02)
    proc.wait()
    wall = time.perf_counter() - start
    if proc.returncode != 0:
        raise SystemExit(f"run n={requests} r={replicas} failed with {proc.returncode}")
    with (out / "single-gpu-poisson" / "summary.csv").open(newline="", encoding="utf-8") as h:
        s = next(csv.DictReader(h))
    return {"requests_target": requests, "replicas": replicas,
            "requests_offered": s["requests_offered"],
            "requests_completed": s["requests_completed"],
            "decode_iterations": s["decode_iterations"],
            "prefill_steps": s["prefill_steps"],
            "wall_seconds": round(wall, 3),
            "peak_rss_mb": round(peak / 2 ** 20, 1)}


import sys

rows = [run(n, r) for n, r in configs_from(sys.argv[1:])]
OUT.mkdir(parents=True, exist_ok=True)
path = OUT / "E23_simulator_scaling.csv"
existing = []
if path.exists():
    with path.open(newline="", encoding="utf-8") as h:
        existing = list(csv.DictReader(h))
fields = list(rows[0])
with path.open("w", newline="", encoding="utf-8") as h:
    writer = csv.DictWriter(h, fieldnames=fields)
    writer.writeheader()
    writer.writerows(existing)
    writer.writerows(rows)
for row in rows:
    print(row)
