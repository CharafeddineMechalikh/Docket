from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "paper" / "figures"
fig, axes = plt.subplots(2, 1, figsize=(5.0, 7.2))
for ax, name, label in zip(axes,
                           ["fig_new_trace_shape_log.png", "fig_new_trace_cdf_counts.png"],
                           "ab"):
    ax.imshow(Image.open(FIG / name).convert("L"), cmap="gray", vmin=0, vmax=255)
    ax.set_title(f"({label})", loc="left", fontsize=10, fontweight="bold")
    ax.axis("off")
fig.subplots_adjust(hspace=0.08)
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_trace_combined.{ext}", bbox_inches="tight",
                dpi=200 if ext == "png" else None)
plt.close(fig)

main = ROOT / "paper" / "main.tex"
t = main.read_text(encoding="utf-8")
a = t.index("\\begin{figure}[htbp]", t.index("\\label{fig:trace-shape}") - 1500)
b = t.index("\\end{figure}", t.index("\\label{fig:trace-shape}")) + len("\\end{figure}")
c = t.index("\\begin{figure}[htbp]", t.index("\\label{fig:trace-cdf}") - 1500)
d = t.index("\\end{figure}", t.index("\\label{fig:trace-cdf}")) + len("\\end{figure}")
new = r"""\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.64\linewidth]{fig_trace_combined.pdf}
  \caption{Trace workload and latency. (a) The four committed windows on a common logarithmic prompt axis;
           every point is one of the 2,000 rows of its window. (b) Completion-conditioned TTFT and end-to-end
           CDFs with contributing sample counts in the legend. Panels are generated from the committed trace
           CSVs and replay request rows.}
  \label{fig:trace-shape}
\end{figure}

"""
t = t[:a] + new + t[d:]
main.write_text(t, encoding="utf-8")
print("merged trace figures")
