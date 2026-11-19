from pathlib import Path
p = Path("paper/supplementary.tex")
s = p.read_text(encoding="utf-8")
block = r"""
\section{Worked sharding example}

The following example recomputes one decode step from the appendix equations for a 124M dense decoder
($P=124{,}000{,}000$, $L=24$, $d_{\text{model}}=768$, 12 KV heads of width 64, fp16), a batch of four
sequences and an aggregate context of 512 tokens. Values are independently calculated by
\code{scripts/review\_sharding\_example.py} and committed as
\code{E19\_sharding\_worked\_example.csv}. Communication is charged per resident layer for the ring
all-reduce and at each of the $S-1$ stage boundaries.

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Independent sharding calculation. Aggregate arithmetic is invariant at
           $1.036\times10^9$ FLOPs; per-device work falls with group size while communication is added.}
  \begin{tabular}{@{}lrrrrrr@{}}
    \toprule
    $T\times S$ & Devices & Device FLOPs & Weights (B) & KV read/write (B) & All-reduce (B) & Hand-off (B) \\
    \midrule
    $1\times1$ & 1 & 1,036,040,192 & 248,000,000 & 6,291,456 / 49,152 & 0 & 0 \\
    $1\times2$ & 2 & 518,020,096  & 124,000,000 & 3,145,728 / 24,576 & 0 & 6,144 \\
    $2\times1$ & 2 & 518,020,096  & 124,000,000 & 3,145,728 / 24,576 & 147,456 & 0 \\
    $2\times2$ & 4 & 259,010,048  & 62,000,000  & 1,572,864 / 12,288 & 73,728 & 6,144 \\
    $4\times1$ & 4 & 259,010,048  & 62,000,000  & 1,572,864 / 12,288 & 221,184 & 0 \\
    $4\times2$ & 8 & 129,505,024  & 31,000,000  & 786,432 / 6,144   & 110,592 & 6,144 \\
    \bottomrule
  \end{tabular}
\end{table}

The $T=S=1$ row reduces to the unsharded byte equation with zero communication. The loader rejects
tensor degrees larger than the KV-head count, so the assumed even KV partition is enforced for these
configurations. The critical path is the sequential sum of stage costs plus hand-offs; concurrent
pipeline execution is not modelled.

"""
s = s.replace("\\end{document}", block + "\\end{document}")
p.write_text(s, encoding="utf-8")
print("appended sharding example")
