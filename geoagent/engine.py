import json

import geopandas as gpd
import shapely
from pyproj import Transformer
from shapely.geometry import Point

from .analysis import ACRE, MILE, rank_distances
from .etl import CRS
from .planner import PLAN, Plan

PROJECT = Transformer.from_crs(4326, CRS, always_xy=True)


def as_geojson(frame):
    copy = frame.to_crs(4326)
    copy.geometry = shapely.orient_polygons(copy.geometry)
    return json.loads(copy.to_json(drop_id=True, allow_nan=False))


def parks(plan, layers):
    frame = layers["parks"]
    if plan.name:
        frame = frame[frame.name.str.contains(plan.name, case=False, regex=False, na=False)]
    return frame.sort_values(["name", "id"]), None, "Dallas covers each park's interior point."


def distances(target, origin, *, miles=None, limit=None):
    ranked = rank_distances(zip(target.id, target.distance(origin)), miles=miles, limit=limit)
    result = target.set_index("id", drop=False).loc[[row[0] for row in ranked]].copy()
    result["distance_mi"] = [round(row[1] / MILE, 6) for row in ranked]
    return result


def near_parks(plan, layers):
    # All equidistant nearest matches may be returned. Collapse ties by library ID.
    libraries = layers["libraries"]
    join = gpd.sjoin_nearest(
        libraries[["id", "geometry"]], layers["parks"][["geometry"]],
        max_distance=plan.miles * MILE + 1e-8, distance_col="meters",
    )
    ranked = rank_distances(zip(join.id, join.meters), miles=plan.miles)
    result = libraries.set_index("id", drop=False).loc[[r[0] for r in ranked]].copy()
    result["distance_mi"] = [round(r[1] / MILE, 6) for r in ranked]
    return result, None, f"Nearest park polygon within {plan.miles:g} mi, inclusive."


def around(plan, layers):
    libraries = layers["libraries"]
    library = libraries[libraries.id == plan.library]
    if len(library) != 1:
        raise ValueError("Unknown library. Select a library from this snapshot.")
    origin = library.geometry.iloc[0]
    result = distances(layers["parks"], origin, miles=plan.miles)
    ring = gpd.GeoDataFrame(geometry=[origin.buffer(plan.miles * MILE, quad_segs=96)], crs=CRS)
    method = (
        f"Park polygons within {plan.miles:g} mi of {library.name.iloc[0]}, inclusive. "
        "The shaded buffer is illustrative. Selection uses exact planar distances."
    )
    return result, as_geojson(ring), method


def nearest(plan, layers):
    point = Point(*PROJECT.transform(plan.point.lon, plan.point.lat))
    return (distances(layers["libraries"], point, limit=plan.limit), None,
            f"Closest {plan.limit} mapped sites to the pin. Equal distances sort by ID.")


OPERATIONS = {"parks": parks, "count": parks, "libraries_near_parks": near_parks,
              "parks_near_library": around, "nearest": nearest}


def execute(plan: Plan, frames: dict, snapshot_id: str):
    plan = PLAN.validate_python(plan.model_dump())
    result, buffer, method = OPERATIONS[plan.op](plan, frames)
    result = result.copy()
    kind = "libraries" if plan.op in ("nearest", "libraries_near_parks") else "parks"
    stats = {"count": len(result)}
    if kind == "parks":
        acres = result.area / ACRE
        result["area_ac"] = acres.round(4)
        stats["sum_ac"] = round(float(acres.sum()), 2)
    if len(result) and "distance_mi" in result:
        stats["nearest_mi"] = float(result.distance_mi.min())
    return {
        "plan": plan.model_dump(), "snapshot": snapshot_id, "layer": kind, "stats": stats,
        "explanation": f"{len(result)} {kind} matched. {method}",
        "results": as_geojson(result), "buffer": buffer,
    }
