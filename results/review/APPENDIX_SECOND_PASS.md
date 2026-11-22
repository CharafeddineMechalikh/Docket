# Second-pass appendix reduction — 54 → 49 pages

One continuous PDF throughout; no separate supplement. Final `paper/main.pdf`: **49 pages** (five
additional pages saved beyond the earlier 59 → 54 reduction). Clean compile, no undefined references.

## Page accounting

| Group | Operation | Pages after | Saved |
|---|---|---|---|
| A | Implementation appendix, class inventory, artifact dictionary | 53 | 1 |
| B | Algorithms 2–4 consolidated; five sweep tables consolidated | 51 | 2 |
| C/D | Findings, mechanism inventory, smoke test, full trace table, worked row, duplicate simulator comparisons removed | 50 | 1 |
| E | Fidelity documentation compressed | 49 | 1 |
| | **Total** | **49** | **5** |

## Removed / merged tables

| Table | Action | Evidence retained |
|---|---|---|
| Class inventory (class-by-class) | Replaced with 5-row component-group table | Responsibilities still in architecture figure and main implementation section |
| 55-field request dictionary | Replaced with grouped description | Field categories, units, null/empty convention, CSV/JSONL parity; exact schema in released artifact specification |
| Reproduction map | Removed with opening of Appendix B | Commands/checksums in `docs/reproducing.md` |
| Arrival-rate, batch, chunk, block, preemption sweeps (5 tables) | Merged into one consolidated sensitivity table | Representative values for each finding; full raw CSVs remain in repository |
| Findings of the evaluation | Removed, replaced by 5-sentence summary | Each finding discussed in evaluation/conclusion |
| Mechanism inventory | Removed, unique out-of-scope limits folded into evidence scope | All seven out-of-scope items preserved in prose |
| Three-repetition smoke test | Removed, concise statement retained | Full per-repetition values in committed summaries |
| Full trace characteristics | Removed, provenance statement retained | Four identities in main Table 11; dataset/licence/conversion in `examples/real-traces/README.md`; BurstGPT citation kept |
| Worked field-by-field row | Removed, one-sentence pointer | Calculation shown in main Section 6.14 |
| Per-mechanism matrix, optional-extension matrix, methodological-dimensions table | Removed; one consolidated validation table kept | "Not verified ≠ absent" caveat and evidence codes retained |
| Detailed fidelity commands | Removed, compact specification retained | 24-cell Table 25, deterministic-replay qualification, post-hoc proxy caveat kept |

Algorithms 2–4 were replaced by one compact scheduling pump that explicitly preserves resumed-prefill
recomputation, cache-refusal handling, shared decode service, bounded retries and recorded stalls.

## Corrections made during editing

- The supplied consolidated sensitivity table described the 480/min result as a three-repetition sweep;
  the source caption specifies **20 repetitions with a 95% CI half-width**, so the manuscript states
  20 repetitions. The 0.055 goodput value is taken from the raw rate table.
- A `\Continue` command unsupported by the local `algorithmic` package was replaced with
  `\textbf{continue}` before the final compile.
- The artifact audit requires the phrase "Command-line and runtime detail"; it was restored as a
  subsection heading in the compact implementation appendix.

## Verification

- `numerical_check.py` **43/43**; `final_artifact_audit.py` **73/73**; citations **38 = 38**, none
  missing or uncited; RQ1–RQ4; horizon wording; release commit in main and appendix; no LaTeX errors.
- `figure_diff.py`: all figure files unchanged.
- Rendered page 38 inspected: compact algorithm and consolidated table legible, no clipping.
- Confirmed preserved: T=S=1 reduction, sharding equations, Kimi liveness matrix, 24-cell fidelity
  results, 70.1% APE with measured-value denominator, 20-repetition deterministic-replay qualification,
  second worked preemption row (0.534468\,s / 0.653114\,s allocated service), release identifier.

**Status: one 49-page self-contained PDF.**
