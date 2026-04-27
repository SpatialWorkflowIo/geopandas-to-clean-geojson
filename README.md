# geopandas-to-clean-geojson

Turn a GeoDataFrame (or a GeoJSON file) into clean, web-ready GeoJSON.

This project applies an explicit pipeline aligned with `description.md`:
1. CRS normalization to WGS84 (`EPSG:4326`)
2. Topology-safe simplification
3. Property flattening
4. Output size optimization

## Install

```bash
python -m pip install -e .
```

For development and tests:

```bash
python -m pip install -e ".[dev]"
```

## Quick start (Python API)

```python
import geopandas as gpd
from geopandas_to_clean_geojson import CleanOptions, clean_geodataframe, write_geojson

gdf = gpd.read_file("data/input.geojson")
options = CleanOptions(
	simplify_tolerance=0.0005,
	coordinate_precision=6,
)

feature_collection = clean_geodataframe(gdf, options)
write_geojson(feature_collection, "data/output.clean.geojson", options=options)
```

## Quick start (CLI)

```bash
clean-geojson data/input.geojson -o data/output.clean.geojson
```

Print to stdout instead of writing a file:

```bash
clean-geojson data/input.geojson --simplify 0.0005 --precision 5
```

## One-command demo

This repo includes a tiny dataset at `examples/data/input.geojson`.
Run the demo script to produce cleaned output at `examples/output/output.clean.geojson`:

```bash
./scripts/demo.sh
```

Fallback:

```bash
python scripts/demo.py
```

The demo prints:
- input/output file paths
- input/output size in bytes
- first feature properties after flattening

## Examples

### Example: flatten nested properties

Input properties:

```json
{
  "name": "Parcel A",
  "meta": {
	"owner": "City",
	"tax": {
	  "year": 2026,
	  "paid": true
	}
  }
}
```

Output properties (`flatten_separator="."`):

```json
{
  "name": "Parcel A",
  "meta.owner": "City",
  "meta.tax.year": 2026,
  "meta.tax.paid": true
}
```

### Example: keep null fields

By default, null properties are dropped to reduce payload size.

```python
from geopandas_to_clean_geojson import CleanOptions

options = CleanOptions(drop_null_properties=False)
```

### Example: pretty output for debugging

```bash
clean-geojson data/input.geojson -o data/output.pretty.geojson --indent 2
```

## API reference

- `CleanOptions(...)`: all pipeline options in one dataclass.
- `clean_geodataframe(gdf, options=None) -> dict`: run full pipeline on a GeoDataFrame.
- `clean_file(input_path, output_path=None, options=None, indent=None) -> dict`: read, clean, optionally write.
- `serialize_geojson(feature_collection, options=None, indent=None) -> str`: serialize to JSON text.
- `write_geojson(feature_collection, output_path, options=None, indent=None) -> Path`: write to disk.

## Development

Run tests with coverage:

```bash
python -m pytest
```

## About Spatial Workflow 

[Spatial Workflow ](https://spatialworkflow.io/)is a structured approach to working with GIS using Python, focused on building reproducible and efficient geospatial pipelines. It covers core [Foundations](https://spatialworkflow.io/foundation)
—from environments and data handling to spatial libraries—applies them in practical [Tasks](https://spatialworkflow.io/tasks)
 such as analysis, automation, and data processing, and addresses common pitfalls through targeted [Troubleshooting](https://spatialworkflow.io/troubleshooting)
. The goal is to provide a clear, modular workflow that scales from exploratory work to production-ready geospatial solutions.