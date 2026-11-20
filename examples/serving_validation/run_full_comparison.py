#!/usr/bin/env python3
"""One-command pipeline: Kaggle output -> Docket replay -> comparison table.

Usage (from the repository root, after copying kaggle_out/ back from Kaggle):

    python examples/serving_validation/run_full_comparison.py --kaggle-out kaggle_out

It performs three steps:
  1. converts kaggle_out/workload.csv into Docket's trace schema;
  2. runs Docket on that exact trace with the committed calibrated scenario;
  3. runs compare_to_docket.py and prints the comparison.

Requires Java/Maven (the same environment as mvn test). No manual path editing.
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENARIO = ROOT / "examples/serving_validation/scenarios/docket-vllm-workload.properties"
COMPARE = ROOT / "examples/serving_validation/compare_to_docket.py"


def convert(kaggle_out: Path) -> Path:
    src = kaggle_out / "workload.csv"
    if not src.exists():
        raise SystemExit(f"missing {src}: copy the Kaggle kaggle_out/ folder here first")
    dst = kaggle_out / "workload_docket.csv"
    with src.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with dst.open("w", newline="", encoding="utf-8") as handle:
        w = csv.writer(handle)
        w.writerow(["arrival_time_s", "model_id", "input_tokens", "output_tokens",
                    "service_class", "session_id"])
        for r in rows:
            w.writerow([r["arrival_s"], "qwen05b", r["prompt_tokens"], r["output_tokens"],
                        "default", ""])
    print(f"[1/3] converted {len(rows)} requests -> {dst}")
    return dst


def exe(name: str) -> str:
    """Resolve an executable, including .cmd/.exe shims on Windows."""
    found = shutil.which(name)
    if found:
        return found
    if os.name == "nt":
        for suffix in (".cmd", ".exe", ".bat"):
            found = shutil.which(name + suffix)
            if found:
                return found
    raise SystemExit(f"cannot find '{name}' on PATH; install Java/Maven first")


def run(cmd: list[str]) -> None:
    cmd = [exe(cmd[0])] + [str(c) for c in cmd[1:]]
    print("$", " ".join(cmd))
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode:
        raise SystemExit(f"command failed with exit {result.returncode}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kaggle-out", type=Path, default=Path("kaggle_out"))
    parser.add_argument("--skip-build", action="store_true", help="skip mvn test-compile")
    args = parser.parse_args()
    kaggle_out = args.kaggle_out if args.kaggle_out.is_absolute() else ROOT / args.kaggle_out

    trace = convert(kaggle_out)
    if not args.skip_build:
        print("[2/3] compiling")
        run(["mvn", "-q", "test-compile"])  # exe() resolves mvn.cmd on Windows

    requests_csv = ROOT / "target/serving-validation/docket-vllm-workload/rep01/requests.csv"
    if requests_csv.exists():
        requests_csv.unlink()  # never compare against a stale run
    print("[2/3] running Docket on the identical trace")
    run([
        "java", "-cp", "target/classes;target/lib/*", "com.mechalikh.docket.cli.Main",
        "-o", "target/serving-validation",
        f"-Dworkload.traceFile={trace}",
        SCENARIO,
    ])
    if not requests_csv.exists():
        raise SystemExit(f"Docket did not write {requests_csv}")

    comparator = kaggle_out / "dynamic_requests.csv"
    if not comparator.exists():
        comparator = kaggle_out / "torch_requests.csv"
    if not comparator.exists():
        raise SystemExit("no comparator CSV found (expected dynamic_requests.csv or torch_requests.csv)")

    print("[3/3] comparing")
    run([
        sys.executable, COMPARE,
        "--docket", requests_csv,
        "--vllm", comparator,
        "--out", ROOT / "results/serving_validation/comparison.csv",
    ])


if __name__ == "__main__":
    main()
