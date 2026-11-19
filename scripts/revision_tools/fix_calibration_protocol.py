from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")

# Table statuses: CPU depth-63 is a fit observation; depth-575 is an out-of-domain diagnostic.
t = t.replace("Batch-1 decode, context 63 & 0.09795 s & 0.09794 s & $0.0\\%$ & in-domain \\\\",
              "Batch-1 decode, context 63 & 0.09795 s & 0.09794 s & $0.0\\%$ & fit \\\\")
t = t.replace("Batch-1 decode, context 575 & 0.1126 s & 0.09857 s & $-12.4\\%$ & out-of-domain \\\\",
              "Batch-1 decode, context 575 & 0.1126 s & 0.09857 s & $-12.4\\%$ & out-of-domain diagnostic \\\\")
# T4 prefills are fitting observations, not held-out.
t = t.replace("Prefill 256 tokens & 0.0359 s & 0.0323 s & $-10.0\\%$ & held-out \\\\",
              "Prefill 256 tokens & 0.0359 s & 0.0323 s & $-10.0\\%$ & fit \\\\")
t = t.replace("Prefill 512 tokens & 0.0518 s & 0.0653 s & $+26.1\\%$ & out-of-domain \\\\",
              "Prefill 512 tokens & 0.0518 s & 0.0653 s & $+26.1\\%$ & fit \\\\")
t = t.replace("Prefill 1,024 tokens & 0.1435 s & 0.1335 s & $-6.9\\%$ & held-out \\\\",
              "Prefill 1,024 tokens & 0.1435 s & 0.1335 s & $-6.9\\%$ & fit \\\\")
t = t.replace("Batch-1 decode, depth 512 & 0.0303 s & 0.0298 s & $-1.6\\%$ & held-out \\\\",
              "Batch-1 decode, depth 512 & 0.0303 s & 0.0298 s & $-1.6\\%$ & in-domain held-out \\\\")
t = t.replace("Batch-1 decode, depth 2,048 & 0.0330 s & 0.0304 s & $-8.0\\%$ & out-of-domain \\\\",
              "Batch-1 decode, depth 2,048 & 0.0330 s & 0.0304 s & $-8.0\\%$ & out-of-domain diagnostic \\\\")

old = """The GPU capture uses the same protocol with one difference: the prefill coefficient is the total
arithmetic over the 256, 512 and 1,024-token points, and the decode coefficient comes from depth zero,
leaving depths 512 and 2,048 as out-of-range observations. Neither capture has enough configurations to
fit a context-dependent curve or to report a confidence interval on a coefficient; both report the
mean and spread of the underlying repetitions in the committed captures. Residual magnitude is
therefore reported point by point in Table~\\ref{tab:calibration} rather
than collapsed into a single accuracy figure."""
new = """The fitting procedures are identical on CPU and T4 and are defined by
\\code{examples/calibration/fit.py} and \\code{gpu\\_benchmark.py}. For both devices the compute coefficient
is total prefill FLOPs divided by total prefill seconds over the 256, 512 and 1,024-token points, and the
bandwidth coefficient is decode bytes per token at depth zero divided by seconds per token. Thus the
three prefill points and the depth-zero decode point are \\emph{fitting observations}. The CPU depth-575
decode and the T4 depth-2,048 decode are out-of-domain diagnostics; the T4 depth-512 decode is the only
in-domain held-out observation. Neither capture has enough configurations to fit a context-dependent
curve or to report a coefficient confidence interval. Residuals are therefore reported point by point
in Table~\\ref{tab:calibration}, with status, rather than collapsed into one accuracy figure."""
if old not in t:
    raise SystemExit("gpu protocol paragraph not found")
t = t.replace(old, new)

