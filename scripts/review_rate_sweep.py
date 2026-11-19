#!/usr/bin/env python3
"""20-seed rate sweep with per-seed spread for the arrival-rate figure."""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
CP = "target/classes;target/lib/*"
MAIN = "com.mechalikh.docket.cli.Main"
RATES = (15, 30, 60, 120, 240, 480)


def run(rate):
    out = OUT / "raw" / "e15" / f"rate{rate}"
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "20", "-s", "1", "-o", str(out),
           "-D", f"workload.ratePerMinute={rate}",
           str(ROOT / "scenarios" / "loaded-7b-memory-pressure.properties")]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"rate {rate}: {result.stderr[:500]}")
    with sorted(out.rglob("summary.csv"))[0].open(newline="") as handle:
        return list(csv.DictReader(handle))


def summarize(runs):
    result = {}
    for column in ("requests_offered", "requests_completed", "goodput", "ttft_s_mean", "ttft_s_p99"):
        values = [float(row[column]) for row in runs]
        mean = statistics.fmean(values)
        sd = statistics.stdev(values)
        result[column] = (mean, sd, 2.093 * sd / len(values) ** 0.5)
    return result


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    header = ["rate_per_minute", "repetitions"]
    for column in ("requests_offered", "requests_completed", "goodput", "ttft_s_mean", "ttft_s_p99"):
        header += [f"{column}_mean", f"{column}_sd", f"{column}_ci95"]
    rows = []
    for rate in RATES:
        runs = run(rate)
        stats = summarize(runs)
        rows.append([rate, len(runs)] + [f"{v:.6f}" for column in stats for v in stats[column]])
        print(f"rate {rate:3d}: completed {stats['requests_completed'][0]:6.2f} "
              f"+/- {stats['requests_completed'][2]:5.2f}")
    path = OUT / "E15_rate_sweep_20seeds.csv"
    with path.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(header)
        writer.writerows(rows)
    print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
