"""Rebuild Figure 6 from committed result files on a white background."""
import csv
import glob
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "paper" / "figures"
RES = ROOT / "results" / "review_experiments"


def read(path):
    with path.open(newline="", encoding="utf-8") as h:
        return list(csv.DictReader(h))


plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
                     "legend.fontsize": 9, "xtick.labelsize": 9, "ytick.labelsize": 9})

fig, axes = plt.subplots(3, 1, figsize=(6.6, 10.6))

# (a) cache occupancy, first five 20-seed baseline repetitions
a = axes[0]
series = []
for path in sorted(glob.glob(str(RES / "raw/e14/baseline-loaded/**/rep*/samples.csv"), recursive=True))[:5]:
    rows = read(Path(path))
    series.append([int(r["used_blocks"]) for r in rows])
times = [float(r["time_s"]) for r in read(Path(sorted(glob.glob(str(RES / "raw/e14/baseline-loaded/**/rep*/samples.csv"), recursive=True))[0]))]
n = min(len(s) for s in series)
mean = [statistics.fmean(s[i] for s in series) for i in range(n)]
sd = [statistics.stdev(s[i] for s in series) for i in range(n)]
a.plot(times[:n], mean, "-", color="0.15", linewidth=1.1, label="mean, 5 repetitions")
a.fill_between(times[:n], [m - d for m, d in zip(mean, sd)], [m + d for m, d in zip(mean, sd)],
               color="0.75", label="+/- 1 SD (descriptive)")
a.set_xlabel("simulated time (s)")
a.set_ylabel("KV cache blocks in use")
a.set_title("(a) Cache occupancy (5 repetitions)")
a.legend(frameon=False, fontsize=9)

# (b) arrival-rate response, 20-seed CI
b = axes[1]
rate = {int(r["rate_per_minute"]): r for r in read(RES / "E15_rate_sweep_20seeds.csv")}
x = sorted(rate)
b.errorbar(x, [float(rate[k]["requests_completed_mean"]) for k in x],
           yerr=[float(rate[k]["requests_completed_ci95"]) for k in x],
           fmt="s--", color="0.25", capsize=3, label="completed")
b.errorbar(x, [100 * float(rate[k]["goodput_mean"]) for k in x],
           yerr=[100 * float(rate[k]["goodput_ci95"]) for k in x],
           fmt="^:", color="0.45", capsize=3, label="goodput (%)")
ax2 = b.twinx()
ax2.errorbar(x, [float(rate[k]["ttft_s_p99_mean"]) for k in x],
             yerr=[float(rate[k]["ttft_s_p99_ci95"]) for k in x],
             fmt="o-", color="0.15", capsize=3, label="TTFT p99 (s)")
b.set_xscale("log")
b.set_xticks(x)
b.set_xticklabels([str(k) for k in x])
b.set_xlabel("offered load (requests/min)")
b.set_ylabel("requests in 30 s / goodput (%)")
ax2.set_ylabel("TTFT p99 (s)")
b.set_title("(b) Finite-horizon response (20 repetitions, 95% CI)")
for key in (15, 120):
    b.annotate(f"{key}/min: {float(rate[key]['requests_completed_mean']):.2f} done",
               (key, float(rate[key]["requests_completed_mean"])),
               textcoords="offset points", xytext=(6, 8), fontsize=9, color="0.3")

# (c) batch ceiling from the committed sweep table values
c = axes[2]
ceilings = [4, 8, 16, 32, 64]
completed = [17.0, 27.67, 36.67, 36.67, 36.67]
goodput = [0.059, 0.155, 0.541, 0.539, 0.539]
mean_batch = [4, 8, 13.1, 12.9, 12.9]
peak_batch = [4, 8, 16, 19, 19]
c.plot(ceilings, completed, "o-", color="0.15", label="completed")
c.plot(ceilings, [100 * g for g in goodput], "^:", color="0.45", label="goodput (%)")
ax3 = c.twinx()
ax3.plot(ceilings, mean_batch, "s--", color="0.25", label="mean batch")
ax3.plot(ceilings, peak_batch, "D:", color="0.55", label="peak batch")
ax3.axhline(19, color="0.65", linestyle=":", linewidth=1)
c.set_xscale("log", base=2)
c.set_xticks(ceilings)
c.set_xticklabels([str(k) for k in ceilings])
c.set_xlabel("batch ceiling (sequences)")
c.set_ylabel("requests in 30 s / goodput (%)")
ax3.set_ylabel("sequences per iteration")
c.set_title("(c) Batch ceiling (3 repetitions)")
c.annotate(f"{ceilings[0]}: {completed[0]:.0f} done, {100 * goodput[0]:.1f}% goodput",
           (ceilings[0], completed[0]), textcoords="offset points", xytext=(8, 8),
           fontsize=9, color="0.3")

for ax in axes:
    ax.grid(axis="y", color="0.85", linewidth=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_system_behaviour.{ext}", bbox_inches="tight",
                dpi=200 if ext == "png" else None)
plt.close(fig)
print("rebuilt white-background system figure")
