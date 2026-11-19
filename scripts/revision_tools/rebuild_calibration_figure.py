import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "paper" / "figures"
RES = ROOT / "examples" / "calibration" / "measurements" / "t4-power-threaded-2026-11-18.json"
CSV = ROOT / "examples" / "calibration" / "measurements" / "t4-multi-model-residuals-2026-11-19.csv"

cpu = [
    ("P256", 2.9688, 2.9467), ("P512", 5.8146, 5.9584), ("P1024", 12.2956, 12.1765),
    ("D63", 0.09795, 0.09794), ("D575", 0.1126, 0.09857),
]
t4 = [
    ("P256", -10.0, "fit"), ("P512", 26.1, "fit"), ("P1024", -6.9, "fit"),
    ("D0", 0.1, "fit"), ("D512", -1.6, "held-out"), ("D2048", -8.0, "out-of-domain"),
]

rows = list(csv.DictReader(CSV.open()))
models = ["qwen05b", "qwen15b", "qwen3b"]
batches = ["1", "2", "4", "8"]

power = json.loads(RES.read_text())
held = power["held_out_prediction"]

fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.2))
a = axes[0, 0]
a.plot([0, 13], [0, 13], color="0.6", linestyle=":", linewidth=1)
for label, measured, simulated in cpu:
    a.plot(measured, simulated, marker={"P256": "o", "P512": "s", "P1024": "^", "D63": "D", "D575": "v"}[label],
           color="0.15", linestyle="None", markersize=5)
    a.annotate(label, (measured, simulated), fontsize=6, xytext=(2, 2), textcoords="offset points")
a.set_xlabel("measured (s)")
a.set_ylabel("simulated (s)")
a.set_title("(a) CPU parity (log scale)")
a.set_xscale("log")
a.set_yscale("log")

b = axes[0, 1]
x = range(len(t4))
styles = {"fit": dict(color="0.35", hatch=""),
          "held-out": dict(color="0.7", hatch="\\\\"),
          "out-of-domain": dict(color="0.85", hatch="//")}
for i, (name, value, status) in enumerate(t4):
    b.bar(i, value, edgecolor="black", linewidth=0.6, **styles[status])
b.axhline(0, color="black", linewidth=0.7)
b.set_xticks(list(x))
b.set_xticklabels([name for name, _, _ in t4], rotation=45, fontsize=7)
b.set_ylabel("simulated - measured (%)")
b.set_title("(b) T4 residuals by status")
b.annotate("+26.1%", xy=(1, 26.1), xytext=(1.45, 24), fontsize=7,
           arrowprops=dict(arrowstyle="-", color="black", linewidth=0.6))
b.text(0.02, 0.96, "dark=fit  hatched=held-out  cross=out-of-domain",
       transform=b.transAxes, fontsize=5.8, va="top")
b.set_ylim(-15, 32)

c = axes[1, 0]
for model, style, marker in zip(models, ("-", "--", ":"), ("o", "s", "^")):
    vals = []
    for batch in batches:
        row = next(r for r in rows if r["short"] == model and r["dimension"] == "batch" and r["level"] == batch)
        vals.append(float(row["mape_percent"]))
    c.plot([1, 2, 4, 8], vals, style, marker=marker, color="0.2", label=model)
c.set_xscale("log", base=2)
c.set_xticks([1, 2, 4, 8])
c.set_xticklabels(["1", "2", "4", "8"])
c.set_xlabel("batch size")
c.set_ylabel("MAPE (%)")
c.set_title("(c) cross-model grid")
c.legend(frameon=False, fontsize=6)

d = axes[1, 1]
labels = ["fit energy", "held-out measured", "held-out predicted"]
values = [power["fit_workload"]["energy_j"], held["measured_energy_j"], held["predicted_energy_j"]]
d.bar(labels, values, color=["0.35", "0.7", "0.85"], edgecolor="black", linewidth=0.5,
      hatch=["", "//", "\\\\"])
d.set_ylabel("energy (J)")
d.set_title(f"(d) board power, {held['error_pct']:.2f}% error")
d.tick_params(axis="x", labelsize=7)

for ax in axes.flat:
    ax.grid(axis="y", color="0.85", linewidth=0.5)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
fig.tight_layout()
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_calibration_all.{ext}", bbox_inches="tight",
                dpi=200 if ext == "png" else None)
plt.close(fig)
print("built calibration figure")
