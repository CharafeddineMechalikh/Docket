from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\section{Threats to validity and provenance}")
b = t.index("\\section{Conclusion and future work}")
new = r"""\section{Threats to validity}
\label{sec:threats}

Following Sargent~\cite{sargent2013vv}, we separate conceptual, implementation and operational
validity. Conceptually, the model covers batching, paging, chunking, preemption and analytical
tensor/pipeline partitioning, but omits overlapped kernels, content-based prefix sharing, host offload,
checkpointing and expert parallelism. Each omission can change a reported conclusion: overlapped
execution changes the cost of a chunked prefill, content-based reuse changes cache pressure, and network
contention changes the value of disaggregation. The results are therefore conditional on the defined
execution semantics. The sharding extension prices declared bandwidth and stage hand-offs; it does not
model concurrent stage execution, pipeline bubbles or measured collectives.

Implementation validity rests on the invariant, regression and worked-row evidence: energy,
utilisation, reservation and aggregate consistency are checked on every run, and the worked rows
reproduce request-level fields from the equations. Operational evidence has four distinct scopes.
\emph{Reconciliation} shows that four 2,000-row trace windows reached the engine intact; it says nothing
about the latency of the systems that produced them. \emph{Component calibration} fits named step-time
and board-power observations: CPU constants describe a mobile CPU at batch one, T4 constants describe
Transformers on one card at batch one, and their effective bandwidths are engine rates rather than
hardware figures. The cross-model grid shows that these coefficients are checkpoint-, batch- and
context-dependent, with a 235\% underestimate at batch eight and context 2,048. \emph{Mechanism
characterisation} covers the synthetic sweeps and examples; a policy that wins under one cost model may
lose under another. \emph{Run-level energy} remains a model output: only the board-power approximation
has a held-out check.

Two limits are structural. Disaggregation is confined to one node with a configured store-and-forward
fabric and a fixed pool split; multi-node placement and runtime pool resizing are outside scope. The
assumed Qwen SLO triples are scenario declarations, not trace labels, so the reported goodput is a joint
statement about device and promise. The 20 repetitions in the fidelity factorial are deterministic
fixed-arrival replays, not independent stochastic workload samples.

"""
t = t[:a] + new + t[b:]
p.write_text(t, encoding="utf-8")
print("threats rewritten")
