import csv
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "paper" / "figures"
E4 = ROOT / "results" / "review_experiments" / "E17_e4_20seeds.csv"
rows = list(csv.DictReader(E4.open()))

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
                     "legend.fontsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9})

fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.4))

# (a) scheduling interaction: completed requests by policy and chunk, 20-seed CI.
a = axes[0]
for policy, style, marker in (("prefill-first", "-", "o"),
                              ("decode-first", "--", "s"),
                              ("interleaved", ":", "^")):
    subset = sorted([r for r in rows if r["policy"] == policy], key=lambda r: int(r["chunk"]))
    x = [int(r["chunk"]) for r in subset]
    y = [float(r["completed_mean"]) for r in subset]
    err = [float(r["completed_ci95"]) for r in subset]
    a.errorbar(x, y, yerr=err, fmt=style + marker, color="0.2", capsize=2, label=policy)
a.set_xscale("log", base=2)
a.set_xticks([128, 512, 1024, 2048])
a.set_xticklabels(["128", "512", "1024", "2048"], fontsize=7)
a.set_xlabel("chunk tokens")
a.set_ylabel("completed (mean, 20 seeds)")
a.set_title("(a) scheduling x chunk (20 repetitions)")
a.legend(frameon=False, fontsize=9, loc="center left")

# (b) TTFT p99 by policy and chunk, 20-seed CI on log scale.
b = axes[1]
for policy, style, marker in (("prefill-first", "-", "o"),
                              ("decode-first", "--", "s"),
                              ("interleaved", ":", "^")):
    subset = sorted([r for r in rows if r["policy"] == policy], key=lambda r: int(r["chunk"]))
    x = [int(r["chunk"]) for r in subset]
    y = [float(r["ttft_p99_mean"]) for r in subset]
    err = [float(r["ttft_p99_ci95"]) for r in subset]
    b.errorbar(x, y, yerr=err, fmt=style + marker, color="0.2", capsize=2, label=policy)
b.set_xscale("log", base=2)
b.set_yscale("log")
b.set_xticks([128, 512, 1024, 2048])
b.set_xticklabels(["128", "512", "1024", "2048"], fontsize=7)
b.set_xlabel("chunk tokens")
b.set_ylabel("TTFT p99 (s, log scale)")
b.set_title("(b) tail latency (20 repetitions)")
b.legend(frameon=False, fontsize=9)

# (c) block size: completed and allocation efficiency (committed 3-repetition sweep).
c = axes[2]
block_positions = [0, 1, 2]
blocks = [8, 16, 32]
completed = [35.0, 36.67, 36.0]
eff = [0.988, 0.986, 0.979]
c.plot(block_positions, completed, "-o", color="0.2", label="completed")
c2 = c.twinx()
c2.plot(block_positions, eff, ":^", color="0.45", label="efficiency")
c2.set_ylim(0.96, 1.0)
c.set_xticks(block_positions)
c.set_xticklabels([f"{b} tokens" for b in blocks], fontsize=7)
c.set_xlabel("block tokens")
c.set_ylabel("completed")
c2.set_ylabel("efficiency")
c.set_title("(c) block size (3 repetitions)")
c.legend(frameon=False, fontsize=9, loc="lower right")

for ax in axes:
    ax.grid(axis="y", color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_chunk_sched_block.{ext}", bbox_inches="tight",
                dpi=200 if ext == "png" else None)
plt.close(fig)
print("built 20-seed chunk/scheduling/block figure")
