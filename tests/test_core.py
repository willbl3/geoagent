import csv
import io
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from geoagent.analysis import ACRE, MILE, export_csv, rank_distances
from geoagent.planner import PLAN, LocalPlanner, Point, Question
from geoagent.sources import acquire, validate_rows


class PlannerTests(unittest.TestCase):
    def test_examples(self):
        for question, op in [
            ("Display public parks in Dallas.", "parks"),
            ("Find libraries within one mile of a park.", "libraries_near_parks"),
            ("Find parks within two miles of a selected library.", "parks_near_library"),
            ("Find the five nearest libraries to a selected map location.", "nearest"),
            ("Count parks within Dallas.", "count"),
            ("parks named white rock", "parks"),
            ("how many parks are there in Dallas?", "count"),
        ]:
            with self.subTest(question=question):
                plan = LocalPlanner().plan(Question(
                    text=question, library="libraries-1", point=Point(lon=-96.8, lat=32.8)
                ))
                self.assertEqual(plan.op, op)
                self.assertEqual(PLAN.validate_json(plan.model_dump_json()), plan)

    def test_reject_unsupported(self):
        for text in ["parks; drop table", "show parks in Austin", "libraries within 0 mi of parks",
                     "parks within two miles of the library", "five nearest libraries",
                     "parks named ../data", "libraries within 11 miles of a park",
                     "show walking distance to parks", "run python", " "]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                LocalPlanner().plan(Question(text=text))

    def test_reject_extra_and_outside(self):
        for body in [{"path": "."}, {"library": "1"}, {"point": {"lon": 32, "lat": -96}},
                     {"point": {"lon": float("nan"), "lat": 32.8}}]:
            with self.assertRaises(ValidationError):
                Question(text="parks", **body)
        with self.assertRaises(ValidationError):
            Question(text="x" * 181)
        for plan in [{"op": "sql"}, {"op": "parks", "command": "echo"},
                     {"op": "libraries_near_parks", "miles": "1"}]:
            with self.assertRaises(ValidationError):
                PLAN.validate_python(plan)

    def test_units_and_cardinality(self):
        self.assertAlmostEqual(MILE, 5280 * 0.3048)
        self.assertAlmostEqual(ACRE, 43560 * 0.3048**2)
        pairs = [("b", 1609.344), ("a", 1609.344), ("b", 1609.344),
                 ("c", 1609.345), ("d", 2), ("d", 0)]
        self.assertEqual(rank_distances(pairs, miles=1),
                         [("d", 0), ("a", 1609.344), ("b", 1609.344)])
        self.assertEqual(rank_distances(reversed(pairs), limit=2), [("d", 0), ("a", 1609.344)])
        self.assertEqual(rank_distances([]), [])
        for value in [-1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                rank_distances([("x", value)])

    def test_csv(self):
        output = export_csv([{"properties": {"name": ' =1, "test"', "address": None}}])
        row = next(csv.DictReader(io.StringIO(output)))
        self.assertEqual(row["name"], "' =1, \"test\"")
        self.assertEqual(row["address"], "")
        self.assertTrue(export_csv([]).startswith("id,name,"))


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.item = {"properties": {"OBJECTID": 1, "LIBRARY": "Fixture", "ADDRESS": None},
                         "geometry": {"type": "Point", "coordinates": [-96.8, 32.8]}}

    def test_inventory(self):
        with patch("geoagent.sources.fetch",
                   side_effect=[{"objectIds": [1]}, {"features": [self.item]}]) as request:
            self.assertEqual(acquire("libraries"), [self.item])
            self.assertEqual(request.call_args.kwargs["outSR"], 4326)

    def test_partial_and_missing(self):
        for rows in [[], [self.item] * 2, [dict(self.item, geometry=None)],
                     [dict(self.item, properties={"OBJECTID": 1})]]:
            with self.assertRaises(ValueError):
                validate_rows("libraries", rows, [1])


if __name__ == "__main__":
    unittest.main()
