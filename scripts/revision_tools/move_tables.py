from pathlib import Path
import sys

main = Path("paper/main.tex")
supp = Path("paper/supplementary.tex")
t = main.read_text(encoding="utf-8")
s = supp.read_text(encoding="utf-8")

blocks = []
for label in sys.argv[1:]:
    needle = "\\label{" + label + "}"
    if needle not in t:
        print("missing", label)
        continue
    idx = t.index(needle)
    start = t.rfind("\\begin{table}", 0, idx)
    end = t.find("\\end{table}", idx) + len("\\end{table}")
    if start < 0 or end < 0:
        print("no environment", label)
        continue
    blocks.append(t[start:end])
    t = t[:start] + t[end:]
    print("moved", label)

insert = "\n\\section{Detailed sweep tables}\n\n" + "\n\n".join(blocks) + "\n"
s = s.replace("\\end{document}", insert + "\\end{document}")
main.write_text(t, encoding="utf-8")
supp.write_text(s, encoding="utf-8")
