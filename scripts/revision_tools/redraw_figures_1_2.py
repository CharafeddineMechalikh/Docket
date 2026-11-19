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


def box(ax, x, y, w, h, text, **style):
    s = BOX.copy(); s.update(style)
    ax.add_patch(FancyBboxPatch((x, y), w, h, **s))
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=6.6)


def arrow(ax, x1, y1, x2, y2, label=None):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=ARROW)
    if label:
        ax.text((x1+x2)/2, (y1+y2)/2 + 0.18, label, ha="center", va="bottom", fontsize=5.5)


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

# ---------------- Figure 2 ----------------
fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.2))

ax = axes[0]
base_axes(ax, "(a) Request lifecycle")
states = [
    (0.4, 4.2, 1.5, 0.9, "ARRIVED"),
    (2.4, 4.2, 1.5, 0.9, "QUEUED"),
    (4.4, 4.2, 1.7, 0.9, "PREFILLING"),
    (6.7, 4.2, 1.6, 0.9, "DECODING"),
    (4.4, 2.2, 1.7, 0.9, "TRANSFERRING"),
]
for x, y, w, h, t in states:
    box(ax, x, y, w, h, t)
arrow(ax, 1.9, 4.65, 2.4, 4.65)
arrow(ax, 3.9, 4.65, 4.4, 4.65)
arrow(ax, 6.1, 4.65, 6.7, 4.65, "colocated")
arrow(ax, 5.25, 4.2, 5.25, 3.1, "disaggregated")
arrow(ax, 6.1, 2.65, 6.7, 4.2)
# self loop for chunking
ax.annotate("", xy=(5.8, 5.1), xytext=(4.7, 5.1), arrowprops=ARROW)
ax.text(5.25, 5.35, "next chunk", ha="center", fontsize=5.5)
# preemption and terminal region
arrow(ax, 6.7, 4.2, 3.15, 5.6, "preempted")
box(ax, 0.4, 6.2, 3.0, 2.4, "terminal states\nCOMPLETED, TRUNCATED\nTIMED_OUT, CANCELLED\nREJECTED", **LIGHT)
arrow(ax, 8.3, 4.65, 3.4, 7.2, "last token / deadline")
box(ax, 6.7, 0.7, 3.0, 1.0, "PREEMPTED -> QUEUED", **LIGHT)

ax = axes[1]
base_axes(ax, "(b) Device memory budget")
segments = [(0.0, 2.6, "weights"), (2.6, 1.2, "runtime"), (3.8, 1.4, "activation"), (5.2, 4.0, "KV pool")]
for start, width, label in segments:
    ax.add_patch(Rectangle((start, 5.0), width, 1.5, facecolor="0.85" if label != "KV pool" else "0.65",
                           edgecolor="black", linewidth=0.8))
    ax.text(start + width/2, 5.75, label, ha="center", va="center", fontsize=6.5)
ax.annotate("", xy=(9.2, 5.0), xytext=(0, 5.0), arrowprops=ARROW)
ax.text(4.6, 4.55, "device memory M", ha="center", fontsize=6.5)
# blocks inside KV pool
for i in range(8):
    ax.add_patch(Rectangle((5.3 + i*0.47, 2.7), 0.4, 1.2, facecolor="white",
                           edgecolor="0.3", linewidth=0.6))
for i in range(3):
    ax.add_patch(Rectangle((5.3 + i*0.47, 2.7), 0.4, 1.2, facecolor="0.5",
                           edgecolor="black", linewidth=0.6))
ax.text(7.2, 2.2, "blocks: reserved (dark), free (white)", ha="center", fontsize=6.2)
ax.text(7.2, 1.4, "capacity = floor(K / (kv * T_b)) * T_b tokens", ha="center", fontsize=6.2)
ax.text(7.2, 0.7, "partial block = internal fragmentation", ha="center", fontsize=6.2, style="italic")
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_model_bw.{ext}", bbox_inches="tight", dpi=200 if ext == "png" else None)
plt.close(fig)
print("redrew Figures 1 and 2")
