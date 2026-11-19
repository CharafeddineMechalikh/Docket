#!/usr/bin/env python3
"""Independently computed sharding example matching the appendix equations."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/review_experiments/E19_sharding_worked_example.csv"

P = 124_000_000
L = 24
D = 768
B = 2
W = P * B
KV = 2 * L * 128 * B  # 12 KV heads, head_dim 64 -> Dkv = 128
N = 4
C = 512

rows = []
for T in (1, 2, 4):
    for S in (1, 2):
        if 12 % T:  # KV heads must divide tensor degree
            continue
        TS = T * S
        layers = L // S
        flops = 2 * (P / TS) * N + 4 * layers * (896 / T) * C
        weights = W / TS
        kv_read = KV / TS * C
        kv_write = KV / TS * N
        allreduce = 2 * (T - 1) / T * N * D * B * layers
        handoff = (S - 1) * N * D * B
        total = weights + kv_read + kv_write + allreduce + handoff
        rows.append(dict(T=T, S=S, devices=TS, device_flops=round(flops),
                         aggregate_flops=round(flops * TS), weights=round(weights),
                         kv_read=round(kv_read), kv_write=round(kv_write),
                         allreduce=round(allreduce), handoff=round(handoff),
                         total_bytes=round(total)))
with OUT.open("w", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r)
print("wrote", OUT.relative_to(ROOT))
