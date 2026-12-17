"""CLI for the independent Ojos evaluator."""

import argparse
import json
from pathlib import Path

from .benchmark import benchmark_configurations
from .reporter import (
    render_comparison_table,
    render_error_images,
    write_json_report,
    write_text_report,
)
from .synthetic_dataset import generate_dataset
from .validation_dataset import generate_validation_dataset


def build_parser():
    parser = argparse.ArgumentParser(
        description="Generate and run the independent Ojos geometric benchmark."
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    generate = subcommands.add_parser("generate", help="Generate a synthetic dataset")
    generate.add_argument("output")
    generate.add_argument("--seed", type=int, default=2026)

    generate_validation = subcommands.add_parser(
        "generate-validation", help="Generate independent validation geometries"
    )
    generate_validation.add_argument("output")
    generate_validation.add_argument("--seed", type=int, required=True)

    run = subcommands.add_parser("run", help="Benchmark configurations")
    run.add_argument("dataset")
    run.add_argument("--output", default="evaluator_output")
    run.add_argument("--h-gap", type=int, default=3)
    run.add_argument("--v-gap", type=int, default=2)
    run.add_argument("--graph-gap", type=int, default=5)
    run.add_argument("--min-area", type=int, default=2)
    run.add_argument("--no-images", action="store_true")
    return parser


def main():
    args = build_parser().parse_args()
    if args.command == "generate":
        dataset = generate_dataset(args.output, seed=args.seed)
        print(json.dumps({"dataset": str(dataset)}, indent=2))
        return
    if args.command == "generate-validation":
        dataset = generate_validation_dataset(args.output, seed=args.seed)
        print(json.dumps({"dataset": str(dataset)}, indent=2))
        return

    configurations = [{
        "name": "V9-h3-v2-g5",
        "adapter": "ojos-v9",
        "params": {
            "h_gap": args.h_gap,
            "v_gap": args.v_gap,
            "graph_gap": args.graph_gap,
            "min_area": args.min_area,
        },
    }, {
        "name": "V9-optimized-tight-gap",
        "adapter": "ojos-v9",
        "params": {
            "h_gap": args.h_gap,
            "v_gap": args.v_gap,
            "graph_gap": 2,
            "min_area": args.min_area,
        },
    }, {
        "name": "V10-experimental",
        "adapter": "ojos-v10",
        "params": {
            "min_area": args.min_area,
        },
    }, {
        "name": "V10.1-global",
        "adapter": "ojos-v10.1",
        "params": {
            "min_area": args.min_area,
        },
    }]
    benchmark_results = benchmark_configurations(args.dataset, configurations)
    output = Path(args.output)
    write_json_report(output, benchmark_results)
    write_text_report(output, benchmark_results)
    render_comparison_table(output, benchmark_results)
    if not args.no_images:
        render_error_images(args.dataset, output / "images", benchmark_results)
    print(json.dumps({"output": str(output), "results": benchmark_results}, indent=2))


if __name__ == "__main__":
    main()
