"""Build the single self-contained PDF from paper/main.tex (no separate appendix).

The appendix material was consolidated into the main text; the build compiles main.tex directly.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"

for _ in range(2):
    for cmd in (["pdflatex", "-interaction=nonstopmode", "main.tex"],
                ["bibtex", "main"],
                ["pdflatex", "-interaction=nonstopmode", "main.tex"]):
        subprocess.run(cmd, cwd=PAPER, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)

log = (PAPER / "main.log").read_text(encoding="utf-8", errors="replace")
for bad in ("! ", "There were undefined references", "Citation"):
    if bad in log:
        print(f"WARNING log contains {bad!r}")
for line in log.splitlines():
    if line.startswith("Output written on"):
        print(line)
        break
