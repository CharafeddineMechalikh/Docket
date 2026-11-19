#!/usr/bin/env python3
"""Disaggregation pool-ratio sweep with identical device profiles and aggregate resources."""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/review_experiments"
RAW = OUT / "raw" / "e20-disagg-ratio"
SCEN = ROOT / "examples/13-prefill-decode-disaggregation/scenarios/ex13-pd-homogeneous.properties"
T4 = 2.776  # t_{0.975,4}

rows = []
for prefill, decode in ((1, 3), (2, 2), (3, 1)):
    dest = RAW / f"p{prefill}d{decode}"
    if dest.exists():
        for p in sorted(dest.rglob("*"), reverse=True):
            p.unlink() if p.is_file() else p.rmdir()
    cmd = ["java", "-cp", "target/classes;target/lib/*", "com.mechalikh.docket.cli.Main", "-q",
           "-r", "5", "-s", "1", "-o", str(dest),
           "-D", f"deployment.prefillReplicas={prefill}",
           "-D", f"deployment.decodeReplicas={decode}", str(SCEN)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{prefill}+{decode}: {r.stderr[:400]}")
    summary = list(csv.DictReader((dest / "ex13-pd-homogeneous/summary.csv").open()))
    rec = {"prefill_replicas": prefill, "decode_replicas": decode, "repetitions": len(summary)}
    for col, name in (("requests_completed", "completed"), ("goodput", "goodput"),
                      ("ttft_s_p99", "ttft_p99"), ("tpot_s_mean", "tpot_mean")):
        vals = [float(x[col]) for x in summary]
        m = statistics.fmean(vals); sd = statistics.stdev(vals)
        rec[f"{name}_mean"] = round(m, 6)
        rec[f"{name}_ci95"] = round(T4 * sd / len(vals) ** 0.5, 6)
    rows.append(rec)
    print(rec, flush=True)

path = OUT / "E20_disagg_ratio.csv"
with path.open("w", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("wrote", path.relative_to(ROOT))
