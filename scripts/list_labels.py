import re
from pathlib import Path
t = Path("paper/main.tex").read_text(encoding="utf-8")
for kind in ("tab", "fig", "eq"):
    labels = re.findall(r"\\label\{(" + kind + r":[^}]+)\}", t)
    print(kind.upper(), len(labels))
    for i, label in enumerate(labels, 1):
        print(f"{i}: {label}")
