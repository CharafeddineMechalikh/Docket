import re
from pathlib import Path

t = Path("paper/main.tex").read_text(encoding="utf-8")
labels = re.findall(r"\\label\{((?:tab|fig|sec|alg):[^}]*)\}", t)
refs = re.findall(r"\\(?:ref|eqref)\{([^}]*)\}", t)
dups = sorted({l for l in labels if labels.count(l) > 1})
print("labels", len(labels), "unique", len(set(labels)), "dups", dups)
unref = [l for l in labels if not l.startswith("sec:") and l not in refs]
print("unreferenced table/fig/alg labels:", unref)
missing = sorted({r for r in refs if r not in labels})
print("refs with no label:", missing)
for kind in ("table", "figure"):
    print(kind, t.count("\\begin{%s}" % kind), "envs")
