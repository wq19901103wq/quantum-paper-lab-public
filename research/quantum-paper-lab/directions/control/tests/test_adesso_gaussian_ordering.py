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

    def test_eq42_regions(self):
        self.assertEqual(ag.ordering_region(3.5, 1.5, 5.0), "preserved")
        self.assertAlmostEqual(ag.glems_opt_m(3.5, 1.5, 5.0), 1.03126371824, places=10)
        self.assertEqual(ag.ordering_region(3.5, 1.5, 4.1), "inverted")
        self.assertEqual(ag.ordering_region(3.5, 1.5, 5.5), "coexistence")
        self.assertEqual(ag.ordering_region(3.5, 1.5, 6.5), "separable")
        self.assertEqual(ag.ordering_region(3.5, 1.5, 10.1), "unphysical")

    def test_covariance_and_pt_boundaries(self):
        for lam in (-1, 0, 1):
            cm = ag.cm_4x4(*ag.cm_params(3.5, 1.5, 9.0, lam))
            self.assertAlmostEqual(np.linalg.det(cm), 81.0, places=10)
        for lam, g in ((1, 6.0), (-1, np.sqrt(28))):
            cm = ag.cm_4x4(*ag.cm_params(3.5, 1.5, g, lam))
            self.assertAlmostEqual(ag.wolf.pt_min_sympl(cm), 1.0, places=10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ag.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertEqual(res["ineq43_violations"], 0)
            self.assertTrue(res["symmetric_saturation"])
            self.assertGreater(res["fig2_inversion_points"], 0)
            self.assertGreater(res["fig2_region_counts"]["coexistence"], 0)
            self.assertEqual(len(res["lower_bound_samples"]), 200)
            self.assertLessEqual(res["closed_form_max_rel_err"], 1e-6)


if __name__ == "__main__":
    unittest.main()
