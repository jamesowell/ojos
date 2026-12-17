# V10 experimental benchmark

Seed: `2026`

This benchmark compares V9 default, V9 with the tight-gap configuration
identified in the initial investigation, and the experimental V10 pipeline
against the same 12 synthetic ground-truth cases.

Generate and rerun:

```bash
ojos-evaluate generate benchmarks/v10-experimental/dataset --seed 2026
ojos-evaluate run benchmarks/v10-experimental/dataset \
  --output benchmarks/v10-experimental/report
```

Machine-readable metrics, text summary, comparison table, and visual overlays
are under `report/`.

## Initial result

| Configuration | Comp P | Comp R | Region P | Region R | ARI | Fusions | Splits |
|---|---:|---:|---:|---:|---:|---:|---:|
| V9-default | 0.629 | 0.787 | 0.396 | 0.417 | 0.636 | 4 | 1 |
| V9-optimized-tight-gap | 0.629 | 0.787 | 0.380 | 0.542 | 0.727 | 0 | 5 |
| V10-experimental | 0.951 | 0.951 | 0.972 | 0.972 | 1.000 | 0 | 0 |

V10 improves component and region metrics on this dataset and eliminates both
incorrect fusion and incorrect split counts. This is one reproducible synthetic
dataset, not a claim of real-world superiority.

## Recommendation

V10 has evidence to merit further validation, but it should remain experimental
until it is tested on a larger independent corpus and real images. Promote V10
only after that external evaluation reproduces the gains without materially
reducing detection.
