from pathlib import Path
p = Path("paper/main.tex")
t = p.read_text(encoding="utf-8")
old = """The workload plan draws two things: when the next request arrives and how long its prompt and output
are. Five arrival patterns are supported. \\code{fixed} places one request every
\\code{workload.\\allowbreak{}intervalSeconds} seconds. \\code{poisson} draws exponential inter-arrival times at
\\code{workload.\\allowbreak{}ratePerMinute}. \\code{bursty} releases \\code{workload.\\allowbreak{}burstSize} requests at the same
instant, periodically. \\code{time-varying} follows a piecewise-constant profile declared as a list of
\\code{workload.\\allowbreak{}rateProfilePerMinute} values with a \\code{workload.\\allowbreak{}rateProfileMinutes} length per
entry. \\code{trace} replays arrival instants and lengths from a CSV file
(\\code{workload.\\allowbreak{}traceFile}), optionally scaled in time and truncated after a number of rows.

Lengths come from distributions rather than constants. The engine ships the usual families (constant,
uniform, triangular, normal, log-normal, exponential, gamma, Erlang, Weibull, Pareto, beta, binomial,
geometric, Poisson, Bernoulli and categorical). Bounded families are sampled then clipped to the
declared minimum and maximum, so the reported mean and variance are those of the clipped variable;
the loader does not silently resample a draw outside the range. A prompt of zero
tokens is impossible, so the loader clamps the input distribution at one token; an output of zero is
legal only through the explicit ``generate nothing'' path. Two further options shape the workload: an
input-to-output ratio (\\code{workload.\\allowbreak{}outputToInputRatio}) and a jitter in tokens on the drawn output
length (\\code{workload.\\allowbreak{}outputJitterTokens}). Requests can be cancelled after
\\code{workload.\\allowbreak{}cancellationDelaySeconds}, exercising the cancellation path, and arrivals can stop after
a given instant so a run can drain.
"""
new = """The workload plan draws arrival instants and prompt/output lengths. It supports fixed, Poisson,
bursty and piecewise-constant arrivals, and a trace mode that replays arrival instants and lengths from
a CSV. Lengths come from common bounded and unbounded families; bounded families are sampled then
clipped to the declared range, so reported moments describe the clipped variable. Prompts are clamped to
at least one token, and arrivals may stop early so a run can drain. Cancellation and input-to-output
mapping are available as explicit scenario options.
"""
if old not in t:
    raise SystemExit("workload block not found")
t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("workload compressed")
