"""Command-line interface for Ojos V9."""

import argparse
import json

from .core import run
from .v10.pipeline import run as run_v10, run_v10_1


def build_parser():
    parser = argparse.ArgumentParser(
        description="Analyze image regions geometrically without OCR."
    )
    parser.add_argument("image", help="Input image path")
    parser.add_argument("--out", default="ojos_v9_out", help="Output directory")
    parser.add_argument("--h-gap", type=int, default=3)
    parser.add_argument("--v-gap", type=int, default=2)
    parser.add_argument("--graph-gap", type=int, default=5)
    parser.add_argument("--min-area", type=int, default=2)
    parser.add_argument(
        "--engine",
        choices=("v9", "v10", "v10.1"),
        default="v9",
        help="Geometric implementation to use (V9 remains the default)",
    )
    return parser


def main():
    args = build_parser().parse_args()
    if args.engine == "v10":
        report = run_v10(args.image, args.out, args.min_area)
    elif args.engine == "v10.1":
        report = run_v10_1(args.image, args.out, args.min_area)
    else:
        report = run(
            args.image,
            args.out,
            args.h_gap,
            args.v_gap,
            args.graph_gap,
            args.min_area,
        )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
