#!/usr/bin/env python3
"""Arrival-horizon versus drain-to-completion experiment, 20 repetitions each."""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
CP = "target/classes;target/lib/*"
MAIN = "com.mechalikh.docket.cli.Main"
SCENARIO = "scenarios/loaded-7b-memory-pressure.properties"
T19 = 2.093


def run(drain):
    name = "drain" if drain else "arrival_horizon"
    out = OUT / "raw" / "drain" / name
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "20", "-s", "1", "-o", str(out)]
    if drain:
        cmd += ["-D", "experiment.drainAtHorizon=true"]
    cmd.append(str(ROOT / SCENARIO))
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{name}: {result.stderr[:800]}")
    with sorted(out.rglob("summary.csv"))[0].open(newline="") as handle:
        return list(csv.DictReader(handle))


def stats(rows, column):
    values = [float(r[column]) for r in rows]
    mean = statistics.fmean(values)
    sd = statistics.stdev(values)
    return mean, sd, T19 * sd / len(values) ** 0.5


def main():
    rows = []
    for drain in (False, True):
        runs = run(drain)
        label = "drain_to_completion" if drain else "arrival_horizon"
        for column, short in [("requests_completed", "completed"),
                              ("goodput", "goodput"),
                              ("ttft_s_p99", "ttft_p99"),
                              ("e2e_s_p99", "e2e_p99")]:
            mean, sd, ci = stats(runs, column)
            rows.append({"arm": label, "metric": short, "n": len(runs),
                         "mean": f"{mean:.6f}", "sd": f"{sd:.6f}", "ci95": f"{ci:.6f}"})
        print(f"{label}: n={len(runs)}")
    path = OUT / "E22_drain_horizon.csv"
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
