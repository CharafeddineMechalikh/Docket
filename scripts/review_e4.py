#!/usr/bin/env python3
"""E4: scheduling policy x chunk size interaction experiment."""
import csv, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "review_experiments" / "raw" / "e4"
OUT = ROOT / "results" / "review_experiments" / "E4_scheduling.csv"
SCEN = "scenarios/loaded-7b-memory-pressure.properties"


def run(policy, chunk, reps=5):
    name = f"{policy}_c{chunk}"
    dest = RAW / name
    dest.mkdir(parents=True, exist_ok=True)
    cmd = ["java", "-cp", "target/classes;target/lib/*", "com.mechalikh.docket.cli.Main",
           "-q", "-r", str(reps), "-s", "1", "-o", str(dest),
           "-D", f"replica.executionPolicy={policy}",
           "-D", f"replica.maxPrefillChunkTokens={chunk}", SCEN]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{name}: {r.stderr[:300]}")
    p = dest / "loaded-7b-memory-pressure" / "summary.csv"
    with p.open(newline="") as f:
        return next(csv.DictReader(f))


def main():
    rows = []
    for policy in ("prefill-first", "decode-first", "interleaved"):
        for chunk in (128, 512, 1024, 2048):
            s = run(policy, chunk)
            rows.append({
                "policy": policy, "chunk": chunk,
                "completed": s["requests_completed"], "goodput": s["goodput"],
                "ttft_p99": s["ttft_s_p99"], "tpot_p99": s["tpot_s_p99"],
                "preemptions": s["preemptions"], "refusals": s["cache_refusals"],
                "stalls": s["stalled_steps"], "energy_j": s["energy_j"],
            })
            print(policy, chunk, "done", flush=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
