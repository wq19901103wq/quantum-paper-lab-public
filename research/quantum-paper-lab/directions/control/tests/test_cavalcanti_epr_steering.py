import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cavalcanti_steering_criteria as ce


class CavalcantiEPRSteering(unittest.TestCase):
    def test_werner_thresholds(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        wt = res["werner_thresholds"]
        self.assertFalse(res["paper_reproduced"])
        self.assertTrue(res["local_checks_passed"])
        self.assertAlmostEqual(wt["ineq39_computed"], (math.sqrt(5.0) - 1.0) / 2.0, places=12)
        self.assertAlmostEqual(wt["ineq66_computed"], 1.0 / math.sqrt(3.0), places=12)
        self.assertAlmostEqual(wt["ineq64_computed"], 1.0 / math.sqrt(2.0), places=12)
        self.assertAlmostEqual(wt["separability_ppt_computed"], 1.0 / 3.0, places=12)
        self.assertAlmostEqual(wt["ineq57_computed"], 1.0 / math.sqrt(3.0), places=12)

    def test_eq57_inferred_spin_variances(self):
        # At mu=0.6 each inferred spin variance is (1 - 0.6**2)/4 = 0.16.
        values = ce.werner_steering_values(0.6)
        self.assertAlmostEqual(values["lhs57"], 0.48, places=12)
        self.assertAlmostEqual(values["rhs57"], 0.5, places=12)
        self.assertLess(values["lhs57"], values["rhs57"])
        values = ce.werner_steering_values(0.5)
        self.assertAlmostEqual(values["lhs57"], 0.5625, places=12)
        self.assertGreater(values["lhs57"], values["rhs57"])

    def test_eq64_normalized_witness(self):
        # 0.65 is below the two-setting threshold even though 2*0.65 > 1.
        ratios = ce.werner_ratios(0.65)
        self.assertAlmostEqual(ratios["v64"], 0.9192388155425118, places=12)
        self.assertLess(ratios["v64"], 1.0)

    def test_cv_ordering(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        self.assertLess(res["cv_max_variance_diff"], 1e-12)
        self.assertTrue(res["cv_ordering_sep_lt_mult_lt_add"])
        at_one = next(row for row in res["cv_boundaries"] if row["nbar"] == 1.0)
        self.assertAlmostEqual(at_one["add"], 0.8838834764831844, places=12)
        for row in res["cv_boundaries"]:
            self.assertLess(row["sep"], row["mult"])
            self.assertLess(row["mult"], row["add"])


if __name__ == "__main__":
    unittest.main()
