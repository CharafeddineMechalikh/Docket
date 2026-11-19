from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

def table_span(label):
    idx = t.index("\\label{" + label + "}")
    start = t.rfind("\\begin{table}", 0, idx)
    end = t.index("\\end{table}", idx) + len("\\end{table}")
    return start, end

a1, b1 = table_span("tab:calibration")
a2, b2 = table_span("tab:calibration-gpu")
new = r"""\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{CPU and T4 calibration residuals. Status distinguishes fitting observations from in-domain
           checks and out-of-domain diagnostics; a fitting point is not an independent validation.}
  \label{tab:calibration}
  \begin{tabular}{@{}lrrrl@{}}
    \toprule
    CPU point & Measured & Simulated & Difference & Status \\
    \midrule
    Prefill 256 tokens & 2.9688 s & 2.9467 s & $-0.7\%$ & fit \\
    Prefill 512 tokens & 5.8146 s & 5.9584 s & $+2.5\%$ & fit \\
    Prefill 1,024 tokens & 12.2956 s & 12.1765 s & $-1.0\%$ & fit \\
    Batch-1 decode, context 63 & 0.09795 s & 0.09794 s & $0.0\%$ & in-domain \\
    Batch-1 decode, context 575 & 0.1126 s & 0.09857 s & $-12.4\%$ & out-of-domain \\
    \bottomrule
  \end{tabular}
  \vspace{0.4em}
  \begin{tabular}{@{}lrrrl@{}}
    \toprule
    T4 point & Measured & Simulated & Difference & Status \\
    \midrule
    Prefill 256 tokens & 0.0359 s & 0.0323 s & $-10.0\%$ & held-out \\
    Prefill 512 tokens & 0.0518 s & 0.0653 s & $+26.1\%$ & out-of-domain \\
    Prefill 1,024 tokens & 0.1435 s & 0.1335 s & $-6.9\%$ & held-out \\
    Batch-1 decode, depth 0 & 0.0296 s & 0.0296 s & $+0.1\%$ & fit \\
    Batch-1 decode, depth 512 & 0.0303 s & 0.0298 s & $-1.6\%$ & held-out \\
    Batch-1 decode, depth 2,048 & 0.0330 s & 0.0304 s & $-8.0\%$ & out-of-domain \\
    \bottomrule
  \end{tabular}
\end{table}
"""
# Replace later span first so earlier indices remain valid.
t = t[:a2] + new + t[b2:]
# The first table was before the second; after replacement it is still present, remove it.
a1 = t.index("\\begin{table}", t.index("The first four rows") - 3000)
b1 = t.index("\\end{table}", t.index("\\label{tab:calibration}", a1)) + len("\\end{table}")
# careful: this may now find the merged table; instead remove the original by locating its unique caption text
orig = t.find("The calibrated scenario against the benchmark it was fitted to")
if orig >= 0:
    s = t.rfind("\\begin{table}", 0, orig)
    e = t.index("\\end{table}", orig) + len("\\end{table}")
    t = t[:s] + t[e:]
t = t.replace("Tables~\\ref{tab:calibration} and~\\ref{tab:calibration-gpu}", "Table~\\ref{tab:calibration}")
p.write_text(t, encoding="utf-8")
print("merged calibration tables")
