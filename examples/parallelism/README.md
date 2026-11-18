# Example: tensor and pipeline parallelism

## Intention

The default deployment places one whole model on one device. This example shows the two ways one
model can instead be spread over several devices, and prices both through the same roofline:

- **tensor parallelism** (`model.tensorParallelSize=n`) shards every layer over `n` devices. Each
  device holds `1/n` of the weights and key-value tensors and performs `1/n` of the arithmetic, then
  pays a ring all-reduce of `2(n-1)/n` hidden activations per step.
- **pipeline parallelism** (`model.pipelineStages=s`) cuts the layer stack into `s` consecutive
  stages. Each stage holds `1/s` of the layers and their cache and pays a point-to-point hand-off
  of one hidden activation per sequence to the next stage.

The two axes multiply: `tensorSize * pipelineStages` devices hold one logical model. The defaults
are one on each axis, so every other scenario in the repository is unchanged.

## What is modelled

The arithmetic is the same roofline as the rest of Docket, applied to the shard a device holds.
For a prefill of `t` tokens after `p` cached tokens, the per-device work is

```
F = 2 * (P / T / S) * t
  + 4 * (L / S) * (Dq / T) * (t*p + t(t+1)/2)
```

with `T` tensor shards and `S` pipeline stages. The per-device bytes are the sharded weights and
KV cache plus the collective traffic (all-reduce for `T > 1`, stage hand-off for `S > 1`). Decode
uses the same division with the batch's context total. An uneven split is refused at load time:
`hiddenDimension` must be divisible by `T` and `layers` by `S`.

The model is analytical and uncalibrated here, exactly as the other synthetic examples. The
communication is charged at the device bandwidth: this is a first-order estimate of an
NVLink-class fabric, not a measured interconnect. A scenario that names a real fabric can be
added once such measurements exist.

## Running it

```bash
mvn -q test-compile
java -cp "target/classes;target/test-classes;target/lib/*" \
    com.mechalikh.docket.cli.Main -r 3 \
    examples/parallelism/scenarios/tensor2-pipeline2.properties
```

The scenario compares the plain loop with a `2 x 2` layout: four devices hold one model, each
serving a quarter of the weights and cache, with all-reduce and hand-off charged per step. The
console prints the parallelism line on the sharded run and omits it on the plain one.
