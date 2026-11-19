from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
for old, new in (
    ("width=0.8\\linewidth", "width=0.72\\linewidth"),
    ("width=0.7\\linewidth", "width=0.64\\linewidth"),
    ("width=0.65\\linewidth", "width=0.6\\linewidth"),
    ("width=0.62\\linewidth", "width=0.58\\linewidth"),
    ("width=0.60\\linewidth", "width=0.56\\linewidth"),
    ("width=0.48\\linewidth", "width=0.46\\linewidth"),
):
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("resized")
