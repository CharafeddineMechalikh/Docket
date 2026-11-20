"""Check manuscript numbers against committed result files."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
checks = []

def read_csv(path):
    with path.open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))

def close(a, b, tol=1e-3):
    return abs(a - b) <= tol

# 20-seed robustness and rate sweep.
rob = {r["case"]: r for r in read_csv(ROOT / "results/review_experiments/E14_statistical_20seeds.csv")}
checks.append(("baseline completed 31.9", close(float(rob["baseline-loaded"]["completed_mean"]), 31.9)))
checks.append(("baseline CI 3.30", close(float(rob["baseline-loaded"]["completed_ci95"]), 3.30, 0.01)))
rate = {int(r["rate_per_minute"]): r for r in read_csv(ROOT / "results/review_experiments/E15_rate_sweep_20seeds.csv")}
checks.append(("rate 60 completed 22.25", close(float(rate[60]["requests_completed_mean"]), 22.25)))
checks.append(("rate 480 TTFT p99 5.214", close(float(rate[480]["ttft_s_p99_mean"]), 5.214, 0.001)))

# Cross-model calibration.
summary = {r["short"]: r for r in read_csv(ROOT / "examples/calibration/measurements/t4-multi-model-summary-2026-11-19.csv")}
checks.append(("qwen05b TFLOPS 7.493", close(float(summary["qwen05b"]["achieved_tflops"]), 7.493, 0.001)))
checks.append(("qwen15b GB/s 69.546", close(float(summary["qwen15b"]["effective_gbs"]), 69.546, 0.001)))
checks.append(("qwen3b MAPE 12.597", close(float(summary["qwen3b"]["mape_percent"]), 12.597, 0.001)))
res = read_csv(ROOT / "examples/calibration/measurements/t4-multi-model-residuals-2026-11-19.csv")
row = next(r for r in res if r["short"] == "qwen3b" and r["dimension"] == "batch" and r["level"] == "8")
checks.append(("qwen3b batch8 MAPE 21.245", close(float(row["mape_percent"]), 21.245, 0.001)))
sens = {r["variant"]: r for r in read_csv(ROOT / "results/review_experiments/E16_sensitivity_20seeds.csv")}
checks.append(("alpha 0.25 completions 40.65", close(float(sens["alpha_0p25"]["completed_mean"]), 40.65)))
checks.append(("alpha 1.0 CI 3.302", close(float(sens["alpha_1p0"]["completed_ci95"]), 3.302, 0.001)))
e4 = read_csv(ROOT / "results/review_experiments/E4_scheduling.csv")
chunks = sorted({int(r["chunk"]) for r in e4})
checks.append(("E4 chunk sizes 128/512/1024/2048", chunks == [128, 512, 1024, 2048]))
e4_20 = {r["policy"] + "_" + r["chunk"]: r for r in read_csv(ROOT / "results/review_experiments/E17_e4_20seeds.csv")}
checks.append(("E4 20 seeds", all(r["repetitions"] == "20" for r in e4_20.values())))
checks.append(("decode-first starvation robust", float(e4_20["decode-first_512"]["completed_mean"]) < 7))

# Board power.
p = json.loads((ROOT / "examples/calibration/measurements/t4-power-threaded-2026-11-18.json").read_text())
checks.append(("board power error 13.15", close(p["held_out_prediction"]["error_pct"], 13.15)))

# Paper contains the key strings.
t = (ROOT / "paper/main.tex").read_text(encoding="utf-8")
for token in ("70.1 percent absolute percentage error", "75a3d6dd6e16f6f4a068fbd24402739b2ab3598d",
              "input provenance", "output evidence status", "mean paired", "in-domain held-out",
              "N_{\\text{out}}", "sum_{j=1}^{R}", "12 prefill configurations",
              "TTFT cells give mean / p99", "\\alpha\\in[0.25,1]",
              "Unless otherwise stated", "Aggregate-capacity control$", "three-repetition ablation",
              "strong-reuse", "b_{\\text{act}}$ (prefill)"):
    checks.append((f"paper contains '{token}'", token in t))
src = (ROOT / "src/main/java/com/mechalikh/docket/cost/RooflineAnalyticalCostModel.java").read_text()
par = (ROOT / "src/main/java/com/mechalikh/docket/domain/Parallelism.java").read_text()
checks.append(("source prefill sharding matches appendix",
               "parametersPerDevice(model) * tokens" in src
               and "layersPerStage(model)" in src and "queryDimensionPerShard(model)" in src))
checks.append(("source decode byte alpha matches appendix",
               "totalContextTokens() * kvReadFraction" in src))
checks.append(("source communication formula matches appendix",
               "2.0 * (tensorSize - 1) / tensorSize * elements * bytesEach" in par
               and "sequences * model.getHiddenDimension() * model.getBytesPerParameter()" in par))
test_src = (ROOT / "src/test/java/com/mechalikh/docket/unit/CostModelTest.java").read_text()
checks.append(("T=S=1 reduction test present", "unshardedParallelismReducesExactlyToThePlainEquations" in test_src))
checks.append(("activation traffic separated", "getActivationTrafficBytesPerSequence()" in src
               and "activationReservationIsNotCountedAsTrafficUnlessDeclared" in test_src))
prof = (ROOT / "src/main/java/com/mechalikh/docket/cost/ProfileCostModel.java").read_text()
checks.append(("profile cost model implements interpolation", "profileSeconds" in prof
               and "batchOneOnly" in prof))
checks.append(("profile comparison artifact exists", (ROOT / "results/review_experiments/E18_profile_comparison.csv").exists()))
checks.append(("sharding worked example exists", (ROOT / "results/review_experiments/E19_sharding_worked_example.csv").exists()))
checks.append(("disagg ratio artifact exists", (ROOT / "results/review_experiments/E20_disagg_ratio.csv").exists()))
for token in ("RQ1.", "profile-calibrated", "b_{\\text{act}}", "131,072 tokens"):
    checks.append((f"paper contains '{token}'", token in t))

for name, ok in checks:
    print(("PASS " if ok else "FAIL ") + name)
if not all(ok for _, ok in checks):
    raise SystemExit(1)
print(f"all {len(checks)} checks passed")
