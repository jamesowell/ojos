"""JSON, text, and image rendering for evaluator reports."""

import json
from pathlib import Path

from PIL import Image, ImageDraw


def aggregate(results):
    """Aggregate benchmark case metrics without hiding failed cases."""
    cases = results["cases"]
    difficulty = {}
    for case in cases:
        level = case["difficulty"]
        difficulty.setdefault(level, []).append(case)

    def mean(level_cases, getter):
        values = [getter(case) for case in level_cases]
        values = [value for value in values if value is not None]
        return sum(values) / len(values) if values else 0.0

    return {
        "configuration": results["configuration"]["name"],
        "case_count": len(cases),
        "total_elapsed_seconds": results["elapsed_seconds"]["total"],
        "component_precision": mean(
            cases, lambda case: case["detection"]["components"]["precision"]
        ),
        "component_recall": mean(
            cases, lambda case: case["detection"]["components"]["recall"]
        ),
        "region_precision": mean(cases, lambda case: case["detection"]["regions"]["precision"]),
        "region_recall": mean(cases, lambda case: case["detection"]["regions"]["recall"]),
        "adjusted_rand_index": mean(cases, lambda case: case["grouping"]["adjusted_rand_index"]),
        "incorrect_fusions": sum(case["grouping"]["incorrect_fusions"] for case in cases),
        "incorrect_splits": sum(case["grouping"]["incorrect_splits"] for case in cases),
        "missing_components": sum(case["errors"]["missing_components"] for case in cases),
        "noise_components": sum(case["errors"]["noise_components"] for case in cases),
        "missing_regions": sum(case["errors"]["missing_regions"] for case in cases),
        "noise_regions": sum(case["errors"]["noise_regions"] for case in cases),
        "by_difficulty": {
            level: {
                "case_count": len(level_cases),
                "component_precision": mean(
                    level_cases, lambda case: case["detection"]["components"]["precision"]
                ),
                "component_recall": mean(
                    level_cases, lambda case: case["detection"]["components"]["recall"]
                ),
                "region_precision": mean(
                    level_cases, lambda case: case["detection"]["regions"]["precision"]
                ),
                "region_recall": mean(
                    level_cases, lambda case: case["detection"]["regions"]["recall"]
                ),
            }
            for level, level_cases in difficulty.items()
        },
    }


def write_json_report(output_dir, benchmark_results):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "ojos.benchmark_report.v1",
        "benchmarks": benchmark_results,
        "summaries": [aggregate(result) for result in benchmark_results],
    }
    (output / "benchmark.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def write_text_report(output_dir, benchmark_results):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    lines = ["OJOS benchmark report", ""]
    for result in benchmark_results:
        summary = aggregate(result)
        lines.extend([
            f"Configuration: {summary['configuration']}",
            f"Cases: {summary['case_count']}",
            f"Component precision: {summary['component_precision']:.3f}",
            f"Component recall: {summary['component_recall']:.3f}",
            f"Region precision: {summary['region_precision']:.3f}",
            f"Region recall: {summary['region_recall']:.3f}",
            f"Adjusted Rand Index: {summary['adjusted_rand_index']:.3f}",
            f"Incorrect fusions: {summary['incorrect_fusions']}",
            f"Incorrect splits: {summary['incorrect_splits']}",
            f"Missing components: {summary['missing_components']}",
            f"Noise components: {summary['noise_components']}",
            f"Missing regions: {summary['missing_regions']}",
            f"Noise regions: {summary['noise_regions']}",
            f"Elapsed seconds: {summary['total_elapsed_seconds']:.6f}",
            "",
        ])
    (output / "benchmark.txt").write_text("\n".join(lines), encoding="utf-8")
    return "\n".join(lines)


def render_comparison_table(output_dir, benchmark_results):
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    lines = ["| Configuration | Comp P | Comp R | Region P | Region R | ARI | Fusions | Splits |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for result in benchmark_results:
        summary = aggregate(result)
        lines.append(
            f"| {summary['configuration']} | "
            f"{summary['component_precision']:.3f} | {summary['component_recall']:.3f} | "
            f"{summary['region_precision']:.3f} | {summary['region_recall']:.3f} | "
            f"{summary['adjusted_rand_index']:.3f} | "
            f"{summary['incorrect_fusions']} | {summary['incorrect_splits']} |"
        )
    (output / "comparison.md").write_text("\n".join(lines), encoding="utf-8")
    return "\n".join(lines)


def render_error_images(dataset_dir, output_dir, benchmark_results):
    """Overlay reference regions in green and V9 predicted regions in red."""
    dataset = Path(dataset_dir)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    generated = []
    for result in benchmark_results:
        configuration_name = result["configuration"]["name"]
        for case in result["cases"]:
            truth_path = dataset / "ground_truth" / f"{case['case']}.json"
            truth = json.loads(truth_path.read_text(encoding="utf-8"))
            image_path = dataset / "images" / Path(truth["image"]).name
            report_path = (
                dataset / "_reports" / configuration_name / case["case"]
                / (
                    "v10_1_report.json"
                    if "V10.1" in configuration_name
                    else ("v10_report.json" if "V10" in configuration_name else "v9_report.json")
                )
            )
            if not report_path.exists():
                continue
            engine_report = json.loads(report_path.read_text(encoding="utf-8"))
            image = Image.open(image_path).convert("RGB")
            draw = ImageDraw.Draw(image)
            for region in truth["regions"]:
                x0, y0, x1, y1 = region["box"]
                draw.rectangle((x0, y0, x1, y1), outline=(0, 170, 0), width=2)
            for region in engine_report.get("groups", []):
                draw.rectangle(
                    (region["x0"], region["y0"], region["x1"], region["y1"]),
                    outline=(220, 30, 30),
                    width=2,
                )
            target = output / f"{configuration_name}_{case['case']}.png"
            image.save(target)
            generated.append(str(target))
    return generated
