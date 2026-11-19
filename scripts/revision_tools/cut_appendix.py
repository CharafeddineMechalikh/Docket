from pathlib import Path

p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\section{Implementation structure}")
b = t.index("\\section{Notation and formula summary}")
t = t[:a] + t[b:]
a = t.index("\\section{Artifact dictionary}")
b = t.index("\\bibliographystyle")
t = t[:a] + t[b:]
p.write_text(t, encoding="utf-8")
print("cut ok")
