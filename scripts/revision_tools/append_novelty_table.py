from pathlib import Path
p = Path("paper/supplementary.tex")
s = p.read_text(encoding="utf-8")
block = r"""
\section{Comparison dimensions beyond feature presence}

Table~1 in the main manuscript records implementational support for serving mechanisms. The following
dimensions are more informative about scientific novelty, and are compared qualitatively against the
simulators cited there rather than as an accuracy ranking.

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Methodological comparison dimensions.}
  \begin{tabular}{@{}p{3.4cm}p{10.0cm}@{}}
    \toprule
    Dimension & What is compared \\
    \midrule
    Execution abstraction & Discrete event, analytical profile, cycle-level backend or trace replay \\
    Cost model & Fixed coefficients, analytical roofline, measured profile, learned surrogate \\
    Calibration & Required measurements and declared supported domains \\
    Validation & Type of independent evidence and the system boundary it covers \\
    Reproducibility & Public source, workloads, artifacts and immutable release identifier \\
    Accounting & Request-level and device-level recomputation, provenance and invariants \\
    Distributed execution & Actual topology and communication model, not only a feature flag \\
    Statistical support & Repetitions, confidence intervals and paired comparisons \\
    \bottomrule
  \end{tabular}
\end{table}

Docket's differentiators on these dimensions are explicit per-step arithmetic, separate input
provenance from output evidence status, independently recomputed request-level metrics, row-wise trace
reconciliation and an immutable release. The paper does not claim higher fidelity than cycle-level
simulators or a production-equivalent serving engine.

"""
p.write_text(s.replace("\\end{document}", block + "\\end{document}"), encoding="utf-8")
print("appended novelty table")
