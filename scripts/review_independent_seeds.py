#!/usr/bin/env python3
"""Independent-base-seed experiment for workload generalisation.

Runs the same controlled cases with several independently chosen base seeds,
20 index-salted repetitions per seed. This tests between-seed variability in
addition to the conditional within-seed variability already reported.
"""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
CP = "target/classes;target/lib/*"
MAIN = "com.mechalikh.docket.cli.Main"
SEEDS = [1, 7, 19, 42, 101]
CASES = {
    "baseline": ("scenarios/loaded-7b-memory-pressure.properties", {}),
    "chunk128": ("scenarios/loaded-7b-memory-pressure.properties",
                 {"replica.maxPrefillChunkTokens": "128"}),
    "batch8": ("scenarios/loaded-7b-memory-pressure.properties",
               {"replica.maxBatchSize": "8"}),
    "no_preempt": ("scenarios/loaded-7b-memory-pressure.properties",
                   {"replica.allowPreemption": "false"}),
}


def run_case(name, scenario, overrides, seed):
    out = OUT / "raw" / "independent_seeds" / f"{name}_s{seed}"
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "20", "-s", str(seed), "-o", str(out)]
    for key, value in overrides.items():
        cmd += ["-D", f"{key}={value}"]
    cmd.append(str(ROOT / scenario))
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name} seed {seed}: {result.stderr[:500]}")
    with sorted(out.rglob("summary.csv"))[0].open(newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    rows = []
    for name, (scenario, overrides) in CASES.items():
        for seed in SEEDS:
            runs = run_case(name, scenario, overrides, seed)
            completed = [float(r["requests_completed"]) for r in runs]
            goodput = [float(r["goodput"]) for r in runs]
            ttft99 = [float(r["ttft_s_p99"]) for r in runs]
            rows.append({
                "case": name, "base_seed": seed, "repetitions": len(runs),
                "completed_mean": statistics.fmean(completed),
                "completed_sd": statistics.stdev(completed),
                "goodput_mean": statistics.fmean(goodput),
                "goodput_sd": statistics.stdev(goodput),
                "ttft_p99_mean": statistics.fmean(ttft99),
                "ttft_p99_sd": statistics.stdev(ttft99),
            })
            print(f"{name} seed={seed}: completed {rows[-1]['completed_mean']:.2f} "
                  f"sd {rows[-1]['completed_sd']:.2f}")
    path = OUT / "E21_independent_base_seeds.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
