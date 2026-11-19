from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
a = t.index("Two assumptions in the roofline are choices")
b = t.index("\\subsection{Finite-horizon response", a)
new = r"""Two assumptions in the roofline are choices rather than measurements: the cache is charged as a full read
per decode step, and the launch overhead is one constant per device. The first is now a scenario knob
(\code{cost.kvReadFraction}) rather than a caveat. Because the earlier three-repetition sweep was too
small to establish a response shape, all sensitivity arms were rerun with 20 independent seeds; the raw
artifacts and the full per-arm table are in the supplementary material and
\code{E16\_sensitivity\_20seeds.csv}. On the loaded scenario, mean completions fall from
$40.7\pm2.6$ at $\alpha=0.25$ to $35.9\pm4.2$, $34.5\pm3.4$ and $31.9\pm3.3$ at the full read. Only the
$\alpha=0.25$ interval is separated from the full-read interval; the two middle intervals overlap both,
so the earlier three-run reading of a sharp preemption cascade at $\alpha=0.5$ is not statistically
established. The defensible conclusion is that the cache-read assumption changes the absolute level,
not that the response is non-monotone.

The device coefficients show clearer effects. Achieved throughput from 60 to 140 TFLOP/s raises
completions from $24.1\pm4.6$ to $34.5\pm3.6$, and bandwidth from 420 to 980 GB/s raises them from
$18.0\pm3.9$ to $41.4\pm2.7$; both intervals are separated. Launch overhead from 0.25 to 1.0 ms changes
completions from $33.6\pm2.4$ to $32.5\pm1.9$, whose intervals overlap. Output-length prediction arms
(oracle, constant and biased factors 0.5 and 1.5) all lie between 31.5 and 32.2 completions with
overlapping intervals. These are mechanism characterisations on one synthetic device, not calibration
of any card; the confidence intervals are the reason the claims are limited to effect magnitude.

"""
t = t[:a] + new + t[b:]
p.write_text(t, encoding="utf-8")
print("sensitivity rewritten")
