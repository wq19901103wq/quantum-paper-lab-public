import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import simon_peres_horodecki_cv as sp


class SimonPeresHorodeckiCV(unittest.TestCase):
    def test_random_generators_are_physical_and_separable(self):
        import numpy as np
        rng = np.random.default_rng(42)
        for generator in (sp.random_physical_cm, sp.random_separable_cm):
            for _ in range(12):
                V = generator(rng)
                nu = float(np.min(np.abs(np.linalg.eigvals(1j * sp.OMEGA @ V))))
                self.assertGreaterEqual(nu, 0.5 - 1e-10)
                if generator is sp.random_separable_cm:
                    self.assertGreaterEqual(sp.pt_min_eig(V), 0.5 - 1e-10)
        V = sp.random_separable_cm(np.random.default_rng(19))
        self.assertGreaterEqual(float(np.linalg.det(V[:2, 2:])), -1e-12)

    def test_tmsv_criterion(self):
        r = 0.5
        n = 0.5 * math.cosh(2 * r)
        c = -0.5 * math.sinh(2 * r)
        V = sp.np.array([[n, 0, c, 0], [0, n, 0, -c], [c, 0, n, 0], [0, -c, 0, n]])
        self.assertTrue(sp.simon_entangled(V))
        self.assertLess(sp.pt_min_eig(V), 0.5)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = sp.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["simon_vs_ppt_agreement_500"])


if __name__ == "__main__":
    unittest.main()
