#!/usr/bin/env python3
"""E4 scheduling x chunk factorial with 20 independent seeds and paired seed structure."""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "review_experiments" / "raw" / "e4_20"
OUT = ROOT / "results" / "review_experiments" / "E17_e4_20seeds.csv"
SCEN = "scenarios/loaded-7b-memory-pressure.properties"
T19 = 2.093
POLICIES = ("prefill-first", "decode-first", "interleaved")
CHUNKS = (128, 512, 1024, 2048)


def run(policy, chunk):
    name = f"{policy}_c{chunk}"
    dest = RAW / name
    if dest.exists():
        for path in sorted(dest.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    cmd = ["java", "-cp", "target/classes;target/lib/*", "com.mechalikh.docket.cli.Main",
           "-q", "-r", "20", "-s", "1", "-o", str(dest),
           "-D", f"replica.executionPolicy={policy}",
           "-D", f"replica.maxPrefillChunkTokens={chunk}", SCEN]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{name}: {r.stderr[:400]}")
    with (dest / "loaded-7b-memory-pressure" / "summary.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def stats(values):
    mean = statistics.fmean(values)
    sd = statistics.stdev(values)
    return mean, sd, T19 * sd / len(values) ** 0.5


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    rows = []
    for policy in POLICIES:
        for chunk in CHUNKS:
            data = run(policy, chunk)
            rec = {"policy": policy, "chunk": chunk, "repetitions": len(data)}
            for column, prefix in (("requests_completed", "completed"),
                                   ("goodput", "goodput"),
                                   ("ttft_s_p99", "ttft_p99"),
                                   ("cache_refusals", "refusals")):
                m, sd, ci = stats([float(r[column]) for r in data])
                rec[f"{prefix}_mean"] = round(m, 6)
                rec[f"{prefix}_sd"] = round(sd, 6)
                rec[f"{prefix}_ci95"] = round(ci, 6)
            rows.append(rec)
            print(f"{policy:13s} {chunk:4d} completed {rec['completed_mean']:6.2f} "
                  f"+/- {rec['completed_ci95']:5.2f}", flush=True)
    with OUT.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