old = """The first four rows of Table~\\ref{tab:calibration} are inside the fitted regime and agree to within
2.5 percent; it is not a curve fit and was not tuned to these points after the fact. The last row is
outside it and misses by 12.4 percent, which Figure~\\ref{fig:calibration-parity} shows as two bars
parting where the other four do not. llama.cpp's attention kernel on this CPU slows with context far
more than the model's bandwidth term predicts, because it charges the strided key-value read at the same
effective bandwidth as the sequential weight read, which the backend does not achieve. The model
therefore warns on every estimate whose cache read is charged at the weight bandwidth, and the scenario
keeps to batch one and short contexts. Reporting the miss is the point: a calibration that published
only the three prefill rows would look better and be less useful.

The five CPU points can be summarised without collapsing the domain distinction. Over all five the mean
absolute percentage error is 3.3 percent, the median 1.0 percent, the maximum 12.4 percent and the mean
signed bias $-2.3$ percent; restricted to the four fitting-and-in-domain points the mean absolute error
is 1.1 percent with a 2.5 percent maximum. The first three prefill rows are the observations the two
coefficients were fitted to, the depth-63 decode row is an in-domain check at the fit condition, and
the depth-575 row is out of domain. A fitting observation is not an independent validation point, and
the table names each one accordingly."""
new = """The four CPU fitting observations agree to within 2.5 percent. The single out-of-domain diagnostic at
context 575 misses by 12.4 percent, which Figure~\\ref{fig:calibration-parity} shows as two bars parting
where the fit rows do not. llama.cpp's attention kernel on this CPU slows with context far more than the
model's bandwidth term predicts, because it charges the strided key-value read at the same effective
bandwidth as the sequential weight read, which the backend does not achieve. The model therefore warns
on every estimate whose cache read is charged at the weight bandwidth, and the scenario keeps to batch
one and short contexts. There is no independent CPU held-out point in this capture: the only non-fitting
row is an out-of-domain diagnostic. Its error is reported rather than treated as validation.

Error statistics respect that distinction. Over the four fitting observations the mean absolute
percentage error is 1.1 percent with a 2.5 percent maximum; the out-of-domain diagnostic contributes a
12.4 percent error. A fitting observation is not an independent validation point, and the table names
each one accordingly."""
if old not in t:
    raise SystemExit("CPU prose not found")
t = t.replace(old, new)

# T4 prose: replace the paragraph that called prefill points held-out/kernel-regime.
old = """The six GPU points split the same way. Decode depth zero is the fitting observation for the decode
coefficient; depths 512 and 2,048 are independent decode points, the second outside the context range
of the fit. The prefill points are in a kernel regime the two coefficients were not shaped for, and the
512-token point is the out-of-domain residual. Across all six points the mean absolute percentage error
is 8.8 percent, the median 7.5 percent, the maximum 26.1 percent and the bias $-0.1$ percent; dropping
the single kernel-regime outlier leaves 5.3 percent mean absolute error and a 10.0 percent maximum.
These are descriptive statistics over six observations, not a confidence interval on the model. The
useful result is structured rather than aggregate: decode holds within 8 percent of the measurement
even out of range, prefill does not, and one coefficient cannot describe both."""
new = """The six T4 points split by the same rule. All three prefill points and the depth-zero decode point are
fitting observations; depth 512 is the single in-domain held-out observation and depth 2,048 is an
out-of-domain diagnostic. The 512-token prefill is therefore a \\emph{fitting} residual of 26.1 percent,
not an independent validation: a single coefficient was fitted to all three prefill points and still
cannot represent the kernel transition at 512 tokens. The genuinely held-out depth-512 decode is within
1.6 percent, and the out-of-domain depth-2,048 decode misses by 8.0 percent. Reporting the 26.1 percent
fitting residual is essential; calling it a held-out error would overstate the evidence. These are
descriptive errors over named points, not confidence intervals on the model."""
if old not in t:
    raise SystemExit("T4 prose not found")
t = t.replace(old, new)

p.write_text(t, encoding="utf-8")
print("calibration protocol fixed")
