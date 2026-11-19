from pathlib import Path
main = Path("paper/main.tex")
supp = Path("paper/supplementary.tex")
t = main.read_text(encoding="utf-8")
s = supp.read_text(encoding="utf-8")
a = t.index("\\begin{table}[htbp]", t.index("\\label{tab:worked}") - 800)
b = t.index("\\end{table}", t.index("\\label{tab:worked}")) + len("\\end{table}")
block = t[a:b]
t = t[:a] + t[b:]
t = t.replace("Appendix~\\ref{app:formulas}\n (Table~\\ref{tab:worked}) sets the artifact and the recomputation side by side for every field of the\n row, so a reader can audit the derivation without interrupting the results narrative.",
              "The supplementary material sets the artifact and the recomputation side by side for every field of the row, so a reader can audit the derivation without interrupting the results narrative.")
s = s.replace("\\end{document}", "\\section{Full worked row}\n\n" + block + "\n\\end{document}")
main.write_text(t, encoding="utf-8")
supp.write_text(s, encoding="utf-8")
print("worked table moved")
