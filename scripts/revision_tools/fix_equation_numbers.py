from pathlib import Path

p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

a = r"""\begin{align}
  \kv &= 2\,L\,h_{\text{kv}}"""
b = r"""\begin{align*}
  \kv &= 2\,L\,h_{\text{kv}}"""
assert t.count(a) == 1, t.count(a)
t = t.replace(a, b, 1)

c = r"""  \text{utilisation}_j &= \min(1, A_j/H).
\end{align}"""
d = r"""  \text{utilisation}_j &= \min(1, A_j/H).
\end{align*}"""
assert t.count(c) == 1, t.count(c)
t = t.replace(c, d, 1)

# Drop alias labels that pointed at the removed appendix rows.
for alias in (
    "  \\label{tab:comparison-evidence}\n",
    "  \\label{tab:impllevels}\n",
    "  \\label{tab:rate}\\label{tab:batch}\\label{tab:chunk}\\label{tab:block}\\label{tab:nopreempt}\n",
):
    if alias in t:
        t = t.replace(alias, "", 1)

p.write_text(t, encoding="utf-8")
print("sharded block unnumbered; alias labels removed")
