"""Inventory appendix sections/tables/figures with PDF pages and main-text reference counts."""
import re, subprocess
from pathlib import Path

P = Path("paper")
m = (P / "main.tex").read_text(encoding="utf-8")
s = (P / "supplementary.tex").read_text(encoding="utf-8")

print("=== APPENDIX SECTIONS + THEIR TABLES/FIGURES ===")
lines = s.splitlines()
secs = [(i, l) for i, l in enumerate(lines) if l.startswith(r"\section") or l.startswith(r"\subsection")]
for k, (i, l) in enumerate(secs):
    end = secs[k+1][0] if k+1 < len(secs) else len(lines)
    block = "\n".join(lines[i:end])
    caps = re.findall(r"\\caption\{(.{0,110})", block, re.S)
    caps = [re.sub(r"\s+", " ", c) for c in caps]
    labels = re.findall(r"\\label\{([^}]*)\}", block)
    print(f"\nL{i+1:4d} {l.strip()}")
    for c in caps:
        print(f"       cap: {c[:100]}")
    if labels:
        print(f"       labels: {', '.join(labels)}")

print("\n=== MAIN-TEXT REF COUNTS INTO THESE LABELS ===")
all_labels = re.findall(r"\\label\{([^}]*)\}", s)
for lab in all_labels:
    n = len(re.findall(r"\\ref\{" + re.escape(lab) + r"\}", m))
    if n:
        print(f"  {lab}: {n} main ref(s)")
