# Paper edits applied to `paper/main.tex`

`paper/` is gitignored, so this tracked file records what changed in the manuscript. The target is
`Docket: A Discrete-Event Simulator for Multi-Replica LLM Inference Serving` (working draft, third
version; target venue SM&T). The edits fold in the capabilities that post-date the draft and refresh
the counts that the new code and tests made stale. No version-changelog framing was added: the
capabilities are described as what the tool does, not as release notes.

## Change map

| Paper location | Change |
|---|---|
| Abstract | Added the quality model and the six-arm factorial; 242 → 269 tests. |
| §1 Contributions | Added the quality model to contribution 1; 242 → 269 tests; 12 → 14 examples; factorial added to contribution 4. |
| §2 Related work, Table 1 (`tab:comparison`) | **Updated the table itself**: five new columns — Spec, Pref, Quant, Fid, Qual — with Docket ✓ (opt-in where applicable) and `n/s` for the five compared simulators. Legend and surrounding prose updated; all "no longer" / release framing removed. |
| Table 2 (`tab:dimensions`) | Added rows for speculative decoding, prefix reuse, quantised kernels, fidelity budgeting, quality evaluation, access link and trace replay; corrected the out-of-scope cells for batching and the KV cache. |
| After Table 2 | Rewritten paragraph mapping the last five Table 1 columns to the Table 2 rows, with the opt-in and evaluation-only caveats. |
| §2 Related work | Clarified that an opt-in prefix cache exists but is keyed on model/length/session and off in all measurements. |
| §4 Metrics, "Service levels and goodput" | New paragraph defining the three post-hoc goodput views as synthetic proxies that never change a decision. |
| §5 Code availability | 13 → 14 examples; added the factorial artifacts; 242 → 269 tests. |
| §5 "Policies as an extension surface" | Four interfaces instead of three (fidelity added); `policy.fidelity.class` in the class-key list; 14 examples (10 Java, 4 scenario-only); removed "1.1 build" phrasing; added the six-arm table and its internal-check caveat. |
| §5 "The test suite" | 242 → 269; 147 → 167 unit; 19 → 26 integration; named the quality and token-goodput tests. |
| §7 Threats to validity | Clarified the opt-in prefix cache and the fidelity hook; added Example 14's generated-trace/internal-check limitation. |
| §8 Conclusion | Added the 24-cell/20-seed factorial and 14 examples to the evaluation summary. |
| Appendix "Reproduction recipe" | 220 → 269 tests; added the Example 14 rebuild commands; 12 → 14 example scripts. |

## Table 1, as it now stands

Columns: Engine, Timing, Bat, KV, Chunk, Pwr, Dis, Het, Edge, Prov, **Spec**, **Pref**, **Quant**,
**Fid**, **Qual**. The five new columns cover capabilities implemented in the code but absent from
the original draft:

- **Spec** — speculative decoding, opt-in, no separate draft model.
- **Pref** — cross-request prefix reuse, opt-in, keyed on model/prompt length/session.
- **Quant** — quantised-kernel arithmetic, opt-in, storage vs compute precision.
- **Fid** — fidelity budgeting via `policy.fidelity` / `deadline-ladder`.
- **Qual** — post-hoc quality scoring via `quality.*`, never changes a decision.

For the five compared simulators these cells are `n/s`, since their open sources do not establish
the presence or absence of these specific mechanisms. Docket is marked ✓ (opt-in noted in the
caption for the first three and the fidelity policy).

## Numbers now quoted in the paper

| Quantity | Old | New | Source |
|---|---:|---:|---|
| Tests | 242 (abstract, contributions, code availability, test suite), 220 (reproduction) | **281** | `mvn test`: `Tests run: 281, Failures: 0, Errors: 0` |
| Unit tests | 147 | **168** | same run |
| Integration tests | 19 | **26** | same run |
| Worked examples | 12 / 13 | **14** | `examples/` directory |
| Java-policy examples | 9 | **10** | Example 14 adds two routing classes |

## Repo documentation updated in the same pass

- `README.md` — `policy.*` table now lists `policy.fidelity`, `policy.fidelity.class`,
  `fidelity.levels`, `fidelity.margin`, `fidelity.minTokens`; extension text names `FidelityPolicy`.
