"""Scientific regression check for the compression pass.

Compares the pre-compression manuscript (paper/main_before_compression.tex) with the revised one.
Reports lost research questions, equations, citations and principal quantitative findings.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
old = (PAPER / "main_before_compression.tex").read_text(encoding="utf-8")
new = (PAPER / "main.tex").read_text(encoding="utf-8")
old_supp = (PAPER / "supplementary_before_compression.tex").read_text(encoding="utf-8")
new_supp = (PAPER / "supplementary.tex").read_text(encoding="utf-8")


def cites(t):
    return set(k.strip() for m in re.finditer(r"\\cite(?:\[[^]]*\])*\{([^}]*)\}", t)
               for k in m.group(1).split(","))


def equations(t):
    out = []
    for m in re.finditer(r"\\begin\{(equation\*?|align\*?)\}(.*?)\\end\{\1\}", t, re.S):
        body = re.sub(r"\\label\{[^}]*\}", "", m.group(2))
        out.append(re.sub(r"\s+", " ", body).strip())
    return out


def rqs(t):
    return set(re.findall(r"\\textbf\{RQ(\d)\.?\}", t))


def labels(t):
    return set(re.findall(r"\\label\{([^}]*)\}", t))


print("=== Structural regression ===")
a, b = rqs(old), rqs(new)
print(f"RQs: old={sorted(a)} new={sorted(b)} lost={sorted(a-b)}")

a, b = cites(old), cites(new)
print(f"Citations: old={len(a)} new={len(b)} lost={sorted(a-b)} added={sorted(b-a)}")

a, b = equations(old), equations(new)
print(f"Equation blocks: old={len(a)} new={len(b)} identical={a == b}")
if a != b:
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            print(f"  DIFF {i}: {x[:90]!r} -> {y[:90]!r}")

a, b = labels(old), labels(new)
print(f"Main labels: old={len(a)} new={len(b)} lost={sorted(a-b)}")
print(f"Supplement labels moved in: new_only={sorted(labels(new_supp)-labels(old_supp))}")

print("\n=== Principal quantitative findings (must remain in main) ===")
must = [
    "70.1", "13.15", "1.1 percent", "12.4 percent", "26.1", "14.4", "37.9",
    "2,000", "131,072", "4,096", "19,984", "286", "179 unit", "20", "+7.95",
    "6.05", "1,635", "0.8175", "5.282584", "10.644291", "0.042453",
    "84 ms", "271", "0.9986", "0.084", "107", "6,887", "173.3", "213.5",
    "0.067/0.100", "33.384", "7.9147", "8.6811", "10.096",
]
for token in must:
    print(f"  {'OK ' if token in new else 'MISSING'} {token}")

print("\n=== Transferred content present in supplement ===")
for token in ["Notation used in the main paper", "Command-line and runtime detail",
              "Artifact files and reproduction map", "Mathematical reference",
              "Assumed SLO targets", "Calibration capture detail", "retry bound"]:
    print(f"  {'OK ' if token in new_supp else 'MISSING'} {token}")

print("\n=== Provenance/claim discipline ===")
for token in ["not validated", "not a physically realizable", "strong-reuse",
              "parameter-pass proxy", "fixed-arrival", "allocated active energy",
              "trace reconciliation", "calibrated simulation", "synthetic mechanism"]:
    print(f"  {'OK ' if token in new or token in new_supp else 'MISSING'} {token}")
