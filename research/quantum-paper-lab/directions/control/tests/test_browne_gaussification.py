import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import browne_gaussification as bg


class BrowneGaussification(unittest.TestCase):
    def test_fixed_point_and_ratio(self):
        lam = 0.4
        a = np.zeros(20)
        a[0], a[1] = 1.0, lam
        a2 = bg.step_schmidt(a, n_max=19)
        self.assertAlmostEqual(a2[1] / a2[0], lam, places=14)
        self.assertAlmostEqual(bg.fidelity_with_tmsv(lam ** np.arange(20), lam), 1.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = bg.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertGreater(res["lambda0_5_step3_success_prob"], 0.5)


if __name__ == "__main__":
    unittest.main()