- `docs/configuration.md` — same keys with validation rules and the "runs before admission" note.
- `docs/comparison.md` — the comparison table gained the same five columns as paper Table 1.

## Verification

- `pdflatex -interaction=nonstopmode -halt-on-error main.tex` twice from `paper/`.
- Output: `main.pdf` (47 pages after the GPU capture); `main.log` reports no undefined
  references/citations and no overfull boxes in the Table 1 region. (`latexmk` is unusable here — MiKTeX lacks Perl — so the
  build used `pdflatex` directly against the committed `.bbl` and figures.)

## GPU calibration added from the Kaggle capture

- Raw capture: `examples/calibration/measurements/hf-transformers-t4-2026-11-18.json`.
- Script: `examples/calibration/gpu_benchmark.py` (two runs: 5 reps fixed order, 10 reps shuffled;
  same systematic pattern, so the residual is not warm-up noise).
- Scenario and committed artifacts: `examples/calibration/scenarios/t4-gpu-qwen05b.properties` and
  `examples/calibration/results/t4-gpu-qwen05b/`. The console prints `overall provenance : measured`.
- Fit: 7.9147 TFLOP/s, 33.384 GB/s engine-effective bandwidth (about 10% of the T4's ~320 GB/s HBM),
  one Tesla T4 only despite a T4x2 allocation, no power telemetry.
- Paper edits: abstract and contribution 3 now name both calibrations; §Calibration gained
  `tab:calibration-gpu` and the narrow-label paragraph; §7 no longer says a GPU estimate is absent
  but states the engine/batch gap; the findings table, conclusion and reproduction recipe were
  updated. The 512-token prefill residual (+26.1%) is reported in all of them, not fitted away.
- Calibration README and the root README gained GPU sections with the full validation table and the
  engine-effective-bandwidth caveat.

## SLO aggregation corrected

- `SloChecks.allMet` now ignores objectives that a request did not state; it returns `null` only when
  none of the three was stated. A regression test in `MetricsTest` covers a single-objective request
  that meets or misses its target and a token-pace-only request. Suite: 281 tests, all passing.
- The paper states the rule where goodput is defined and where Example 14 is introduced: an objective
  at zero is not applicable, and a request contributes when the stated targets hold. The comparison
  table narrative carries no flag semantics.
- The Example 14 factorial was regenerated: 6 arms x 4 overheads x 20 seeds. The `served` metric is
  `COMPLETED` and `e2e_met`, so the six-arm grid is unchanged; the goodput columns now reflect the
  stated first-token and end-to-end targets.
- `aggregate.py`, `FINDINGS.md` and the Example 14 README describe the same rule.
- Conclusion: the future-work paragraph now names the missing context-dependent compute curve and
  power telemetry; the calibration paragraph states that the CPU and T4 coefficients belong to their
  named scenarios and must not be mixed. Test counts are 281 throughout.

## Review round 1 – model correctness

- Attention FLOPs now use the query-head width, cache bytes the KV-head width; `ModelProfile.queryDimension()`
  added, all three cost call sites and both calibration scripts updated, GQA unit test added.
- Both calibrations refitted with the corrected arithmetic: CPU 0.0868 TFLOP/s, GPU 7.9147 TFLOP/s and
  33.384 GB/s engine-effective bandwidth. All validation tables, scenarios, captures, artifacts and
  paper numbers were regenerated; the GPU 512-token residual is 26.1% and reported.
- Energy equations now use `H_eff = max(H, t_last)`; utilisation still uses the arrival horizon.
- Context-limit termination now ends in a new `TRUNCATED` state rather than `COMPLETED`, with a test;
  downlink is charged for partial answers. Paper lifecycle text names the five terminal states.
- Test counts are 281 total, 174 unit, 28 integration, 2 invariant, 5 regression, 17 CLI, 55 examples.

## Not changed

- Version wording elsewhere in the paper (e.g. the code-availability tag sentence and the
  reproduction commands naming `docket-1.1.jar`) was left alone; only newly written text avoids
  release framing. Say the word if you want those lines neutralised too.
- No claim from a separate placement paper was imported: Example 14 remains an internal robustness
  check and a worked example, not a revision of an external study's conclusion.
