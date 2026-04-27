from __future__ import annotations

import json
from datetime import date

import pytest

from geopandas_to_clean_geojson.core import (
    CleanOptions,
    _clean_feature_collection,
    _flatten_feature_properties,
    _flatten_mapping,
    _json_safe,
    _load_geopandas,
    _round_floats,
    clean_file,
    clean_geodataframe,
    flatten_properties,
    normalize_crs_to_wgs84,
    optimize_size,
    serialize_geojson,
    simplify_geometries,
    write_geojson,
)


class FakeGeometrySeries:
    def __init__(self):
        self.calls = []

    def simplify(self, tolerance, preserve_topology):
        self.calls.append((tolerance, preserve_topology))
        return {"simplified": tolerance, "preserve_topology": preserve_topology}


class FakeGeoDataFrame:
    def __init__(self, feature_collection, crs="EPSG:3857"):
        self._feature_collection = feature_collection
        self.crs = crs
        self.geometry = FakeGeometrySeries()
        self.to_crs_calls = []

    def copy(self):
        cloned = FakeGeoDataFrame(self._feature_collection, crs=self.crs)
        cloned.geometry = self.geometry
        return cloned

    def to_crs(self, epsg):
        self.to_crs_calls.append(epsg)
        return FakeGeoDataFrame(self._feature_collection, crs=f"EPSG:{epsg}")

    def to_json(self, drop_id=True):
        assert drop_id is True
        return json.dumps(self._feature_collection)


def test_normalize_crs_to_wgs84_converts_non_wgs84():
    gdf = FakeGeoDataFrame({"type": "FeatureCollection", "features": []}, crs="EPSG:3857")
    normalized = normalize_crs_to_wgs84(gdf)
    assert gdf.to_crs_calls == [4326]
    assert normalized.crs == "EPSG:4326"


def test_normalize_crs_to_wgs84_returns_copy_for_wgs84():
    gdf = FakeGeoDataFrame({"type": "FeatureCollection", "features": []}, crs="EPSG:4326")
    normalized = normalize_crs_to_wgs84(gdf)
    assert normalized is not gdf


def test_normalize_crs_to_wgs84_requires_crs():
    gdf = FakeGeoDataFrame({"type": "FeatureCollection", "features": []}, crs=None)
    with pytest.raises(ValueError):
        normalize_crs_to_wgs84(gdf)


def test_simplify_geometries_with_positive_tolerance():
    gdf = FakeGeoDataFrame({"type": "FeatureCollection", "features": []})
    simplified = simplify_geometries(gdf, 10.0)
    assert simplified.geometry == {"simplified": 10.0, "preserve_topology": True}


def test_simplify_geometries_noop_when_tolerance_zero():
    gdf = FakeGeoDataFrame({"type": "FeatureCollection", "features": []})
    same_object = simplify_geometries(gdf, 0)
    assert same_object is gdf


def test_flatten_mapping_recursive():
    nested = {"meta": {"owner": {"name": "City"}}, "name": "A"}
    assert _flatten_mapping(nested, "", ".") == {"meta.owner.name": "City", "name": "A"}


def test_json_safe_handles_common_values():
    class Demo:
        def __str__(self):
            return "demo"

    assert _json_safe(date(2026, 4, 27)) == "2026-04-27"
    assert _json_safe({"k": {"v": 1}}) == {"k": {"v": 1}}
    assert _json_safe({1, 2}) in ([1, 2], [2, 1])
    assert _json_safe(Demo()) == "demo"


def test_flatten_feature_properties_drops_null_and_empty():
    feature = {
        "type": "Feature",
        "properties": {"a": None, "meta": {"x": 1}},
        "geometry": {"type": "Point", "coordinates": [1, 2]},
    }
    options = CleanOptions(drop_null_properties=True, drop_empty_properties=True)
    flattened = _flatten_feature_properties(feature, options)
    assert flattened["properties"] == {"meta.x": 1}


