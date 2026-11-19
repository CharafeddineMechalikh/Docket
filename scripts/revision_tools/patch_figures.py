from pathlib import Path

p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

# 1. Architecture: replace the two blocks with one combined two-panel figure.
a = t.index("\\begin{figure}[!htbp]")
b = t.index("\\subsection{Components}", a)
c = t.index("\\end{figure}", b) + len("\\end{figure}")
combined = r"""\begin{figure}[!htbp]
  \centering
  \includegraphics[width=0.66\linewidth]{fig_arch_combined.pdf}
  \caption{Docket's architecture and workflow. (a) The delta between \sys{} and the PureEdgeSim 6.1 engine:
           pale tiles are engine classes used as published, mid tiles are the extension seam, and dark tiles
           are \sys{} code. (b) Scenario-to-artifact flow: a strict loader builds the scenario, the runner
           seeds each repetition, the \code{ReplicaServer} loop consults the analytical models and policies,
           and the recorder and report produce the artifacts.}
  \label{fig:arch}
\end{figure}

"""
t = t[:a] + combined + t[c:]
t = t.replace("Figure~\\ref{fig:delta} marks the boundary", "Figure~\\ref{fig:arch}(a) marks the boundary")

# 2. Model semantics: lifecycle + memory budget.
a = t.index("\\begin{figure}[htbp]")
b = t.index("\\includegraphics[width=0.6\\linewidth]{fig_lifecycle.png}")
start = t.rfind("\\begin{figure}", 0, b)
end = t.find("\\end{figure}", b) + len("\\end{figure}")
# remove the lifecycle figure block only
t = t[:start] + t[end:]
# find memory figure block
b = t.index("\\includegraphics[width=0.56\\linewidth]{fig_memory.png}")
start = t.rfind("\\begin{figure}", 0, b)
end = t.find("\\end{figure}", b) + len("\\end{figure}")
combined = r"""\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.62\linewidth]{fig_model_semantics.pdf}
  \caption{Model semantics. (a) Request lifecycle: the self-loop on \emph{Prefilling} is chunked prefill,
           the \emph{Decoding}--\emph{Queued} edge is preemption with recompute, and the terminal region
           groups completed, rejected, timed-out, cancelled and truncated outcomes. (b) KV-cache memory
           budget: weights, runtime and activation reservations precede the paged pool whose block count
           sets the concurrency ceiling.}
  \label{fig:memory}
\end{figure}

"""
t = t[:start] + combined + t[end:]

# 3. Calibration: replace fitted roofline + parity figures with one combined figure.
b = t.index("\\includegraphics[width=0.46\\linewidth]{fig_roofline_fitted.pdf}")
start = t.rfind("\\begin{figure}", 0, b)
end = t.find("\\end{figure}", b) + len("\\end{figure}")
t = t[:start] + t[end:]
b = t.index("\\includegraphics[width=0.58\\linewidth]{fig_new_parity.pdf}")
start = t.rfind("\\begin{figure}", 0, b)
end = t.find("\\end{figure}", b) + len("\\end{figure}")
combined = r"""\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.6\linewidth]{fig_calibration_combined.pdf}
  \caption{Calibration geometry and residuals. (a) Fitted roofline on the measured device: prefill points
           lie on the compute ceiling and batch-one decode on the memory slope. (b) Simulated against
           measured step duration for the CPU capture; the diagonal is exact agreement and the
           out-of-range point is visible as an outlier. Both panels are drawn from the committed captures,
           not from rounded manuscript values.}
  \label{fig:calibration-parity}
\end{figure}

"""
t = t[:start] + combined + t[end:]

# 4. System behaviour: cache + rate + batch.
for width, name in (("0.46\\linewidth", "fig_cache_multiseed.pdf"),
                    ("0.72\\linewidth", "fig_new_sweep_rate_ci.pdf"),
                    ("0.72\\linewidth", "fig_sweep_batch.pdf")):
    b = t.index("\\includegraphics[width=" + width + "]{" + name + "}")
    start = t.rfind("\\begin{figure}", 0, b)
    end = t.find("\\end{figure}", b) + len("\\end{figure}")
    t = t[:start] + t[end:]
combined = r"""\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.68\linewidth]{fig_system_behaviour.pdf}
  \caption{System behaviour under load. (a) Cache occupancy over five seeds with mean and one standard
           deviation. (b) Finite-horizon response to offered load across 20 seeds, with 95\% confidence
           intervals. (c) Batch-ceiling sweep; the dashed line marks the cache-imposed ceiling. The panels
           share the conclusion that the cache, not the configured ceiling, binds concurrency.}
  \label{fig:cache-occupancy}
\end{figure}

"""
t = t[:combined_start:] if False else t  # placeholder
# insert combined figure before the first sweep narrative it replaced
anchor = "Figure~\\ref{fig:sweep-rate} sweeps the offered load"
idx = t.index(anchor)
t = t[:idx] + combined + t[idx:]

p.write_text(t, encoding="utf-8")
print("figures patched")
