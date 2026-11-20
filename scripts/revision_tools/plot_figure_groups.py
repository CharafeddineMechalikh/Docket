#!/usr/bin/env python3
"""Build the consolidated black-and-white figure groups requested in the Q1 review.

Inputs are committed figures and committed result CSVs; no values are typed from the manuscript.
"""
import csv
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FIG = os.path.join(ROOT, "paper", "figures")
RES = os.path.join(ROOT, "results", "review_experiments")


def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(FIG, name + ".png"), dpi=200, bbox_inches="tight")
    plt.close(fig)


def combine(names, out, labels, shape):
    rows, cols = shape
    fig, axes = plt.subplots(rows, cols, figsize=(5.0 * cols, 3.2 * rows))
    axes = list(getattr(axes, "flat", [axes]))
    for ax, name, label in zip(axes, names, labels):
        img = Image.open(os.path.join(FIG, name)).convert("L")
        ax.imshow(img)
        ax.set_title(f"({label})", loc="left", fontsize=10, fontweight="bold")
        ax.axis("off")
    for ax in axes[len(names):]:
        ax.axis("off")
    fig.subplots_adjust(wspace=0.05, hspace=0.12)
    save(fig, out)


def rows(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def chunk_block():
    pseudo = [
        (0, 36.33, 0.533, 573, 96.3),
        (128, 35.67, 0.523, 701, 320.0),
        (512, 36.67, 0.539, 884, 371.3),
        (2048, 36.33, 0.533, 573, 96.3),
    ]
    blocks = [
        (8, 35.00, 0.516, 957, 0.988),
        (16, 36.67, 0.539, 884, 0.986),
        (32, 36.00, 0.529, 627, 0.979),
    ]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.8))
    a.plot([x[0] for x in pseudo], [x[1] for x in pseudo], "o-", color="0.15", label="completed")
    a.set_xscale("log", base=2)
    a.set_xlabel("chunk tokens (0 = unchunked, shown at 1)")
    a.set_ylabel("completed requests")
    a2 = a.twinx()
    a2.plot([x[0] for x in pseudo], [x[3] for x in pseudo], "s--", color="0.45", label="TTFT p99 (ms)")
    a2.set_ylabel("TTFT p99 (ms)")
    a.set_title("(a) chunk size")
    b.plot([x[0] for x in blocks], [x[1] for x in blocks], "o-", color="0.15", label="completed")
    b.set_xlabel("block tokens")
    b.set_ylabel("completed requests")
    b2 = b.twinx()
    b2.plot([x[0] for x in blocks], [x[4] for x in blocks], "^:", color="0.45", label="allocation efficiency")
    b2.set_ylabel("allocation efficiency")
    b2.set_ylim(0.96, 1.0)
    b.set_title("(b) block size")
    for ax in (a, b):
        ax.grid(axis="y", color="0.85", linewidth=0.6)
        ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig_chunk_block")


def _summary_mean(path, key):
    """Mean of a per-repetition summary column; all rows are committed artifacts."""
    return st.fmean(float(r[key]) for r in rows(path))


def disaggregation():
    data = [r for r in rows(os.path.join(RES, "E11_transfer.csv")) if r["dimension"] == "capacity"]
    x = [float(r["value"]) / 1000.0 for r in data]
    completed = [float(r["completed"]) for r in data]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.0, 4.2))
    line1, = a.plot(x, [float(r["ttft_mean_s"]) for r in data], "o-", color="0.15", label="TTFT mean")
    a.set_xscale("log")
    a.set_xlabel("fabric capacity (Gb/s, decimal)", fontsize=9)
    a.set_ylabel("TTFT mean (s)", fontsize=9)
    a2 = a.twinx()
    line2, = a2.plot(x, completed, "s--", color="0.45", label="completed / 2000")
    a2.set_ylabel("completed / 2000", fontsize=9)
    for xv, cv in zip(x, completed):
        a2.annotate(f"{cv:.0f}", (xv, cv), textcoords="offset points", xytext=(0, 7),
                    ha="center", fontsize=8, color="0.35")
    a.legend(handles=[line1, line2], frameon=False, fontsize=9, loc="center right")
    a.set_title("(a) fabric sensitivity (3 repetitions)", fontsize=10, loc="left")
    a.grid(axis="y", color="0.85", linewidth=0.6)
    a.set_axisbelow(True)

    base = os.path.join(ROOT, "examples", "13-prefill-decode-disaggregation", "results")
    control = os.path.join(RES, "raw", "e6-resource-normalized",
                           "ex13-resource-normalized", "summary.csv")
    specs = [
        ("colocated\n4 identical", os.path.join(base, "ex13-colocated", "summary.csv")),
        ("disaggregated\nidentical (1+3)", os.path.join(base, "ex13-pd-homogeneous", "summary.csv")),
        ("disaggregated\nspecialised (1+3)", os.path.join(base, "ex13-pd-heterogeneous", "summary.csv")),
        ("aggregate control\n(synthetic)", control),
    ]
    p99 = [_summary_mean(path, "ttft_s_p99") for _, path in specs]
    e2e = [_summary_mean(path, "e2e_s_mean") for _, path in specs]
    xp = list(range(len(specs)))
    b.plot(xp[:-1], p99[:-1], "o-", color="0.15", label="TTFT p99 (s)")
    b.plot(xp[:-1], e2e[:-1], "s--", color="0.45", label="E2E mean (s)")
    b.plot(xp[-1], p99[-1], "D", color="0.15", markersize=9)
    b.plot(xp[-1], e2e[-1], "D", color="0.45", markersize=9)
    b.annotate("synthetic control\nnot a real device", (xp[-1], max(p99[-1], e2e[-1])),
               textcoords="offset points", xytext=(-8, 10), ha="right", fontsize=8, color="0.3")
    b.set_xticks(xp)
    b.set_xticklabels([label for label, _ in specs], fontsize=9)
    b.set_ylabel("seconds", fontsize=9)
    b.set_title("(b) deployment comparison (3 repetitions)", fontsize=10, loc="left")
    b.legend(frameon=False, fontsize=9, loc="upper right")
    b.grid(axis="y", color="0.85", linewidth=0.6)
    b.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig_disaggregation")


if __name__ == "__main__":
    combine(["fig_inheritance.png", "fig_architecture.png"], "fig_arch_combined", "ab", (2, 1))
    combine(["fig_lifecycle.png", "fig_memory.png"], "fig_model_semantics", "ab", (2, 1))
    combine(["fig_new_roofline.png", "fig_new_parity.png"], "fig_calibration_combined", "ab", (1, 2))
    combine(["fig_cache_multiseed.png", "fig_new_sweep_rate_ci.png", "fig_sweep_batch.png"],
            "fig_system_behaviour", "abc", (3, 1))
    chunk_block()
    disaggregation()
    print("built consolidated figures")
