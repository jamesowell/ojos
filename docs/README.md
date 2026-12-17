# Ojos V9

V9 is the active implementation. It does not recognize text or solve CAPTCHAs.
It performs a geometric pipeline:

1. Convert the input to grayscale and generate an Otsu binary mask.
2. Repair short horizontal and vertical gaps.
3. Remove long horizontal rules from the region-analysis mask.
4. Extract connected components.
5. Link components by horizontal proximity and vertical alignment.
6. Export region groups, candidate crops, and a JSON report.

V7 and V8 are preserved under `archive/` for historical study.

An experimental V10 architecture is documented in
[`v10-relations-and-multiscale.md`](v10-relations-and-multiscale.md). V10 is
opt-in and does not replace V9 as the main implementation.
