from __future__ import annotations

import runpy

import pytest


def test_module_main_exits_with_cli_code(monkeypatch):
    from geopandas_to_clean_geojson import cli

    monkeypatch.setattr(cli, "main", lambda: 0)

    with pytest.raises(SystemExit) as exc:
        runpy.run_module("geopandas_to_clean_geojson.__main__", run_name="__main__")

    assert exc.value.code == 0

