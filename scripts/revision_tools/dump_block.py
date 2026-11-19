from pathlib import Path
t = Path("paper/main.tex").read_text(encoding="utf-8")
a = t.index("\\begin{tabular}{@{}p{2.65cm}")
b = t.index("\\end{tabular}", a) + len("\\end{tabular}")
print(repr(t[a:b]))
