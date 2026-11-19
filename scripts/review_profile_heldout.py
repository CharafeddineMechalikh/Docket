#!/usr/bin/env python3
"""Held-out context comparison: fit per-batch profile on small points, test largest point."""
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv"
OUT = ROOT / "results/review_experiments/E18_profile_heldout.csv"
rows = list(csv.DictReader(SRC.open()))


def interp(fit, x, field):
    fit = sorted(fit, key=lambda r: float(r[field]))
    if x <= float(fit[0][field]):
        return float(fit[0]["measured_s"])
    if x >= float(fit[-1][field]):
        return float(fit[-1]["measured_s"])
    for lo, hi in zip(fit, fit[1:]):
        if float(lo[field]) <= x <= float(hi[field]):
            w = (x - float(lo[field])) / (float(hi[field]) - float(lo[field]))
            return float(lo["measured_s"]) + w * (float(hi["measured_s"]) - float(lo["measured_s"]))
    raise AssertionError


def stats(errors):
    a = [abs(e) for e in errors]
    return dict(n=len(errors), mape=statistics.fmean(a), median=statistics.median(a),
                max=max(a), bias=statistics.fmean(errors))

recs = []
for r in rows:
    kind = r["kind"]
    size = int(r["tokens"] if kind == "prefill" else r["context"])
    held_size = 1024 if kind == "prefill" else 2048
    if size != held_size:
        continue
    fit = [x for x in rows if x["model"] == r["model"] and x["kind"] == kind
           and int(x["batch"]) == int(r["batch"])
           and int(x["tokens"] if kind == "prefill" else x["context"]) < held_size]
    if kind == "prefill":
        pred = interp(fit, size, "tokens") * size / int(min(fit, key=lambda x: abs(int(x["tokens"]) - size))["tokens"])
    else:
        pred = interp(fit, size, "context")
    measured = float(r["measured_s"])
    recs.append(dict(model=r["model"], kind=kind, batch=r["batch"], size=size,
                     measured_s=measured, roofline_s=float(r["predicted_s"]), profile_s=pred,
                     roofline_err=100*(float(r["predicted_s"])-measured)/measured,
                     profile_err=100*(pred-measured)/measured))

with OUT.open("w", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
for name, key in (("roofline", "roofline_err"), ("profile", "profile_err")):
    print(name, stats([float(r[key]) for r in recs]))
print("wrote", OUT.relative_to(ROOT))
