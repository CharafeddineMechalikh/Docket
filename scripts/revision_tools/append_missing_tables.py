from pathlib import Path
p = Path("paper/supplementary.tex")
s = p.read_text(encoding="utf-8")
block = r"""
\section{Additional tables from the main manuscript}

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Mechanism inventory omitted from the main text.}
  \label{tab:dimensions}
  \begin{tabular}{@{}p{3.4cm}p{4.6cm}p{5.8cm}@{}}
    \toprule
    Mechanism & Configuration & Out of scope \\
    \midrule
    Disaggregation & \code{deployment.disaggregated} & overlapped kernels, pipelined hand-off \\
    Heterogeneous pools & \code{devices}, \code{deployment.*} & runtime resizing, cross-phase reuse \\
    Continuous batching & \code{replica.maxBatchSize} & admission mid-step \\
    Chunked prefill & \code{replica.maxPrefillChunkTokens} & weight reuse across chunks \\
    Paged KV cache & \code{replica.tokensPerBlock} & content-addressed reuse \\
    Preemption & \code{replica.allowPreemption}, \code{victimOrder} & checkpointing \\
    Prediction & \code{workload.prediction} & learned predictors \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Fidelity-by-placement factorial from the main text. Each cell is a mean over 20 deterministic
           fixed-arrival replays, not independent stochastic workload samples.}
  \label{tab:ex14}
  \begin{tabular}{lrrrrrr}
    \toprule
    Overhead & Naive & Ladder & Static & Static & Joint & Joint \\
             &       & only   & + ladder & no fid & no fid & + ladder \\
    \midrule
    $1\times$   & 0.015 & 0.013 & 0.013 & 0.015 & 0.887 & 1.000 \\
    $1.5\times$ & 0.000 & 0.000 & 0.000 & 0.000 & 0.688 & 1.000 \\
    $2\times$   & 0.000 & 0.000 & 0.000 & 0.000 & 0.459 & 0.998 \\
    $3\times$   & 0.004 & 0.006 & 0.002 & 0.002 & 0.167 & 0.972 \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Evidence levels used in the manuscript.}
  \label{tab:taxonomy}
  \begin{tabular}{@{}p{3.2cm}p{10.2cm}@{}}
    \toprule
    Level & Question \\
    \midrule
    Conceptual model & Are the mechanisms reasonable abstractions of serving? \\
    Implementation verification & Does the code implement the stated model? \\
    Input reconciliation & Do workload records match their source? \\
    Component calibration & Do cost equations reproduce named step times? \\
    Mechanism characterisation & Do policies behave as the model specifies? \\
    \bottomrule
  \end{tabular}
\end{table}

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Analytical verification of the sharding equations.}
  \label{tab:parallel-check}
  \begin{tabular}{@{}lrrrr@{}}
    \toprule
    $T\times S$ & Devices & Device flops & Aggregate flops & Step (ms) \\
    \midrule
    $1\times1$ & 1 & $1.14\times10^9$ & $1.14\times10^9$ & 1.83 \\
    $2\times1$ & 2 & $5.71\times10^8$  & $1.14\times10^9$ & 1.17 \\
    $1\times2$ & 2 & $5.71\times10^8$  & $1.14\times10^9$ & 1.17 \\
    $2\times2$ & 4 & $2.86\times10^8$  & $1.14\times10^9$ & 0.83 \\
    $4\times1$ & 4 & $2.86\times10^8$  & $1.14\times10^9$ & 0.83 \\
    $4\times2$ & 8 & $1.43\times10^8$  & $1.14\times10^9$ & 0.67 \\
    \bottomrule
  \end{tabular}
\end{table}

"""
s = s.replace("\\end{document}", block + "\\end{document}")
p.write_text(s, encoding="utf-8")
print("appended")
