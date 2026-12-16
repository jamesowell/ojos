# Ojos Evaluator

The evaluator measures geometric behavior independently of the Ojos visual
engine. Synthetic images and JSON ground truth are stored separately.

## Generate a dataset

```bash
ojos-evaluate generate evaluator_data
```

The seed is recorded in `manifest.json`. The generated directory contains:

- `images/`: test images
- `ground_truth/`: expected component and region boxes
- `manifest.json`: ordered case list
- `_reports/`: V9 reports written by benchmark runs

## Run V9

```bash
ojos-evaluate run evaluator_data --output evaluator_output
```

Reports are written to:

- `benchmark.json`: complete machine-readable results
- `benchmark.txt`: readable summary
- `comparison.md`: Markdown table
- `images/`: green reference boxes and red V9 boxes

## Metrics

- **Component precision/recall:** true positives are predicted components
  matched one-to-one with reference components by greedy IoU; false positives
  are unmatched predictions and false negatives are unmatched references.
- **Region precision/recall:** the same greedy correspondence is applied to
  region boxes. Precision is TP / (TP + FP); recall is TP / (TP + FN).
  Matching uses IoU >= 0.5 and sorts candidate matches by IoU descending.
- **False positives/negatives:** detection errors at component and region levels.
- **Incorrect fusion:** one predicted region contains components belonging to
  multiple reference regions.
- **Incorrect split:** one reference region is covered by multiple predictions.
- **Adjusted Rand Index:** grouping similarity over matched components.
- **Elapsed time:** wall-clock time for the engine adapter.

## Limitations

IoU matching is sensitive to small coordinate offsets and is not a pixel-level
segmentation score. ARI is computed only over matched components, so lost
components and noise are reported separately by precision/recall. Synthetic
cases test geometric behavior, not semantic understanding. Do not compare
different dataset versions or seeds using the same aggregate as a benchmark.
