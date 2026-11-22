"""Final integrity checks after the event-horizon and Figure 2 polish."""
import re
from pathlib import Path

P = Path(__file__).resolve().parents[2] / "paper"
m = (P / "main.tex").read_text(encoding="utf-8")
b = (P / "references.bib").read_text(encoding="utf-8")
s = (P / "supplementary.tex").read_text(encoding="utf-8")

k = set(x.strip() for mm in re.finditer(r"\\cite(?:\[[^]]*\])*\{([^}]*)\}", m)
        for x in mm.group(1).split(","))
bk = set(re.findall(r"@\w+\s*\{\s*([^,\s]+)", b))
print(f"citations={len(k)} bib={len(bk)} missing={sorted(k-bk)} uncited={sorted(bk-k)}")
print("RQs:", sorted(set(re.findall(r"\\textbf\{RQ(\d)\.?\}", m))))
print("horizon wording:", "running flag false" in m)
print("release tag in main+supp:", "v1.3.0" in m and "v1.3.0" in s)
print("table labels:", re.findall(r"\\label\{(tab:[^}]*)\}", m)[:6])
