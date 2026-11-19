from pathlib import Path
main = Path("paper/main.tex")
supp = Path("paper/supplementary.tex")
t = main.read_text(encoding="utf-8")
s = supp.read_text(encoding="utf-8")
a = t.index("\\begin{figure}[htbp]", t.index("\\label{fig:roof}") - 800)
b = t.index("\\end{figure}", t.index("\\label{fig:roof}")) + len("\\end{figure}")
block = t[a:b]
t = t[:a] + t[b:]
t = t.replace("Figure~\\ref{fig:roof} shows a single step's duration estimate.",
              "A single step's duration is estimated by the ceiling rule.")
s = s.replace("\\end{document}", "\\section{Roofline schematic}\n\n" + block + "\n\\end{document}")
main.write_text(t, encoding="utf-8")
supp.write_text(s, encoding="utf-8")
print("moved roofline schematic to supplement")
