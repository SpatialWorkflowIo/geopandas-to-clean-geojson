from __future__ import annotations

import json

from geopandas_to_clean_geojson import CleanOptions, clean_file


def test_clean_file_geojson_fallback_without_geopandas(monkeypatch, tmp_path):
    from geopandas_to_clean_geojson import core

    monkeypatch.setattr(core, "_load_geopandas", lambda: (_ for _ in ()).throw(RuntimeError("missing")))

    input_path = tmp_path / "input.geojson"
    output_path = tmp_path / "output.geojson"

    input_payload = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"meta": {"owner": "City"}, "drop": None},
                "geometry": {"type": "Point", "coordinates": [1.123456789, 2.987654321]},
            }
        ],
    }
    input_path.write_text(json.dumps(input_payload), encoding="utf-8")

    cleaned = clean_file(input_path, output_path=output_path, options=CleanOptions(coordinate_precision=4))

    assert cleaned["features"][0]["properties"] == {"meta.owner": "City"}
    assert cleaned["features"][0]["geometry"]["coordinates"] == [1.1235, 2.9877]
    assert output_path.exists()

