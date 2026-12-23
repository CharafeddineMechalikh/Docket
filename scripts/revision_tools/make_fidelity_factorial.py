"""Two-panel fidelity-by-placement factorial, from the values in the manuscript."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OVERHEAD = [1.0, 1.5, 2.0, 3.0]
# attainment: completed requests meeting the class end-to-end objective / offered
DATA = {
    "least-predicted work": {"off": [0.015, 0.000, 0.000, 0.004], "on": [0.013, 0.000, 0.000, 0.006]},
    "edge-only": {"off": [0.015, 0.000, 0.000, 0.002], "on": [0.013, 0.000, 0.000, 0.002]},
    "joint tier/budget": {"off": [0.887, 0.688, 0.459, 0.167], "on": [1.000, 1.000, 0.998, 0.972]},
}
STYLE = {
    "least-predicted work": dict(marker="o", linestyle="--", color="#777777"),
    "edge-only": dict(marker="s", linestyle=":", color="#b07d2b"),
    "joint tier/budget": dict(marker="^", linestyle="-", color="#1f4e79"),
}

fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.3), sharey=True)
for ax, state, title in ((axes[0], "off", "(a) Fidelity ladder off"), (axes[1], "on", "(b) Fidelity ladder on")):
    for name, series in DATA.items():
        ax.plot(OVERHEAD, series[state], label=name, linewidth=1.8, markersize=5.5, **STYLE[name])
    ax.set_title(title, fontsize=13, pad=8)
    ax.set_xlabel("overhead multiplier", fontsize=12)
    ax.set_xticks(OVERHEAD)
    ax.set_xticklabels([r"$1\times$", r"$1.5\times$", r"$2\times$", r"$3\times$"])
    ax.set_ylim(-0.06, 1.06)
    ax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(labelsize=10.5)
    ax.grid(True, linewidth=0.4, alpha=0.5)
axes[0].set_ylabel("attainment", fontsize=12)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", ncol=3, fontsize=11, frameon=False,
           bbox_to_anchor=(0.5, -0.02))
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig("paper/figures/fig_fidelity_factorial.pdf", bbox_inches="tight")
print("written")
