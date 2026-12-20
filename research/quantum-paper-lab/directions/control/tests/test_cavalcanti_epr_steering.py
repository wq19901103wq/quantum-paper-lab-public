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
        self.assertTrue(res["paper_reproduced"])
        self.assertAlmostEqual(wt["ineq39"], (math.sqrt(5.0) - 1.0) / 2.0, places=12)
        self.assertAlmostEqual(wt["ineq57_66"], 1.0 / math.sqrt(3.0), places=12)
        self.assertAlmostEqual(wt["ineq64"], 1.0 / math.sqrt(2.0), places=12)
        self.assertAlmostEqual(wt["separability_ppt"], 1.0 / 3.0, places=12)
        self.assertAlmostEqual(wt["theoretical_steering"], 0.5, places=12)

    def test_cv_ordering(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ce.run(Path(tmp) / "metrics.json")
        self.assertLess(res["cv_max_variance_diff"], 1e-12)
        self.assertTrue(res["cv_ordering_mult_lt_add_lt_sep"])
        for row in res["cv_boundaries"]:
            self.assertLess(row["sep"], row["mult"])
            self.assertLess(row["mult"], row["add"])


if __name__ == "__main__":
    unittest.main()
