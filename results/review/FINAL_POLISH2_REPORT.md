# Final polish report — 42-page manuscript

Final compiled state: `paper/main.pdf` **42 pages**, `paper/supplementary.pdf` **16 pages**.
No font size, margin, line-spacing or template change. Same journal template throughout.

## Corrections made

| Priority | Item | Correction |
|---|---|---|
| 1 | Table 1 layout | Split the single cramped environment into **two separate tables** with their own captions. Panel labels (a) and (b) are now in the captions, not in the data rows. Column separation increased (1.2 pt → 3 pt), type increased from `\scriptsize` to `\footnotesize`, simulator-name column widened. The standalone "Docket as the framework described here" note was integrated into the first caption and removed from the prose. Both tables render on page 4 with clean alignment. |
| 2 | Figure 2 readability | Redrawn from `scripts/revision_tools/redraw_figures_1_2.py`. State and memory labels enlarged; transition labels reduced to the essential `fabric` label; ordinary preemption (solid arrow to "PREEMPTED -> QUEUED: discard KV, recompute") is now visually distinct from the liveness release (dashed grey arrow to "SUSPENDED PREFILL -> QUEUED: liveness cache release"). Panels retained side by side at 0.94 linewidth so the page count is unchanged. Caption retained verbatim. |
| 3 | Page 6 configuration sentence | "A scenario that loads is therefore meaningful" → "A scenario that loads therefore satisfies the declared configuration and physical-consistency checks; it does not by itself establish the validity of the modelling assumptions." |
| 4 | Figures 7 and 8 | Rendered pages 36–37 at 150 dpi and inspected. Figure 8 (completed vs not-completed, 20 paired repetitions) is legible and preserved unchanged. Figure 7's three panels are small but readable at 100% zoom; no change made to avoid adding a page. |
| 5 | References and supplement | Citation-to-bibliography check: 38 cited keys = 38 entries, none missing, none uncited. 13 DOIs present in the bibliography (unchanged; previously verified against publisher records). Verified that the supplement contains the mathematical reference, assumed SLO targets, artifact dictionary, reproduction recipe, full comparison matrix, both worked rows and command-line detail. The immutable tag `v1.1.0` and commit `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d` match in main and supplement. |
| 6 | Final PDF inspection | Both PDFs compiled with the existing template; no LaTeX errors and no undefined references or citations. Minor pre-existing overfull boxes (<17 pt) remain but no clipping of tables, figures or equations was observed. |

## No scientific changes

No equation, numerical result, seed, repetition count, experimental interpretation, calibration claim or
stated limitation was changed. The only content change outside presentation was the page-6 sentence
under Priority 3, which weakens a claim as the review requested.

## Verification summary

- `numerical_check.py`: **43/43 passed**.
- `figure_diff.py`: all 8 figure captions unchanged; only the intentional Figure 2 width change.
- References: 38/38; RQ1–RQ4 present; clean LaTeX logs.
- Page count: **42** (main), **16** (supplement).

Remaining author-supplied items: institutional affiliation, Elsevier formatting, and final publisher
bibliographic validation. No further revision cycle is recommended.
