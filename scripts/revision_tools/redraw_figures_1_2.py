"""Redraw Figures 1 and 2 in black and white from their Mermaid source content."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

FIG = Path(__file__).resolve().parents[2] / "paper" / "figures"

BOX = dict(boxstyle="round,pad=0.25", facecolor="0.92", edgecolor="black", linewidth=0.8)
LIGHT = dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="0.35", linewidth=0.7)
ARROW = dict(arrowstyle="->", color="black", linewidth=0.9, shrinkA=2, shrinkB=2)


def box(ax, x, y, w, h, text, fontsize=6.6, **style):
    s = BOX.copy(); s.update(style)
    ax.add_patch(FancyBboxPatch((x, y), w, h, **s))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fontsize)


def arrow(ax, x1, y1, x2, y2, label=None, fontsize=5.5, dashed=False):
    props = ARROW.copy()
    if dashed:
        props["linestyle"] = "--"
        props["color"] = "0.35"
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=props)
    if label:
        ax.text((x1+x2)/2, (y1+y2)/2 + 0.18, label, ha="center", va="bottom",
                fontsize=fontsize, color="0.3" if dashed else "black")


def base_axes(ax, title, xlim=(0, 10), ylim=(0, 10)):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.axis("off")
    ax.set_title(title, loc="left", fontsize=9, fontweight="bold")


# ---------------- Figure 1 ----------------
fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2))

ax = axes[0]
base_axes(ax, "(a) PureEdgeSim / Docket boundary")
box(ax, 0.2, 0.4, 4.2, 9.0, "", facecolor="white", edgecolor="black")
box(ax, 5.6, 0.4, 4.2, 9.0, "", facecolor="white", edgecolor="black")
ax.text(2.3, 9.0, "PureEdgeSim 6.1 engine", ha="center", fontsize=7.5, fontweight="bold")
ax.text(7.7, 9.0, "Docket extension", ha="center", fontsize=7.5, fontweight="bold")
box(ax, 0.5, 6.7, 3.6, 1.7, "simulationengine\nclock, event queue\nSimEntity, AbstractQueueElement", **LIGHT)
box(ax, 0.5, 4.7, 3.6, 1.5, "distribution\nseeded samplers", **LIGHT)
box(ax, 0.5, 2.9, 3.6, 1.4, "network\nLinkProfile", **LIGHT)
box(ax, 0.5, 1.2, 3.6, 1.4, "energy\nEnergyModelComputingNode", **LIGHT)
box(ax, 5.9, 7.4, 3.6, 1.0, "engine\nReplicaServer, InferenceService, WorkloadSource")
box(ax, 5.9, 6.1, 3.6, 1.0, "domain\nInferenceRequest")
box(ax, 5.9, 4.8, 3.6, 1.0, "network / power\nLinkProfile, GpuPowerModel")
box(ax, 5.9, 3.5, 3.6, 1.0, "models\nRoofline, KvCachePool, GpuMemoryManager")
box(ax, 5.9, 1.2, 3.6, 1.9, "config, policy, metrics\nSettings, Scenario, Main\npolicies, RequestRecorder, Report")
arrow(ax, 2.3, 7.5, 5.9, 7.9, "extends")
arrow(ax, 2.3, 7.0, 5.9, 6.5, "extends")
arrow(ax, 2.3, 3.6, 5.9, 5.2, "extends")
arrow(ax, 2.3, 1.9, 5.9, 5.0, "extends")

ax = axes[1]
base_axes(ax, "(b) Scenario-to-artifact workflow")
steps = [
    (0.4, 7.6, 2.4, 1.1, "scenario + workload\n.properties / CSV"),
    (3.4, 7.6, 2.4, 1.1, "strict loader\nconfig echo"),
    (6.4, 7.6, 3.1, 1.1, "WorkloadPlan\nseeded arrivals/lengths"),
    (6.4, 5.2, 3.1, 1.3, "PureEdgeSim event queue\narrival, prefill, iteration"),
    (3.4, 5.2, 2.4, 1.3, "ReplicaServer\nbatch loop"),
    (0.4, 5.2, 2.4, 1.3, "resource accounting\ncache, cost, power"),
    (0.4, 2.5, 2.4, 1.1, "RequestRecorder\nterminal rows"),
    (3.4, 2.5, 2.4, 1.1, "RunResult\ninvariants"),
    (6.4, 2.5, 3.1, 1.1, "Report\nsummary, SLO, config, requests"),
]
for x, y, w, h, text in steps:
    box(ax, x, y, w, h, text)
arrow(ax, 2.8, 8.15, 3.4, 8.15)
arrow(ax, 5.8, 8.15, 7.9, 8.0)
arrow(ax, 7.9, 7.6, 7.9, 6.5)
arrow(ax, 6.4, 5.85, 5.8, 5.85)
arrow(ax, 3.4, 5.85, 2.8, 5.85)
arrow(ax, 1.6, 5.2, 1.6, 3.6)
arrow(ax, 2.8, 3.05, 3.4, 3.05)
arrow(ax, 5.8, 3.05, 6.4, 3.05)
ax.text(4.7, 0.9, "Provenance attached at loader, cost model and every output row",
        ha="center", fontsize=6.5, style="italic")
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_arch_bw.{ext}", bbox_inches="tight", dpi=200 if ext == "png" else None)
plt.close(fig)

# ---------------- Figure 2 (stacked panels, larger labels) ----------------
fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.6))

ax = axes[0]
ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
ax.set_title("(a) Request lifecycle", loc="left", fontsize=11, fontweight="bold")
for x, y, w, h, t in [
    (0.2, 6.2, 1.6, 0.9, "ARRIVED"),
    (2.4, 6.2, 1.6, 0.9, "QUEUED"),
    (4.7, 6.2, 2.2, 0.9, "PREFILLING"),
    (7.9, 6.2, 1.9, 0.9, "DECODING"),
    (4.7, 3.8, 2.2, 0.9, "TRANSFERRING"),
]:
    box(ax, x, y, w, h, t, fontsize=9.5)
arrow(ax, 1.8, 6.65, 2.4, 6.65)
arrow(ax, 4.0, 6.65, 4.8, 6.65)
arrow(ax, 6.8, 6.65, 7.8, 6.65)
arrow(ax, 5.8, 6.2, 5.8, 4.7)
ax.text(6.05, 5.5, "fabric", ha="left", fontsize=9.5)
arrow(ax, 6.8, 4.25, 7.8, 6.2)
# chunked prefill self-loop (label in caption, not on the figure)
ax.annotate("", xy=(6.4, 7.1), xytext=(5.2, 7.1), arrowprops=ARROW)
# terminal
box(ax, 0.2, 8.2, 6.2, 1.1,
    "terminal: COMPLETED, TRUNCATED, TIMED_OUT, CANCELLED, REJECTED",
    fontsize=8.5, **LIGHT)
arrow(ax, 7.8, 6.2, 6.4, 8.2)
# recovery paths: two labelled rows below the state row
box(ax, 0.2, 2.0, 4.4, 1.1, "PREEMPTED -> QUEUED\ndiscard KV, recompute", fontsize=8.5, **LIGHT)
arrow(ax, 7.8, 6.2, 2.4, 3.1)
box(ax, 5.0, 2.0, 4.8, 1.1, "SUSPENDED PREFILL -> QUEUED\nliveness cache release", fontsize=8.5, **LIGHT)
arrow(ax, 5.4, 6.2, 7.2, 3.1, dashed=True)

ax = axes[1]
base_axes(ax, "(b) Device memory budget")
ax.set_title("(b) Device memory budget", loc="left", fontsize=11, fontweight="bold")
segments = [(0.0, 2.3, "weights"), (2.3, 1.8, "runtime"), (4.1, 1.8, "activation"), (5.9, 4.0, "KV pool")]
for start, width, label in segments:
    ax.add_patch(Rectangle((start, 5.0), width, 1.5, facecolor="0.85" if label != "KV pool" else "0.65",
                           edgecolor="black", linewidth=0.8))
    ax.text(start + width/2, 5.75, label, ha="center", va="center", fontsize=9.5)
ax.annotate("", xy=(9.9, 5.0), xytext=(0, 5.0), arrowprops=ARROW)
ax.text(4.9, 4.55, "device memory M", ha="center", fontsize=9.5)
for i in range(8):
    ax.add_patch(Rectangle((6.0 + i*0.45, 2.6), 0.38, 1.2, facecolor="white",
                           edgecolor="0.3", linewidth=0.6))
for i in range(3):
    ax.add_patch(Rectangle((6.0 + i*0.45, 2.6), 0.38, 1.2, facecolor="0.5",
                           edgecolor="black", linewidth=0.6))
ax.text(7.9, 2.0, "reserved (dark) / free (white) blocks", ha="center", fontsize=9.5)
ax.text(7.9, 1.2, "capacity = floor(K / (kv T_b)) T_b tokens", ha="center", fontsize=9.5)
ax.text(7.9, 0.5, "partial block = internal fragmentation", ha="center", fontsize=9, style="italic")
ax.set_ylim(0, 10)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_model_bw.{ext}", bbox_inches="tight", dpi=200 if ext == "png" else None)
plt.close(fig)
print("redrew Figures 1 and 2")
