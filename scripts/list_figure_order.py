import re
from pathlib import Path
t = Path("paper/main.tex").read_text(encoding="utf-8")
for i, m in enumerate(re.finditer(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", t), 1):
    seg = t[m.end():m.end()+1200]
    cap = re.search(r"\\caption\{(.*?)\}", seg, re.S)
    lbl = re.search(r"\\label\{(fig:[^}]+)\}", seg)
    cap_text = re.sub(r"\s+", " ", cap.group(1))[:130] if cap else "-"
    print(f"{i}: {m.group(1)} | {lbl.group(1) if lbl else '-'} | {cap_text}")
