import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_bb_thresholds as bb


class BBThresholdTests(unittest.TestCase):
    def setUp(self):
        self.groups = bb.load(Path("results/graphqec-d5-20261216/threshold-inputs.csv"))

    def test_published_selection_reproduces_prior_calculation(self):
        expected = {"BPOSD": 0.007875737255286019, "GraphQEC": 0.007329306711917078}
        for method, target in expected.items():
            rows = {
                n: [
                    (p, y)
                    for p, y in self.groups[(method, n)]
                    if p <= 0.0075
                    and not (method == "GraphQEC" and n == 144 and p <= 0.002)
                ]
                for n in (72, 144)
            }
            self.assertAlmostEqual(bb.threshold(rows[72], rows[144]), target, places=9)

    def test_shared_windows_enforce_three_points_per_curve(self):
        item = bb.record("published_exclusion", 0.0025, 0.0045, self.groups)
        self.assertIsNotNone(item)
        for key in (
            "bposd_72_points",
            "bposd_144_points",
            "graphqec_72_points",
            "graphqec_144_points",
        ):
            self.assertGreaterEqual(item[key], 3)
        self.assertIsNone(bb.record("published_exclusion", 0.001, 0.002, self.groups))

    def test_only_positive_restored_counts_enter_log_fit(self):
        excluded = bb.record("published_exclusion", 0.001, 0.0075, self.groups)
        included = bb.record("include_low_network_144", 0.001, 0.0075, self.groups)
        self.assertEqual(excluded["graphqec_144_points"], 11)
        self.assertEqual(included["graphqec_144_points"], 13)
        self.assertEqual(
            [p for p, y in self.groups["GraphQEC", 144] if y == 0], [0.001]
        )
        self.assertEqual(
            sum(y > 0 and p <= 0.002 for p, y in self.groups["GraphQEC", 144]), 2
        )
        self.assertIsNone(
            bb.record("include_low_network_144", 0.001, 0.002, self.groups)
        )
        self.assertIsNotNone(
            bb.record("include_low_network_144", 0.001, 0.0025, self.groups)
        )


if __name__ == "__main__":
    unittest.main()
