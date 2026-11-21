"""Build a single self-contained PDF: main manuscript + supplementary material.

Produces paper/main_full.tex by concatenating the two existing LaTeX sources into one
document (continuous section/figure/table numbering and a single bibliography), then
compiles it to paper/main.pdf. The original sources stay intact for auditability.
"""
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"

main = PAPER.joinpath("main.tex").read_text(encoding="utf-8").splitlines()
supp = PAPER.joinpath("supplementary.tex").read_text(encoding="utf-8").splitlines()


def find(lines, needle):
    for i, line in enumerate(lines):
        if line.strip() == needle:
            return i
    raise ValueError(f"not found: {needle}")


mi_doc = find(main, r"\begin{document}")
mi_bib = next(i for i, l in enumerate(main) if l.startswith(r"\bibliographystyle"))
si_doc = find(supp, r"\begin{document}")
si_maketitle = find(supp, r"\maketitle")
si_end = find(supp, r"\end{document}")
assert si_doc < si_maketitle < si_end

preamble = "\n".join(main[:mi_doc])
main_body = "\n".join(main[mi_doc:mi_bib])

# Drop the supplement's own title block; its body starts after \maketitle.
supp_body = "\n".join(supp[si_maketitle + 1:si_end])
# One duplicate label existed between the two documents; rename it in the supplement copy.
supp_body = supp_body.replace(r"\label{alg:pump}", r"\label{sup:alg:pump}")

divider = "\n".join(["", r"\clearpage", r"\section*{Supplementary material}", ""])
tail = "\n".join([r"\bibliographystyle{unsrtnat}", r"\bibliography{references}",
                  r"\end{document}", ""])

merged = "\n".join([preamble, main_body, divider, supp_body, tail])
(PAPER / "main_full.tex").write_text(merged, encoding="utf-8")
print(f"wrote paper/main_full.tex ({len(merged.splitlines())} lines)")

# Compile in the paper/ directory so figures and the .bib resolve.
for _ in range(2):
    for cmd in (["pdflatex", "-interaction=nonstopmode", "main_full.tex"],
                ["bibtex", "main_full"],
                ["pdflatex", "-interaction=nonstopmode", "main_full.tex"]):
        subprocess.run(cmd, cwd=PAPER, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)

built = PAPER / "main_full.pdf"
if not built.exists():
    raise SystemExit("compile failed: paper/main_full.pdf not produced")

log = (PAPER / "main_full.log").read_text(encoding="utf-8", errors="replace")
for bad in ("! ", "There were undefined references", "Citation"):
    if bad in log:
        print(f"WARNING log contains {bad!r}")

total_pages = 0
for line in log.splitlines():
    if line.startswith("Output written on"):
        total_pages = int(line.split("(")[1].split()[0])
print(f"compiled {built.name}: {total_pages} pages")

shutil.copyfile(built, PAPER / "main.pdf")
built.unlink()  # keep a single deliverable PDF in paper/
print("copied main_full.pdf -> main.pdf (single self-contained PDF)")
