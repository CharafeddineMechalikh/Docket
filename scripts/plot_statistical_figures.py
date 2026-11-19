#!/usr/bin/env python3
"""Figures that add the uncertainty and sample counts requested in review.

All inputs are committed artifacts: E15 (20-seed rate sweep), E14 (20-seed comparisons),
the four replayed request tables and the four committed trace windows.
"""
import csv
import glob
import os
import statistics as stats

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "paper", "figures")
TRACES = ["azure-conv", "qwen-traceA", "kimi-conversation", "burstgpt"]
STYLES = {"azure-conv": ("0.0", "-"), "qwen-traceA": ("0.4", "--"),
          "kimi-conversation": ("0.65", "-."), "burstgpt": ("0.2", ":")}


def rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    for extension in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, name + "." + extension), dpi=200, bbox_inches="tight")
    plt.close(fig)


def rate_with_ci():
    path = os.path.join(ROOT, "results", "review_experiments", "E15_rate_sweep_20seeds.csv")
    data = rows(path)
    rates = [int(r["rate_per_minute"]) for r in data]
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.6, 2.7))
    left.errorbar(rates, [float(r["requests_completed_mean"]) for r in data],
                  yerr=[float(r["requests_completed_ci95"]) for r in data],
                  fmt="s--", color="0.45", markersize=4, capsize=2, label="completed")
    left.plot(rates, [float(r["requests_offered_mean"]) for r in data], "o-",
              color="0.15", markersize=4, label="offered")
    left.errorbar(rates, [100 * float(r["goodput_mean"]) for r in data],
                  yerr=[100 * float(r["goodput_ci95"]) for r in data],
                  fmt="^:", color="0.0", markersize=4, capsize=2, label="goodput (%)")
    left.set_xscale("log")
    left.set_xticks(rates)
    left.set_xticklabels([str(r) for r in rates])
    left.set_xlabel("offered load (requests/min)")
    left.set_ylabel("requests in 30 s")
    left.legend(frameon=False, fontsize=8, loc="upper left")

    right.errorbar(rates, [float(r["ttft_s_p99_mean"]) for r in data],
                   yerr=[float(r["ttft_s_p99_ci95"]) for r in data],
                   fmt="s--", color="0.45", markersize=4, capsize=2, label="p99")
    right.errorbar(rates, [float(r["ttft_s_mean_mean"]) for r in data],
                   yerr=[float(r["ttft_s_mean_ci95"]) for r in data],
                   fmt="o-", color="0.15", markersize=4, capsize=2, label="mean")
    right.set_xscale("log")
    right.set_xticks(rates)
    right.set_xticklabels([str(r) for r in rates])
    right.set_xlabel("offered load (requests/min)")
    right.set_ylabel("time to first token (s)")
    right.legend(frameon=False, fontsize=8, loc="upper left")
    for axes in (left, right):
        axes.grid(True, color="0.85", linewidth=0.6)
        axes.set_axisbelow(True)
        for side in ("top", "right"):
            axes.spines[side].set_visible(False)
    fig.tight_layout()
    save(fig, "fig_new_sweep_rate_ci")


def cdf_counts():
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.6, 2.5))
    for metric, xlabel, axes in (("ttft_s", "time to first token (s)", left),
                                 ("e2e_s", "end-to-end latency (s)", right)):
        for trace in TRACES:
            path = os.path.join(ROOT, "target", "replay-fig", trace, "rep01", "requests.csv")
            values = sorted(float(r[metric]) for r in rows(path) if r[metric])
            n = len(values)
            axes.plot(values, [i / n for i in range(1, n + 1)], color=STYLES[trace][0],
                      linestyle=STYLES[trace][1], linewidth=1.3, label=f"{trace} (n={n})")
            axes.set_xscale("log")
            axes.set_ylim(0, 1.04)
            axes.set_yticks([0.25, 0.5, 0.75, 0.99])
            axes.set_xlabel(xlabel)
            axes.set_ylabel("cumulative fraction")
            axes.grid(True, color="0.85", linewidth=0.6)
            axes.set_axisbelow(True)
        axes.legend(frameon=False, fontsize=6.2, loc="lower right")
    fig.tight_layout()
    save(fig, "fig_new_trace_cdf_counts")


def shape_log():
    fig, axes = plt.subplots(2, 2, figsize=(5.2, 3.5))
    windows = {"azure-conv": 424.259, "qwen-traceA": 587.966,
               "kimi-conversation": 531.0, "burstgpt": 191.0}
    for axis, trace in zip(axes.ravel(), TRACES):
        path = os.path.join(ROOT, "examples", "real-traces", "data", trace + ".csv")
        data = rows(path)
        axis.plot([float(r["arrival_time_s"]) for r in data],
                  [int(r["input_tokens"]) for r in data], ".", color="0.3", markersize=1.6)
        axis.set_yscale("log")
        axis.set_xlim(0, windows[trace])
        axis.set_title(f"{trace}, {len(data)} rows over {windows[trace]:.0f} s", fontsize=7.6)
        axis.set_xlabel("arrival time (s)")
        axis.set_ylabel("prompt tokens (log)")
        axis.grid(True, color="0.85", linewidth=0.6)
        axis.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig_new_trace_shape_log")


if __name__ == "__main__":
    rate_with_ci()
    cdf_counts()
    shape_log()
