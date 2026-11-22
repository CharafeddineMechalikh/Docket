# Figure 1 regenerated with Mermaid.js

## Problem

The original `fig_arch_bw.pdf` rendered with garbled text (font-encoding failure): panel labels and
class names were unreadable at journal page scale. The reviewer asked for a fix, optionally Mermaid.

## Fix

- New Mermaid sources in `paper/figures/`:
  - `fig_arch_boundary.mmd` — panel (a): two subgraphs (PureEdgeSim 6.1 engine / Docket extension)
    with four `extends` arrows, engine classes white and extension classes grey.
  - `fig_arch_flow.mmd` — panel (b): scenario → strict loader → WorkloadPlan → Experiment →
    WorkloadSource → InferenceService → ReplicaServer → resource accounting / RequestRecorder →
    RunResult → Report, grouped into Inputs / Planning / Engine / Outputs columns.
- Rendered with `@mermaid-js/mermaid-cli` 12.2.0 (Edge) at scale 3 and assembled into
  `fig_arch_mermaid.png` (two vertically stacked panels) with PIL.
- `paper/main.tex` now includes `fig_arch_mermaid.png`; caption and `fig:arch` label unchanged.

## Verification

- Page 4 rendered and inspected at 150 dpi: all labels legible, no garbled glyphs, both panels fit on
  one page, caption beneath figure. The figure no longer floats to page 5.
- `main.pdf` 50 pages, clean compile, no undefined references.
- `numerical_check.py` 43/43; `final_artifact_audit.py` 73/73; citations 38/38; RQ1–RQ4; release tag.
- `figure_diff.py` reports only the intentional Figure 1 include change (previously Figure 2).
- No scientific content changed; the figure is a regeneration from the same architecture facts.
