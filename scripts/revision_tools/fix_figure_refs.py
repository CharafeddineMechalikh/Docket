from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
for old, new in (
    ("fig:life", "fig:memory"),
    ("fig:roof-fitted", "fig:calibration-parity"),
    ("fig:sweep-rate", "fig:cache-occupancy"),
    ("fig:sweep-batch", "fig:cache-occupancy"),
):
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("refs fixed")
