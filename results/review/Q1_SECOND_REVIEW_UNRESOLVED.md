# Unresolved items from the second Q1 review

Conservative companion to `Q1_SECOND_REVIEW_RESPONSE.md`. An item is listed if the revised
manuscript or repository does not fully demonstrate the reviewer's request. No missing data was
invented.

## A. Open

### A1. Figure redrawing at final journal column width
Captions for Figures 1--6 were improved in the earlier round, but the artwork was not regenerated.
Specifically outstanding: larger fonts and distinct arrow styles in Fig. 1; readable state and
memory labels plus the first-token/liveness edges in Fig. 2; n labels and a completion panel in
Fig. 3; Gb/s axis label and decimal-byte note on the artwork in Fig. 4; three evidence classes,
zero line, signed-residual definition, `y=x` line and log scales in Fig. 5; separate CI/SD
encodings and N per panel in Figs. 6--8. Sources exist (`paper/figures/*.mmd`,
`scripts/plot_figures.py`, `scripts/plot_statistical_figures.py`); this is a regeneration task.

### A2. Publisher/Crossref metadata verification
The second review asks that every title, author list, venue, page range, DOI and publication
status be checked before submission. Crossref/API access was unavailable; the prior round checked
13 DOIs via publisher pages retrieved by web search. The 2025--2026 simulator and trace-dataset
records were **not re-verified** here. Citation completeness was verified (38 cited = 38 entries,
no undefined citations), which is a different check.

### A3. `α_pre` sensitivity parameter
The reviewer offered two options for M1. I chose option A (label the existing one-pass rule as a
strong-reuse assumption) because option B would change step times and require rerunning the chunk
sweep, prefill calibration, worked request and every admission/scheduling result. No new
`α_pre` knob was implemented; the chunk-size sweep is offered as the available sensitivity
evidence. If the editor requires the parameterised alternative, that is a new experimental
programme, not a text edit.

### A4. CSV column naming for energy
`summary.csv:energy_j` is device energy and `requests.csv:energy_j` is allocated active energy.
The distinction is documented in §4.6.5 and §4.7.2 but the columns were not renamed, because a
rename would break the schema, readers and every committed run.

### A5. Institutional affiliation and venue formatting
No affiliation, postal address or Elsevier style file exists in the repository. The author line
carries only an email address; this must be supplied by the author.

### A6. No production continuous-batching comparison
No vLLM/SGLang/other serving-engine validation was run; hardware and backend access are
unavailable. Claims are explicitly narrowed, but this cannot be resolved without new experiments.

## B. Partially addressed

### B1. Table 13 (Table 11 in the revised PDF) layout
The table is split into two aligned panels and the control row is relabelled, but it is not in
landscape or full-width, and Figure 4's artwork still does not show the control row as a separate
marked series (the caption states the distinction).

### B2. Page-level defaults table
The manuscript points to the committed scenario files and the supplementary configuration table
rather than adding a compact defaults table of all parameters that materially affect results.

### B3. Per-panel sample counts in figures
Figure captions now state N and error-bar meanings; the plotted legends themselves were not
regenerated with N labels.

## C. Verification record

- 286/286 Java tests; 43/43 numerical checks; main PDF 48 pages and supplement 12 pages, both
  with clean LaTeX logs; 38/38 bibliography entries cited.
- Worked-request timestamps and calibration percentages were recomputed from committed CSVs
  (`E18_profile_comparison.csv`, `t4-multi-model-residuals-2026-11-19.csv`,
  `baseline-dispersion/loaded/.../rep01/requests.csv`).

## D. Versioning note

The manuscript files live in `paper/`, which is gitignored; the revised PDFs and `.tex` files are
deliverables on disk. The updated `scripts/revision_tools/numerical_check.py` is a tracked source
change. No new result tag was created: `v1.1.0` remains the immutable result release.
