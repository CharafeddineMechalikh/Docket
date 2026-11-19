# Final targeted revision report

**Input review:** `main(20261119-192644).pdf` (41 pages).
**Output:** `paper/main.pdf` (41 pages), `paper/supplementary.pdf` (11 pages).
**Release:** `v1.1.0` at `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.
**Checks:** 282 tests pass; `numerical_check.py` 20/20; both PDFs compile with no undefined references.

---

## 1. Page-by-page change log

| Page | Change |
| --- | --- |
| 11 | Prefill-suspension paragraph rewritten to separate allocation-failure retention, running-decode preemption and liveness-release recomputation. |
| 14 | Existing preemption/liveness distinction retained; no further compression. |
| 20 | Fidelity result explicitly labelled an API/extension-surface demonstration, with a pointer to the new supplementary documentation. |
| 31–33 | Sensitivity section rewritten from 3-repetition numbers to 20-seed means and 95% CI half-widths; non-monotonic cascade claim qualified. |
| 32 | Figure 6 caption corrected: the cache is an upper bound and the configured ceiling binds below it. |
| 33–34 | Text reconciled with E4's actual chunk levels (128/512/1024/2048) and the separate 0-token sweep; 1,024-token result added. |
| 34 | Figure 7(c) block axis changed to three categorical positions labelled 8/16/32 tokens. |
| 34–35 | Three-run preemption bimodality claim replaced by a cautious mechanism illustration; 20-seed paired result retained as principal evidence. |
| Appendix | Notation and sharded equations retain `N_out`, `R`, `a`, `A_j`, `I_j`; rendered equations checked. |
| Supplementary | Fidelity factorial documentation added; sensitivity CSV added to inventory; supplementary PDF regenerated. |

---

## 2. Technical discrepancy report

| Issue | Resolution |
| --- | --- |
| Prefill suspension described too broadly as retaining work. | Three cases now distinguished; liveness release explicitly not ordinary preemption. Code paths inspected: `suspendPrefill` keeps reservation, `preemptOneVictim` clears a running decode's KV state, `releaseWaitingCaches` clears queued partial-prefill state. Existing liveness and recompute-counter regressions cover the behavioural cases. |
| Figure 6 caption generalised cache binding. | Caption now states the configured ceiling binds below the cache-imposed limit. |
| Figure 7 chunk labels differed from prose. | E4 data audited (`128, 512, 1024, 2048`); the 0-token point belongs to the separate sweep. Text and figure now distinguish the experiments. |
| Figure 7 block ticks automatic. | Categorical axis with three labelled configurations. |
| Sensitivity based on three repetitions. | Rerun with 20 seeds; CIs reported and claims qualified. Detailed CSV in supplement. |
| Preemption bimodality overclaimed. | Three-run result now illustrative; 20-seed paired difference is principal evidence. |
| Fidelity support possibly incomplete. | Supplement now documents attainment metric, `q(f)=f`, 24 configurations, placement policies, raw aggregate results and reproduction commands. |
| Supplement referenced but not included. | `paper/supplementary.pdf` compiled and inventory cites every moved artifact. |

---

## 3. Numerical consistency

`python scripts/revision_tools/numerical_check.py` — **20/20 checks passed**, including:

- baseline mean 31.9 and CI 3.30; rate-60 22.25; rate-480 p99 5.214;
- cross-model coefficients and MAPE values;
- 3B batch-8 MAPE 21.245 and the 235% underestimate in the manuscript;
- 20-seed alpha results (40.65 at 0.25; CI 3.302 at full read);
- E4 chunk values `128, 512, 1024, 2048`;
- board-power error 13.15%;
- notation tokens and immutable commit hash present.

---

## 4. Final self-review

**Ready for submission, subject to journal formatting.** The calibration contradiction, figure defects, notation collisions, Table 7 denominators, sensitivity methodology and preemption overclaim are resolved. The 235% cross-model failure remains prominent, and Docket is positioned as an auditable framework with scoped calibration rather than a production-performance predictor.

**Remaining scope boundaries, retained explicitly:** component-level hardware evidence, static-batch Transformers comparator, two-coefficient roofline, intra-node fabric, analytical sharding, 2,000-row trace cuts with assumed SLOs, and an edge substrate that is architectural rather than experimentally demonstrated.
