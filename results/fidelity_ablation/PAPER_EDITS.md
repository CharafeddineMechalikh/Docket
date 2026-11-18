# Paper edits applied to `paper/main.tex`

`paper/` is gitignored, so this tracked file records what changed in the manuscript. The target is
`Docket: A Discrete-Event Simulator for Multi-Replica LLM Inference Serving` (working draft, third
version, 30 October 2026; target venue SM&T). The edits fold in the changes that landed after that
draft: Example 14, the configurable quality model, the three goodput views and the opt-in mechanisms,
and refresh the counts that the new code and tests made stale.

## Change map

| Paper location | Change |
|---|---|
| Abstract | Added the quality model and the six-arm factorial; 242 → 269 tests. |
| §1 Contributions | Added the quality model to contribution 1; 242 → 269 tests; 12 → 14 examples; factorial added to contribution 4. |
| §2 Related work | Clarified that an opt-in prefix cache exists but is keyed on model/length/session and off in all measurements. |
| §4 Metrics, "Service levels and goodput" | New paragraph defining the three post-hoc goodput views as synthetic proxies that never change a decision. |
| §5 Code availability | 13 → 14 examples; added the factorial artifacts; 242 → 269 tests. |
| §5 "Policies as an extension surface" | 12 → 14 examples (10 Java, 4 scenario-only); described Examples 13 and 14; added the six-arm table and its internal-check caveat. |
| §5 "The test suite" | 242 → 269; 147 → 167 unit; 19 → 26 integration; named the quality and token-goodput tests. |
| §7 Threats to validity | Clarified the opt-in prefix cache; added Example 14's synthetic-trace/internal-check limitation. |
| §8 Conclusion | Added the 24-cell/20-seed factorial and 14 examples to the evaluation summary. |
| Appendix "Reproduction recipe" | 220 → 269 tests; added the Example 14 rebuild commands; 12 → 14 example scripts. |

## Numbers now quoted in the paper

| Quantity | Old | New | Source |
|---|---:|---:|---|
| Tests | 242 (abstract, contributions, code availability, test suite), 220 (reproduction) | **269** | `mvn test`: `Tests run: 269, Failures: 0, Errors: 0` |
| Unit tests | 147 | **167** | same run |
| Integration tests | 19 | **26** | same run |
| Worked examples | 12 / 13 | **14** | `examples/` directory |
| Java-policy examples | 9 | **10** | Example 14 adds two routing classes |

## Example 14 table added (§5)

Share of requests completed within their class end-to-end objective, mean over 20 seeds per cell:

| Overhead | Naive | Ladder only | Static + ladder | Static, no fid | Joint, no fid | Joint + ladder |
|---|---:|---:|---:|---:|---:|---:|
| 1x | 0.015 | 0.013 | 0.013 | 0.015 | 0.887 | **1.000** |
| 1.5x | 0.000 | 0.000 | 0.000 | 0.000 | 0.688 | **1.000** |
| 2x | 0.000 | 0.000 | 0.000 | 0.000 | 0.459 | **0.998** |
| 3x | 0.004 | 0.006 | 0.002 | 0.002 | 0.167 | **0.972** |

Source: `results/fidelity_ablation/pivot.csv`. The surrounding text states the 97–99 point cost of
removing placement, the 80.5 point conditional ladder gain at 3x, the 0.90 → 0.42 token ratio, the
reason `all_slo_met` is unused, and that this is an internal check under the authors' synthetic cost
model, not an independent replication.

## Verification

- `pdflatex -interaction=nonstopmode -halt-on-error main.tex` run twice from `paper/`.
- Output: `main.pdf` (45 pages); `main.log` reports no undefined references or citations.
- `latexmk` is not usable here (MiKTeX lacks the Perl script engine), so the build used `pdflatex`
  directly against the committed `.bbl` and figures.

## Not changed

- Version wording stays at 1.1 in the paper, which says the release will be tagged `v1.1` before
  submission. The repository still builds `docket-1.0.1.jar`; bump the repository version and tag
  before submission so the commands in the reproduction recipe match the artifacts.
- No related-work claim about the separate placement studies was added: this manuscript describes
  the simulator, and the Example 14 result is presented as an internal robustness check and a worked
  example, not as a revision of an external paper's conclusion.
