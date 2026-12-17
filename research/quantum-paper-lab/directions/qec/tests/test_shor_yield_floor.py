import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from shor_smolin import TABLE_II, TOLERANCE, yield_rate
from shor_yield_floor import row_intervals, solve


class YieldFloorTests(unittest.TestCase):
    def test_all_fourteen_bands_invert_to_ordered_truncation_intervals(self):
        rows = row_intervals()
        self.assertEqual(len(rows), 14)
        for row, (k, f) in zip(rows, TABLE_II):
            self.assertEqual(row["k"], k)
            self.assertEqual(row["f_table"], f)
            self.assertAlmostEqual(row["f_high"] - row["f_low"], 2 * TOLERANCE)
            self.assertLessEqual(row["yield_low"], row["yield_high"])
            self.assertAlmostEqual(row["trunc_low"], k * row["yield_low"])
            self.assertAlmostEqual(row["raw_yield_low"], yield_rate(k, f - TOLERANCE))

    def test_optimizer_finds_maximum_common_constant_not_rowwise_fits(self):
        rows = [
            dict(k=1, yield_low=1.0, yield_high=3.0),
            dict(k=2, yield_low=2.0, yield_high=4.0),
            dict(k=3, yield_low=5.0, yield_high=6.0),
        ]
        result = solve(rows)
        self.assertEqual(result["max_rows"], 2)
        self.assertEqual(result["chosen_rows"], [1, 2])
        self.assertEqual(result["best_intervals"][0]["yield_low"], 2.0)
        self.assertEqual(result["best_intervals"][0]["yield_high"], 3.0)
        self.assertEqual(result["minimum_incompatible_instances"], [[1, 3], [2, 3]])

    def test_zero_baseline_is_not_counted_as_positive_floor(self):
        rows = row_intervals()
        result = solve(rows)
        self.assertGreater(result["best_intervals"][0]["yield_low"], 0)
        self.assertNotIn(0.0, [x["yield_low"] for x in result["best_intervals"]])

    def test_pair_and_block_floors(self):
        data = row_intervals()
        for key in ("yield", "trunc"):
            result = solve(data, key)
            self.assertEqual(result["max_rows"], 11)
            self.assertEqual(result["excluded_rows"], [6, 9, 14])
            self.assertIn([5, 6], result["minimum_incompatible_instances"])
            self.assertEqual(len(result["zero_yield_rows"]), 9)
            for band in result["best_intervals"]:
                for side in ("_low", "_high"):
                    x = band[key + side]
                    self.assertEqual(
                        [
                            r["k"]
                            for r in data
                            if r[key + "_low"] <= x <= r[key + "_high"]
                        ],
                        band["rows"],
                    )
        self.assertEqual(solve([dict(k=1, yield_low=0, yield_high=0)])["max_rows"], 0)


if __name__ == "__main__":
    unittest.main()
