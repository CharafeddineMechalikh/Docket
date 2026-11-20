# E6 — resource-normalized disaggregation

`examples/13-prefill-decode-disaggregation/scenarios/ex13-resource-normalized.properties` offers the
aggregate resources of the four-device specialised deployment on ONE colocated device: 330 TFLOP/s,
10,750 GB/s, 264 GiB, 1,550 W active. Against `ex13-pd-heterogeneous.properties` (1 compute + 3
bandwidth cards) on the same workload and seed.

## Raw artifacts

The comparator was re-run from the committed scenario with its declared `experiment.repetitions=3`,
seed 1, producing per-repetition rows and per-request tables under:

```
results/review_experiments/raw/e6-resource-normalized/ex13-resource-normalized/
    summary.csv              # one row per repetition (3 rows)
    config.txt, slo.csv
    rep01..rep03/requests.csv, requests.jsonl, samples.csv
```

Reproduce from the repository root after `mvn -q test-compile`:

```
java -cp "target/classes;target/lib/*" com.mechalikh.docket.cli.Main \
  -o results/review_experiments/raw/e6-resource-normalized \
  examples/13-prefill-decode-disaggregation/scenarios/ex13-resource-normalized.properties
```

## Statistics

All four deployment rows in the manuscript table use the **same statistic**: the mean over three
repetitions of each per-repetition summary value, with identical offered traffic (mean 1,464.67 per
run). No row is a single run, and the table reports no uncertainty intervals.

| Deployment | Completed (mean of 3) | Goodput | TTFT p99 (mean of 3) | Energy (mean of 3) |
|---|---:|---:|---:|---:|
| Colocated, equal aggregate budget | 1,462.67 | 0.9986 | 0.0837 s | 363,384 J (100.9 Wh) |
| Disaggregated, specialised (4 cards) | 1,459.67 | 0.9966 | 0.2715 s | 350,778 J (97.4 Wh) |

Earlier versions of this note quoted rep 1 only (1,452 completions, 0.082 s p99, 361,414 J) alongside
a three-repetition mean for the specialised row; that mixture of statistics is retired. The raw
`summary.csv` files for all four deployments now support the same three-repetition mean.

The colocated device matches or beats the specialised four-card deployment on latency at the same
aggregate compute, bandwidth, memory and power, with slightly higher energy because its single batch
loop never idles a pool. This does **not** show that disaggregation is useless: the specialised fleet
pays a store-and-forward fabric hop and a fixed four-way split, while the aggregated device is an
artificial single card with all resources in one place. It shows that the latency win reported in
Example 13 is partly a resource-budget effect, not purely an architectural one. The paper keeps the
original four-device comparison as a device-count study and reports this row as a boundary check.
