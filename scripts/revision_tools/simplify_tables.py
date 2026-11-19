from pathlib import Path
main = Path("paper/main.tex")
supp = Path("paper/supplementary.tex")
t = main.read_text(encoding="utf-8")
s = supp.read_text(encoding="utf-8")

old_cap = """           ``Prov'' a provenance label on every output, ``Spec'' speculative decoding, ``Pref'' cross-request
           prefix reuse, ``Quant'' quantised-kernel arithmetic, ``Fid'' a fidelity-budgeting policy, and
           ``Qual'' post-hoc quality scoring. A check in the last five columns marks a mechanism \\sys{}
           implements: the three execution extensions, tensor/pipeline sharding and the fidelity
           policy are opt-in and off by default, and the quality columns are evaluation views that
           change no decision. This table records implementational support only; the supplementary
           material gives the implementation level and evidence for each mechanism. Rows are ordered by
           year of publication.}"""
new_cap = """           ``Prov'' a provenance label on every output. Optional extensions (speculative decoding,
           prefix reuse, quantised kernels, fidelity and quality views, and sharding) are documented in
           the supplementary comparison matrix; all are opt-in and off in the measured configurations.
           This table records implementational support only; the supplementary material gives the
           implementation level and evidence for each mechanism. Rows are ordered by year of publication.}"""
if old_cap not in t:
    raise SystemExit("comparison caption not found")
t = t.replace(old_cap, new_cap)

a = t.index("\\begin{tabular}{@{}p{2.65cm}")
b = t.index("\\end{tabular}", a) + len("\\end{tabular}")
new_rows = r"""\begin{tabular}{@{}p{2.65cm}p{1.72cm}p{1.0cm}*{8}{c}@{}}
    \toprule
    Simulator & Engine & Timing & Bat & KV & Chunk & Pwr & Dis & Het & Edge & Prov \\
    \midrule
    Vidur~\cite{agrawal2024vidur}          & custom     & profiled + learned & \checkmark & \checkmark & \checkmark & -- & -- & -- & -- & -- \\
    ReaLLM~\cite{peng2025reallm}           & custom     & trace-driven       & \checkmark & n/s        & n/s        & -- & -- & -- & -- & -- \\
    LLMServingSim~\cite{cho2024llmservingsim} & custom & cycle-level        & \checkmark & \checkmark & n/s        & -- & -- & -- & -- & -- \\
    LLMServingSim 2.0~\cite{cho2026llmservingsim2} & ASTRA-sim & cycle-level       & \checkmark & \checkmark & \checkmark & \checkmark & \checkmark & \checkmark & -- & -- \\
    CloudSimLLM~\cite{jiang2026cloudsimllm} & CloudSim & n/s                & n/s        & n/s        & n/s        & \checkmark & n/s & n/s & -- & n/s \\
    \sys{} (this paper)                    & PureEdgeSim & roofline           & \checkmark & \checkmark & \checkmark & \checkmark & \checkmark & \checkmark & \checkmark & \checkmark \\
    \bottomrule
  \end{tabular}"""
t = t[:a] + new_rows + t[b:]

full = r"""
\section{Full simulator comparison matrix}

\begin{table}[htbp]
  \centering
  \footnotesize
  \caption{Extended comparison including optional extensions. Sharding is analytical in Docket.}
  \label{tab:comparison-full}
  \begin{tabular}{@{}lccccc@{}}
    \toprule
    Simulator & Speculative & Prefix reuse & Quantised & Fidelity/quality & Sharding \\
    \midrule
    Vidur & n/s & n/s & n/s & n/s & documented \\
    ReaLLM & n/s & n/s & n/s & n/s & n/s \\
    LLMServingSim & n/s & n/s & n/s & n/s & documented \\
    LLMServingSim 2.0 & n/s & n/s & n/s & n/s & documented \\
    CloudSimLLM & n/s & n/s & n/s & n/s & n/s \\
    Docket & implemented & implemented & implemented & implemented & analytical \\
    \bottomrule
  \end{tabular}
\end{table}
"""
s = s.replace("\\end{document}", full + "\\end{document}")
main.write_text(t, encoding="utf-8")
supp.write_text(s, encoding="utf-8")
print("tables simplified")
