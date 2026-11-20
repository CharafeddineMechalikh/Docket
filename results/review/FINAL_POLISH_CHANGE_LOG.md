# Final polishing pass — change log and page-count comparison

Baseline: the 43-page `main(9).pdf` state (saved as `paper/main_before_compression.tex` plus the
compression-pass edits recorded in `COMPRESSION_CHANGE_LOG.md`).
Final: **42 pages**, `paper/main.pdf`. Supplement: **16 pages**, `paper/supplementary.pdf`.
No typography changed: same class, margins, fonts, line spacing, figure widths.

## Page-count comparison

| Version | Main pages | Supplement pages | Change |
|---|---:|---:|---|
| Original review baseline | 49 | 12 | — |
| After compression pass | 43 | 15 | −6 |
| After final polish | **42** | **16** | **−1** |

## Modifications in this pass

| # | Location | Type | Change | Justification |
|---|---|---|---|---|
| 1 | §2 (p. 3) | deletion | Removed the second occurrence of "edge substrate is an architectural capability, not a demonstrated placement advantage"; kept the first | Review issue 1; novelty paragraph now lists only the three contributions |
| 2 | §4.5.2 (p. 18) | deletion | Removed the duplicated energy-attribution paragraph (the second 100/10,000-token example); kept the formal rule, the first example, the idle-vs-allocated distinction, the invariant and the future-work sentence | Review issue 2 |
| 3 | §4.4.3 (pp. 16–17) | consolidation | Ordinary-preemption vs release-pass distinction shortened to 5 lines; stall paragraph no longer re-explains why blocks are released; deadlock observation and the regression test retained | Review issue 3 |
| 4 | §4.1.2 (p. 7) | clarification | "Arrivals may stop early so a run can drain" → early arrival termination ends the input stream, not the simulation, and is not a drain of admitted work (cross-ref §4.4.3) | Technical check A |
| 5 | §4.1.1 (pp. 6–8) | transfer | Configuration-group inventory and the "twenty-one lines" paragraph moved to the supplement; strict validation, precedence, units and provenance retained | Review issue 5 |
| 6 | Table 1 prose (pp. 3–4) | consolidation | Shortened the post-table novelty paragraph; table and all its qualifiers unchanged | Review issue 4 |
| 7 | §6.12 (p. 38) | transfer | Second worked request (preemption, allocated service) moved to supplement §Full worked row; first worked example retained in main | Review issue 6 |
| 8 | Appendix A (p. 40) | transfer | Complete formula summary and sharded derivations moved to supplement §Mathematical reference; main appendix reduced to a cross-reference | Review §5; 42-page target |
| 9 | Supplement | additions | Second worked row, sharded equation block, minimal-scenario/configuration detail | Nothing deleted from the scientific record |

## Scientific checks after the pass

- `python scripts/revision_tools/numerical_check.py`: **43/43 passed**.
- `python scripts/revision_tools/figure_diff.py`: 8/8 `includegraphics` statements identical, 8/8 figure
  captions unchanged, image files unchanged.
- Citations: 38 cited keys = 38 bibliography entries; no undefined references.
- Research questions: RQ1–RQ4 all present and answered in the conclusion.
- Edge-substrate qualification: exactly one occurrence (the duplicate was removed).

See `FINAL_POLISH_CONSISTENCY.md` for the full consistency verification.
