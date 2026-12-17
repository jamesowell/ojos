# OJOS V10: spatial relations and multiscale analysis

V10.1 is an experimental follow-up that retains V10's detector and explicit
relations while changing only structural grouping. See
[`v10.1-global-grouping.md`](v10.1-global-grouping.md) for the complete-link
compatibility policy and independent validation results.

## Architecture

V10 separates the following stages:

1. **Detection:** Otsu thresholding, rule projection, and connected-component
   extraction.
2. **Geometric features:** bounds, centers, area, aspect ratio, fill ratio,
   and multiscale support.
3. **Spatial relations:** left/right, above/below, alignment, overlap,
   containment, relative distance, continuity, and scale ratio.
4. **Compatibility:** pair-level evidence and a conservative compatibility
   score. Relations remain structured; they are not collapsed at extraction.
5. **Structural grouping:** conservative union only at compatible edges.
   Isolated pairs are not promoted to structures by a small gap alone.
6. **Presentation:** region boxes, candidate crops, overlays, and a JSON report.

V9 is not modified by V10 and remains the default.

## Spatial relation policy

The implementation does not use character or language prediction. It also
does not use ground truth during inference. The main guarded cases are:

- Tall horizontally aligned components merge only in multi-component runs.
- Narrow components can support vertical edge continuity.
- Containment and extreme scale differences reduce compatibility.
- Shared multiscale evidence reinforces, but never creates, a connection.
- Transitive chains are not assumed: a pair needs direct compatible evidence,
  and isolated pairs or distant components are preserved.

## Multiscale policy

V10 analyzes 0.5x, 1.0x, and 2.0x masks. Scales are evidence, not independent
final predictions:

- Original-scale components define the report and metric matching.
- Reduced and enlarged masks provide stability support.
- Upscaling is not treated as creation of information.
- An enlarged or reduced detection does not override a missing original
  component.

The benchmark shows that multiscale support is small in these synthetic cases;
the primary gain is conservative original-scale detection and grouping.

## Failures and limitations

V10 may still fail where geometry is genuinely ambiguous. It cannot distinguish
all nearby independent structures from related structures without semantic
information. It may split dot/stroke or fragmented structures if continuity
evidence is weak. Rule removal is projection-based and can misidentify dense
rules or near-long lines. Synthetic metrics do not measure real typography,
perspective, anti-aliasing, color, texture, or pixel-level segmentation.

## Reproducibility

```bash
ojos-evaluate generate benchmarks/v10-experimental/dataset --seed 2026
ojos-evaluate run benchmarks/v10-experimental/dataset \
  --output benchmarks/v10-experimental/report
```

The benchmark uses the same manifest and JSON ground truth for V9 and V10.
