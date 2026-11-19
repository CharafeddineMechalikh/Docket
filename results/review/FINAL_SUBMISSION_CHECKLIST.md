# Final submission checklist

**Manuscript:** `paper/main.pdf` (41 pages).
**Supplement:** `paper/supplementary.pdf` (11 pages).
**Results release:** tag `v1.1.0`, commit `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.
**Final source state:** tag `v1.1.1`, commit `24669427f7bb8ab24a085c8b3dfb35efcce06947` (documentation, figure and validation-range corrections only; no reported number changes).
**Checks:** `mvn test` 282/282; `numerical_check.py` 25/25; both PDFs compile with no undefined references.

---

## 1. Corrections made from this review

| # | Item | Resolution |
| --- | --- | --- |
| 1 | α lower bound inconsistent | Loader now enforces `[0.25, 1]`; `RooflineAnalyticalCostModel` Javadoc, `README.md`, Table 14 and Section 4.2.3 agree; new unit test rejects 0.2 and 1.01. All reported α values remain valid. |
| 2 | 24-point grid ambiguous | Text now states 12 prefill + 12 decode configurations per model, four fitting observations and twenty held out. |
| 3 | Table 11 statistic labels | Column headings now say TTFT mean/p99 and TPOT mean/maximum; values recomputed from `examples/13-prefill-decode-disaggregation/results/*/summary.csv` means. The incorrect colocated TPOT maximum 0.0830 s was replaced with the mean-of-maxima 0.0547 s. |
| 4 | Five-seed factorial | Rerun with 20 independent seeds (`E17_e4_20seeds.csv`, `raw/e4_20/`). Figure 7(a,b) has 95% CI bars. Text reports the robust decode-first starvation effect and explicitly refuses a fine-grained ordering where intervals overlap. |
| 5 | Fidelity supplementary | Supplement now documents the attainment metric, `q(f)=f`, 24 configurations, placement policies, raw aggregate results and reproduction commands. Main text labels it an API/extension-surface demonstration. |
| 6 | Supplementary availability | `paper/supplementary.pdf` compiled; inventory cites the comparison matrix, dictionaries, example catalogue, fidelity factorial, sweep tables, sharding probe and reproduction commands. |
| 7 | Numerical audit | 25 checks against committed CSV/JSON files pass; includes α CI, E4 20-seed means, cross-model residuals and the 235% failure. |

---

## 2. Preserved scientific content

The following were deliberately retained: the 235% batch-eight failure; the four evidence classes
(verification, reconciliation, component calibration, mechanism characterisation); the preemption
trade-off; the resource-normalised disaggregation comparator; both worked requests; and explicit limits
of the single-node fabric, non-overlapping execution and analytical sharding.

---

## 3. Final self-review

The manuscript is ready for submission subject to journal formatting. Its identity is clear: an
auditable, reproducible discrete-event simulator with explicit accounting, workload reconciliation and
carefully scoped calibration—not a general predictor of production serving performance. Remaining
scope boundaries are stated explicitly rather than hidden.
