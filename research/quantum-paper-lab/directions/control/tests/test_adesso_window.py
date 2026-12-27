"""Regression checks for both ends of the three-mode counterexample."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from adesso_window import summarize


class AdessoWindowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.summary = summarize()
        cls.points = cls.summary["points"]

    def test_independent_roots_and_equation_11(self):
        for error in (*self.summary["numeric_minus_analytic"],
                      self.summary["eta_one_minus_fidelity_root"]):
            self.assertLess(abs(error), 1e-11)
        for label, row in self.points.items():
            with self.subTest(point=label):
                for key in ("fidelity_minus_eq11", "eta_minus_eq11", "collective_vacuum_error"):
                    self.assertLess(abs(row[key]), 1e-11)
        self.assertAlmostEqual(self.points["previous"]["fidelity"], .4986713766032937, places=12)

    def test_lower_root_is_excluded(self):
        for label in ("zero", "lower_outside", "lower"):
            row = self.points[label]
            self.assertGreaterEqual(row["coherent_displacement_min"], -1e-12)
            self.assertGreater(row["log_cosh_moment_ratio"], 0)
        self.assertAlmostEqual(self.points["lower"]["relative_x_variance"], 1, places=12)
        row = self.points["lower_inside"]
        self.assertLess(row["coherent_displacement_min"], -1e-4)
        self.assertLess(row["log_cosh_moment_ratio"], 0)
        # The earlier fixed-width tail test misses this genuinely entangled state.
        self.assertGreater(row["tail_ratio_L3"], 1)
        self.assertTrue(all(value < 1 for value in row["cut_pt_min"]))

    def test_upper_root_is_included(self):
        for label in ("lower_inside", "midpoint", "previous", "upper_inside",
                      "upper", "upper_outside"):
            row = self.points[label]
            self.assertLess(row["log_cosh_moment_ratio"], 0)
            self.assertGreater(min(row["r1"], row["r2"]), 0)
        self.assertAlmostEqual(self.points["upper"]["fidelity"], .5, places=12)
        self.assertLess(self.points["upper_inside"]["fidelity"], .5)
        self.assertGreater(self.points["upper_outside"]["fidelity"], .5)


if __name__ == "__main__":
    unittest.main()
