"""Only the checked-in registry is a source of request URLs."""

import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REGISTRY = json.loads((DATA / "registry.json").read_text(encoding="utf-8"))
LAYERS = REGISTRY["layers"]
MAX_ROWS = {"parks": 2000, "libraries": 200, "city": 2000}


def digest(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def fetch(url, **params):
    with urlopen(url + "/query?" + urlencode(params), timeout=60) as response:
        blob = response.read(64_000_001)
    if len(blob) > 64_000_000:
        raise ValueError("Source exceeded 64 MB.")
    result = json.loads(blob)
    if "error" in result or result.get("exceededTransferLimit"):
        raise ValueError(f"Incomplete ArcGIS response for {url}")
    return result


def validate_rows(key, features, ids):
    actual = [item["properties"]["OBJECTID"] for item in features]
    if not 0 < len(ids) <= MAX_ROWS[key] or sorted(actual) != sorted(set(ids)):
        raise ValueError(f"{key} is empty, oversized, duplicated or incomplete")
    for item in features:
        attrs = item["properties"]
        spec = LAYERS[key]
        if not {spec["name"], *spec["attributes"]} <= attrs.keys():
            raise ValueError(f"{key} schema changed")
        kind = (item.get("geometry") or {}).get("type")
        allowed = {"Polygon", "MultiPolygon"} if spec["geometry"] == "Polygon" else {"Point"}
        if kind not in allowed or type(attrs["OBJECTID"]) is not int:
            raise ValueError(f"{key} missing or unexpected geometry or ID")


def acquire(key):
    spec = LAYERS[key]
    url = spec["url"]
    ids = sorted(fetch(url, where="1=1", returnIdsOnly="true", f="json")["objectIds"])
    if not 0 < len(ids) <= MAX_ROWS[key] or len(ids) != len(set(ids)):
        raise ValueError(f"{key} invalid ID response")
    fields = ["OBJECTID", spec["name"], *spec["attributes"]]
    features = []
    for start in range(0, len(ids), 200):
        result = fetch(
            url,
            objectIds=",".join(map(str, ids[start:start + 200])),
            outFields=",".join(fields),
            returnGeometry="true",
            outSR=4326,
            f="geojson",
        )
        features.extend(result["features"])
    validate_rows(key, features, ids)
    return sorted(features, key=lambda f: f["properties"]["OBJECTID"])
