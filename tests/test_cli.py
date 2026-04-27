from __future__ import annotations

import json

from geopandas_to_clean_geojson import cli


def test_build_parser_defaults():
    parser = cli.build_parser()
    args = parser.parse_args(["input.geojson"])
    assert args.input == "input.geojson"
    assert args.output is None
    assert args.simplify == 0.0
    assert args.precision == 6


def test_main_prints_to_stdout_when_no_output(monkeypatch, capsys):
    captured = {}

    def fake_clean_file(input_path, output_path, options, indent):
        captured["input"] = input_path
        captured["output"] = output_path
        captured["options"] = options
        captured["indent"] = indent
        return {"type": "FeatureCollection", "features": []}

    monkeypatch.setattr(cli, "clean_file", fake_clean_file)

    rc = cli.main(["in.geojson", "--simplify", "1.2", "--precision", "4", "--indent", "2"])
    stdout = capsys.readouterr().out

    assert rc == 0
    assert captured["input"] == "in.geojson"
    assert captured["output"] is None
    assert captured["options"].simplify_tolerance == 1.2
    assert captured["options"].coordinate_precision == 4
    assert captured["indent"] == 2
    assert json.loads(stdout)["type"] == "FeatureCollection"


def test_main_writes_file_when_output_given(monkeypatch):
    called = {}

    def fake_clean_file(input_path, output_path, options, indent):
        called["input"] = input_path
        called["output"] = str(output_path)
        called["drop_null"] = options.drop_null_properties
        called["drop_empty"] = options.drop_empty_properties
        called["separator"] = options.flatten_separator
        called["indent"] = indent
        return {"type": "FeatureCollection", "features": []}

    monkeypatch.setattr(cli, "clean_file", fake_clean_file)

    rc = cli.main(
        [
            "in.geojson",
            "-o",
            "out.geojson",
            "--keep-null-properties",
            "--keep-empty-properties",
            "--flatten-separator",
            "_",
        ]
    )

    assert rc == 0
    assert called == {
        "input": "in.geojson",
        "output": "out.geojson",
        "drop_null": False,
        "drop_empty": False,
        "separator": "_",
        "indent": None,
    }

