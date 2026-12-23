#!/usr/bin/env python3
"""Cross-model transfer matrix for the T4 calibration grid.

Each row of the committed grid carries the flops and bytes of one observation.
The roofline time is max(flops / Phi, bytes / beta), so applying a checkpoint's
fitted coefficients (Phi_A, beta_A) to another checkpoint's observations tests
whether the coefficients transfer. The diagonal reproduces the within-model
errors; the off-diagonal cells are the transfer errors.

Reads examples/calibration/measurements/t4-cross-model-grid-2026-11-19.csv and
t4-multi-model-summary-2026-11-19.csv. Prints a 3x3 mean absolute percentage
error matrix over all 24 points and over the 20 held-out points per checkpoint.
"""
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEAS = ROOT / "examples" / "calibration" / "measurements"
ORDER = ["qwen05b", "qwen15b", "qwen3b"]


def rows(name):
    with (MEAS / name).open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


summary = {r["short"]: r for r in rows("t4-multi-model-summary-2026-11-19.csv")}
grid = rows("t4-cross-model-grid-2026-11-19.csv")


def is_fit(r):
    """The four batch-one observations used for fitting: three prefills and decode 64."""
    return r["batch"] == "1" and (r["kind"] == "prefill" or r["context"] == "64")


def mape(fit, obs, held_out_only):
    phi = float(summary[fit]["achieved_tflops"]) * 1e12
    beta = float(summary[fit]["effective_gbs"]) * 1e9
    errors = []
    for r in obs:
        if held_out_only and is_fit(r):
            continue
        predicted = max(float(r["flops"]) / phi, float(r["bytes"]) / beta)
        measured = float(r["measured_s"])
        errors.append(abs(predicted - measured) / measured)
    return 100.0 * statistics.fmean(errors)


def matrix(held_out_only):
    return {fit: {obs: mape(fit, [r for r in grid if r["model"] == obs], held_out_only)
                  for obs in ORDER} for fit in ORDER}


def print_matrix(title, m):
    print(title)
    print("coeff \\ obs      " + "".join(f"{o:>10}" for o in ORDER))
    for fit in ORDER:
        print(f"{fit:<16}" + "".join(f"{m[fit][o]:>9.1f}%" for o in ORDER))


print_matrix("All 24 points per checkpoint", matrix(False))
print()
print_matrix("Held-out 20 points per checkpoint", matrix(True))
off = [m for fit in ORDER for obs, m in matrix(True)[fit].items() if obs != fit]
print()
print(f"off-diagonal held-out mean: {statistics.fmean(off):.1f}%")
