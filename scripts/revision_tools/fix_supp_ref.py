from pathlib import Path
p = Path("paper/supplementary.tex")
t = p.read_text(encoding="utf-8")
t = t.replace("Figure~\\ref{fig:calibration-parity} plots the fitted version.",
              "the calibration figure in the main manuscript plots the fitted version.")
p.write_text(t, encoding="utf-8")
print("fixed")
