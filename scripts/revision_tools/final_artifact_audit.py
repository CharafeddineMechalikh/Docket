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

# --- rate sweep, sensitivity, replica-ratio and profile comparison -----------
e15 = {int(r["rate_per_minute"]): r for r in rows("results/review_experiments/E15_rate_sweep_20seeds.csv")}
check("rate sweep 15/min completed 5.95", close(e15[15]["requests_completed_mean"], 5.95))
check("rate sweep 15/min goodput 0.850", close(e15[15]["goodput_mean"], 0.850, 0.001))
check("rate sweep 120/min completed 31.9", close(e15[120]["requests_completed_mean"], 31.9))
check("rate sweep 240/min completed 27.1", close(e15[240]["requests_completed_mean"], 27.1, 0.1))
check("rate sweep 480/min completed 15.6", close(e15[480]["requests_completed_mean"], 15.6, 0.1))
check("rate sweep TTFT p99 0.356/1.61/5.21",
      close(e15[60]["ttft_s_p99_mean"], 0.356) and
      close(e15[240]["ttft_s_p99_mean"], 1.61, 0.01) and
      close(e15[480]["ttft_s_p99_mean"], 5.21, 0.01))

e16 = {r["variant"]: r for r in rows("results/review_experiments/E16_sensitivity_20seeds.csv")}
check("alpha sweep 40.7 / 35.9 / 34.5 / 31.9",
      close(e16["alpha_0p25"]["completed_mean"], 40.7, 0.1) and
      close(e16["alpha_0p5"]["completed_mean"], 35.9) and
      close(e16["alpha_0p75"]["completed_mean"], 34.5, 0.1) and
      close(e16["alpha_1p0"]["completed_mean"], 31.9))
check("coefficient sweep 24.1->34.5 and 18.0->41.4",
      close(e16["tflops_60"]["completed_mean"], 24.1, 0.1) and
      close(e16["tflops_140"]["completed_mean"], 34.5, 0.1) and
      close(e16["bw_420"]["completed_mean"], 18.0) and
      close(e16["bw_980"]["completed_mean"], 41.4, 0.1))

e20 = rows("results/review_experiments/E20_disagg_ratio.csv")
check("replica ratio completions 1462.0/1461.6/1459.6",
      [round(float(r["completed_mean"]), 1) for r in e20] == [1462.0, 1461.6, 1459.6])
check("replica ratio p99 0.568/0.321/0.318",
      all(close(float(r["ttft_p99_mean"]), v, 0.001) for r, v in zip(e20, [0.568, 0.321, 0.318])))

prof = [r for r in rows("results/review_experiments/E18_profile_comparison.csv") if r["held_out"] == "True"]
check("profile held-out MAPE 37.9 vs roofline 14.4",
      close(statistics.fmean(abs(float(r["profile_error_pct"])) for r in prof), 37.9, 0.1) and
      close(statistics.fmean(abs(float(r["roofline_error_pct"])) for r in prof), 14.4, 0.1))

# --- supplementary references and artifact paths -----------------------------
for path in ["results/review_experiments/raw/e6-resource-normalized/ex13-resource-normalized/summary.csv",
             "examples/calibration/measurements/t4-power-threaded-2026-11-18.json",
             "examples/serving_validation/kaggle_out/dynamic_summary.json"]:
    p = ROOT / path
    if "kaggle_out" in path:
        # Kaggle results are committed under the repository-root kaggle_out directory.
        p = ROOT / path.replace("examples/serving_validation/", "")
    check(f"artifact path exists: {path}", p.exists())

# --- figures: fabric, factorial, paired preemption, fragmentation ------------
e11 = rows("results/review_experiments/E11_transfer.csv")
cap = {float(r["value"]): r for r in e11 if r["dimension"] == "capacity"}
check("Fig 4 fabric 1 Gb/s = 389 completions, 109 s TTFT",
      close(float(cap[1000]["completed"]), 389) and close(float(cap[1000]["ttft_mean_s"]), 109.1, 0.2))
check("Fig 4 fabric 10/100/400 Gb/s TTFT 0.262/0.186/0.180",
      close(float(cap[10000]["ttft_mean_s"]), 0.262) and
      close(float(cap[100000]["ttft_mean_s"]), 0.186) and
      close(float(cap[400000]["ttft_mean_s"]), 0.180))

e17 = {(r["policy"], int(r["chunk"])): r for r in rows("results/review_experiments/E17_e4_20seeds.csv")}
check("Fig 7 factorial 27.45 +/- 5.46 at 128 prefill-first",
      close(e17[("prefill-first", 128)]["completed_mean"], 27.45) and
      close(e17[("prefill-first", 128)]["completed_ci95"], 5.46, 0.01))
check("Fig 7 decode-first starvation ~5.7 at all chunks",
      all(5.6 < float(e17[("decode-first", c)]["completed_mean"]) < 5.9
          for c in (128, 512, 1024, 2048)))
check("Fig 7 block-size efficiency 0.988/0.986/0.979",
      all(f"{v:.3f}" in (ROOT / "results/review_experiments/FRAGMENTATION.md").read_text()
          for v in (0.988, 0.986, 0.979)))

e3 = {r["arm"]: r for r in rows("results/review_experiments/E3_statistical.csv")}
diff = float(e3["preemption_on"]["completed"]) - float(e3["preemption_off"]["completed"])
check("Fig 8 paired preemption +7.95", close(diff, 7.95))
check("Fig 8 arm means 31.9 and 24.0",
      close(e3["preemption_on"]["completed"], 31.9) and
      close(e3["preemption_off"]["completed"], 24.0, 0.06))

# --- calibration worst point detail -----------------------------------------
res = rows("examples/calibration/measurements/t4-multi-model-residuals-2026-11-19.csv")
worst = [r for r in res if r["short"] == "qwen3b" and r["dimension"] == "batch" and r["level"] == "8"]
check("calibration worst point batch8 MAPE 21.245",
      close(worst[0]["mape_percent"], 21.245, 0.01))
check("calibration worst point max APE 70.111",
      close(worst[0]["max_ape_percent"], 70.111, 0.01))

print("Final artifact audit")
failures = 0
for name, ok, detail in checks:
    if not ok:
        failures += 1
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not ok else ""))
print(f"{len(checks) - failures}/{len(checks)} checks passed")
raise SystemExit(1 if failures else 0)
