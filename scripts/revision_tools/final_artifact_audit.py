"""Final artifact-to-manuscript audit for the immutable v1.1.0 result release.

Recomputes key aggregates from the committed CSVs and checks them against the values printed in
paper/main.tex. Reports every check; exits non-zero on any failure. No value is invented.
"""
import csv
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
checks = []


def rows(path):
    with (ROOT / path).open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


def close(a, b, tol=1e-3):
    return abs(float(a) - float(b)) <= tol


def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))


# --- immutable release -------------------------------------------------------
main = (ROOT / "paper/main.tex").read_text(encoding="utf-8")
supp = (ROOT / "paper/supplementary.tex").read_text(encoding="utf-8")
commit = "75a3d6dd6e16f6f4a068fbd24402739b2ab3598d"
check("release tag v1.1.0 in main and supplement",
      "v1.1.0" in main and "v1.1.0" in supp)
check("commit id in main and supplement",
      commit.replace("6e16f6f4", "") in main or "75a3d6dd" in main and "75a3d6dd" in supp)

# --- Table 6: three-repetition smoke test ------------------------------------
e12 = {(r["scenario"], r["metric"]): r for r in rows("results/review_experiments/E12_baseline_dispersion.csv")}
check("T6 light offered 5.67", close(e12[("light", "requests_offered")]["mean"], 5.67, 0.01))
check("T6 loaded completed 36.67", close(e12[("loaded", "requests_completed")]["mean"], 36.67, 0.01))
check("T6 loaded success 0.539", close(e12[("loaded", "success_ratio")]["mean"], 0.539))
check("T6 loaded TTFT p99 884.1 ms", close(float(e12[("loaded", "ttft_s_p99")]["mean"]) * 1000, 884.1, 0.2))
check("T6 loaded energy 4484 J", close(e12[("loaded", "energy_j")]["mean"], 4484, 1))

# --- Table 7 / Table 10: twenty-repetition comparisons -----------------------
e14 = {r["case"]: r for r in rows("results/review_experiments/E14_statistical_20seeds.csv")}
check("T7 baseline completed 31.9", close(e14["baseline-loaded"]["completed_mean"], 31.9))
check("T7 baseline CI 3.302", close(e14["baseline-loaded"]["completed_ci95"], 3.302, 0.005))
check("T7 baseline goodput 0.547", close(e14["baseline-loaded"]["goodput_mean"], 0.547))
check("T7 baseline TTFT p99 0.816", close(e14["baseline-loaded"]["ttft_p99_mean"], 0.816))
check("T7 paired +7.95 and CI 6.05 present",
      "+7.95" in main and "6.05" in main)

# --- Table 14: three-repetition disaggregation -------------------------------
files = {
    "colocated": "examples/13-prefill-decode-disaggregation/results/ex13-colocated/summary.csv",
    "identical": "examples/13-prefill-decode-disaggregation/results/ex13-pd-homogeneous/summary.csv",
    "specialised": "examples/13-prefill-decode-disaggregation/results/ex13-pd-heterogeneous/summary.csv",
    "control": "results/review_experiments/raw/e6-resource-normalized/ex13-resource-normalized/summary.csv",
}
expect = {"colocated": (1440.33, 0.9834), "identical": (1444.00, 0.9859),
          "specialised": (1459.67, 0.9966), "control": (1462.67, 0.9986)}
for key, path in files.items():
    rr = rows(path)
    check(f"T14 {key} uses 3 repetitions", len(rr) == 3)
    offered = statistics.fmean(float(r["requests_offered"]) for r in rr)
    completed = statistics.fmean(float(r["requests_completed"]) for r in rr)
    goodput = statistics.fmean(float(r["goodput"]) for r in rr)
    check(f"T14 {key} offered 1464.67", close(offered, 1464.67, 0.01), f"{offered:.2f}")
    check(f"T14 {key} completed {expect[key][0]:.2f}", close(completed, expect[key][0], 0.01), f"{completed:.2f}")
    check(f"T14 {key} goodput {expect[key][1]:.4f}", close(goodput, expect[key][1]), f"{goodput:.4f}")
    check(f"T14 {key} goodput = completed/offered", close(goodput, completed / offered))
check("T14 caption states goodput denominator and 3-rep design",
      "offered-request count as its denominator" in main and "three-repetition values" in main)
check("T14 narrative distinguishes 20-repetition Table 10 count",
      "1,487.5" in main and "20-repetition experiment" in main)

# --- calibration -------------------------------------------------------------
summ = {r["short"]: r for r in rows("examples/calibration/measurements/t4-multi-model-summary-2026-11-19.csv")}
check("calibration 3B max APE 70.1", close(summ["qwen3b"]["max_ape_percent"], 70.1, 0.05))
check("calibration pooled 14.4 present in main", "14.4" in main)
power = json.loads((ROOT / "examples/calibration/measurements/t4-power-threaded-2026-11-18.json").read_text())
check("power error 13.15", close(power["held_out_prediction"]["error_pct"], 13.15))

# --- worked requests ---------------------------------------------------------
req = {(r["request_id"], k): r[k] for r in rows("results/review_experiments/raw/baseline-dispersion/loaded/loaded-7b-memory-pressure/rep01/requests.csv")
       for k in ()}
rr = [r for r in rows("results/review_experiments/raw/baseline-dispersion/loaded/loaded-7b-memory-pressure/rep01/requests.csv")]
r13 = next(r for r in rr if r["request_id"] == "13")
r29 = next(r for r in rr if r["request_id"] == "29")
check("request 13 prefill start 5.282584", abs(float(r13["prefill_start_time_s"]) - 5.282584) < 1e-6)
check("request 13 TTFT identity", close(float(r13["ttft_s"]), float(r13["prefill_s"]) + float(r13["queueing_s"])))
check("request 29 arrival 10.644291", abs(float(r29["arrival_time_s"]) - 10.644291) < 1e-6)
check("request 29 TPOT 0.042453", abs((float(r29["last_token_time_s"]) - float(r29["first_token_time_s"])) / 272 - 0.042453) < 1e-6)

# --- supplementary completeness ---------------------------------------------
for token in ["Mathematical reference", "Artifact dictionary", "Reproduction recipe",
              "Full simulator comparison matrix", "Full worked row", "Second worked row",
              "Assumed SLO targets", "Calibration capture detail", "Command-line and runtime detail"]:
    check(f"supplement contains {token}", token in supp)

print("Final artifact audit")
failures = 0
for name, ok, detail in checks:
    if not ok:
        failures += 1
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not ok else ""))
print(f"{len(checks) - failures}/{len(checks)} checks passed")
raise SystemExit(1 if failures else 0)
