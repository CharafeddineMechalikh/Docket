"""Remove a labelled table environment from a .tex file, replacing it with a note."""
import sys
from pathlib import Path

path = Path(sys.argv[1])
label = sys.argv[2]
note = sys.argv[3]
lines = path.read_text(encoding="utf-8").splitlines()
li = next(i for i, l in enumerate(lines) if l.strip() == f"\\label{{{label}}}")
start = max(i for i in range(li) if lines[i].strip() == r"\begin{table}[htbp]")
end = next(i for i in range(li, len(lines)) if lines[i].strip() == r"\end{table}")
lines[start:end + 1] = ["", note, ""]
path.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"removed table {label} from {path.name}")
