"""Inventory tables, figures, sections and page mapping for the reduction plan."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "paper"


def captions(path):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    print(f"\n===== {path.name} =====")
    for i, line in enumerate(lines):
        if r"\caption" in line:
            cap = " ".join(l.strip() for l in lines[i:i + 3])
            cap = re.sub(r"\\label\{[^}]*\}", "", cap)
            cap = re.sub(r"\\(cite|ref)\{[^}]*\}", "[cite/ref]", cap)
            print(f"L{i+1:4d} caption: {cap[:150]}")
        elif r"\label{tab:" in line or r"\label{fig:" in line:
            print(f"       {line.strip()[:80]}")


for name in ("main.tex", "supplementary.tex"):
    captions(P / name)

# page mapping of current merged PDF
subprocess.run(["pdftotext", "-layout", str(P / "main.pdf"), "/tmp/cur.txt"],
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
text = Path("/tmp/cur.txt").read_text(encoding="utf-8", errors="replace")
pages = text.split("\f")
print(f"\n===== current PDF: {len(pages)-1} pages =====")
keys = ["\caption", "Table ", "Figure ", "Abstract", "References"]
for n, page in enumerate(pages[:60], 1):
    first = next((l.strip() for l in page.splitlines() if l.strip()), "")
    print(f"p{n:2d}: {first[:90]}")
