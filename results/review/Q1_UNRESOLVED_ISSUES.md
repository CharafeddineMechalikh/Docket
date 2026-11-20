# Unresolved and partially resolved issues from the Q1 major-revision review

This report is deliberately conservative: an item is listed here if the revised manuscript,
code or artifacts do not fully demonstrate the reviewer's request. It accompanies
`Q1_MAJOR_REVISION_RESPONSE.md`. No missing measurement has been fabricated.

## A. Open — requires work not possible from repository evidence alone

### A1. Figure redrawing at final journal column width
The reviewer asked for larger fonts, unambiguous legends, separate axes and explicit
evidence-class encoding in Figures 1--6. **Captions were revised** (Figures 2, 3, 4, 5 and 6)
but the figure images themselves were not regenerated with larger fonts or new markers.
Remaining work:
- Fig. 1: enlarge labels; high-contrast engine/Docket legend; traceable provenance flow.
- Fig. 2: reduce congestion in the lifecycle and memory panels; draw the first-token emission
  at the prefill-completion edge and the distinct partial-prefill release edge; label runtime
  and activation reservations as assumptions.
- Fig. 3: larger legend; completion-rate panel; `n` per CDF curve.
- Fig. 4: x-axis label in Gb/s and decimal byte convention on the artwork (the caption now
  states both); separate comparable metrics from the boundary row.
- Fig. 5: three visual classes (fit / in-domain held-out / out-of-domain diagnostic), zero
  line, signed-residual definition, `y=x` line and explicit log scales; the caption states
  these, but the plot markers were not regenerated.
- Fig. 6: separate 95% CI and SD encodings; distinct axes and marker mapping.
Sources exist (`paper/figures/*.mmd`, `scripts/plot_figures.py`,
`scripts/plot_statistical_figures.py`); this is a regeneration task, not a science task.

### A2. Reference metadata re-verification
The prior round checked 13 DOIs against publisher records via web search
(`REVIEW_LEDGER.md`, item 14.5). Crossref/API access was unavailable in this round, so the
2026 simulator references (`cho2026llmservingsim2`, `jiang2026cloudsimllm`) and their exact
feature claims were **not re-verified against the final published versions**. Citation
*completeness* was verified (38 cited keys = 38 entries; no undefined citations), but
metadata correctness was not re-checked.

### A3. Institutional affiliation and Elsevier formatting
No affiliation, correspondence postal address or journal-specific style is present in the
repository. The author line carries only an email address and a target-venue note. These must
be supplied by the author before submission.

### A4. No continuous-batching serving-engine comparison
No vLLM, SGLang or other production continuous-batching validation was run; accelerator and
backend access are unavailable in this environment. The manuscript now states this explicitly
(§6.7, §7, conclusion) and frames the matched Transformers script as a narrow static-batch
comparator. This cannot be resolved without new experiments.

## B. Partially resolved — text fixed, schema/artifact change not made

### B1. CSV column naming for energy
The review asked that column names distinguish total device/fleet energy from allocated
per-request energy. Currently `summary.csv` uses `energy_j` (device energy) and `requests.csv`
uses `energy_j` (allocated active energy). Renaming would break the artifact schema, the
schema documentation, every reader script and every committed run. The distinction is now
stated in §4.7.2, the artifact contract of §4.6.5, and the metric table, and per-request
values are consistently called *allocated active energy*; the columns were **not renamed**.

### B2. Sensitivity tornado plot / compact range table
The sensitivity section now states the robustness criterion and points to the committed
20-seed `E16_sensitivity_20seeds.csv` with baseline and tested ranges in prose, but no tornado
plot or compact baseline/range table was added. Ranges can be taken only from committed
experiments; none were invented.

### B3. Test-category table in the supplement
The main paper now reports 179 unit, 28 integration, 2 invariant, 5 regression, 17 CLI and
55 example tests and the key properties they pin. The supplementary per-category table was
not expanded with property-level detail.

## C. Resolved during this round but requiring a commit

### C1. Resource-normalised comparator raw artifacts
The `†` row of Table 11 previously had no raw CSV. It was re-run from its committed scenario
(3 repetitions, seed 1) into
`results/review_experiments/raw/e6-resource-normalized/ex13-resource-normalized/`
(`summary.csv`, `config.txt`, `slo.csv`, `rep01..rep03/requests.csv`). These files are new and
untracked; they must be committed with the other source changes.

### C2. Source and manuscript changes are partly unversioned
Tracked changes: `src/main/java/.../RooflineAnalyticalCostModel.java` (Javadoc dimension),
`scripts/review_sharding_example.py` (corrected `D_q`/`D_kv`),
`results/review_experiments/E19_sharding_worked_example.csv` (regenerated),
`results/review_experiments/E6_README.md`. The new raw artifact directory is untracked.
`paper/` is gitignored, so the revised `main.tex`, `supplementary.tex`, `main.pdf` and
`supplementary.pdf` are not versioned by git; they are the deliverable files on disk and
should be packaged explicitly.

## D. Verification record (for completeness, not unresolved)

- `mvn test`: 286/286 passing.
- `scripts/revision_tools/numerical_check.py`: 41/41 passing.
- `paper/main.pdf`: 47 pages; no undefined references or citations.
- `paper/supplementary.pdf`: 12 pages; no undefined references.
- Citation completeness: 38/38 bibliography entries cited, no missing keys.

## E. Deliberate scope decisions (not defects)

- The paper continues to describe an auditable simulation framework rather than a general
  predictor of production serving latency; this is the reviewer's recommended framing.
- Trace replays continue to be labelled ingestion reconciliation and liveness exercise, not
  production-latency validation.
- Qwen SLO triples, device profiles and fabric limits remain clearly marked as declared
  assumptions.
