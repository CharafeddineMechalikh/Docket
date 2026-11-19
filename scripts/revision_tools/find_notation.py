import re
from pathlib import Path
t = Path("paper/main.tex").read_text(encoding="utf-8")
for i, line in enumerate(t.splitlines(), 1):
    if re.search(r"\$N\$|\\\(N\\\)|N_\{|N\^|\bN\b|\\frac\{.*N|\bA_j\b|\$A\$|A\,n|A\$", line):
        print(f"{i}: {line.strip()}")
