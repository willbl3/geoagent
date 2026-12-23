"""End-to-end ETL checks with synthetic geometries and real GeoPackage I/O."""

import json

import pytest
from shapely.geometry import Point, box, mapping

from geoagent import etl


def feature(identifier, geometry, **attributes):
    return {"type": "Feature", "properties": dict(OBJECTID=identifier, **attributes),
                "geometry": mapping(geometry)}


def test_replay_and_failed_refresh(monkeypatch, tmp_path):
    monkeypatch.setattr(etl, "DATA", tmp_path)
    park = {"PARK_NAME": "Test", "ADDRESS": None, "OWNED_BY": None, "PARK_TYPE": None}
    inputs = {
        "city": [feature(1, box(-96.9, 32.7, -96.7, 32.9), CITY="DALLAS")],
        "libraries": [
            feature(1, Point(-96.8, 32.8), LIBRARY="A", ADDRESS=None),
            feature(2, Point(-96.6, 32.8), LIBRARY="B", ADDRESS=None),
            feature(3, Point(-96.9, 32.7), LIBRARY="C", ADDRESS=None),
        ],
        "parks": [
            feature(1, box(-96.84, 32.81, -96.83, 32.82), **park),
            feature(2, box(-96.84, 32.81, -96.83, 32.82), **park),
        ],
    }
    monkeypatch.setattr(etl, "acquire", inputs.__getitem__)
    etl.build()
    previous, manifest = etl.snapshot()
    assert set(previous["libraries"].id) == {"libraries-1", "libraries-3"}
    assert len(previous["parks"]) == 1
    source = tmp_path / manifest["snapshot"]
    etl.build(source)
    current, replay = etl.snapshot()
    assert manifest["layers"] == replay["layers"]
    assert previous["parks"].geometry.equals(current["parks"].geometry)
    (source / "parks.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="Changed replay"):
        etl.build(source)
    assert etl.snapshot()[1]["snapshot"] == replay["snapshot"]
    manifest["snapshot"] = "snapshot-wrong"
    (source / "manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="identity mismatch"):
        etl.snapshot(source)
