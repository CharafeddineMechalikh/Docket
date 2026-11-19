# Response to final Q1 review

**Input:** `main(20261119-185014).pdf` (42 pages).
**Output:** `paper/main.pdf` (41 pages), `paper/supplementary.pdf` (10 pages).
**Immutable release:** tag `v1.1.0`, commit `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.
**Checks:** 283 tests pass; `numerical_check.py` 17/17; both PDFs compile with no undefined references.

---

## 1. Calibration protocol audit — resolved from source

I reconstructed the fitting procedure from `examples/calibration/fit.py` and
`gpu_benchmark.py`, not from the manuscript:

- **Both CPU and T4 compute coefficient:** total prefill FLOPs / total prefill seconds over
  **256, 512 and 1,024-token points**.
- **Both bandwidth coefficients:** decode bytes per token at **depth 0** / seconds per token.
- **CPU capture:** depth-0 decode (context 63) is therefore a **fitting observation**; the
  depth-512/context-575 capture in the separate depth file is an **out-of-domain diagnostic**.
- **T4 capture:** all three prefill points and depth-0 decode are **fitting observations**;
  depth 512 is the only **in-domain held-out** observation; depth 2,048 is an
  **out-of-domain diagnostic**.

Table 12 now labels each row accordingly. The 26.1% T4 residual at 512 tokens is explicitly a
**fitting residual**, not independent validation: a single coefficient fitted to all three prefill
points still cannot represent the kernel transition. Error statistics now use only the genuinely
held-out T4 decode point (−1.6%) and the out-of-domain decode diagnostic (−8.0%); the CPU
out-of-domain diagnostic is 12.4%. No fitting residual is presented as validation.

---

## 2. Figure repairs

| Figure | Problem | Fix |
| --- | --- | --- |
| 1 | Yellow/green source image, caption absent from rendered page, panel (b) clipped by page number. | Redrawn from the Mermaid content with matplotlib: white background, black outlines, grey fills, labelled (a)/(b), complete caption. Rendered page checked with `pdftotext`. |
| 2 | Same yellow/green source issue. | Redrawn as a two-panel lifecycle + memory-budget figure in black and white with consistent typography. |
| 3 | Source panels had been mapped through matplotlib's default colour map. | Regenerated with `cmap="gray", vmin=0, vmax=255`. |
| 4 | Panel (a) secondary axis for completed requests was not described. | Caption now states that the right axis is completed/2,000 and that panel (b) has no completion quantity. |
| 5 | Largest residual could be visually clipped. | Rebuilt with y-range −15 to +32, zero reference line, hatched out-of-domain bars and an annotated **+26.1%** fitting residual. |
| 6 | Yellow background from three older source PNGs. | Rebuilt from committed E14/E15 data on a white background. |
| 7 | Needed scheduling interaction visible. | Rebuilt with scheduling×chunk, p99 TTFT and block-efficiency panels from `E4_scheduling.csv` and the block sweep. |
| 8 | Already correct. | Retained. |

All eight figures are black and white with distinct markers/line styles, grey fills or hatching,
vector PDF output and panel labels.

---

## 3. Notation, tables and cross-references

- `N` for output tokens → `N_{\text{out}}`; replica count → `R`; activation bytes → `a`;
  active seconds → `A_j`. Equations (3), (5)–(8), the appendix and the notation table were
  updated consistently.
- Table 7 now has explicit offered-count and horizon columns, two clearly separated experiment
  groups (30 s loaded vs 300 s disaggregation), and a caption stating that ± values are 95% CI
  half-widths on per-seed means, not standard deviations. The paired preemption difference
  (+7.95 completions, 95% CI ±6.05) remains in the text.
- Table 1 optional extension columns moved to the supplement; Table 2 compressed to scenario
  differences; the full worked-row table moved to the supplement while the main text keeps the
  complete derivation.
- All figure/table/equation/section references compile with no undefined labels.

---

## 4. Compression

The manuscript is **41 pages** (target 38–40). I compressed Table 1, Table 2 and the test-suite
description, and moved the worked-row table to the supplement, but did not remove calibration
evidence, the liveness before/after evidence, the 20-seed tables or reproduction details. Further
compression would remove material the review asked to preserve, so I stopped at 41.

---

## 5. Deliverables

- Revised manuscript: `paper/main.pdf` (41 pages).
- Supplementary material: `paper/supplementary.pdf` (10 pages).
- Page-by-page change log: this report, Section 1–4.
- Table/figure change log: this report, Sections 2–3.
- Technical discrepancy report: calibration status contradiction, Figure 1 caption/clipping,
  Figure 5 range, notation collisions, Table 7 denominators, Figure 4 axes — all resolved.
- Numerical consistency report: `python scripts/revision_tools/numerical_check.py`, 17/17 checks
  pass against `E14`, `E15`, the T4 cross-model CSVs and the power JSON.
- Release: `v1.1.0` at `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`; commands in the supplement.
- Final self-review below.

---

## 6. Final Q1-style self-review

**Strengths.** The calibration methodology is now unambiguous and the largest error is presented as a
fitting residual rather than disguised as validation. Figures are legible, monochrome and generated
from committed data. Notation is internally consistent, Table 7 states its denominators, and the
reproducibility release is immutable. The paper remains honest that Docket is an auditable framework,
not a general production-performance predictor.

**Remaining limitations.** Hardware evidence is still component-level; the Transformers replay is
static-batch rather than a production continuous-batching stack; the roofline is still a
two-coefficient fit; disaggregation is intra-node over a configured fabric; sharding is analytical;
trace windows are 2,000-row cuts with assumed SLOs; and the edge substrate is architectural rather
than experimentally validated. The 235% batch-eight underestimate remains prominent in the
abstract, calibration, threats and conclusion. These are evidence boundaries, not unresolved
editing defects.
