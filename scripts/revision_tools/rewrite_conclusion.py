from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\section{Conclusion and future work}")
b = t.index("\\appendix")
new = r"""\section{Conclusion and future work}
\label{sec:future}

\sys{} is a reproducible discrete-event simulator whose contribution is a transparent execution model:
colocated and disaggregated serving, batching, chunking, a paged cache, preemption with recompute and
analytical tensor/pipeline partitioning. The equations, resource accounting and reporting semantics are
stated in full and checked by tests; accounting invariants close on every run and reported fields can be
recomputed from request rows.

The evidence has four scopes. Verification shows that the implementation follows the specified equations.
Row-by-row reconciliation of four public windows verifies workload ingestion, not production latency.
Component calibration to a laptop CPU and a T4 reproduces in-range points and exposes substantial
out-of-domain errors, including a 235\% underestimate at batch eight in the cross-model grid. The
remaining experiments are mechanism characterisations under synthetic devices: the cache caps batch size,
a low ceiling destroys goodput, preemption improves completion but complicates conditional latency, and
the disaggregation result depends on the resource vector and fabric bandwidth.

The next step is a context-dependent cost model and a workload-dependent power model, followed by
multi-node transfer, overlapped prefill/decode and checkpointed preemption. Model, scenarios, traces,
calibration captures, tests and reproduction commands are released so that every claim can be audited.

"""
t = t[:a] + new + t[b:]
p.write_text(t, encoding="utf-8")
print("conclusion rewritten")
