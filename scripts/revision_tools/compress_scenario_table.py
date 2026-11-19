from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\begin{tabular}{@{}lrr@{}}", t.index("\\label{tab:scenarios}"))
b = t.index("\\end{tabular}", a) + len("\\end{tabular}")
new = r"""\begin{tabular}{@{}lrr@{}}
    \toprule
    Parameter & light (`single-gpu-poisson') & loaded (`loaded-7b-memory-pressure') \\
    \midrule
    Model parameters & 124\,M & 7\,B \\
    Layers / query heads / KV heads / head dim & 12 / 12 / 12 / 64 & 32 / 32 / 32 / 128 \\
    Hidden dimension & 768 & 4096 \\
    Context window & 2048 tokens & 4096 tokens \\
    Arrival pattern & Poisson, 6 req/min & Poisson, 120 req/min \\
    Prompt length (min/mode/max) & 64 / 512 / 2048 & 128 / 1024 / 2048 \\
    Targets (TTFT, TPOT, E2E) & 1 s, 0.05 s, 15 s & 2 s, 0.1 s, 30 s \\
    \bottomrule
  \end{tabular}"""
t = t[:a] + new + t[b:]
t = t.replace("Both share a device", "Both share the declared device, scheduling and cache settings")
p.write_text(t, encoding="utf-8")
print("scenario table compressed")
