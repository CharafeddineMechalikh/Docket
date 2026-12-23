#!/usr/bin/env python3
"""Simulator cost and scaling: wall-clock time and peak memory of the engine itself.

Runs the light scenario at a fixed arrival rate, choosing the simulated duration so
that rate * duration / 60 equals the target request count, and records the wall
clock, the peak resident memory of the JVM, the work counters (offered, completed,
decode iterations, prefill steps) and their rates from summary.csv. Simulation
speed and simulated serving latency are separate performance dimensions: only the
former is measured here.
"""
import csv
import os
import subprocess
import sys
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

# requests, replicas, sampling interval in simulated seconds (0 disables sampling)
DEFAULT_CONFIGS = [(2000, 1, 1), (10000, 1, 1), (25000, 1, 1), (10000, 4, 1), (10000, 1, 0)]


def configs_from(argv):
    """Reads request:replica[:sampling] tuples from the command line, or the default sweep."""
    if not argv:
        return DEFAULT_CONFIGS
    configs = []
    for arg in argv:
        parts = [int(part) for part in arg.split(":")]
        configs.append((parts[0], parts[1], parts[2] if len(parts) > 2 else 1))
    return configs


def run(requests, replicas, sampling):
    out = RAW / f"n{requests}_r{replicas}_s{sampling}"
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    duration = requests * 60.0 / RATE
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "1", "-o", str(out),
           "-D", f"experiment.durationSeconds={duration:.1f}",
           "-D", f"workload.ratePerMinute={RATE}",
           "-D", f"replicas.count={replicas}",
           "-D", f"metrics.samplingIntervalSeconds={sampling}",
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
        raise SystemExit(f"run n={requests} r={replicas} s={sampling} failed with {proc.returncode}")
    with (out / "single-gpu-poisson" / "summary.csv").open(newline="", encoding="utf-8") as h:
        s = next(csv.DictReader(h))
    offered = int(float(s["requests_offered"]))
    decode = int(float(s["decode_iterations"]))
    prefill = int(float(s["prefill_steps"]))
    steps = decode + prefill
    return {"requests_target": requests, "replicas": replicas,
            "sampling_interval_s": sampling,
            "requests_offered": offered,
            "requests_completed": s["requests_completed"],
            "decode_iterations": decode,
            "prefill_steps": prefill,
            "steps": steps,
            "steps_per_second": round(steps / wall, 0),
            "requests_per_second": round(offered / wall, 1),
            "wall_seconds": round(wall, 3),
            "peak_rss_mb": round(peak / 2 ** 20, 1)}


rows = [run(n, r, s) for n, r, s in configs_from(sys.argv[1:])]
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
