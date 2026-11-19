from pathlib import Path
p = Path("paper/supplementary.tex")
s = p.read_text(encoding="utf-8")
block = r"""
\section{Fidelity-factorial documentation}

This section supplies the evidence behind the fidelity result reported in Section~5.1 of the main
manuscript. It is an API/extension-surface demonstration with a post-hoc quality proxy, not an
evaluation of LLM answer quality.

\paragraph{Attainment metric.} A request counts as served when its final state is \code{COMPLETED} and
it meets its stated end-to-end class objective (0.80 s for \code{rag-inference}, 0.25 s for
\code{control-reasoning}). The generated trace also states a first-token objective and no token-time
objective, so the TPOT check is not applicable. Attainment is the served count divided by the offered
count for the class; all arms replay the same fixed arrivals.

\paragraph{Quality and budget.} The default curve is \code{linear}, so $q(f)=f$ with $f$ the granted
fidelity share and $q(1)=1$. The ladder levels are $1$, $0.5$, $0.25$ and $0.1$ of the requested
reasoning trace, with a floor of 64 tokens and a 15\% prediction margin. \code{quality\_weighted\_goodput},
\code{token\_weighted\_goodput} and \code{model\_quality\_weighted\_goodput} are post-hoc proxies; the
default \code{tokenWeight=0} means the quality score depends on the granted budget, not measured output
quality. Granted fidelity is not delivered output length.

\paragraph{Twenty-four configurations.} Six arms are crossed with four generated agentic overhead
levels (1.0, 1.5, 2.0, 3.0); each cell has 20 deterministic fixed-arrival repetitions.
\begin{center}
  \footnotesize
  \begin{tabular}{@{}lll@{}}
    \toprule
    Arm & Placement rule & Ladder \\
    \midrule
    \code{ex14-naive} & \code{least-predicted-work} & off \\
    \code{ex14-fidelity} & \code{least-predicted-work} & on \\
    \code{ex14-static-edge} & \code{EdgeTierOnlyRouting} & on \\
    \code{ex14-edge-nofid} & \code{EdgeTierOnlyRouting} & off \\
    \code{ex14-joint-nofid} & \code{JointTierBudgetRouting} & off \\
    \code{ex14-joint} & \code{JointTierBudgetRouting} & on \\
    \bottomrule
  \end{tabular}
\end{center}
\code{least-predicted-work} routes to the replica with the smallest predicted work;
\code{EdgeTierOnlyRouting} confines placement to the phone and two on-premise servers (a
data-sovereignty baseline); \code{JointTierBudgetRouting} additionally scores the wide-area hop and the
granted budget against the class deadline.

\paragraph{Raw aggregate results.} The committed \code{results/fidelity_ablation/summary.csv},
\code{pivot.csv} and \code{metadata.json} contain the 24-cell values, per-seed records, frozen design and
SHA-256 hashes. The pivoted attainment table is reproduced in Table~\ref{tab:ex14} above; the 20
repetitions in each cell are deterministic replays of the same arrival trace and do not provide a
stochastic confidence interval.

\paragraph{Reproduction.}
\begin{verbatim}
mvn -q -DskipTests package
javac -cp target/docket-1.1.0.jar -d target/ex14-classes \
  examples/14-fidelity-aware-edge-routing/src/main/java/com/mechalikh/docket/examples/fidelityedge/*.java
powershell -File scripts/run_ex14.ps1
python results/fidelity_ablation/aggregate.py
\end{verbatim}
The scenario definitions are \code{examples/14-fidelity-aware-edge-routing/scenarios/*.properties};
\code{make_arm_scenarios.py} regenerates the five sibling arms from the joint arm by changing only the
placement rule and whether the ladder runs.

"""
s = s.replace("\\end{document}", block + "\\end{document}")
p.write_text(s, encoding="utf-8")
print("fidelity supplement appended")
