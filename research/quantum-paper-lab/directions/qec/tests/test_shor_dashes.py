import math
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "scripts"))
import shor_dashes


class ProjectionTests(unittest.TestCase):
    def test_projection_interior_and_clamped_ends(self):
        d, t, q = shor_dashes.projection((2, 1), (0, 0), (4, 0))
        self.assertAlmostEqual(d, 1)
        self.assertAlmostEqual(t, 0.5)
        self.assertEqual(q, (2.0, 0.0))
        self.assertEqual(shor_dashes.projection((-2, 0), (0, 0), (4, 0))[2], (0.0, 0.0))
        self.assertEqual(shor_dashes.projection((6, 0), (0, 0), (4, 0))[2], (4.0, 0.0))

    def test_duplicate_segment_endpoint_is_finite(self):
        self.assertEqual(shor_dashes.projection((3, 4), (0, 0), (0, 0))[0], 5)

    def test_ordered_even_midpoint_counts_and_baseline(self):
        result = shor_dashes.compare()
        self.assertEqual(result["total_points"], 409)
        self.assertEqual(result["prior_main_comparison"], {"passed": 609, "total": 832, "changed": False})
        self.assertEqual([result["counts"][str(k)]["points"] for k in (2, 4, 6)], [126, 143, 140])


    def test_ordered_positions_reproduce_each_hit(self):
        result = shor_dashes.compare()
        rows = result["records"]
        for k, count, reversals in [(2, 87, 0), (4, 107, 2), (6, 111, 0)]:
            stats = result["counts"][str(k)]
            self.assertEqual(stats["ordered_hits"], count)
            self.assertEqual(stats["nearest_reversals"], reversals)
            for outside, key in [(False, "ordered_witness"), (True, "sentinel_ordered_witness")]:
                line = shor_dashes.polyline(k, outside=outside)
                previous = -1
                for row in rows:
                    if row["k"] != k:
                        continue
                    position = row[key]
                    self.assertEqual(position is not None, outside or row["within_half_width_2px"])
                    if position is None:
                        continue
                    self.assertGreater(position, previous)
                    previous = position
                    j = min(int(position), len(line)-2)
                    xy = tuple(a+(b-a)*(position-j) for a, b in zip(line[j], line[j+1]))
                    self.assertLessEqual(math.dist((row["x"], row["y"]), xy), 2+1e-9)

    def test_recorded_distances(self):
        archive = HERE.parents[1]/"results/shor-dashes-20261217"
        table = shor_dashes.read_csv(archive / "comparison.csv")
        self.assertEqual(len(table), 409)
        self.assertEqual(sum(float(r["sentinel_distance"]) <= 2 for r in table), 409)
        self.assertEqual(sum(float(r["distance_px"]) <= 2 for r in table), 305)
        self.assertEqual(sum(r["prior_same_x_pass"] == "True" for r in table), 275)
        self.assertEqual(sum(r["prior_same_x_pass"] == "False" and
                             float(r["distance_px"]) <= 2 for r in table), 33)
        for row in table:
            self.assertEqual(float(row["model_rate"])-float(row["paper_rate"]),
                             float(row["rate_delta_model_minus_paper"]))


if __name__ == "__main__":
    unittest.main()
