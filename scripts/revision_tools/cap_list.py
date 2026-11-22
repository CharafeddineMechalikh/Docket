import re, sys
from pathlib import Path
t = Path(sys.argv[1]).read_text(encoding="utf-8")
for m in re.finditer(r"\\caption\{(.{0,110})", t, re.S):
    c = re.sub(r"\s+", " ", m.group(1))
    print(c[:100])
