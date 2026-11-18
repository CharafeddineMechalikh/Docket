# E6 — resource-normalized disaggregation

`ex13-resource-normalized.properties` offers the aggregate resources of the four-device specialised
deployment on ONE colocated device: 330 TFLOP/s, 10,750 GB/s, 264 GiB, 1,550 W active. Against
`ex13-pd-heterogeneous.properties` (1 compute + 3 bandwidth cards) on the same workload and seed:

| Deployment | Completed | Goodput | TTFT p99 (s) | TPOT p99 (s) | E2E p99 (s) | Energy (J) |
|---|---:|---:|---:|---:|---:|---:|
| Colocated, equal aggregate budget | 1,452 | 0.998 | 0.082 | 0.0025 | 0.661 | 361,414 |
| Disaggregated, specialised (4 cards) | 1,450 | 0.997 | 0.271 | 0.0043 | 1.589 | 353,356 |

The colocated device matches or beats the specialised four-card deployment on every latency metric
at the same aggregate compute, bandwidth, memory and power, with slightly higher energy because its
single batch loop never idles a pool. This does **not** show that disaggregation is useless: the
specialised fleet pays a 40 ms-class fabric hop and a fixed four-way split, while the aggregated
device is an artificial single card with all resources in one place. It shows that the latency win
reported in Example 13 is partly a resource-budget effect, not purely an architectural one. The
paper states this boundary and keeps the original four-device comparison as a device-count study.
