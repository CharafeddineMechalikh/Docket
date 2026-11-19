#!/usr/bin/env python3
"""20-seed uncertainty for the main stochastic comparisons of the evaluation."""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
CP = "target/classes;target/lib/*"
MAIN = "com.mechalikh.docket.cli.Main"
T19 = 2.093  # two-sided 95% critical value for 19 degrees of freedom

CASES = [
    ("baseline-loaded", "scenarios/loaded-7b-memory-pressure.properties", {}),
    ("rate-60", "scenarios/loaded-7b-memory-pressure.properties", {"workload.ratePerMinute": "60"}),
    ("rate-120", "scenarios/loaded-7b-memory-pressure.properties", {"workload.ratePerMinute": "120"}),
    ("batch-16", "scenarios/loaded-7b-memory-pressure.properties", {"replica.maxBatchSize": "16"}),
    ("batch-64", "scenarios/loaded-7b-memory-pressure.properties", {"replica.maxBatchSize": "64"}),
    ("chunk-128", "scenarios/loaded-7b-memory-pressure.properties", {"replica.maxPrefillChunkTokens": "128"}),
    ("chunk-512", "scenarios/loaded-7b-memory-pressure.properties", {"replica.maxPrefillChunkTokens": "512"}),
    ("disagg-identical", "examples/13-prefill-decode-disaggregation/scenarios/ex13-pd-homogeneous.properties", {}),
    ("disagg-specialised", "examples/13-prefill-decode-disaggregation/scenarios/ex13-pd-heterogeneous.properties", {}),
]


def run(name, scenario, overrides):
    out = OUT / "raw" / "e14" / name
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "20", "-s", "1", "-o", str(out)]
    for key, value in overrides.items():
        cmd += ["-D", f"{key}={value}"]
    cmd.append(str(ROOT / scenario))
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name}: {result.stderr[:500]}")
    summary = sorted(out.rglob("summary.csv"))[0]
    with summary.open(newline="") as handle:
        return list(csv.DictReader(handle))


def stats(rows, column):
    values = [float(r[column]) for r in rows]
    mean = statistics.fmean(values)
    sd = statistics.stdev(values)
    return mean, sd, T19 * sd / len(values) ** 0.5


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    header = ["case", "repetitions", "completed_mean", "completed_sd", "completed_ci95",
              "goodput_mean", "goodput_sd", "goodput_ci95", "ttft_p99_mean", "ttft_p99_sd",
              "ttft_p99_ci95"]
    rows = []
    for name, scenario, overrides in CASES:
        runs = run(name, scenario, overrides)
        c = stats(runs, "requests_completed")
        g = stats(runs, "goodput")
        t = stats(runs, "ttft_s_p99")
        rows.append([name, len(runs)] + [f"{v:.6f}" for v in c + g + t])
        print(f"{name:20s} completed {c[0]:7.2f} +/- {c[2]:5.2f}, "
              f"goodput {g[0]:.4f} +/- {g[2]:.4f}")
    path = OUT / "E14_statistical_20seeds.csv"
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
