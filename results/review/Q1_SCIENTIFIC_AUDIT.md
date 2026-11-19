# Q1 scientific audit and revision record

## Baseline

- Manuscript before revision: `main(20261119-213452).pdf`, 41 pages.
- Source release used for all reported results: `v1.1.0`, commit `75a3d6dd6e16f6f4a068fbd24402739b2ab3598d`.
- Tests before: 283. Tests after: 286.
- Final manuscript: `paper/main.pdf`, 43 pages; `paper/supplementary.pdf`, 12 pages.
- Numerical checks: 41/41 pass (`scripts/revision_tools/numerical_check.py`).

## Scientific audit findings and resolutions

| Review issue | Severity | Resolution |
| --- | --- | --- |
| No end-to-end validation against a production serving system | Critical | Added explicit scope statement: Kaggle script runs a matched static-batch Transformers loop, but no vLLM/SGLang comparison is claimed. Docket is positioned as an auditable framework, not a production predictor. |
| Batch/context-dependent cost model | Critical | Implemented `ProfileCostModel` (`cost.model=profile-calibrated`) with interpolation and extrapolation warnings. Held-out comparison on 60 T4 points shows batch-one interpolation is worse than the roofline (MAPE 37.9% vs 14.4%); reported as a negative result, not hidden. Artifacts: `E18_profile_comparison.csv`, `E18_profile_heldout.csv`, cross-model grid CSV. |
| Activation reservation conflated with traffic | Critical | Added independent `model.activationTrafficBytesPerSequence`, default 0; memory budget still uses reservation `a`, traffic equations use `b_act`. Reported scenario results unchanged because both activation terms are zero. Unit test added. |
| Tensor/pipeline communication undercounted | Critical | All-reduce charged per resident layer and per token/sequence; pipeline hand-off charged at each of `S-1` boundaries; prefill hand-off scales with chunk length. Loader rejects tensor degrees that do not divide KV-head count. Critical path defined as sequential stages plus hand-offs. Independent worked example `E19_sharding_worked_example.csv` added. |
| Energy validation insufficient | Major | Retained two-level power model; documented that only board-level power has a held-out check and run-level energy remains model output. Introduced no unmeasured phase-dependent power. |
| Disaggregation not factorial | Major | Added replica-ratio sweep (1+3, 2+2, 3+1) on identical hardware (`E20_disagg_ratio.csv`), showing prefill queueing vs TPOT trade-off; resource-normalised comparator retained. |
| Trace context configuration unclear | Major | Paper now states fp16, 80 GiB device, 32,768-token context for Azure/Qwen/BurstGPT, 131,072 for Kimi, 4,096 output cap, no truncation/filtering. |
| Statistical consolidation | Major | 20-seed experiments used for central comparisons; paired CI reported; fixed-arrival fidelity repetitions distinguished. |
| Novelty beyond feature presence | Major | Supplementary comparison table now contrasts execution abstraction, cost model, calibration, validation, reproducibility, accounting, distributed execution and statistical support. |
| Research questions missing | Major | RQ1--RQ4 added to introduction and mapped to evaluation sections. |
| Title/date/metadata | Major | Title changed to "An Auditable Discrete-Event Simulation Framework"; date updated to 19 November 2026. Institutional affiliation remains unavailable and must be supplied at submission. |

## Mathematical specification changes

- $B_{\mathrm{pre}} = W + M_{kv}(p+t) + b_{\mathrm{act}} + C_{\mathrm{pre,comm}}(t)$
- $B_{\mathrm{dec}} = W + \alpha M_{kv}C + M_{kv}n + b_{\mathrm{act}}n + C_{\mathrm{dec,comm}}(n)$
- $C_{\mathrm{pre,comm}}(t) = \frac{2(T-1)}{T}t d_{\mathrm{model}}b_w\frac{L}{S} + (S-1)t d_{\mathrm{model}}b_w$
- $C_{\mathrm{dec,comm}}(n) = \frac{2(T-1)}{T}n d_{\mathrm{model}}b_w\frac{L}{S} + (S-1)n d_{\mathrm{model}}b_w$
- Fleet utilisation retains $\min(1,\sum_j A_j/(RH))$; per-device utilisation uses $H$.

Implementation, tests, documentation and appendix agree on these definitions.

## Remaining limitations

1. No vLLM or SGLang end-to-end comparison was possible in this environment; the matched Transformers script is supplied and the manuscript does not claim production validation.
2. The profile model is only as good as its measured table; batch-one interpolation does not extrapolate to larger batches.
3. Board-level power does not validate request-level energy.
4. Disaggregation remains intra-node with a configured fabric and fixed pool split.
5. The 235% T4 failure remains prominent and is treated as a central finding.
6. Institutional affiliation and final journal formatting must be supplied at submission.

## Verification

- `mvn test`: 286/286.
- `numerical_check.py`: 41/41.
- `main.pdf`: 43 pages, no undefined references.
- `supplementary.pdf`: 12 pages, no undefined references.
