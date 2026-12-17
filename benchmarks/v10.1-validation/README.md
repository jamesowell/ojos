# V10.1 independent validation

This holdout uses 11 geometric cases per seed, with geometry patterns distinct
from the 12-case seed-2026 development set. Seeds `7319` and `19031` vary the
layout offsets and seeded noise. Both use the same case templates, so these
two runs are repeated seeded samples, not two independent sources of real
images.

Generate and run each set:

```bash
ojos-evaluate generate-validation benchmarks/v10.1-validation/seed-7319/dataset \
  --seed 7319
ojos-evaluate run benchmarks/v10.1-validation/seed-7319/dataset \
  --output benchmarks/v10.1-validation/seed-7319/report

ojos-evaluate generate-validation benchmarks/v10.1-validation/seed-19031/dataset \
  --seed 19031
ojos-evaluate run benchmarks/v10.1-validation/seed-19031/dataset \
  --output benchmarks/v10.1-validation/seed-19031/report
```

The comparison command evaluates the same cases and ground truth with V9
default, V9 tight-gap, legacy V10, and V10.1. Ground truth is loaded only by
the evaluator. PNG inputs are reproducibly generated and are not tracked
because the repository-wide `.gitignore` excludes `*.png`.

## Frozen results

| Seed | Configuration | Comp P/R | Region P/R | ARI | Fusions | Splits |
|---|---|---:|---:|---:|---:|---:|
| 7319 | V9 default | 0.556 / 0.645 | 0.417 / 0.500 | 0.875 | 0 | 1 |
| 7319 | V9 tight-gap | 0.556 / 0.645 | 0.143 / 0.182 | 0.375 | 0 | 8 |
| 7319 | V10 legacy | 1.000 / 1.000 | 0.523 / 0.591 | 0.518 | 0 | 9 |
| 7319 | V10.1 global | 1.000 / 1.000 | 0.523 / 0.591 | 0.518 | 0 | 9 |
| 19031 | V9 default | 0.556 / 0.645 | 0.417 / 0.500 | 0.875 | 0 | 1 |
| 19031 | V9 tight-gap | 0.556 / 0.645 | 0.143 / 0.182 | 0.375 | 0 | 8 |
| 19031 | V10 legacy | 1.000 / 1.000 | 0.523 / 0.591 | 0.518 | 0 | 9 |
| 19031 | V10.1 global | 1.000 / 1.000 | 0.523 / 0.591 | 0.518 | 0 | 9 |

V10.1 and legacy V10 have identical per-case metrics on both validation runs:
the global constraint passes the targeted chain test but did not change
grouping on this holdout. V10 detects every reference component here, but
grouping remains weak: both V10 modes split 9 reference regions, with ARI
0.518. The V9 tight-gap setting also regresses sharply outside development,
consistent with parameter overfitting.

These are synthetic axis-aligned scenes with one family of templates and
seeded point noise. They do not establish real-world performance. ARI is
computed only on matched components; fusion/split counts are likewise
conditional on matched detections. See each seed's `report/benchmark.json` for
full case-level metrics. The frozen V9/V10/V10.1 parameters are documented in
`docs/v10.1-global-grouping.md`.

## Recommendation

Keep V10.1 experimental. Its complete-link check passes the adversarial
three-node unit test and preserves development fragments after the documented
continuity exception, but it produced no measurable grouping change against
legacy V10 on either holdout. Both V10 modes still split nine validation
regions. This supports continuing targeted research, not promoting V10.1 or
replacing V9 as the stable default. A larger independent corpus with varied
real-image geometry is needed before a production recommendation.
