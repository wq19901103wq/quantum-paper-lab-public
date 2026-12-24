import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import huelga_ramsey_entanglement as hre


class HuelgaRamseyEntanglement(unittest.TestCase):
    def test_eq14_common_limit(self):
        # Eq. (14): both preparations reach sqrt(2 e / (n tau_dec T)) at their optimal shot times
        for n in (1, 2, 4, 6):
            lim = hre.limit_uncertainty(n)
            self.assertAlmostEqual(hre.uncorrelated_uncertainty(0.5, n, 1.0, 1.0), lim, places=10)
            self.assertAlmostEqual(hre.ghz_uncertainty(0.5 / n, n, 1.0, 1.0), lim, places=10)

    def test_footnote15_state(self):
        # n=2 symmetric state a=sqrt(0.3), b=sqrt(0.2) gives ~2% improvement over Eq. (14)
        B2 = hre.symmetric_dicke_basis(2)
        Sx, Sy, _ = hre.spin_matrices(2)
        a14 = [math.sqrt(0.3), math.sqrt(0.2)]
        sens, t_opt = hre.generalized_ramsey_sensitivity(
            a14, B2.conj().T @ Sx @ B2, B2.conj().T @ (Sy @ Sy) @ B2, 2)
        imp = 100.0 * (1.0 - sens / hre.limit_uncertainty(2))
        self.assertGreater(imp, 1.5)
        self.assertLess(imp, 2.5)
        self.assertGreater(t_opt, 0.0)

    def test_dicke_basis_symmetric(self):
        # symmetric basis states are normalized and mutually orthogonal
        for n in (2, 3, 4):
            B = hre.symmetric_dicke_basis(n)
            np_b = B.conj().T @ B
            for i in range(np_b.shape[0]):
                for j in range(np_b.shape[0]):
                    self.assertAlmostEqual(float(np_b[i, j].real), 1.0 if i == j else 0.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = hre.run(Path(tmp) / "metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertLess(res["fig4_dashed_visual_max_dev"], 0.6)
            self.assertLess(res["fig4_solid_visual_max_dev"], 0.8)
            self.assertLess(res["eq14_common_limit_max_err"], 1e-10)
            # Eq. (21): stored optimal parameters satisfy the t_opt equation
            self.assertLess(res["eq21_root_max_residual"], 1e-8)


if __name__ == "__main__":
    unittest.main()
