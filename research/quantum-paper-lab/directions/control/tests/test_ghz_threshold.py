"""Regression checks for the convergence and threshold interpretations."""
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ghz_threshold as threshold
from ghz_survival import direct, indirect, werner


class ThresholdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = threshold.run()

    def test_same_brackets_and_fixed_points(self):
        for row in self.metrics["table_i"]:
            n = row["n"]
            with self.subTest(n=n):
                low, high = row["at_400"]["bracket"]
                self.assertEqual(row["at_200"]["bracket"], [low, high])
                self.assertLess(high - low, 6e-11)
                state, _ = threshold.trajectory(n, low, 400)
                self.assertAlmostEqual(state[0, 0], 2.**(1-n), places=12)
                self.assertAlmostEqual(state[1].sum(), 0., places=12)
                self.assertAlmostEqual(row["projected_b"], row["paper_b"], places=12)

    def test_table_grid_counterexample(self):
        rows = self.metrics["table_i"]
        self.assertEqual([r["ceiling_printed"] for r in rows], threshold.A)
        self.assertEqual(rows[-1]["nearest_printed"], "0.19")
        self.assertFalse(rows[-1]["old_two_significant_match"])
        uniform, printed = self.metrics["grids"][-2:]
        self.assertEqual(uniform["feasible_budget_count"], 0)
        self.assertEqual(printed["first_budget_at_old_target"], 42)

    def test_no_pair_counterexamples(self):
        for row, expected in zip(self.metrics["no_pair"], ["2/5", "4/11", "8/23"]):
            with self.subTest(n=row["n"]):
                self.assertEqual(row["indirect_exact"], expected)
                self.assertAlmostEqual(row["indirect_projected"], float(Fraction(expected)), places=12)
                self.assertEqual(row["p2_final"], [0., row["paper_direct"], 1.])
                if row["n"] > 3:
                    self.assertLess(row["projected_at_paper_decimal"], .5)

    def test_figure_2_interval_counterexample(self):
        f = .51
        self.assertLess(direct(werner(3, f))[0], indirect(3, f)[0])


if __name__ == "__main__":
    unittest.main()
