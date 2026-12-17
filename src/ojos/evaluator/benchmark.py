"""Benchmark adapters and comparable V9 configuration runs."""

import time

from .evaluator import evaluate
from .ground_truth import load_ground_truth


def benchmark_configurations(dataset_dir, configurations):
    """Run a benchmark over adapter-callable configurations."""
    dataset_dir = str(dataset_dir)
    results = []
    for configuration in configurations:
        results.append(_benchmark_configuration(dataset_dir, configuration))
    return results


def benchmark_v9(dataset_dir):
    """Benchmark V9 with default parameters."""
    return benchmark_configurations(dataset_dir, [{
        "name": "V9-default",
        "adapter": "ojos-v9",
        "params": {},
    }])


def benchmark_v10(dataset_dir):
    """Benchmark the experimental V10 implementation."""
    return benchmark_configurations(dataset_dir, [{
        "name": "V10-experimental",
        "adapter": "ojos-v10",
        "params": {},
    }])


def benchmark_v10_1(dataset_dir):
    """Benchmark V10.1's globally compatible structural grouping."""
    return benchmark_configurations(dataset_dir, [{
        "name": "V10.1-global",
        "adapter": "ojos-v10.1",
        "params": {},
    }])


def _v9_adapter(image_path, output_dir, params):
    from ojos.core import run

    started = time.perf_counter()
    report = run(image_path, output_dir, **params)
    elapsed = time.perf_counter() - started
    return report, elapsed


def _v10_adapter(image_path, output_dir, params):
    from ojos.v10.pipeline import run

    started = time.perf_counter()
    report = run(image_path, output_dir, **params)
    elapsed = time.perf_counter() - started
    return report, elapsed


def _v10_1_adapter(image_path, output_dir, params):
    from ojos.v10.pipeline import run_v10_1

    started = time.perf_counter()
    report = run_v10_1(image_path, output_dir, **params)
    elapsed = time.perf_counter() - started
    return report, elapsed


def _benchmark_configuration(dataset_dir, configuration):
    import json
    from pathlib import Path

    dataset_dir = Path(dataset_dir)
    adapter_name = configuration["adapter"]
    if adapter_name not in ("ojos-v9", "ojos-v10", "ojos-v10.1"):
        raise ValueError(f"Unsupported benchmark adapter: {adapter_name}")

    with open(dataset_dir / "manifest.json", "r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    cases = []
    elapsed_values = []
    for case_id in manifest["cases"]:
        truth_path = dataset_dir / "ground_truth" / f"{case_id}.json"
        truth = load_ground_truth(truth_path)
        image_path = dataset_dir / "images" / Path(truth["image"]).name
        report_dir = dataset_dir / "_reports" / configuration["name"] / case_id
        if adapter_name == "ojos-v9":
            report, elapsed = _v9_adapter(
                str(image_path), str(report_dir), configuration["params"]
            )
        elif adapter_name == "ojos-v10":
            report, elapsed = _v10_adapter(
                str(image_path), str(report_dir), configuration["params"]
            )
        else:
            report, elapsed = _v10_1_adapter(
                str(image_path), str(report_dir), configuration["params"]
            )
        elapsed_values.append(elapsed)
        cases.append(evaluate(truth, report, elapsed_seconds=elapsed))

    return {
        "schema": "ojos.benchmark.v1",
        "configuration": configuration,
        "dataset": str(dataset_dir),
        "elapsed_seconds": {
            "total": sum(elapsed_values),
            "mean": sum(elapsed_values) / len(elapsed_values) if elapsed_values else 0.0,
        },
        "cases": cases,
    }
