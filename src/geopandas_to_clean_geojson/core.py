from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

WGS84_EPSG = 4326


@dataclass(frozen=True)
class CleanOptions:
    """Configuration for producing web-ready GeoJSON."""

    simplify_tolerance: float = 0.0
    coordinate_precision: int = 6
    flatten_separator: str = "."
    drop_null_properties: bool = True
    drop_empty_properties: bool = True
    sort_keys: bool = True
    ensure_ascii: bool = False


def _load_geopandas() -> Any:
    try:
        import geopandas as gpd
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "GeoPandas is required to read non-GeoJSON geospatial files. Install with: pip install geopandas"
        ) from exc
    return gpd


def normalize_crs_to_wgs84(gdf: Any) -> Any:
    """Return a GeoDataFrame in EPSG:4326 (WGS84)."""
    if getattr(gdf, "crs", None) is None:
        raise ValueError("Input GeoDataFrame must define a CRS before normalization.")

    if str(gdf.crs).upper() == "EPSG:4326":
        return gdf.copy()
    return gdf.to_crs(epsg=WGS84_EPSG)


def simplify_geometries(gdf: Any, tolerance: float) -> Any:
    """Simplify geometries with topology preserved."""
    if tolerance <= 0:
        return gdf

    simplified = gdf.copy()
    simplified.geometry = simplified.geometry.simplify(tolerance, preserve_topology=True)
    return simplified


def _flatten_mapping(mapping: dict[str, Any], parent_key: str, separator: str) -> dict[str, Any]:
    items: dict[str, Any] = {}
    for key, value in mapping.items():
        key_as_str = str(key)
        merged_key = f"{parent_key}{separator}{key_as_str}" if parent_key else key_as_str
        if isinstance(value, dict):
            items.update(_flatten_mapping(value, merged_key, separator))
        else:
            items[merged_key] = value
    return items


def _json_safe(value: Any) -> Any:
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_safe(item) for item in value]
    return str(value)


def _flatten_feature_properties(feature: dict[str, Any], options: CleanOptions) -> dict[str, Any]:
    properties = feature.get("properties") or {}
    flattened: dict[str, Any] = {}
    for key, value in properties.items():
        key_as_str = str(key)
        if isinstance(value, dict):
            flattened.update(_flatten_mapping(value, key_as_str, options.flatten_separator))
        else:
            flattened[key_as_str] = value

    clean_properties: dict[str, Any] = {}
    for key, value in flattened.items():
        safe_value = _json_safe(value)
        if options.drop_null_properties and safe_value is None:
            continue
        clean_properties[key] = safe_value

    if options.drop_empty_properties and not clean_properties:
        feature.pop("properties", None)
    else:
        feature["properties"] = clean_properties
    return feature


def _round_floats(value: Any, precision: int) -> Any:
    if isinstance(value, float):
        return round(value, precision)
    if isinstance(value, list):
        return [_round_floats(item, precision) for item in value]
    if isinstance(value, dict):
        return {key: _round_floats(item, precision) for key, item in value.items()}
    return value


def geojson_from_gdf(gdf: Any) -> dict[str, Any]:
    """Convert GeoDataFrame to a FeatureCollection dictionary."""
    return json.loads(gdf.to_json(drop_id=True))


def flatten_properties(feature_collection: dict[str, Any], options: CleanOptions) -> dict[str, Any]:
    output = copy.deepcopy(feature_collection)
    features = output.get("features", [])
    output["features"] = [_flatten_feature_properties(feature, options) for feature in features]
    return output


def optimize_size(feature_collection: dict[str, Any], options: CleanOptions) -> dict[str, Any]:
    output = copy.deepcopy(feature_collection)
    features = output.get("features", [])
    optimized_features: list[dict[str, Any]] = []
    for feature in features:
        new_feature = copy.deepcopy(feature)
        geometry = new_feature.get("geometry")
        if geometry is not None:
            new_feature["geometry"] = _round_floats(geometry, options.coordinate_precision)
        optimized_features.append(new_feature)
    output["features"] = optimized_features
    return output


def _clean_feature_collection(feature_collection: dict[str, Any], options: CleanOptions) -> dict[str, Any]:
    if feature_collection.get("type") != "FeatureCollection":
        raise ValueError("Input JSON must be a GeoJSON FeatureCollection.")

    output = copy.deepcopy(feature_collection)
    # GeoJSON is expected in WGS84 for web map usage.
    output.pop("crs", None)
    flattened = flatten_properties(output, options)
    return optimize_size(flattened, options)


def clean_geodataframe(gdf: Any, options: CleanOptions | None = None) -> dict[str, Any]:
    """Apply the full transform pipeline: CRS -> simplify -> flatten -> optimize."""
    config = options or CleanOptions()
    gdf_wgs84 = normalize_crs_to_wgs84(gdf)
    gdf_simplified = simplify_geometries(gdf_wgs84, config.simplify_tolerance)
    feature_collection = geojson_from_gdf(gdf_simplified)
    flattened = flatten_properties(feature_collection, config)
    return optimize_size(flattened, config)


def serialize_geojson(
    feature_collection: dict[str, Any], options: CleanOptions | None = None, indent: int | None = None
) -> str:
    """Serialize FeatureCollection as compact GeoJSON."""
    config = options or CleanOptions()
    return json.dumps(
        feature_collection,
        ensure_ascii=config.ensure_ascii,
        sort_keys=config.sort_keys,
        separators=(",", ":") if indent is None else None,
        indent=indent,
    )


def write_geojson(
    feature_collection: dict[str, Any],
    output_path: str | Path,
    options: CleanOptions | None = None,
    indent: int | None = None,
) -> Path:
    """Write GeoJSON to disk and return the output path."""
    output = Path(output_path)
    output.write_text(serialize_geojson(feature_collection, options=options, indent=indent) + "\n", encoding="utf-8")
    return output


def clean_file(
    input_path: str | Path,
    output_path: str | Path | None = None,
    options: CleanOptions | None = None,
    indent: int | None = None,
) -> dict[str, Any]:
    """Read a geospatial file, transform it, optionally write GeoJSON.

    If GeoPandas is unavailable, `.geojson`/`.json` files are processed directly.
    """
    config = options or CleanOptions()
    input_file = Path(input_path)

    try:
        gpd = _load_geopandas()
    except RuntimeError:
        if input_file.suffix.lower() not in {".geojson", ".json"}:
            raise
        raw = json.loads(input_file.read_text(encoding="utf-8"))
        cleaned = _clean_feature_collection(raw, config)
    else:
        gdf = gpd.read_file(input_file)
        cleaned = clean_geodataframe(gdf, options=config)

    if output_path is not None:
        write_geojson(cleaned, output_path, options=config, indent=indent)
    return cleaned

