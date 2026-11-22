"""Replace run-in paragraph headings that immediately precede floats with normal lead text.

A \\paragraph heading followed by a floating table can leave the heading orphaned on a different
page. The lead sentence stays with the body text; the table floats to wherever LaTeX prefers.
"""
from pathlib import Path

p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

# Drop headings whose table already has an in-text lead sentence.
for heading in (
    r"\paragraph{Alternative KV traffic rules.}" + "\n",
    r"\paragraph{Analytical verification of the sharding equations.}" + "\n",
    r"\paragraph{Consolidated sensitivity evidence.}" + "\n",
    r"\paragraph{Fidelity-by-placement factorial.}" + "\n",
    r"\paragraph{Kimi liveness regression.}" + "\n",
    r"\paragraph{Declared per-class SLO targets.}" + "\n",
):
    assert t.count(heading) == 1, (heading, t.count(heading))
    t = t.replace(heading, "", 1)

# The evidence-basis table had no lead sentence: add one, then drop its heading.
old = r"\paragraph{Evidence basis and implementation level.}" + "\n" + r"\begin{table}[htbp]"
new = ("Table~\\ref{tab:validation} records the evidence basis and implementation level for every "
       "mechanism claimed.\n" + r"\begin{table}[htbp]")
assert t.count(old) == 1
t = t.replace(old, new, 1)

p.write_text(t, encoding="utf-8")
print("run-in headings before floats replaced with lead text")
