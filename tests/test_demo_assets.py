from __future__ import annotations

import json
from pathlib import Path


def test_demo_input_geojson_is_valid_feature_collection():
    repo_root = Path(__file__).resolve().parents[1]
    path = repo_root / "examples" / "data" / "input.geojson"
    payload = json.loads(path.read_text(encoding="utf-8"))

    assert payload["type"] == "FeatureCollection"
    assert len(payload["features"]) >= 1

