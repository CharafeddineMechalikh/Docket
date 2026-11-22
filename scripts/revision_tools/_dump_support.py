from pathlib import Path

lines = Path("paper/main.tex").read_text(encoding="utf-8").splitlines()
start = next(i for i, l in enumerate(lines) if l.strip() == r"\section{Supporting evidence and sharded accounting}")
end = next(i for i, l in enumerate(lines) if i > start and l.strip() == r"\section{Threats to validity}")
print("section lines", start + 1, end)
for i in range(start, end):
    l = lines[i].strip()
    if l.startswith(("\\paragraph", "\\begin{table}", "\\end{table}", "\\begin{align}", "\\end{align}", "\\caption", "\\label")):
        print(i + 1, l[:110])
