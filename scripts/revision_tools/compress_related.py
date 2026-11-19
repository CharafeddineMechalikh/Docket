from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("\\paragraph{Efficiency techniques.}")
b = t.index("\\begin{table}[htbp]", a)
new = r"""\paragraph{Efficiency techniques and parallelism.} Four families matter here. Kernel tricks such as
FlashAttention reduce attention traffic without changing the arithmetic~\cite{dao2022flashattention};
quantisation shrinks both resident weights and bytes per step~\cite{frantar2023optq,lin2024awq};
scheduling decides which step runs next; and placement decides where it runs. The default keeps the
first two at nominal values and charges weights once per step and the cache once per step. For models
larger than one device, tensor parallelism shards each layer and charges a ring all-reduce, while
pipeline parallelism partitions layers and charges a point-to-point hand-off; both are analytical
layer partitioning, not a concurrent pipeline schedule with bubbles or overlap.

\paragraph{Serving systems.} Orca introduced iteration-level
batching~\cite{yu2022orca}, PagedAttention a block-based KV cache~\cite{kwon2023pagedattention},
Sarathi-Serve interleaved chunked prefills with decodes~\cite{agrawal2024sarathi}, and DistServe and
Splitwise separated the two phases across resources~\cite{zhong2024distserve,patel2024splitwise}. Docket
models continuous batching, a paged cache, chunked prefill and preemption with recompute. Three
semantic differences matter. Prefill priority is a scheduling rule: one prefill chunk or one decode
iteration at a time, prefill first, so chunking cost appears as head-of-line delay rather than being
hidden in an overlapped step. Recompute discards a victim's KV state and rebuilds it on resume, unlike
checkpointing~\cite{zhang2023shepherd}. Intra-node disaggregation uses a configured store-and-forward
fabric, not a measured multi-node hop. AlpaServe explores model
parallelism~\cite{li2023alpaserve}, Shepherd preemptible capacity~\cite{zhang2023shepherd}, Llumnix
migration~\cite{sun2024llumnix}, $\mu$-Serve power-aware scheduling~\cite{qiu2024userve} and Mooncake
KV/compute separation~\cite{qin2025mooncake}; Docket's optional prefix cache is keyed on model, prompt
length and session, not content, and is off in every measured configuration.

\paragraph{Performance modelling and simulators.} The roofline bounds a step by its arithmetic or
memory limit~\cite{williams2009roofline}; its energy analogue bounds energy per operation and per
byte~\cite{choi2013rooflineenergy}. Docket uses the former as a per-step cost primitive and a coarser
piecewise-constant version of the latter for power. PureEdgeSim supplies an extensible cloud/edge
discrete-event substrate~\cite{mechalikh2021pureedgesim}; transparency and reproducibility are
themselves argued to be simulator qualities~\cite{mechalikh2025quality}, and Sargent's
verification/validation vocabulary~\cite{sargent2013vv} organises Section~\ref{sec:threats}. MLPerf
fixes workload and reporting rules for training and inference~\cite{mattson2020mlperftraining,reddi2020mlperfinference}.
Among serving simulators, Vidur profiles operators and learns scheduling
costs~\cite{agrawal2024vidur}, ReaLLM couples kernel profiles with trace-driven
simulation~\cite{peng2025reallm}, LLMServingSim co-simulates scheduling with a cycle-level
backend~\cite{cho2024llmservingsim}, its 2.0 successor adds heterogeneous and disaggregated serving with
power modelling~\cite{cho2026llmservingsim2}, and CloudSimLLM targets energy- and SLO-aware datacenter
serving~\cite{jiang2026cloudsimllm}. Table~\ref{tab:comparison} compares the mechanisms. Against
LLMServingSim~2.0 the difference is abstraction and execution model, not greater fidelity: Docket has no
cycle-level backend or overlapped kernels, but offers explicit per-step arithmetic, separate input
provenance from output evidence status, row-wise trace reconciliation, and an edge-oriented substrate.
That substrate is an architectural capability here, not a demonstrated performance advantage.

"""
t = t[:a] + new + t[b:]
p.write_text(t, encoding="utf-8")
print("related work compressed")
