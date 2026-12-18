import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shor_rate_brackets as analysis


class ShorRateBracketTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = analysis.table_analysis()

    def test_each_table_rounding_window_has_strict_endpoint_signs(self):
        self.assertEqual(len(self.rows), 14)
        for row in self.rows:
            signs = [x["sign"] for x in row["s_minus_1_at_window_endpoints"]]
            self.assertIn(signs, (["positive", "negative"], ["negative", "negative"]))

    def test_five_printed_values_are_strictly_outside_rounding_windows(self):
        excluded = [r["k"] for r in self.rows if not r["rounding_can_explain"]]
        self.assertEqual(excluded, [6, 8, 9, 11, 13])
        for row in self.rows:
            if row["k"] in excluded:
                self.assertEqual(row["root_interval_relation"], "below")
                self.assertEqual(
                    [x["sign"] for x in row["s_minus_1_at_window_endpoints"]],
                    ["negative", "negative"],
                )

    def test_nine_remaining_printed_values_bracket_the_root(self):
        included = [r["k"] for r in self.rows if r["rounding_can_explain"]]
        self.assertEqual(included, [1, 2, 3, 4, 5, 7, 10, 12, 14])

    def test_figure_zero_order_and_first_visible_point(self):
        rows = analysis.figure_analysis()
        order = [
            r["k"] for r in sorted(rows, key=lambda r: r["continuous_zero_yield_f"])
        ]
        self.assertEqual(order, [5, 7, 3, 6, 4, 1, 2])
        k1 = next(r for r in rows if r["k"] == 1)
        self.assertEqual(k1["first_in_frame_point"]["x"], 915.0)
        self.assertGreater(k1["first_point_is_right_of_zero"], False)


if __name__ == "__main__":
    unittest.main()
