import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import gkp_codewords as gkp


class GKPCodewords(unittest.TestCase):
    def test_normalization_and_limits(self):
        from scipy.integrate import quad
        total = sum(quad(lambda q: float(gkp.psi_0(q, 0.25, 0.25)) ** 2, (n - 0.5) * math.sqrt(math.pi), (n + 0.5) * math.sqrt(math.pi), limit=200, epsabs=1e-13)[0]
                    for n in range(-12, 13))
        self.assertAlmostEqual(total, 1.0, places=12)
        # Integrate |psi_0|^2 over the even bins ( complements to 1 with intrinsic error )
        alpha = math.sqrt(math.pi)
        even = 0.0
        from scipy.integrate import quad
        inv_norm2 = 1.0 / (gkp.norm_codeword(0.25, 0.25) ** 2)
        for n in range(-6, 6):
            c = 2 * n * alpha
            even += quad(lambda q: float(gkp.codeword_raw(q, 0.25, 0.25)) ** 2 * inv_norm2, c - alpha / 2, c + alpha / 2)[0]
        self.assertAlmostEqual(even + gkp.intrinsic_error_prob(0.25, 0.25), 1.0, places=12)

    def test_plus_state_contains_odd_peaks(self):
        import numpy as np
        q = np.array([0., math.sqrt(math.pi), 2*math.sqrt(math.pi)])
        peaks = gkp.p_plus(q, .25, .25)
        np.testing.assert_allclose(peaks, np.exp(-(.25*q)**2)/math.sqrt(math.pi), atol=1e-5, rtol=0)
        self.assertTrue(gkp.wigner_lattice_check()["marginal_ok"])

    def test_qudit_and_wigner(self):
        q = gkp.check_qudit_code()
        self.assertTrue(q["stabilizer_fixed"] and q["logical_algebra"] and q["nine_error_subspaces_span_d"])
        w = gkp.wigner_lattice_check()
        self.assertTrue(w["dp_dq_bound_check"])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = gkp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["p_error_Delta_0_25"], 1e-6)


if __name__ == "__main__":
    unittest.main()
