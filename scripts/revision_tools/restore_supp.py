"""Restore supplementary.tex body from the last good merged main_full.tex."""
from pathlib import Path

P = Path("paper")
cur = P.joinpath("supplementary.tex").read_text(encoding="utf-8").splitlines()
merged = P.joinpath("main_full.tex").read_text(encoding="utf-8").splitlines()

# Preamble is still intact in the truncated file: everything through \maketitle.
mi = next(i for i, l in enumerate(cur) if l.strip() == r"\maketitle")
preamble = cur[:mi + 1]

# In the merged document the supplement body sits between the divider and the bibliography.
di = next(i for i, l in enumerate(merged) if l.strip() == r"\section*{Supplementary material}")
bi = next(i for i, l in enumerate(merged) if l.startswith(r"\bibliographystyle"))
body = merged[di + 1:bi]

out = preamble + [""] + body + [r"\end{document}", ""]
P.joinpath("supplementary.tex").write_text("\n".join(out), encoding="utf-8")
print(f"restored supplementary.tex: {len(out)} lines (body {len(body)} lines)")
