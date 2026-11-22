"""Promote selected appendix tables into the main text, keep sharded equations, drop the appendix.

Evidence-based decisions:
  PROMOTE (unique evidence already cited textually by the main text):
    tab:prefill-traffic, tab:sweeps, tab:params, tab:validation, tab:ex14,
    tab:parallel-check, tab:liveness, SLO targets table, sharded equations.
  REMOVE (documentation, duplicates, repo-available schemas):
    complete scenario, class diagram/inventory, artifact dictionary, reproduction recipe,
    scheduling algorithm, roofline schematic, inventory, full simulator comparison,
    full worked row, comparison dimensions, notation table, smoke test, full trace stats,
    calibration capture detail.
"""
import re
from pathlib import Path

P = Path("paper")
mpath, spath = P / "main.tex", P / "supplementary.tex"
m = mpath.read_text(encoding="utf-8")
s = spath.read_text(encoding="utf-8")


def block_by_label(text, label, kind="table"):
    lines = text.splitlines()
    i = next(k for k, l in enumerate(lines) if l.strip() == f"\\label{{{label}}}")
    start = max(k for k in range(i) if lines[k].strip() == f"\\begin{{{kind}}}[htbp]" or
                (kind == "table" and lines[k].strip() == r"\begin{table}[htbp]"))
    end = next(k for k in range(i, min(i + 80, len(lines)))
               if lines[k].strip() == f"\\end{{{kind}}}")
    return "\n".join(lines[start:end + 1])


promote = [
    ("Alternative KV traffic rules", "tab:prefill-traffic"),
    ("Consolidated sensitivity evidence", "tab:sweeps"),
    ("Configuration parameters and experimental ranges", "tab:params"),
    ("Evidence basis and implementation level", "tab:validation"),
    ("Fidelity-by-placement factorial", "tab:ex14"),
    ("Analytical verification of the sharding equations", "tab:parallel-check"),
    ("Kimi liveness regression", "tab:liveness"),
]
parts = []
for title, lab in promote:
    parts.append(f"\\paragraph{{{title}.}}\n" + block_by_label(s, lab))

# SLO targets: unlabeled table, extract by its caption line.
lines = s.splitlines()
ci = next(k for k, l in enumerate(lines) if "Declared per-class objectives" in l)
st = max(k for k in range(ci) if lines[k].strip() == r"\begin{table}[htbp]")
en = next(k for k in range(ci, ci + 40) if lines[k].strip() == r"\end{table}")
parts.append("\\paragraph{Declared per-class SLO targets.}\n" + "\n".join(lines[st:en + 1]))

# Sharded equations: keep the align block from the mathematical reference.
mi = next(k for k, l in enumerate(lines) if l.strip() == r"\section{Mathematical reference}")
al = next(k for k in range(mi, len(lines)) if lines[k].strip() == r"\begin{align}")
ae = next(k for k in range(al, len(lines)) if lines[k].strip() == r"\end{align}")
eqs = "\n".join(lines[al:ae + 1])
parts.append("\\paragraph{Sharded equations and accounting.}\n" +
             "The sharded expressions generalise Equations~\\eqref{eq:fpre}--\\eqref{eq:bdec}; " +
             "all byte quantities are per device, communication is charged per participating device, " +
             "and there are no pipeline bubbles, stage-level timings or overlap.\n" + eqs)

newsec = ("\\section{Supporting evidence and sharded accounting}\n"
          "These tables and equations carry the unique numerical evidence and derivations behind "
          "results reported above; full raw outputs and schemas are in the immutable release.\n\n"
          + "\n\n".join(parts) + "\n")

anchor = r"\section{Threats to validity}"
assert anchor in m
m = m.replace(anchor, newsec + "\n" + anchor, 1)

# Fix the three Appendix~A references in main (appendix is removed).
m = m.replace("Appendix~\\ref{app:formulas}", "the supporting-evidence section")
m = m.replace("defined in Appendix~\\ref{app:formulas}", "defined below")

# Drop main Appendix A and the \appendix command; keep bibliography.
i = m.find(r"\appendix")
assert i >= 0
bib = m.find(r"\bibliographystyle", i)
m = m[:i] + m[bib:]

# Reword textual pointers that no longer have an appendix to point to.
m = m.replace("(full per-repetition values are in the appendix)", "(full per-repetition values are in the release)")
m = m.replace("is in the appendix; Table~\\ref{tab:robust}", "is summarised above; Table~\\ref{tab:robust}")
m = m.replace("The full before/after liveness matrix is in the appendix;", "The full before/after liveness matrix appears below;")
m = m.replace("(full statistics, dataset licences and conversions are in the appendix)", "(dataset licences and conversions are in the release)")
m = m.replace("are in the supplementary material and", "are in the immutable release and")
m = m.replace("The prefill chunk sweep in the supplementary material", "The prefill chunk sweep")

mpath.write_text(m, encoding="utf-8")
print("promoted tables and sharded equations; removed appendix from main.tex")
