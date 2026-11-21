# Seed-derivation, PRNG and statistical-terminology audit

Date: 21 November 2026. Triggered by the `main(8).pdf` review: Section 5.2 called the repetition
streams "independent" and said standard errors were measured "across seeds", while the experiment
actually uses index-salted repetitions of **one** base seed.

## 1. What the code actually does (verified, not assumed)

The PRNG and the seed mixer are **not** in the Docket source tree: they live in the pinned Maven
dependency `io.github.charafeddinemechalikh:pureedgesim:6.1` (`pom.xml:23`, `:158–164`), class
`com.mechalikh.pureedgesim.distribution.Randomness`. The dependency JAR actually resolved on this
machine was disassembled with `javap -c -p`.

Docket side (`src/main/java/com/mechalikh/docket/experiment/Experiment.java:95–100`):

```java
long seed = scenario.getSeed();
Randomness.setSeed(seed);          // base seed, same for every repetition
Randomness.beginScenario(repetition);  // 1-based index used as a salt
```

- Base seed: `experiment.seed`, default 1, parsed as `double` then cast to `long` (`Scenario.java:231`).
- Repetition index: 1-based loop counter (`Experiment.java:83–85`), rejected if `< 1` (`:96–97`).
- PRNG: `java.util.Random`, constructed inside `Randomness.getRandom()` as
  `new java.util.Random(mix(seed, salt))` and cached in a `ThreadLocal`. The unseeded
  `SecureRandom` fallback is never taken because Docket always calls `setSeed` first.
- Bytecode of `Randomness.mix(long a, long b)` (constants read from the constant pool):

```
z = a ^ (b * C1);  z ^= z >>> 33;  z *= C2;  z ^= z >>> 33;
C1 = 0x9E3779B97F4A7C15L   (= -7046029254386353131)
C2 = 0xFF51AFD7ED558CCD    (= -49064778989728563)
```

  i.e. a splitmix64-style XOR–multiply–shift (MurmurHash3 fmix64 finalizer) hash — **not** simple
  `seed + index`. The two constants and the operation order were independently re-verified with
  `javap` during this audit.

- Sampler binding: a PureEdgeSim `Distribution` captures the thread's `Random` when created;
  `WorkloadPlan.copyForRun()` rebuilds prompt/output-length samplers each repetition
  (`WorkloadPlan.java:689–722`), and `WorkloadSource.exponentialDelay()` / `jitterSampler()`
  bind the inter-arrival and jitter samplers (`WorkloadSource.java:237–242`, `:334–341`). The
  sampler-binding-count delta is recorded in `summary.csv` (`Experiment.java:105, 132`).
- Distinctness / reproducibility: `mix` is a composition of bijections on 64-bit words, hence
  injective in the index. `java.util.Random` uses only the low 48 bits (`(s ^ 0x5DEECE66D) &
  (2^48−1)`), so collision was checked explicitly: for base seeds 1, 7 and 2024 and indices 1–20,
  both the 64-bit mixed seeds and the resulting 48-bit `Random` states are distinct (no collisions).
  Integration tests verify that the same index reproduces its stream and different indices differ
  (`ExperimentIntegrationTest.java:51–90`); `ScenarioRegressionTest.java:65–80` pins the binding
  count at 3.
- Common random numbers are obtained by running both arms with the same base seed and the same
  repetition count (`scripts/review_experiments.py:27–32, 74–82`), so matched indices receive
  matched mixed seeds.

## 2. Corrections applied

| Location | Change |
|---|---|
| p. 23, §5.2 | "different repetitions explore independent streams" → replaced by the exact mechanism: base seed `S`, one-based index `r`, `java.util.Random` via PureEdgeSim 6.1 `Randomness`, and the exact mixer `MIX(S,r)=g(g(S⊕rC₁)C₂)` with both constants. Added the explicit caveat: distinct streams establish reproducibility, not statistical independence; the `t`-based intervals treat repetitions as exchangeable experimental replicates, an assumption of the analysis. |
| p. 23, §5.2 | "Independent repetitions are the different random streams the repetition index salts, which is what the standard errors across seeds measure" → the reviewer's wording: repetition-level variation from distinct index-derived streams; standard errors computed across run-level statistics, not individual requests. |
| p. 24, §6 | "independent repetition-level run statistics" → "repetition-level run statistics generated using distinct index-derived pseudorandom streams"; one-base-seed clarification retained. |
| p. 25, §6.3 | "20-seed interval" → "20-repetition confidence interval"; "paired 20-seed comparison" → "paired 20-repetition comparison"; "paired seed differences" → "paired repetition-level differences". |
| §6.1, abstract, §6.10–6.12, captions, supplement | Remaining "20-seed" phrasing → "20-repetition" for consistency; Table 9 caption "independent workload samples" → "distinct workload samples". Filenames such as `E16_sensitivity_20seeds.csv` are unchanged. |
| Kept as-is | The two statements that fixed-arrival trace replays are **not** independent workload samples (pp. 26–27) — these are correct and were praised in the review. |

No number, seed, configuration, result, or scientific claim changed.

## 3. Verification

- `main.pdf`: **42 pages**, clean compile, no undefined references/citations; pages 23–25 rendered
  and visually inspected (formula glyphs, reflow, paragraph breaks all correct); Table 14 on p. 30
  still shows the shortened labels with unchanged values.
- `supplementary.pdf`: **16 pages**, clean compile.
- `numerical_check.py`: **43/43**; `final_artifact_audit.py`: **73/73**; `final_integrity.py`:
  38/38 citations, RQ1–RQ4, horizon wording and release commit present.
- Independent `javap` disassembly confirms the documented mixer constants and operation order;
  explicit collision check confirms distinct streams for the indices actually used.

**Status: terminology and documentation aligned; ready for final PDF quality assurance.**
