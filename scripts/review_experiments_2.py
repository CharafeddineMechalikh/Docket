#!/usr/bin/env python3
"""Runs the second round of review experiments: cache-read sensitivity, victim selection,
transfer sensitivity, and baseline dispersion.

Every number written here comes from a real simulator run. The outputs land in
results/review_experiments/ and are referenced from the paper.
"""
import csv
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
CP = "target/classes;target/lib/*"
MAIN = "com.mechalikh.docket.cli.Main"


def run(scenario, out_dir, reps=3, seed=1, overrides=None):
    """Runs one configuration and returns its summary rows."""
    if out_dir.exists():
        for p in sorted(out_dir.rglob("*"), reverse=True):
            if p.is_file():
                p.unlink()
            elif p.is_dir():
                p.rmdir()
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", str(reps), "-s", str(seed), "-o", str(out_dir)]
    for key, value in (overrides or {}).items():
        cmd += ["-D", f"{key}={value}"]
    cmd.append(str(scenario))
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{scenario} {overrides}: {result.stderr[:600]}")
    path = sorted(out_dir.rglob("summary.csv"))[0]
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def mean(rows, column):
    return statistics.fmean(float(r[column]) for r in rows)


def sd(rows, column):
    values = [float(r[column]) for r in rows]
    return statistics.stdev(values) if len(values) > 1 else 0.0


def recompute_ratio(out_dir):
    """Recomputed tokens over all prefill tokens processed, from the per-request rows."""
    recomputed = 0.0
    processed = 0.0
    for path in out_dir.rglob("requests.csv"):
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                recomputed += float(row["recomputed_tokens"])
                processed += float(row["input_tokens"]) + float(row["recomputed_tokens"])
    return recomputed / processed if processed else 0.0


def write(name, header, rows):
    path = OUT / name
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"wrote {path.relative_to(ROOT)} ({len(rows)} rows)")


def alpha_sweep():
    scenario = ROOT / "scenarios" / "loaded-7b-memory-pressure.properties"
    rows = []
    for alpha in ("0.25", "0.5", "0.75", "1.0"):
        out_dir = OUT / "raw" / "alpha" / f"a{alpha.replace('.', 'p')}"
        runs = run(scenario, out_dir, overrides={"cost.kvReadFraction": alpha})
        rows.append([alpha, f"{mean(runs, 'requests_completed'):.2f}", f"{mean(runs, 'goodput'):.4f}",
                     f"{mean(runs, 'ttft_s_p99'):.6f}", f"{mean(runs, 'mean_batch'):.3f}",
                     f"{mean(runs, 'preemptions'):.2f}", f"{mean(runs, 'cache_refusals'):.1f}",
                     f"{mean(runs, 'tokens_per_second'):.1f}"])
    write("E10_alpha.csv",
          ["kv_read_fraction", "completed", "goodput", "ttft_p99_s", "mean_batch", "preemptions",
           "cache_refusals", "tokens_per_second"], rows)


def victim_sweep():
    scenario = ROOT / "scenarios" / "loaded-7b-memory-pressure.properties"
    rows = []
    for order in ("newest-first", "lowest-priority", "longest-context"):
        out_dir = OUT / "raw" / "victim" / order
        runs = run(scenario, out_dir, reps=5, overrides={"replica.victimOrder": order})
        rows.append([order, f"{mean(runs, 'requests_completed'):.2f}", f"{mean(runs, 'goodput'):.4f}",
                     f"{mean(runs, 'preemptions'):.2f}", f"{mean(runs, 'ttft_s_mean'):.6f}",
                     f"{mean(runs, 'ttft_s_p99'):.6f}", f"{mean(runs, 'tpot_s_p99'):.6f}",
                     f"{mean(runs, 'peak_cache_occupancy'):.4f}", f"{mean(runs, 'stalled_steps'):.1f}",
                     f"{recompute_ratio(out_dir):.4f}", f"{sd(runs, 'requests_completed'):.2f}"])
    write("E9_victim.csv",
          ["victim_order", "completed", "goodput", "preemptions", "ttft_mean_s", "ttft_p99_s",
           "tpot_p99_s", "peak_cache", "stalled_steps", "recompute_ratio", "completed_sd"], rows)


def transfer_sweep():
    scenario = ROOT / "examples" / "13-prefill-decode-disaggregation" / "scenarios" / "ex13-pd-homogeneous.properties"
    rows = []
    for bandwidth in ("1000", "10000", "100000", "400000"):
        out_dir = OUT / "raw" / "transfer" / f"bw{bandwidth}"
        runs = run(scenario, out_dir, overrides={"link.fabric.capacityMbps": bandwidth})
        rows.append(["capacity", bandwidth, f"{mean(runs, 'ttft_s_mean'):.6f}", f"{mean(runs, 'ttft_s_p99'):.6f}",
                     f"{mean(runs, 'tpot_s_mean'):.6f}", f"{mean(runs, 'e2e_s_p99'):.6f}",
                     f"{mean(runs, 'requests_completed'):.2f}", f"{mean(runs, 'tokens_per_second'):.1f}"])
    for latency in ("0.5", "5", "20"):
        out_dir = OUT / "raw" / "transfer" / f"lat{latency.replace('.', 'p')}"
        runs = run(scenario, out_dir, overrides={"link.fabric.latencyMs": latency})
        rows.append(["latency", latency, f"{mean(runs, 'ttft_s_mean'):.6f}", f"{mean(runs, 'ttft_s_p99'):.6f}",
                     f"{mean(runs, 'tpot_s_mean'):.6f}", f"{mean(runs, 'e2e_s_p99'):.6f}",
                     f"{mean(runs, 'requests_completed'):.2f}", f"{mean(runs, 'tokens_per_second'):.1f}"])
    write("E11_transfer.csv",
          ["dimension", "value", "ttft_mean_s", "ttft_p99_s", "tpot_mean_s", "e2e_p99_s", "completed",
           "tokens_per_second"], rows)


def baseline_dispersion():
    rows = []
    for label, scenario in (("light", ROOT / "scenarios" / "single-gpu-poisson.properties"),
                            ("loaded", ROOT / "scenarios" / "loaded-7b-memory-pressure.properties")):
        out_dir = OUT / "raw" / "baseline-dispersion" / label
        runs = run(scenario, out_dir)
        for column in ("requests_offered", "requests_completed", "success_ratio", "goodput", "ttft_s_mean",
                       "ttft_s_p99", "e2e_s_mean", "e2e_s_p99", "tpot_s_mean", "queueing_s_mean",
                       "prefill_s_mean", "decode_s_mean", "tokens_per_second", "mean_batch", "peak_batch",
                       "preemptions", "cache_refusals", "stalled_steps", "peak_cache_occupancy",
                       "device_utilisation", "energy_j"):
            rows.append([label, column, f"{mean(runs, column):.6f}", f"{sd(runs, column):.6f}",
                         f"{statistics.median(float(r[column]) for r in runs):.6f}"])
    write("E12_baseline_dispersion.csv", ["scenario", "metric", "mean", "sd", "median"], rows)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    alpha_sweep()
    victim_sweep()
    transfer_sweep()
    baseline_dispersion()
