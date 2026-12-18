import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_layout_hulls as zh


class HullTests(unittest.TestCase):
    def test_hull_and_rectangle_intersections(self):
        square = zh.hull([(0, 0), (1, 0), (1, 1), (0, 1), (0.5, 0.5)])
        self.assertEqual(len(square), 4)
        self.assertTrue(zh.intersects(square, ((0.4, 0.6), (0.4, 0.6))))
        self.assertFalse(zh.intersects(square, ((2, 3), (2, 3))))
        self.assertTrue(zh.intersects([(0, 0), (1, 1)], ((0.4, 0.6), (0.4, 0.6))))

    def test_acceptance_slice_distinguishes_unreachable(self):
        poly = [(0, 0), (1, 1), (2, 0)]
        self.assertEqual(zh.x_slice_bounds(poly, (0.5, 1.5)), [0.0, 1.0])
        self.assertIsNone(zh.x_slice_bounds(poly, (3, 4)))

    def test_nine_against_archived_points(self):
        pts = zh.load_points()["nine_all"]
        path = (zh.ROOT / zh.SOURCES["nine_all"]).with_name("comparison.csv")
        with path.open() as f:
            rows = [row for row in csv.DictReader(f) if row["circuit"] == "all"]
        self.assertEqual(len(rows), 40)
        for row in rows:
            point = pts[int(row["index"])]
            self.assertAlmostEqual(point["p"], float(row["p"]), places=12)
            self.assertAlmostEqual(
                point[{"21a": "A", "21b": "Q"}[row["panel"]]],
                float(row["exact"]),
                places=12,
            )

    def test_archives_have_exactly_five_twenty_point_circuits(self):
        points = zh.load_points()
        self.assertEqual(set(points), set(zh.TARGETS))
        self.assertTrue(all(len(rows) == 20 for rows in points.values()))
        results = zh.analyze(points)
        self.assertTrue(results["nine_all"]["raw"]["acceptance_reachable"])
        self.assertFalse(results["nine_all"]["raw"]["rounding_box_intersects"])
        self.assertFalse(results["seven_all"]["raw"]["rounding_box_intersects"])
        self.assertTrue(results["seven_all"]["log"]["rounding_box_intersects"])


if __name__ == "__main__":
    unittest.main()
