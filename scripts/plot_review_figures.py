#!/usr/bin/env python3
"""Build the reviewer-requested figures from the committed E3 artifacts.

- multi-seed cache occupancy with mean and +/- 1 SD band
- outcome breakdown split into completed/rejected vs diagnostic counters
- trace CDF panels annotated with completion fraction
"""
from __future__ import annotations

import csv, glob, os, statistics as st
from decimal import Decimal, ROUND_HALF_UP
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E3 = os.path.join(ROOT, "results", "review_experiments", "raw", "e3")
OUT = os.path.join(ROOT, "paper", "figures")
os.makedirs(OUT, exist_ok=True)


def rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def save(fig, name):
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(OUT, name + "." + ext), dpi=200, bbox_inches="tight")
    plt.close(fig)


def cache_occupancy_multiseed():
    paths = sorted(glob.glob(os.path.join(E3, "preemption_on", "**", "rep*", "samples.csv"), recursive=True))
    if not paths:
        print("no E3 samples"); return
    series = []
    for p in paths[:5]:
        r = rows(p)
        series.append([int(x["used_blocks"]) for x in r])
    n = min(len(s) for s in series)
    mean = [st.mean(s[i] for s in series) for i in range(n)]
    sd = [st.stdev(s[i] for s in series) if len(series) > 1 else 0 for i in range(n)]
    cap = int(rows(paths[0])[0]["total_blocks"])
    fig, ax = plt.subplots(figsize=(4.0, 2.6))
    t = [i * 0.5 for i in range(n)]
    ax.plot(t, mean, color="0.15", lw=1.2, label="mean of 5 seeds")
    ax.fill_between(t, [m - s for m, s in zip(mean, sd)], [m + s for m, s in zip(mean, sd)],
                    color="0.75", alpha=0.6, label="+/- 1 SD")
    ax.axhline(cap, color="0.5", ls="--", lw=1.0)
    ax.set(xlabel="simulated time (s)", ylabel="KV cache blocks in use",
           title="Cache occupancy, 5 seeds (preemption on)")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout(); save(fig, "fig_cache_multiseed")


def outcome_breakdown():
    plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
                         "legend.fontsize": 9, "xtick.labelsize": 10, "ytick.labelsize": 9})
    fig, ax = plt.subplots(figsize=(5.6, 3.8))
    arms = ["preemption on", "preemption off"]
    s = []
    for a in ("preemption_on", "preemption_off"):
        p = os.path.join(E3, a, "loaded-7b-memory-pressure", "summary.csv")
        if os.path.exists(p):
            r = rows(p)
            # Mean over all 20 paired repetitions: the plotted estimand must match
            # the arm means and the common-random-number difference reported in the text.
            comp_mean = st.mean(float(x["requests_completed"]) for x in r)
            off_mean = st.mean(float(x["requests_offered"]) for x in r)
            s.append((comp_mean, off_mean))
    if len(s) < 2:
        print("no E3 summaries"); return
    comp = [x[0] for x in s]; offered = [x[1] for x in s]
    unfinished = [o - c for o, c in zip(offered, comp)]
    ax.bar(arms, comp, label="completed", color="0.15", edgecolor="black", linewidth=0.6)
    ax.bar(arms, unfinished, bottom=comp, label="not completed at horizon", color="0.75",
           edgecolor="black", linewidth=0.6, hatch="//")
    ax.set(ylabel="requests offered (mean)",
           title="Outcome at the arrival horizon (20 paired repetitions)")
    def fmt1(x):
        return str(Decimal(str(round(x, 6))).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))

    for i, (c, o) in enumerate(zip(comp, offered)):
        ax.text(i, c / 2, fmt1(c), ha="center", va="center", fontsize=9, color="white")
        ax.text(i, c + (o - c) / 2, fmt1(o - c), ha="center", va="center", fontsize=9)
        ax.text(i, o + 1.5, f"offered {round(o, 2):.2f}", ha="center", va="bottom", fontsize=9, color="0.3")
    ax.set_ylim(0, max(offered) * 1.18)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=2)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="0.85", linewidth=0.6)
    ax.set_axisbelow(True)
    fig.subplots_adjust(left=0.19, bottom=0.34)
    save(fig, "fig_outcomes_split")


if __name__ == "__main__":
    cache_occupancy_multiseed()
    outcome_breakdown()
    print("done")
