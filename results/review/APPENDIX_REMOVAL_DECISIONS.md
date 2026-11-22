# Removing the appendices: keep / promote / drop decisions

## Decision rule

One question per item: **does it carry evidence or a derivation that the main text cites and that a
reader needs to check a reported number?** If yes, it moves into the main text next to the passage
that relies on it. If it is documentation, a duplicate of main text, or a schema/listing available in
the immutable release, it is dropped. Nothing that a reported number depends on was dropped.

## Promoted into the main text (10 items)

| Added | Where it now sits | Why it is needed |
|---|---|---|
| Table: alternative KV traffic rules | Model, immediately after the Rule A paragraph | The only evidence for the one-pass traffic assumption and the 3.7x--7.8x spread |
| Sharded equations (unnumbered) | Model, after Equations (2)--(5) | Defines `C_comm` and the $T\times S$ forms the paper cites |
| Table: analytical sharding verification | Model, after the sharded equations | Shows aggregate FLOPs are invariant and step time falls |
| Table: Kimi liveness regression | Implementation, test suite | The liveness evidence (600-row stall; 2,000-row completion after fix) |
| Table: evidence basis / implementation level | Implementation, before Evaluation | States the level and basis of every mechanism claimed |
| Table: configuration parameters and ranges | Evaluation setup | Lets a reader map every reported number to a key, unit and range |
| Table: declared per-class SLO targets | Objectives | The assumed targets that define goodput attainment |
| Table: fidelity-by-placement factorial | Disaggregation | The 24-cell internal factorial behind the fidelity claim |
| Table: consolidated sensitivity evidence | Cost-model sensitivity | Range, fixed assumptions and evidence class for each sweep |
| Figure numbering kept | — | All 8 main figures are already cited |

All ten are now cited by number in the body text; no table is unreferenced.

## Removed (not promoted)

| Removed | Reason |
|---|---|
| Complete scenario listing (`fig:minimal`) | The two committed scenarios and Table 10 already give the keys and ranges |
| Class diagram and class inventory (`fig:objects`, `tab:classes`) | Repo `docs/` and the source are the reference; adds no numeric evidence |
| Artifact dictionary | Repo `docs/` and the release contain the schema |
| Reproduction recipe / command lines | In the immutable release; code-availability paragraph points there |
| Scheduling algorithm listing | The main text already describes the pump in prose; the listing was a duplicate |
| Roofline schematic | Figure 3 and Equations (1)--(5) already carry the model |
| Supplementary inventory / release contents | Releases are identified by tag and commit in the code-availability paragraph |
| Full simulator comparison matrix | Main Table 1 already compares execution, batching/KV, disaggregation, energy, calibration and provenance |
| Full worked row (second row) | Main Section "A worked request" keeps the recomputation trace |
| Comparison dimensions beyond feature presence | Main text keeps the provenance/evidence axes in Table 7 |
| Notation table | Symbols are defined inline where Equations (1)--(8) are introduced |
| Three-repetition smoke test | The 20-repetition Table 11 is the principal reference; smoke test is summarised in text |
| Full trace-window statistics | Main Table 12 keeps rows/rate/max prompt; licences and conversions are in the release |
| Calibration capture detail | Main calibration tables and Figure 5 carry the residuals and populations |
| Assumed-SLO prose section | Compressed to the Table 13/14 lead sentences |
| Mathematical-reference section shell | Both surviving pieces (sharded equations, verification) moved to the model section |

## What was protected

- Equations (1)--(8) keep their numbers: the sharded block is `align*` (unnumbered), so
  `eq:pool`, `eq:energy`, `eq:fleet` remain (6), (7), (8).
- All 38 citations, the 8 figures, all 20-repetition tables and every reported value are unchanged.
- Conditional-uncertainty wording, provenance/evidence separation and the immutable release
  identifier are untouched.

## Result

- Single PDF from `paper/main.tex`; no appendix, no separate supplement.
- 22 tables, 8 figures, all with in-text callouts.
- 43 pages, clean compile, no undefined or multiply-defined references.
- `numerical_check.py` 43/43; `final_artifact_audit.py` 73/73; citations 38/38; RQ1--RQ4.
