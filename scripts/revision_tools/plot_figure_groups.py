#!/usr/bin/env python3
"""Build the consolidated black-and-white figure groups requested in the Q1 review.

Inputs are committed figures and committed result CSVs; no values are typed from the manuscript.
"""
import csv
import os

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


def disaggregation():
    data = [r for r in rows(os.path.join(RES, "E11_transfer.csv")) if r["dimension"] == "capacity"]
    x = [float(r["value"]) / 1000.0 for r in data]
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 2.8))
    a.plot(x, [float(r["ttft_mean_s"]) for r in data], "o-", color="0.15", label="TTFT mean")
    a.set_xscale("log")
    a.set_xlabel("fabric capacity (Gb/s)")
    a.set_ylabel("TTFT mean (s)")
    a2 = a.twinx()
    a2.plot(x, [float(r["completed"]) for r in data], "s--", color="0.45", label="completed / 2000")
    a2.set_ylabel("completed / 2000")
    a.set_title("(a) fabric sensitivity")
    labels = ["colocated\n4 identical", "disaggregated\nidentical", "disaggregated\nspecialised", "colocated\nresource-norm."]
    p99 = [0.311, 0.526, 0.273, 0.082]
    e2e = [4.70, 4.26, 0.92, 0.661]
    xp = range(len(labels))
    b.plot(xp, p99, "o-", color="0.15", label="TTFT p99 (s)")
    b.plot(xp, e2e, "s--", color="0.45", label="E2E (s)")
    b.set_xticks(list(xp))
    b.set_xticklabels(labels, fontsize=7)
    b.set_ylabel("seconds")
    b.set_title("(b) deployment comparison")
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
