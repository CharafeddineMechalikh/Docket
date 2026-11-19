from pathlib import Path
p = Path("paper/supplementary.tex")
s = p.read_text(encoding="utf-8")
block = r"""
\section{Supplementary inventory and release contents}

This supplement is part of the immutable release. The following artifacts are included in the release and
are cited from the corresponding main-text sections:

\begin{itemize}
  \item Complete configuration-key dictionary and defaults (\code{README.md}, \code{docs/}).
  \item Class dependency graph and behaviour-carrying class inventory (Section~1 of this supplement).
  \item Full 55-field request and 71-column summary artifact dictionaries (Section~2 and \code{docs/reproducing.md}).
  \item All fourteen policy examples with their scenarios and committed results (\code{examples/01-* to 14-*}).
  \item Detailed Java class-loading procedure (\code{docs/contributing.md} and example policy sources).
  \item Full reproduction commands (Section~3 of this supplement).
  \item Raw trace reconciliation output (\code{examples/real-traces/verify\_replays.py} and committed manifests).
  \item Detailed benchmark capture procedure (\code{examples/calibration/README.md} and the Kaggle scripts).
  \item Complete sweep tables (Section~5 of this supplement and \code{results/review\_experiments/}).
  \item Full worked preemption example (\code{results/fidelity\_ablation/PAPER\_EDITS.md} and request artifacts).
  \item Sharding probe and implementation results (\code{scripts/ParallelismProbe.java} and \code{E13\_parallelism.csv}).
\end{itemize}

The immutable release is tag \code{v1.1.0}, commit
\code{75a3d6dd6e16f6f4a068fbd24402739b2ab3598d}. Every table and figure in the main manuscript and this
supplement can be regenerated from that commit with the commands in Section~3 and the scripts named in
\code{results/review/Q1\_REVISION\_REPORT.md}.

"""
s = s.replace("\\end{document}", block + "\\end{document}")
p.write_text(s, encoding="utf-8")
print("inventory appended")
