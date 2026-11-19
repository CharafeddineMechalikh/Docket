from pathlib import Path

main = Path("paper/main.tex")
supp = Path("paper/supplementary.tex")
t = main.read_text(encoding="utf-8")
s = supp.read_text(encoding="utf-8")

blocks = []
for label in ("alg:prefill", "alg:decode", "alg:pump"):
    needle = "\\label{" + label + "}"
    idx = t.index(needle)
    start = t.rfind("\\begin{algorithm}", 0, idx)
    end = t.find("\\end{algorithm}", idx) + len("\\end{algorithm}")
    blocks.append(t[start:end])
    t = t[:start] + t[end:]

# Replace Algorithm~\ref with plain text after removal.
t = t.replace("Algorithm~\\ref{alg:prefill} is the prefill path.", "The prefill path is as follows.")
t = t.replace("Algorithm~\\ref{alg:decode} is the decode path.", "The decode path is as follows.")
t = t.replace("The pump that implements it (Algorithm~\\ref{alg:pump}) tries, in order:",
              "The pump that implements it tries, in order:")
t = t.replace("The retry bound in Algorithm~\\ref{alg:pump} is a robustness guard",
              "The retry bound in the pump is a robustness guard")

insert = "\n\\section{Detailed scheduling algorithms}\n\n" + "\n\n".join(blocks) + "\n"
s = s.replace("\\end{document}", insert + "\\end{document}")
main.write_text(t, encoding="utf-8")
supp.write_text(s, encoding="utf-8")
print("moved", len(blocks), "algorithms")
