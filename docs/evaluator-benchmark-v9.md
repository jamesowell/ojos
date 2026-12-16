# Initial V9 evaluator benchmark

Date: 2026-12-16

The benchmark used 12 deterministic synthetic cases at seed 2026. It was run
against V9 with three `graph_gap` configurations. The images and JSON ground
truth are generated independently; no OCR or semantic recognition was used.

## Results

| Configuration | Comp P | Comp R | Region P | Region R | ARI | Fusions | Splits |
|---|---:|---:|---:|---:|---:|---:|---:|
| V9-default | 0.629 | 0.787 | 0.396 | 0.417 | 0.636 | 4 | 1 |
| V9-tight-gap (`graph_gap=2`) | 0.629 | 0.787 | 0.380 | 0.542 | 0.727 | 0 | 5 |
| V9-wide-gap (`graph_gap=8`) | 0.629 | 0.787 | 0.479 | 0.500 | 0.636 | 4 | 1 |

The table reports mean precision/recall across cases, not a percentage of
pixels. Component precision and recall are identical for all three
configurations because they do not change component extraction.

## Specific findings

- **Easy and 2x scale cases:** V9 detected components and regions correctly.
- **Nearby independent components:** default and wide gaps created 2 incorrect
  fusions each. The tight gap avoided fusions.
- **Related structures:** the tight gap split related text-like components
  3 times and the related structure once.
- **Horizontal rules:** default and wide gaps incorrectly fused a horizontal
  rule case; tight gap retained the 3 expected regions.
- **Dots and strokes:** V9 produced 1 incorrect split at all tested gaps.
- **Noise:** noise was repeatedly detected as components and regions. The
  tight gap sometimes matched some noisy-region output, but precision remained
  low.
- **4x scale:** V9 lost all reference components in this synthetic case.
- **Fragmented structures:** default and tight gaps lost most components,
  while wide gap recovered the region for the fragmented structure case.

## Recommendations

1. Replace the fixed horizontal graph gap with scale-aware and local estimates.
2. Add row/line inference before component-level graph union.
3. Preserve a `noise_score` or component confidence instead of emitting every
   geometric component as content.
4. Use multi-scale component extraction and verify results across resolutions.
5. Add explicit disconnected-fragment evidence and prohibited-fusion rules.
6. Before optimizing V9, expand the 4x-scale, fragmentation, and noise cases.

## Limitations

The benchmark currently contains 12 synthetic deterministic cases. It does not
measure pixel accuracy, semantic correctness, real-world typography, or
performance across a large corpus. ARI is computed only over matched
components. The 4x-scale failure should be investigated in future work before
changing V9.

## Metric definitions and biases

- Precision is `true positives / (true positives + false positives)`.
- Recall is `true positives / (true positives + false negatives)`.
- IoU is the intersection area divided by the union area of two boxes.
- Region matching is greedy, one-to-one, and requires IoU >= 0.5.
- ARI is applicable only when at least one component is matched; otherwise it
  is reported as not applicable rather than a perfect score.
- Synthetic rectangles can favor axis-aligned segmentation and do not represent
  anti-aliasing, perspective, color, texture, or realistic typography.
- A small dataset can amplify individual fusions or splits. All results are
  comparative evidence for these 12 cases, not an absolute measurement of
  general OJOS vision quality.
