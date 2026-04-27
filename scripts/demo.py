from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


def main() -> int:
    input_path = ROOT / "examples" / "data" / "input.geojson"
    output_path = ROOT / "examples" / "output" / "output.clean.geojson"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        from geopandas_to_clean_geojson import CleanOptions, clean_file
    except Exception as exc:
        print(
            "Demo failed: project package is not importable. "
            "Restore source files in 'src/geopandas_to_clean_geojson' and install dependencies.",
            file=sys.stderr,
        )
        print(f"Import error: {exc}", file=sys.stderr)
        return 1

    options = CleanOptions(simplify_tolerance=0.0, coordinate_precision=6)

    try:
        cleaned = clean_file(input_path, output_path=output_path, options=options, indent=2)
    except RuntimeError as exc:
        print(f"Demo failed: {exc}", file=sys.stderr)
        return 1

    input_size = input_path.stat().st_size
    output_size = output_path.stat().st_size
    first_properties = cleaned.get("features", [{}])[0].get("properties", {})

    print("Demo complete.")
    print(f"Input:  {input_path}")
    print(f"Output: {output_path}")
    print(f"Input size:  {input_size} bytes")
    print(f"Output size: {output_size} bytes")
    print("First feature properties after flattening:")
    print(json.dumps(first_properties, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