def test_flatten_feature_properties_can_remove_properties_key():
    feature = {"type": "Feature", "properties": {"a": None}}
    options = CleanOptions(drop_null_properties=True, drop_empty_properties=True)
    flattened = _flatten_feature_properties(feature, options)
    assert "properties" not in flattened


def test_round_floats_recursive():
    payload = {"coords": [1.1234567, {"x": 2.3456789}], "n": 3}
    assert _round_floats(payload, 3) == {"coords": [1.123, {"x": 2.346}], "n": 3}


def test_flatten_properties_applies_to_all_features():
    collection = {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "properties": {"meta": {"v": 1}}},
            {"type": "Feature", "properties": {"meta": {"v": 2}}},
        ],
    }
    output = flatten_properties(collection, CleanOptions())
    assert output["features"][0]["properties"] == {"meta.v": 1}
    assert output["features"][1]["properties"] == {"meta.v": 2}


def test_optimize_size_rounds_geometry_only():
    collection = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"score": 1.123456789},
                "geometry": {"type": "Point", "coordinates": [1.123456789, 2.987654321]},
            }
        ],
    }
    output = optimize_size(collection, CleanOptions(coordinate_precision=4))
    assert output["features"][0]["geometry"]["coordinates"] == [1.1235, 2.9877]
    assert output["features"][0]["properties"]["score"] == 1.123456789


def test_clean_geodataframe_runs_full_pipeline():
    collection = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"meta": {"owner": "City"}, "empty": None},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[1.123456789, 2.987654321], [3.123456789, 4.987654321]],
                },
            }
        ],
    }
    gdf = FakeGeoDataFrame(collection, crs="EPSG:3857")
    output = clean_geodataframe(gdf, CleanOptions(simplify_tolerance=0.1, coordinate_precision=3))

    assert output["features"][0]["properties"] == {"meta.owner": "City"}
    assert output["features"][0]["geometry"]["coordinates"] == [[1.123, 2.988], [3.123, 4.988]]


def test_serialize_geojson_compact_and_sorted():
    text = serialize_geojson({"b": 2, "a": 1}, options=CleanOptions(sort_keys=True), indent=None)
    assert text == '{"a":1,"b":2}'


def test_write_geojson_writes_newline(tmp_path):
    path = tmp_path / "output.geojson"
    write_geojson({"type": "FeatureCollection", "features": []}, path)
    assert path.read_text(encoding="utf-8").endswith("\n")


def test_clean_file_reads_with_geopandas_and_optionally_writes(monkeypatch, tmp_path):
    collection = {"type": "FeatureCollection", "features": []}
    fake_gdf = FakeGeoDataFrame(collection, crs="EPSG:4326")

    class FakeGeoPandasModule:
        @staticmethod
        def read_file(path):
            assert str(path).endswith("in.geojson")
            return fake_gdf

    from geopandas_to_clean_geojson import core

    monkeypatch.setattr(core, "_load_geopandas", lambda: FakeGeoPandasModule)

    output_path = tmp_path / "out.geojson"
    output = clean_file(tmp_path / "in.geojson", output_path=output_path)

    assert output == collection
    assert output_path.exists()


def test_load_geopandas_raises_clear_error(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "geopandas":
            raise ImportError("missing geopandas")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)

    with pytest.raises(RuntimeError, match="GeoPandas is required"):
        _load_geopandas()


def test_load_geopandas_returns_module_when_available(monkeypatch):
    import sys
    import types

    fake_module = types.SimpleNamespace(read_file=lambda _: None)
    monkeypatch.setitem(sys.modules, "geopandas", fake_module)
    assert _load_geopandas() is fake_module


def test_clean_feature_collection_strips_crs_and_validates_type():
    payload = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "EPSG:3857"}},
        "features": [{"type": "Feature", "properties": {"meta": {"x": 1}}, "geometry": None}],
    }
    out = _clean_feature_collection(payload, CleanOptions())
    assert "crs" not in out

    with pytest.raises(ValueError, match="FeatureCollection"):
        _clean_feature_collection({"type": "Feature"}, CleanOptions())

