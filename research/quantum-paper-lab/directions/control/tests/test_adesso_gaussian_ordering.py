import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adesso_gaussian_ordering as ag


class AdessoGaussianOrdering(unittest.TestCase):
    def test_gmems_closed_form_and_pt(self):
        s, d, g = 3.5, 1.5, 5.0
        self.assertAlmostEqual(ag.gmems_opt_m(s, d, g), 1.08216242145, places=10)
        cm = ag.cm_4x4(*ag.cm_params(s, d, g, -1.0))
        self.assertLess(ag.wolf.pt_min_sympl(cm), 1.0)
        self.assertTrue(ag.is_physical(s, d, g))
        self.assertFalse(ag.is_physical(2.0, 1.5, 3.0))  # |d| > s-1

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ag.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertEqual(res["ineq43_violations"], 0)
            self.assertTrue(res["symmetric_saturation"])
            self.assertGreater(res["fig2_inversion_points"], 100)


if __name__ == "__main__":
    unittest.main()
