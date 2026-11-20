# Final targeted revision — change log and verification

Final state: `paper/main.pdf` **42 pages**, `paper/supplementary.pdf` **16 pages**. No new experiments,
no typography changes, no scientific result altered.

## Edits by page

| Page | Edit | Justification |
|---|---|---|
| 24–25 | Added one sentence explaining why the three-repetition loaded-scenario result (36.7 completions) is not the central estimate: the difference from 31.9 ± 3.3 reflects small-sample variability, so the 20-repetition estimate is the principal reference. | Review issue 3; no value changed. |
| 28–29 | Replaced the disaggregation lead with explicit **Comparison A** (identical-profile separation), **Comparison B** (resource specialisation), and **Comparison C** (artificial aggregate-capacity boundary), plus a pointer to the fabric sweep. The duplicated 1 Gb/s numbers in the lead were removed; the detailed sweep paragraph below is unchanged. | Review issue 2; makes the three estimands explicit without a new figure. |
| 29 | Added a sentence stating that the 1,487.5 completions for the specialised fleet in Table 10 come from a separate 20-repetition experiment and are not comparable with the three-repetition counts in Table 14. | Distinguishes repetition designs. |
| 30 | Table 14 performance panel: added **Offered** and **Completed** columns; caption now states the goodput denominator and that these are three-repetition values not to be substituted with Table 10. Retained the aggregate-capacity control and its footnote. | Review issue 1. |
| 32 | Added a sentence stating that the external dynamic-batching comparison exposes the magnitude and direction of differences between two execution abstractions and does **not** estimate prediction error against a production serving engine. | Review issue 4. |
| 30 | Added a sentence stating that completed/offered and all-objectives-met/offered coincide numerically in these four configurations while remaining distinct definitions. | Review item B. |
| 39 | No change to reference [14]: fetched the USENIX ATC '25 primary page. Its own BibTeX reads `title = {{KVCache} Cache in the Wild: Characterizing and Optimizing {KVCache} Cache at a Large Cloud Provider}` — identical to our entry. The repeated phrase is in the published title (confirmed independently by ACM DL and DBLP), not a transcription error; changing it would introduce an error. | Review item A; verification result. |

No other pages were edited. The bibliography was otherwise left unchanged: 38 entries, 13 DOIs; all
previously checked against publisher records, and citation/reference consistency re-verified here.

## Independently verified numerical values (`final_artifact_audit.py`, 73/73)

From the committed v1.1.0 artifacts:

- **Table 6 (3 repetitions):** light offered 5.67; loaded completed 36.67; loaded success 0.539;
  loaded TTFT p99 884.1 ms; loaded energy 4,484 J.
- **Table 7 / Table 10 (20 repetitions):** baseline completed 31.9 with CI 3.302; goodput 0.547;
  TTFT p99 0.816; paired +7.95 with CI 6.05 present in the text.
- **Table 14 (3 repetitions, all four deployments):** offered 1,464.67 for every row; completed
  1,440.33 / 1,444.00 / 1,459.67 / 1,462.67; goodput 0.9834 / 0.9859 / 0.9966 / 0.9986; each
  goodput recomputed as completed ÷ offered; caption and narrative verified to use this design and
  to distinguish Table 10's 20-repetition count.
- **Sweeps and ablations (20 repetitions):** rate sweep (5.95/31.9/27.1/15.6 completions; TTFT p99
  0.356/1.61/5.21 s), sensitivity (α sweep 40.7/35.9/34.5/31.9; coefficient sweeps 24.1→34.5 and
  18.0→41.4), replica-ratio sweep (1,462.0/1,461.6/1,459.6 completions; p99 0.568/0.321/0.318 s),
  and profile-vs-roofline held-out MAPE 37.9% vs 14.4%.
- **Calibration:** 3B maximum APE 70.1% (from `t4-multi-model-summary-2026-11-19.csv`), pooled 14.4%
  present in the text, held-out power error 13.15% (from the NVML JSON).
- **Figures:** fabric sweep (389 completions/109 s at 1 Gb/s; 0.262/0.186/0.180 s at 10/100/400
  Gb/s), factorial (27.45 ± 5.46 at 128 prefill-first; decode-first starvation 5.7 at every chunk),
  block-size efficiencies 0.988/0.986/0.979, paired preemption +7.95 with arm means 31.9/24.0, and
  calibration worst point (batch-8 MAPE 21.245%, max APE 70.111%).
- **Worked requests:** request 13 prefill start 5.282584 s and TTFT = queueing + prefill; request 29
  arrival 10.644291 s and TPOT 0.042453 s.
- **Supplementary:** all nine expected sections/tables present; artifact paths for the control
  summary, NVML capture and Kaggle comparator exist.
- **Release:** `v1.1.0` tag and commit `75a3d6dd…` present in both main and supplement; 38 cited keys
  = 38 entries; RQ1–RQ4 present; `numerical_check.py` 43/43.

## Compilation

`pdflatex` + `bibtex` (two further passes) on both PDFs: no errors, no undefined references or
citations. Only pre-existing minor paragraph overfull boxes (<17 pt) remain. The widened Table 14
introduced no overfull box and was visually inspected on rendered page 30.

**Status: final; no further revision recommended.**
