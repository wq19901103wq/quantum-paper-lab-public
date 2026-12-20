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
        q = math.tanh(1.0) ** 2
        probabilities = [(1 - q) * q ** k for k in range(256)]
        reference = -sum(p * math.log2(p) for p in probabilities)
        self.assertAlmostEqual(e_sym, reference, places=10)
        self.assertAlmostEqual(e_gen, reference, places=10)
        self.assertAlmostEqual(wg.eg_symmetric(c, s, -s), reference, places=10)
        for mode in ("symmetric", "asymmetric"):
            self.assertAlmostEqual(wg.fiber_eg(1.0, 0.0, 0.0, mode), reference, places=10)

    def test_joint_pure_entropy(self):
        q1, q2 = (math.tanh(r) ** 2 for r in (0.3, 1.0))
        probabilities = [(1 - q1) * q1 ** j * (1 - q2) * q2 ** k
                         for j in range(64) for k in range(256)]
        reference = -sum(p * math.log2(p) for p in probabilities)
        self.assertAlmostEqual(wg.joint_pure_entropy(0.3, 1.0), reference, places=10)

    def test_separable_state_zero_eG(self):
        # Correlated symmetric thermal state above the PPT threshold.
        e_val, m_val = wg.eg_general(2.0, 2.0, 0.5, -0.5)
        self.assertAlmostEqual(e_val, 0.0, places=10)
        self.assertAlmostEqual(m_val, 1.0, places=8)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = wg.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["symmetric_closed_vs_general_max_diff"], 1e-9)
            self.assertLess(res["fig2_origin_max_diff"], 1e-10)
            self.assertLess(res["pure_joint_additivity_max_diff"], 1e-9)


if __name__ == "__main__":
    unittest.main()
