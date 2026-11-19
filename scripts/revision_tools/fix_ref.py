from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
t = t.replace("This table records implementational support only; validation evidence\n            is separated in Table~\\ref{tab:impllevels}. Rows are ordered by year of publication.",
              "This table records implementational support only; the supplementary\n            material gives the implementation level and evidence for each mechanism. Rows are ordered by\n            year of publication.")
p.write_text(t, encoding="utf-8")
print("done")
