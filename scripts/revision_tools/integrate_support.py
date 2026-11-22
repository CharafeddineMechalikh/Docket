"""Integrate the promoted appendix tables into their topical main-text sections.

Removes the catch-all "Supporting evidence and sharded accounting" section and moves each
table/equation block next to the main-text passage that relies on it. No numbers change.
"""
from pathlib import Path

p = Path("paper/main.tex")
lines = p.read_text(encoding="utf-8").splitlines()

SEC_START = next(i for i, l in enumerate(lines) if l.strip() == r"\section{Supporting evidence and sharded accounting}")
SEC_END = next(i for i, l in enumerate(lines) if i > SEC_START and l.strip() == r"\section{Threats to validity}")

# 1-indexed inclusive block ranges measured from the dumped section layout.
RANGES = {
    "kv_traffic": (1883, 1901),
    "sensitivity": (1903, 1924),
    "params": (1926, 1954),
    "validation": (1956, 1987),
    "ex14": (1989, 2011),
    "parallel": (2013, 2031),
    "liveness": (2033, 2054),
    "slo": (2056, 2072),
    "sharded": (2074, 2090),
}

blocks = {k: "\n".join(lines[a - 1:b]) for k, (a, b) in RANGES.items()}

# The SLO table lost its appendix label; give it a main-text label for the new reference.
assert r"\label{tab:slo}" not in blocks["slo"]
blocks["slo"] = blocks["slo"].replace(r"\end{tabular}", r"\end{tabular}" + "\n" + r"  \label{tab:slo}", 1)

# Sanity: each block must contain its expected label.
expected = {
    "kv_traffic": "tab:prefill-traffic",
    "sensitivity": "tab:sweeps",
    "params": "tab:params",
    "validation": "tab:validation",
    "ex14": "tab:ex14",
    "parallel": "tab:parallel-check",
    "liveness": "tab:liveness",
    "sharded": r"\begin{align}",
}
for k, token in expected.items():
    assert token in blocks[k], f"{k} block missing {token}"

body = lines[:SEC_START] + lines[SEC_END:]
text = "\n".join(body)


def insert_after(anchor_line, payload):
    """Insert payload after the first line that equals anchor_line."""
    global text
    needle = anchor_line + "\n"
    idx = text.find(needle)
    assert idx >= 0, f"anchor not found: {anchor_line[:70]}"
    if text.count(needle) != 1:
        raise AssertionError(f"anchor not unique ({text.count(needle)}): {anchor_line[:70]}")
    at = idx + len(needle)
    text = text[:at] + payload + "\n\n" + text[at:]


# --- Model section: alternative KV traffic rules, then sharded forms + verification ---
insert_after(r"Section~\ref{sec:eval} depends on them.", blocks["kv_traffic"])
insert_after(r"their byte-expansion term.", blocks["sharded"] + "\n\n" + blocks["parallel"])

# --- Implementation: liveness regression and evidence-basis matrix ---
insert_after(r"the GQA and sharding reduction tests, and the trace liveness regression.", blocks["liveness"])
insert_after(r"the numbers still fails the build.", blocks["validation"])

# --- Setup: configuration parameters ---
insert_after(r"run adds a measured \emph{speed} for a laptop CPU at batch one, not for a GPU.", blocks["params"])

# --- Objectives: declared SLO targets ---
insert_after(r"of 1,411 completed text requests meet it). The result is conditional on the assumed triples.", blocks["slo"])

# --- Disaggregation: fidelity-by-placement factorial ---
insert_after(r"is roughly flat across the three.", blocks["ex14"])

# --- Sensitivity: consolidated sweep evidence (place at end of subsection) ---
sensi_start = text.find(r"\subsection{Cost-model sensitivity}")
sensi_end = text.find(r"\subsection{Finite-horizon response to increasing offered load}", sensi_start)
assert sensi_end > sensi_start
text = text[:sensi_end] + blocks["sensitivity"] + "\n\n" + text[sensi_end:]

# --- Rewrite stale appendix/supplement pointers to real table references ---
repl = {
    r"\ref{sec:threats}); the appendix carries notation, dictionaries, detailed experiments and reproduction commands.":
        r"\ref{sec:threats}); notation is in the formulas above, and artifact dictionaries, detailed experiment records and reproduction commands are in the immutable release.",
    r"and validation-evidence matrix are in the appendix. Checked 20 November 2026.}":
        r"and the per-mechanism validation evidence in Table~\ref{tab:validation}. Checked 20 November 2026.}",
    r"Validation evidence is detailed in the supplementary comparison matrix; no cross-tool validation":
        r"Validation evidence for each mechanism is summarised in Table~\ref{tab:validation}; no cross-tool validation",
    r"provided in the supplement; the main text focuses on the semantics that determine reported results.":
        r"documented in the release; the main text focuses on the semantics that determine reported results.",
    r"and defaults is in the repository's \code{docs/} reference and the supplementary minimal scenario.":
        r"and defaults is in the repository's \code{docs/} reference and the committed minimal scenario.",
    r"The supplementary minimal scenario exercises the full path from scenario to artifacts.":
        r"The committed minimal scenario exercises the full path from scenario to artifacts.",
    r"and tabulated in the supplementary configuration table.}":
        r"and tabulated in Table~\ref{tab:params}.}",
    r"committed scenario files and the supplementary configuration table.":
        r"committed scenario files and Table~\ref{tab:params}.",
    r"is verified by the reduction test at $T=S=1$ and the worked example in the supplement.":
        r"is verified by the reduction test at $T=S=1$.",
    r"the appendix. These are evaluations of the stated equations, not new measurements, and no result in":
        r"Table~\ref{tab:prefill-traffic}. These are evaluations of the stated equations, not new measurements, and no result in",
    r"the appendix uses the same $\alpha\kv C$ term.":
        r"the sharded form below uses the same $\alpha\kv C$ term.",
    r"communication term $C_{\text{comm}}$ of the supporting-evidence section is added to each byte total and":
        r"communication term $C_{\text{comm}}$ defined below is added to each byte total and",
    r"Optional proxies are described in the appendix.}":
        r"Optional proxies are reported alongside the primary metric where used.}",
    r"the appendix). All values are recorded after the documented conversion; the simulator does":
        r"the immutable release). All values are recorded after the documented conversion; the simulator does",
    r"in the supplementary configuration table. Table~\ref{tab:objectives} reports goodput of 1,635/2,000":
        r"in Table~\ref{tab:slo}. Table~\ref{tab:objectives} reports goodput of 1,635/2,000",
    r"percent overestimate; sample counts and spreads are in the supplement. This checks the active/idle":
        r"percent overestimate; sample counts and spreads are recorded in the immutable release. This checks the active/idle",
    r"1.858039$\,s, both as recorded. The appendix sets the artifact and recomputation side by side for every":
        r"1.858039$\,s, both as recorded. The release sets the artifact and recomputation side by side for every",
    r"field, and a second row there exercises preemption and allocated service after recomputation: it shows":
        r"field, and a second recorded row exercises preemption and allocated service after recomputation: it shows",
}
for old, new in repl.items():
    if old not in text:
        raise AssertionError(f"pointer not found: {old[:80]}")
    text = text.replace(old, new, 1)

p.write_text(text + "\n", encoding="utf-8")
print("integrated supporting tables into main text; supporting section removed")
