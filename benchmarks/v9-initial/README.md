# V9 initial benchmark snapshot

Seed: `2026`

This directory preserves the manifest, JSON ground truth, and report snapshot
for the first 12-case Ojos benchmark.

The synthetic PNG images and per-run V9 output directories are reproducible
artifacts and are intentionally not committed. Regenerate them with:

```bash
ojos-evaluate generate benchmarks/v9-initial/dataset --seed 2026
ojos-evaluate run benchmarks/v9-initial/dataset \
  --output benchmarks/v9-initial/report
```

The committed `report/benchmark.json` is the machine-readable initial result.
It contains execution times for the machine on which it was generated, so
elapsed times are informational rather than portable performance rankings.
