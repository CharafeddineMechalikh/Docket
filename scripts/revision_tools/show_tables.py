import sys
from pathlib import Path

path = Path(sys.argv[1])
L = path.read_text(encoding="utf-8").splitlines()
for name in sys.argv[2:]:
    try:
        i = next(j for j, l in enumerate(L) if l.strip() == f"\\label{{{name}}}")
    except StopIteration:
        print(f"=== {name} NOT FOUND ===")
        continue
    print(f"=== {name} at line {i+1} ===")
    for j in range(max(0, i - 4), min(len(L), i + 24)):
        print(f"{j+1}: {L[j]}")
    print()
