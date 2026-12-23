"""Acquire or replay a snapshot, then publish only after validation."""

import argparse
import json
import os
import re
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import shapely
from shapely.geometry import box

from .sources import DATA, LAYERS, REGISTRY, acquire, digest, validate_rows

CRS = REGISTRY["analysis_crs"]


def normalize(key, features):
    spec = LAYERS[key]
    frame = gpd.GeoDataFrame.from_features(features, crs="EPSG:4326")
    if frame.empty or frame.geometry.isna().any() or frame.is_empty.any():
        raise ValueError(f"{key} empty geometry")
    if not frame.geometry.covered_by(box(-97.2, 32.5, -96.4, 33.1)).all():
        raise ValueError(f"{key} coordinates outside Dallas region")
    frame = frame.to_crs(CRS)
    frame["id"] = key + "-" + frame.OBJECTID.astype(str)
    frame["name"] = frame[spec["name"]].fillna("").str.strip()
    missing = frame["name"].eq("")
    if key in ("libraries", "city") and missing.any():
        raise ValueError(f"{key} missing name")
    frame.loc[missing, "name"] = frame.loc[missing, "id"]
    if key == "city":
        frame = frame[frame.name.str.casefold().eq("dallas")].copy()
    repairs = int((~frame.is_valid).sum())
    if repairs:
        frame.geometry = frame.geometry.make_valid(method="structure", keep_collapsed=False)
    allowed = ["Point"] if key == "libraries" else ["Polygon", "MultiPolygon"]
    if (frame.empty or not frame.is_valid.all() or frame.is_empty.any()
            or not frame.geom_type.isin(allowed).all()):
        raise ValueError(f"{key} invalid after repair or missing Dallas")
    fields = ["id", "name", *spec["attributes"], "geometry"]
    frame = frame[fields].rename(columns=str.lower).sort_values("id")
    frame.geometry = frame.geometry.normalize()
    frame = frame.drop_duplicates(subset=["name", "geometry"])
    return frame, {
        "received": len(features), "repaired": repairs,
        "unnamed": int(missing.sum()), "normalized": len(frame),
    }


def check_frame(key, frame):
    if (frame.empty or frame.crs.to_epsg() != 32614 or not frame.id.is_unique
            or not frame.is_valid.all() or frame.is_empty.any()
            or frame[["id", "name"]].isna().any().any()):
        raise ValueError(f"Invalid stored layer {key}")


def snapshot(path=None):
    if path is None:
        name = (DATA / "current").read_text().strip()
        if not re.fullmatch(r"snapshot-[a-z0-9_]+", name):
            raise ValueError("Invalid snapshot pointer")
        path = DATA / name
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    if manifest["snapshot"] != path.name:
        raise ValueError("Snapshot identity mismatch")
    file = path / "dallas.gpkg"
    if digest(file.read_bytes()) != manifest["package_sha256"]:
        raise ValueError("Snapshot changed. Rebuild the local data.")
    frames = {}
    for key in LAYERS:
        frame = gpd.read_file(file, layer=key, engine="pyogrio")
        check_frame(key, frame)
        frames[key] = frame
    return frames, manifest


def build(replay: Path | None = None, *, destination: Path | None = None):
    root = DATA if destination is None else destination
    path = Path(tempfile.mkdtemp(prefix="snapshot-", dir=root))
    original = json.loads((replay / "manifest.json").read_text(encoding="utf-8")) if replay else None
    manifest = {
        "registry": REGISTRY, "layers": {}, "snapshot": path.name,
        "acquired_utc": original["acquired_utc"] if original else datetime.now(UTC).isoformat(),
        "steps": ["ArcGIS ID inventory", "WGS84 GeoJSON", "UTM 14N",
                  "validate/repair", "deduplicate name + normalized geometry",
                  "Dallas covers representative point", "GeoPackage readback"],
    }
    file = path / "dallas.gpkg"
    for key in ("city", "parks", "libraries"):
        raw = path / f"{key}.json"
        if replay:
            blob = (replay / raw.name).read_bytes()
            if digest(blob) != original["layers"][key]["sha256"]:
                raise ValueError(f"Changed replay data for {key}")
            features = json.loads(blob)
            validate_rows(key, features, [f["properties"]["OBJECTID"] for f in features])
        else:
            features = acquire(key)
            blob = json.dumps(features, sort_keys=True, allow_nan=False).encode()
        raw.write_bytes(blob)
        frame, stats = normalize(key, features)
        if key == "city":
            city = frame.geometry.union_all()
            if not city.covers(gpd.GeoSeries.from_xy([-96.797], [32.776], crs=4326)
                               .to_crs(CRS).iloc[0]):
                raise ValueError("Boundary excludes central Dallas")
            shapely.prepare(city)
        else:
            frame = frame[shapely.covers(city, frame.geometry.representative_point())].copy()
        check_frame(key, frame)
        frame.to_file(file, layer=key, driver="GPKG", engine="pyogrio", index=False)
        manifest["layers"][key] = dict(**stats, kept=len(frame), sha256=digest(blob))
        print(key, stats, "kept", len(frame))
    manifest["package_sha256"] = digest(file.read_bytes())
    (path / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    snapshot(path)
    pointer = path / "pointer"
    pointer.write_text(path.name)
    os.replace(pointer, root / "current")
    print("Active", path.name)
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path)
    build(parser.parse_args().replay)
