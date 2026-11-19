#!/usr/bin/env python3
"""Compare the two-coefficient roofline with a batch/context profile on held-out T4 rows."""
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv"
OUT = ROOT / "results/review_experiments/E18_profile_comparison.csv"

rows = list(csv.DictReader(SRC.open()))


def interp(rows, x, field):
    rows = sorted(rows, key=lambda r: float(r[field]))
    if x <= float(rows[0][field]):
        return float(rows[0]["measured_s"])
    if x >= float(rows[-1][field]):
        return float(rows[-1]["measured_s"])
    for lo, hi in zip(rows, rows[1:]):
        if float(lo[field]) <= x <= float(hi[field]):
            w = (x - float(lo[field])) / (float(hi[field]) - float(lo[field]))
            return float(lo["measured_s"]) + w * (float(hi["measured_s"]) - float(lo["measured_s"]))
    raise AssertionError


def profile_time(row):
    model, kind, batch = row["model"], row["kind"], int(row["batch"])
    subset = [r for r in rows if r["model"] == model and r["kind"] == kind and int(r["batch"]) == 1]
    if kind == "prefill":
        t = int(row["tokens"])
        base = interp(subset, t, "tokens")
        nearest = min(subset, key=lambda r: abs(int(r["tokens"]) - t))
        return base * t / int(nearest["tokens"])
    c = int(row["context"])
    return interp(subset, c, "context")


def stats(errors):
    absolute = [abs(e) for e in errors]
    return {
        "n": len(errors),
        "mape": statistics.fmean(absolute),
        "median": statistics.median(absolute),
        "max": max(absolute),
        "bias": statistics.fmean(errors),
    }


records = []
for row in rows:
    measured = float(row["measured_s"])
    baseline = float(row["predicted_s"])
    profile = profile_time(row)
    records.append({
        "model": row["model"], "kind": row["kind"], "batch": row["batch"],
        "size": row["tokens"] if row["kind"] == "prefill" else row["context"],
        "measured_s": measured, "roofline_s": baseline, "profile_s": profile,
        "roofline_error_pct": 100 * (baseline - measured) / measured,
        "profile_error_pct": 100 * (profile - measured) / measured,
        "held_out": int(row["batch"]) > 1 or (row["kind"] == "decode" and int(row["context"]) > 64),
    })

with OUT.open("w", newline="") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(records[0]))
    writer.writeheader()
    writer.writerows(records)

held = [r for r in records if r["held_out"]]
for name, key in (("roofline", "roofline_error_pct"), ("profile", "profile_error_pct")):
    s = stats([float(r[key]) for r in held])
    print(name, s)
print("wrote", OUT.relative_to(ROOT))
