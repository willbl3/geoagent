"""Run the five real queries and compare results with separate GIS calculations."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from pyproj import Geod
from shapely.geometry import Point
from shapely.ops import nearest_points

from .engine import PROJECT, execute
from .etl import build, snapshot
from .planner import LocalPlanner, Question
from .planner import Point as Pin
from .sources import DATA, REGISTRY


def verify_replay(frames, manifest):
    """Rebuild from hashed inputs without changing the active snapshot."""
    assert manifest["registry"] == REGISTRY, "Source registry changed. Refresh before release."
    source = DATA / manifest["snapshot"]
    with TemporaryDirectory(dir=DATA) as temp:
        rebuilt, replay = snapshot(build(source, destination=Path(temp)))
        assert replay["layers"] == manifest["layers"]
        assert replay["acquired_utc"] == manifest["acquired_utc"]
        for key, frame in frames.items():
            assert frame.equals(rebuilt[key]), f"Replay mismatch in {key}"
    print("Dallas replay matched all layers.")


def main():
    frames, manifest = snapshot()
    verify_replay(frames, manifest)
    sites = frames["libraries"].sort_values("id")
    parks = frames["parks"]
    city = frames["city"].geometry.union_all()
    pin = Pin(lon=-96.797, lat=32.776)
    origin = Point(*PROJECT.transform(pin.lon, pin.lat))
    assert city.covers(origin) and len(sites) >= 5 and len(parks) > 0
    assert all(city.covers(p.representative_point()) for p in parks.geometry)
    assert all(city.covers(p) for p in sites.geometry)

    def query(text):
        q = Question(text=text, library=sites.id.iloc[0], point=pin)
        response = execute(LocalPlanner().plan(q), frames, manifest["snapshot"])
        rows = response["results"]["features"]
        ids = [row["properties"]["id"] for row in rows]
        assert len(set(ids)) == len(ids) == response["stats"]["count"]
        print(text, json.dumps(response["stats"]))
        return ids

    displayed = query("Display public parks in Dallas")
    assert set(displayed) == set(parks.id)
    assert query("Count parks within Dallas") == displayed
    # Brute-force nearest points, independent of the nearest-join implementation.
    library_ids = set()
    for site in sites.itertuples():
        for park in parks.geometry:
            a, b = nearest_points(site.geometry, park)
            if a.distance(b) <= 1609.344 + 1e-8:
                library_ids.add(site.id)
                break
    assert set(query("Libraries within one mile of a park")) == library_ids
    near_site = {p.id for p in parks.itertuples()
                 if p.geometry.dwithin(sites.geometry.iloc[0], 3218.688 + 1e-8)}
    print("Reference library", sites.id.iloc[0], sites.name.iloc[0])
    assert set(query("Parks within two miles of the selected library")) == near_site

    nearest = query("Five nearest libraries to the map pin")
    geod = Geod(ellps="WGS84")
    geodesic = {}
    for site in sites.to_crs(4326).itertuples():
        meters = geod.inv(pin.lon, pin.lat, site.geometry.x, site.geometry.y)[2]
        planar = origin.distance(sites.loc[sites.id == site.id, "geometry"].iloc[0])
        assert abs(planar - meters) <= max(0.05, 0.001 * meters)
        geodesic[site.id] = meters
    assert len(nearest) == 5
    reference = sorted(geodesic, key=lambda i: (geodesic[i], i))[:5]
    print("UTM nearest", nearest, "WGS84 nearest", reference)
    assert nearest == reference, "Review near ties and projection sensitivity before publishing"
    print("Dallas checks passed for", manifest["snapshot"])


if __name__ == "__main__":
    main()
