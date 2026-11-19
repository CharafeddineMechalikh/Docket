from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\subsection{What the evaluation establishes, and what it does not}")
b = t.index("\\section{Threats to validity}", a)
t = t[:a] + t[b:]
p.write_text(t, encoding="utf-8")
print("removed evaluation summary subsection")
