from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\begin{table}[htbp]", t.index("\\label{tab:disagg}") - 2000)
b = t.index("\\end{table}", t.index("\\label{tab:disagg-resources}")) + len("\\end{table}")
# absorb the second table start, which lies between a and b
new = r"""\begin{table}[htbp]
  \centering
  \footnotesize
  \setlength{\tabcolsep}{3pt}
  \caption{Deployment, aggregate resources and performance for the disaggregation study. The resource-normalised
           row puts the specialised fleet's entire resource vector on one artificial colocated device and is a
           boundary check, not a realistic deployment. TTFT and TPOT cells give mean then p99/max; the boundary
           row reports only p99 values from the committed comparator.}
  \label{tab:disagg}
  \begin{tabular}{@{}lrrrrr@{}}
    \toprule
    Deployment & Compute & Bandwidth & Memory & Idle/active & Devices \\
               & TFLOP/s & GB/s      & GiB    & W           & \\
    \midrule
    Colocated, 4 identical           & 400 & 2,800  & 96  & 80/1,200   & 4 \\
    Disaggregated, identical (1+3)   & 400 & 2,800  & 96  & 80/1,200   & 4 \\
    Disaggregated, specialised (1+3) & 330 & 10,750 & 264 & 110/1,550 & 4 \\
    Colocated, resource-normalised   & 330 & 10,750 & 264 & 110/1,550 & 1 \\
    \bottomrule
  \end{tabular}
  \vspace{0.4em}
  \begin{tabular}{@{}lrrrrrr@{}}
    \toprule
    Deployment & Goodput & TTFT (s) & TPOT (s) & E2E (s) & tok/s & Energy (Wh) \\
    \midrule
    Colocated, 4 identical           & 0.9834 & 0.134/0.311 & 0.0237/0.0830 & 4.70  & 940.7 & 99.9 \\
    Disaggregated, identical (1+3)   & 0.9859 & 0.177/0.526 & 0.0211/0.0219 & 4.26  & 941.6 & 88.5 \\
    Disaggregated, specialised (1+3) & 0.9966 & 0.098/0.273 & 0.0043/0.0044 & 0.92  & 948.2 & 97.4 \\
    Colocated, resource-normalised   & 0.998  & p99 0.082   & p99 0.0025   & p99 0.661 & n/r  & 100.4 \\
    \bottomrule
  \end{tabular}
\end{table}
"""
t = t[:a] + new + t[b:]
p.write_text(t, encoding="utf-8")
print("merged disaggregation tables")
