import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import adesso_extremal_entanglement as ae


class AdessoExtremalEntanglement(unittest.TestCase):
    def test_glems_spectrum_and_boundary(self):
        mu1, mu2 = 0.8, 0.6
        mu = 0.62
        a, b, cp, cm = ae.glems_params(mu1, mu2, mu)
        nu_m, nu_p, nu_t = ae.sympl_and_pt_min(ae.cm_from_standard(a, b, cp, cm))
        self.assertAlmostEqual(nu_m, 1.0, places=12)
        self.assertAlmostEqual(nu_p, 1.0 / mu, places=12)
        self.assertLess(nu_t, 1.0)
        # At the Table I coexistence boundary, GLEMS becomes separable (nu_tilde = 1)
        mub = mu1 * mu2 / np.sqrt(mu1 ** 2 + mu2 ** 2 - mu1 ** 2 * mu2 ** 2)
        self.assertAlmostEqual(ae.sympl_and_pt_min(ae.cm_from_standard(*ae.glems_params(mu1, mu2, mub)))[2], 1.0, places=10)

    def test_purity_regions(self):
        self.assertEqual(ae.classify_purity_region(0.8, 0.7, 0.4), "unphysical")
        self.assertEqual(ae.classify_purity_region(0.8, 0.7, 0.60), "coexistence")
        self.assertEqual(ae.classify_purity_region(0.8, 0.7, 0.78), "entangled_only")

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = ae.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["glems_spectrum_max_err"], 1e-10)
            self.assertLess(res["eq91_min_log_negativity_max_err"], 1e-10)
            self.assertTrue(res["thermal_damping_death"][0]["entangled"])
            self.assertFalse(res["thermal_damping_death"][-1]["entangled"])


if __name__ == "__main__":
    unittest.main()
