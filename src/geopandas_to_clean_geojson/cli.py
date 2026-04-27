from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .core import CleanOptions, clean_file, serialize_geojson


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="clean-geojson",
        description="Convert GeoDataFrame-compatible files to clean, web-ready GeoJSON.",
    )
    parser.add_argument("input", help="Input path (anything GeoPandas can read)")
    parser.add_argument("-o", "--output", help="Output GeoJSON path; if omitted, prints to stdout")
    parser.add_argument("--simplify", type=float, default=0.0, help="Topology-safe simplify tolerance")
    parser.add_argument("--precision", type=int, default=6, help="Coordinate precision for output")
    parser.add_argument("--flatten-separator", default=".", help="Separator used for nested property keys")
    parser.add_argument(
        "--keep-null-properties",
        action="store_true",
        help="Keep properties with null values (dropped by default)",
    )
    parser.add_argument(
        "--keep-empty-properties",
        action="store_true",
        help="Keep empty properties objects (removed by default)",
    )
    parser.add_argument("--indent", type=int, default=None, help="Pretty-print JSON with indentation")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    options = CleanOptions(
        simplify_tolerance=args.simplify,
        coordinate_precision=args.precision,
        flatten_separator=args.flatten_separator,
        drop_null_properties=not args.keep_null_properties,
        drop_empty_properties=not args.keep_empty_properties,
    )

    output_path = Path(args.output) if args.output else None
    cleaned = clean_file(args.input, output_path=output_path, options=options, indent=args.indent)

    if output_path is None:
        print(serialize_geojson(cleaned, options=options, indent=args.indent))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

