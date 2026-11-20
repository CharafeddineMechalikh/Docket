#!/usr/bin/env python3
"""Compare a Kaggle continuous-batching run with Docket on the identical workload.

Usage (on the local machine, after copying kaggle_out/ back from Kaggle):

    python examples/serving_validation/compare_to_docket.py \
        --docket path/to/docket-replay/rep01/requests.csv \
        --vllm kaggle_out/vllm_requests.csv \
        --out results/serving_validation/comparison.csv

The comparison reports completions, TTFT, TPOT, E2E and throughput for both arms, plus signed
relative differences. It deliberately does NOT label the Docket arm a prediction: until the
Docket arm uses a cost model calibrated on this same backend, differences conflate backend
behaviour with the cost model. See README.md for the interpretation rules.
"""
from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path


def read(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def value(row: dict, *names: str) -> float | None:
    for name in names:
        if name in row and row[name] not in ("", "NaN", "nan"):
            try:
                return float(row[name])
            except ValueError:
                continue
    return None


def percentile(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    k = (len(ordered) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo)


def is_completed(row: dict) -> bool:
    """Accept Docket's final_state and the Kaggle script's boolean completed column."""
    flag = row.get("completed")
    if flag is not None:
        return str(flag).strip().lower() in ("true", "1", "yes")
    return row.get("final_state") == "COMPLETED"


def summarise(rows: list[dict]) -> dict:
    offered = len(rows)
    completed = sum(1 for r in rows if is_completed(r))
    ttft = [v for r in rows if (v := value(r, "ttft_s")) is not None and v > 0]
    e2e = [v for r in rows if (v := value(r, "e2e_s")) is not None and v > 0]
    tpot = [v for r in rows if (v := value(r, "tpot_s")) is not None and v > 0]
    gen = sum(int(value(r, "output_tokens_generated", "generated_tokens") or 0) for r in rows)
    span = max([v for r in rows if (v := value(r, "last_token_s", "last_token_time_s")) is not None] or [0])
    return {
        "offered": offered,
        "completed": completed,
        "success_ratio": completed / offered if offered else 0.0,
        "ttft_n": len(ttft),
        "ttft_p50_s": percentile(ttft, 0.5),
        "ttft_p95_s": percentile(ttft, 0.95),
        "e2e_n": len(e2e),
        "e2e_p95_s": percentile(e2e, 0.95),
        "tpot_n": len(tpot),
        "tpot_mean_s": statistics.fmean(tpot) if tpot else float("nan"),
        "tokens_generated": gen,
        "tokens_per_second": gen / span if span else 0.0,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docket", required=True, type=Path, help="Docket requests.csv for the same workload")
    parser.add_argument("--vllm", required=True, type=Path, help="Kaggle vllm_requests.csv")
    parser.add_argument("--out", type=Path, default=Path("results/serving_validation/comparison.csv"))
    args = parser.parse_args()

    arms = {"docket": summarise(read(args.docket)), "vllm": summarise(read(args.vllm))}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["metric", "docket", "vllm", "relative_diff_vllm_minus_docket_pct"])
        for metric in arms["docket"]:
            d, v = arms["docket"][metric], arms["vllm"][metric]
            diff = (v - d) / d * 100 if d else float("nan")
            writer.writerow([metric, f"{d:.6f}", f"{v:.6f}", f"{diff:.3f}"])
            print(f"{metric:22s} docket={d:12.4f}  vllm={v:12.4f}  diff={diff:8.2f}%")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
