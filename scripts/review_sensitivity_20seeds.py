#!/usr/bin/env python3
"""20-seed sensitivity runs for the cost-model and prediction assumptions."""
import csv
import statistics
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "review_experiments"
CP = "target/classes;target/lib/*"
MAIN = "com.mechalikh.docket.cli.Main"
SCENARIO = ROOT / "scenarios" / "loaded-7b-memory-pressure.properties"
T19 = 2.093

VARIANTS = {
    "alpha_0p25": ["cost.kvReadFraction=0.25"],
    "alpha_0p5": ["cost.kvReadFraction=0.5"],
    "alpha_0p75": ["cost.kvReadFraction=0.75"],
    "alpha_1p0": ["cost.kvReadFraction=1.0"],
    "tflops_60": ["device.achievedTFLOPS.fp16=60"],
    "tflops_140": ["device.achievedTFLOPS.fp16=140"],
    "bw_420": ["device.memoryBandwidthGBs=420"],
    "bw_980": ["device.memoryBandwidthGBs=980"],
    "launch_0p25": ["device.kernelLaunchOverheadMs=0.25"],
    "launch_1p0": ["device.kernelLaunchOverheadMs=1.0"],
    "oracle": ["workload.prediction=oracle"],
    "constant": ["workload.prediction=constant", "workload.predictionConstant=128"],
    "bias_0p5": ["workload.prediction=biased-factor", "workload.predictionFactor=0.5"],
    "bias_1p5": ["workload.prediction=biased-factor", "workload.predictionFactor=1.5"],
}


def run(label, overrides):
    out = OUT / "raw" / "e16" / label
    if out.exists():
        for path in sorted(out.rglob("*"), reverse=True):
            path.unlink() if path.is_file() else path.rmdir()
    cmd = ["java", "-cp", CP, MAIN, "-q", "-r", "20", "-s", "1", "-o", str(out)]
    for override in overrides:
        cmd += ["-D", override]
    cmd.append(str(SCENARIO))
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"{label}: {result.stderr[:400]}")
    with sorted(out.rglob("summary.csv"))[0].open(newline="") as handle:
        return list(csv.DictReader(handle))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for label, overrides in VARIANTS.items():
        runs = run(label, overrides)
        rec = {"variant": label, "repetitions": len(runs)}
        for source, name in (("requests_completed", "completed"), ("goodput", "goodput"),
                             ("ttft_s_p99", "ttft_p99"), ("preemptions", "preemptions"),
                             ("cache_refusals", "refusals")):
            values = [float(r[source]) for r in runs]
            mean = statistics.fmean(values)
            sd = statistics.stdev(values)
            rec[f"{name}_mean"] = round(mean, 6)
            rec[f"{name}_sd"] = round(sd, 6)
            rec[f"{name}_ci95"] = round(T19 * sd / len(values) ** 0.5, 6)
        rows.append(rec)
        print(f"{label:16s} completed {rec['completed_mean']:6.2f} +/- {rec['completed_ci95']:5.2f}")
    fields = list(rows[0].keys())
    with (OUT / "E16_sensitivity_20seeds.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
