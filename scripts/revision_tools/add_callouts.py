"""Add in-text callouts for promoted floats and fix the 'appears below' pointer."""
from pathlib import Path

p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

repl = {
    r"""\paragraph{Analytical verification of the sharding equations.}""":
        r"""\paragraph{Analytical verification of the sharding equations.}
Per-device flops fall with $T\times S$ while aggregate flops stay fixed and the derived step time
falls; Table~\ref{tab:parallel-check} records the checked configurations.""",

    r"""\paragraph{Kimi liveness regression.}""":
        r"""\paragraph{Kimi liveness regression.}
Table~\ref{tab:liveness} records the regression on the committed Mooncake/Kimi cuts before and after
the queued-cache release.""",

    r"""\paragraph{Fidelity-by-placement factorial.}""":
        r"""\paragraph{Fidelity-by-placement factorial.}
Table~\ref{tab:ex14} isolates placement strategy from the fidelity ladder across four overhead
multipliers; each cell is an attainment ratio.""",

    r"""\paragraph{Consolidated sensitivity evidence.}""":
        r"""\paragraph{Consolidated sensitivity evidence.}
Table~\ref{tab:sweeps} consolidates the representative sweep evidence; each row states its range,
fixed assumptions and evidence class.""",

    r"""\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.64\linewidth]{fig_trace_combined.pdf}""":
        r"""Figure~\ref{fig:trace-shape} shows the prompt-length distributions of the four windows and
the simulated latency distributions obtained by replaying them.

\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.64\linewidth]{fig_trace_combined.pdf}""",

    r"""so residuals are reported point by point in
Table~\ref{tab:calibration}. The fitted CPU rates""":
        r"""so residuals are reported point by point in
Table~\ref{tab:calibration} and Figure~\ref{fig:calibration-parity}. The fitted CPU rates""",

    r"""These are behavioural observations of two different execution abstractions.""":
        r"""These are behavioural observations of two different execution abstractions.
Table~\ref{tab:dynamic-comparator} states what is and is not held constant across the two arms.""",

    r"""read as general results for chunked-prefill systems with interleaved execution.

\begin{algorithm}[htbp]""":
        r"""read as general results for chunked-prefill systems with interleaved execution.

Algorithm~\ref{alg:pump} states the step-selection loop, rebuilt after every completed step.

\begin{algorithm}[htbp]""",

    r"""The full before/after liveness matrix appears below; the Kimi finding is stated above.""":
        r"""The full before/after liveness matrix is in Table~\ref{tab:liveness}; the Kimi finding is stated above.""",
}

for old, new in repl.items():
    if old not in t:
        raise AssertionError(f"not found: {old[:70]!r}")
    if t.count(old) != 1:
        raise AssertionError(f"not unique ({t.count(old)}): {old[:70]!r}")
    t = t.replace(old, new, 1)

p.write_text(t, encoding="utf-8")
print("callouts added")
