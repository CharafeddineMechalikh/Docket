# Internal KV-cache fragmentation by block size

`ResourceSample` now records `useful_tokens` (tokens actually cached by running sequences) beside
`reserved_tokens` (allocated block capacity). The difference is the internal fragmentation from
whole-block rounding. Re-running the loaded scenario's block-size sweep with this counter gives, on
one repetition, 59 samples per block size:

| Tokens per block | Mean wasted tokens | Max wasted tokens | Mean allocation efficiency |
|---:|---:|---:|---:|
| 8  | 169.8 | 1,627 | 0.988 |
| 16 | 193.2 | 647   | 0.986 |
| 32 | 294.5 | 781   | 0.979 |

Larger blocks waste more per allocation on average (0.979 efficiency at 32 vs 0.988 at 8), but the
maximum waste is not monotone: the 8-token run reaches 1,627 wasted tokens because its cache fills
with many more small reservations. The effect is around one percent across this range, consistent
with the paper's statement that block size is second order at this pool size. The counter is now in
`samples.csv` for every run, so the reader can recompute these values from committed artifacts.
