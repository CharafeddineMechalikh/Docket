from pathlib import Path
files = [
    "README.md", "docs/contributing.md", "docs/reproducing.md",
    "results/fidelity_ablation/PAPER_EDITS.md",
    "results/review/FINAL_Q1_REVIEW_RESPONSE.md",
    "results/review/FINAL_REVISION_MANDATE_REPORT.md",
    "results/review/FINAL_TARGETED_REVISION_REPORT.md",
    "results/review/Q1_REVISION_REPORT.md",
    "results/review/REVIEW_LEDGER.md",
    "results/review/FINAL_SUBMISSION_CHECKLIST.md",
    "paper/main.tex", "paper/supplementary.tex",
]
for name in files:
    p = Path(name)
    if not p.exists():
        continue
    t = p.read_text(encoding="utf-8")
    t = t.replace("283", "286").replace("176 unit", "179 unit")
    p.write_text(t, encoding="utf-8")
print("updated test counts")
