# V10.1 development experiments

These runs use the original seed-2026, 12-case development benchmark. They
were used to iterate on V10.1 before validation parameters were frozen.

| Run | Region P/R | ARI | Fusions | Splits | Note |
|---|---:|---:|---:|---:|---|
| V10 legacy | 0.972 / 0.972 | 1.000 | 0 | 0 | Existing grouping reference |
| V10.1 round 1 | 0.917 / 0.931 | 1.000 | 0 | 0 | Scale veto split the dot/stem case |
| V10.1 round 2 | 0.972 / 0.972 | 1.000 | 0 | 0 | Vertical-continuity exception restored the case |

Round 1's `06_dots_and_strokes` region precision/recall fell to 0.333/0.500.
The adjustment was made on development data only. Both machine-readable
rounds, text summaries, and comparison tables are retained in their respective
directories. Round 2 matched legacy V10 on this development benchmark; that is
not evidence of an independent validation improvement.
