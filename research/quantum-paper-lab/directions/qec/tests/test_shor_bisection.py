import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from shor_bisection import BRACKETS, bisect_states
from shor_smolin import TABLE_II, threshold


class BisectionTests(unittest.TestCase):
    def test_three_common_brackets_cover_all_table_rows(self):
        self.assertEqual(len(BRACKETS), 3)
        for k, _ in TABLE_II:
            for bracket in BRACKETS:
                states = bisect_states(k, bracket)
                self.assertEqual(len(states), 120)
                self.assertEqual(
                    {s["representative"] for s in states},
                    {"lower", "midpoint", "upper"},
                )
                self.assertEqual({s["iterations"] for s in states}, set(range(1, 41)))

    def test_bisection_encloses_known_root(self):
        states = bisect_states(5, BRACKETS[2])
        at_forty = [s for s in states if s["iterations"] == 40]
        values = [s["f"] for s in at_forty]
        self.assertLessEqual(min(values), threshold(5))
        self.assertGreaterEqual(max(values), threshold(5))

    def test_first_stop_is_binding(self):
        from shor_bisection import scan

        # All rows have an exact later match, but an earlier state already qualifies.
        bad = dict(f=0.6, entropy_error=0.001, yield_error=0.001)
        curves = {k: [bad] + [dict(bad, f=f)] * 35 for k, f in TABLE_II}
        result = scan(curves)
        self.assertEqual(result["fixed_best"], 14)
        for metric in ("entropy_error", "yield_error"):
            self.assertEqual(result[metric]["best"], 0)

    def test_invalid_bracket_rejected(self):
        with self.assertRaises(ValueError):
            bisect_states(3, (0.1, 0.2))


if __name__ == "__main__":
    unittest.main()
