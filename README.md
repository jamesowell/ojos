# ojos

**Ojos** is an experiment in geometric artificial-intelligence vision. It
analyzes image structure and produces region candidates without OCR, character
prediction, language models, or CAPTCHA solving.

## Main implementation

The primary implementation is **V9**. It builds connected components from a
binary image, links nearby components into a region graph, and exports masks,
overlays, candidate crops, a contact sheet, and a JSON report.

V7 and V8 remain in [`archive/`](archive/) as historical implementations that
are useful for studying how the project evolved.

## Installation

Requires Python 3.10 or newer.

```bash
python -m pip install .
```

For a development installation:

```bash
python -m pip install -e .
```

## Usage

Analyze an image and write V9 output files:

```bash
ojos image.png --out ojos_output
```

Or run the package module:

```bash
python -m ojos image.png --out ojos_output
```

The generated report is written to `ojos_output/v9_report.json`.

Run the experimental V10 pipeline explicitly:

```bash
ojos image.png --out ojos_v10_output --engine v10
```

V10 writes `v10_report.json` and keeps V9 unchanged as the default.

V10.1's global-compatibility grouping is also opt-in:

```bash
ojos image.png --out ojos_v10_1_output --engine v10.1
```

## Repository layout

- `src/ojos/` - V9 implementation and command-line interface
- `src/ojos/evaluator/` - independent synthetic benchmark and metrics
- `archive/` - historical V7 and V8 implementations
- `tests/` - automated tests
- `examples/` - sample inputs and usage
- `docs/` - project documentation

## Evaluator

Generate and run the independent synthetic benchmark:

```bash
ojos-evaluate generate evaluator_data --seed 2026
ojos-evaluate run evaluator_data --output evaluator_output
```

See [`docs/evaluator.md`](docs/evaluator.md) for metrics and limitations.
The initial reproducible report is archived in
[`benchmarks/v9-initial/report/`](benchmarks/v9-initial/report/).

## Limitations

Ojos identifies geometric regions only. It does not verify characters or
interpret text. Nearby characters may merge and fragmented strokes may split.
