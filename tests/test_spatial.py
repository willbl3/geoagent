import csv
import io
import math

import geopandas as gpd
import pytest
from fastapi.testclient import TestClient
from pyproj import Geod, Transformer
from shapely.geometry import Point, Polygon, box, mapping

from geoagent.api import create_app
from geoagent.engine import PROJECT, execute
from geoagent.etl import CRS, normalize
from geoagent.planner import Around, Nearby, Nearest, Parks
from geoagent.planner import Point as Pin

X, Y = 700000, 3630000


def layer(key, shapes):
    ids = [f"{key}-{i}" for i in range(len(shapes))]
    return gpd.GeoDataFrame({"id": ids, "name": ids}, geometry=shapes, crs=CRS)


@pytest.fixture
def frames():
    return {
        "city": layer("city", [box(X-5000, Y-5000, X+5000, Y+5000)]),
        "parks": layer("parks", [box(X-100, Y-100, X, Y+100),
                                 box(X-100, Y+100, X, Y+200)]),
        "libraries": layer("libraries", [
            Point(X, Y+100), Point(X+1609.344, Y), Point(X+1609.345, Y),
            Point(X-50, Y), Point(X+10, Y), Point(X+20, Y),
        ]),
    }


def test_touch_inside_tie_threshold_and_area(frames):
    result = execute(Nearby(op="libraries_near_parks", miles=1), frames, "fixture")
    rows = [f["properties"] for f in result["results"]["features"]]
    assert [r["id"] for r in rows] == [f"libraries-{i}" for i in [0, 3, 4, 5, 1]]
    assert [r["distance_mi"] for r in rows[:2]] == [0, 0]
    assert rows[-1]["distance_mi"] == 1
    data = execute(Parks(op="count"), frames, "fixture")
    assert data["stats"] == {"count": 2, "sum_ac": 7.41}
    assert "crs" not in data["results"]
    assert execute(Parks(op="parks", name="absent"), frames, "fixture")["results"]["features"] == []


def test_buffer_and_empty(frames):
    data = execute(Around(op="parks_near_library", miles=1, library="libraries-1"), frames, "f")
    assert data["stats"]["count"] == 1
    ring = gpd.GeoDataFrame.from_features(data["buffer"], crs=4326).to_crs(CRS)
    assert ring.area.iloc[0] == pytest.approx(math.pi * 1609.344**2, rel=0.0001)
    data = execute(Around(op="parks_near_library", miles=1, library="libraries-2"), frames, "f")
    assert data["stats"]["count"] == 0


def test_projection_and_nearest(frames):
    lon, lat = Transformer.from_crs(CRS, 4326, always_xy=True).transform(X, Y)
    assert PROJECT.transform(lon, lat) == pytest.approx((X, Y), abs=1e-5)
    point = Pin(lon=lon, lat=lat)
    data = execute(Nearest(op="nearest", point=point, limit=5), frames, "f")
    assert data["stats"]["count"] == 5
    assert data["results"]["features"][0]["properties"]["id"] == "libraries-4"
    a, b = frames["libraries"].to_crs(4326).geometry.iloc[[1, 4]]
    meters = Geod(ellps="WGS84").inv(a.x, a.y, b.x, b.y)[2]
    assert meters == pytest.approx(1599.344, rel=0.001)


def test_topology_and_null(frames):
    poly = Polygon([(-96.81,32.8),(-96.8,32.81),(-96.81,32.81),(-96.8,32.8),(-96.81,32.8)])
    props = {"OBJECTID": 1, "PARK_NAME": "Bow", "ADDRESS": None, "PARK_TYPE": None, "OWNED_BY": None}
    item = {"type": "Feature", "properties": props, "geometry": mapping(poly)}
    frame, stats = normalize("parks", [item, dict(item, properties=dict(props, OBJECTID=2))])
    assert stats["repaired"] == 2 and len(frame) == 1 and frame.is_valid.all()
    with pytest.raises(ValueError):
        normalize("parks", [dict(item, geometry=None)])


def test_http(frames):
    with TestClient(create_app(lambda: (frames, {"snapshot": "fixture"}))) as client:
        assert client.get("/api/catalog").status_code == 200
        for body in [{"text": "SQL"}, {"text": "parks", "path": "."}, {"text": "parks within "
                      "1 mile of the library", "library": "libraries-999"}]:
            assert client.post("/api/query", json=body).status_code == 422
        assert client.post("/api/query", json={"text": "a"*5000}).status_code == 413
        body = {"text": "parks"}
        assert client.post("/api/query", json=body).json()["stats"]["count"] == 2
        assert len(list(csv.DictReader(io.StringIO(client.post("/api/csv", json=body).text)))) == 2
