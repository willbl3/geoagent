"""Deterministic reductions shared by the spatial operations and exports."""

import csv
import io

MILE = 1609.344
ACRE = 4046.8564224


def rank_distances(pairs, *, miles=None, limit=None):
    """A one-to-many join reduces to one minimum per target before ranking."""
    minimum = {}
    for target, meters in pairs:
        if not 0 <= meters < float("inf"):
            raise ValueError("Expected a finite distance")
        if miles is None or meters <= miles * MILE + 1e-8:
            minimum[target] = min(meters, minimum.get(target, meters))
    return sorted(minimum.items(), key=lambda row: (row[1], row[0]))[:limit]


def export_csv(features):
    stream = io.StringIO(newline="")
    fields = ["id", "name", "address", "park_type", "owned_by", "area_ac", "distance_mi"]
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for feature in features:
        row = feature["properties"].copy()
        for key, value in row.items():
            if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
                row[key] = "'" + value
        writer.writerow(row)
    return stream.getvalue()
