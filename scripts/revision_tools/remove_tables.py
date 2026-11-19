from pathlib import Path
import sys

p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

for label in sys.argv[1:]:
    needle = "\\label{" + label + "}"
    if needle not in t:
        print("missing", label)
        continue
    idx = t.index(needle)
    start = t.rfind("\\begin{table", 0, idx)
    end = t.find("\\end{table}", idx)
    if start < 0 or end < 0:
        print("no environment", label)
        continue
    end += len("\\end{table}")
    # absorb one following blank line
    if t[end:end+2] == "\n\n":
        end += 1
    t = t[:start] + t[end:]
    print("removed", label)

p.write_text(t, encoding="utf-8")
