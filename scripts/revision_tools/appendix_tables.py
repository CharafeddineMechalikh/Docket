from pathlib import Path
import re

L = Path("paper/supplementary.tex").read_text(encoding="utf-8").splitlines()
for i, line in enumerate(L):
    if "\\caption" in line or "\\label{tab:" in line:
        cap = " ".join(x.strip() for x in L[i:i + 2])
        cap = re.sub(r"\\label\{[^}]*\}", "", cap)
        print(f"L{i+1:4d} {cap[:140]}")
