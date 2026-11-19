from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("Figure~\\ref{fig:sweep-outcomes} collects the outcome mix")
b = t.index("Figure~\\ref{fig:outcomes-split} separates this accounting")
new = """The outcome mix across the sweep shows the two failure modes: overload is absorbed by admission
refusals, whereas a low batch ceiling leaves requests unfinished at the horizon because there is nowhere
to put them. Several configurations are the same experiment under another name because the cache caps
the batch at nineteen sequences. Figure~\\ref{fig:outcomes-split} makes the preemption comparison explicit.

"""
t = t[:a] + new + t[b:]
p.write_text(t, encoding="utf-8")
print("outcomes figure removed")
