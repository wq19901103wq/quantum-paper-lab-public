import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import wolf_gaussian_eof as wg


class WolfGaussianEOF(unittest.TestCase):
    def test_tmsv_closed_form(self):
        c, s = math.cosh(2.0), math.sinh(2.0)
        e_sym = wg.eg_symmetric(c, -s, s)
        e_gen, _ = wg.eg_general(c, c, -s, s)
        self.assertAlmostEqual(e_sym, e_gen, places=10)
        self.assertAlmostEqual(e_sym, wg.H(2.0), places=10)

    def test_separable_state_zero_eG(self):
        # Product squeezed thermal state with n^2 - kq*kp >= n^2 and no EPR correlations
        e_val, m_val = wg.eg_general(2.0, 2.0, 0.5, -0.5)
        self.assertAlmostEqual(e_val, 0.0, places=10)
        self.assertAlmostEqual(m_val, 1.0, places=8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = wg.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["symmetric_closed_vs_general_max_diff"], 1e-9)


if __name__ == "__main__":
    unittest.main()
