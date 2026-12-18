from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from colmenarez_bridge_rate import analyze, intersect, probability_interval


class BridgeRateTest(unittest.TestCase):
    def test_probability_domain_and_zero_slope(self):
        self.assertAlmostEqual(probability_interval(0.8, 0.5, 0, 0.1)[0][0], 5.0)
        self.assertEqual(probability_interval(0.5, 0.5, 0, 0.1), [[0.0, 10.0]])
        self.assertEqual(probability_interval(0.5, 0.4, 0.01, 0.1), [])
        self.assertEqual(probability_interval(0.2, 0.5, 0, 0.1), [[5.0, 5.0]])
        interval = probability_interval(0.2, 0.35, 0.01, 0.1)[0]
        self.assertAlmostEqual(interval[0], 2.333333333333333)
        self.assertAlmostEqual(interval[1], 2.666666666666667)
        with self.assertRaises(ValueError):
            probability_interval(0.2, 0.5, -1, 0.1)

    def test_intersection(self):
        rows = [
            dict(key="x", readable=True, k_intervals=[[0, 0.2]]),
            dict(key="y", readable=True, k_intervals=[[0.3, 1]]),
        ]
        self.assertEqual(intersect(rows)["intervals"], [])

    def test_archived_75_points(self):
        result = analyze()
        self.assertEqual((result["readable"], result["unreadable"]), (67, 8))
        self.assertEqual((result["original_hits"], result["predicted_hits"]), (4, 3))
        self.assertEqual(result["observed_extra_x_hits"], 67)
        self.assertEqual(len(result["points"]), 75)
        self.assertEqual(result["global_k_intersection"]["intervals"], [])
        self.assertEqual(set(result["by_distance"]), {"3", "5", "7", "9", "11"})
        for row in result["points"]:
            self.assertAlmostEqual(
                row["predicted_minus_extra_x"], row["predicted"] - row["extra_x"]
            )
            if not row["readable"]:
                self.assertIsNone(row["k_intervals"])
                continue
            self.assertAlmostEqual(
                row["predicted"],
                row["original"] + (1 - 2 * row["original"]) * row["physical_p"],
            )
            for lo, hi in row["k_intervals"]:
                self.assertLessEqual(0, lo)
                self.assertLessEqual(lo, hi)
                self.assertLessEqual(hi * row["physical_p"], 1 + 1e-15)


if __name__ == "__main__":
    unittest.main()
