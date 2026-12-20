import math
import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fiurasek_gaussian_cp_maps as fg


class FiurasekGaussianCPMaps(unittest.TestCase):
    def test_schur_complement_physical(self):
        chi = fg.tmsv_cm(0.7)
        g_in = 0.6 * np.eye(2)
        g_out, _ = fg.schur_output_cm(chi, g_in)
        self.assertGreaterEqual(fg.sympl_min_eig(g_out), 0.5 - 1e-10)
        self.assertAlmostEqual(fg.sympl_min_eig(g_out), math.sqrt(np.linalg.det(g_out)), places=10)

    def test_independent_copies_are_physical_and_have_entangled_pairs(self):
        cm = 0.7 * fg.tmsv_cm(0.6) + 0.15 * np.eye(4)
        joint = fg.independent_copies(cm)
        first, second = [0, 1, 4, 5], [2, 3, 6, 7]
        np.testing.assert_allclose(joint[np.ix_(first, second)], 0, atol=1e-10)
        np.testing.assert_allclose(joint[np.ix_(first, first)], cm, atol=1e-10)
        np.testing.assert_allclose(joint[np.ix_(second, second)], cm, atol=1e-10)
        self.assertGreater(np.linalg.eigvalsh(joint)[0], 0)
        self.assertGreaterEqual(fg.sympl_min_eig(joint), 0.5 - 1e-10)
        self.assertAlmostEqual(fg.pt_min_eig(cm), (0.3 + 0.7 * math.exp(-1.2)) / 2, places=10)

    def test_schur_complement_reflects_input_momentum(self):
        r, offdiag = 0.7, 0.2
        a, c = math.cosh(2 * r) / 2, math.sinh(2 * r) / 2
        g_out, _ = fg.schur_output_cm(fg.tmsv_cm(r), np.array([[0.8, offdiag], [offdiag, 0.8]]))
        expected = c * c * offdiag / ((a + 0.8) ** 2 - offdiag ** 2)
        self.assertAlmostEqual(g_out[0, 1], expected, places=10)

    def test_projection_conditions_correlated_modes(self):
        # Projecting just one arm of a TMSV onto vacuum prepares vacuum on the other.
        # Modes B1 and B2 are spectator vacua.
        cm = np.eye(8) / 2
        cm[:4, :4] = fg.tmsv_cm(0.6)
        projected = fg.vacuum_project(cm)
        np.testing.assert_allclose(projected, np.eye(4) / 2, rtol=0, atol=1e-10)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = fg.run(Path(tmp) / "metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertLess(res["choi_squeezing_vs_direct_max_diff"], 1e-10)
            self.assertLess(res["conditional_displacement_cov_diff"], 5e-3)
            self.assertTrue(res["two_copy_vacuum_projection_preserves_E_N"])
            self.assertAlmostEqual(res["pt_min_eig_after_two_copy_protocol"],
                                   (0.3 + 0.7 * math.exp(-1.2)) / 2, places=10)


if __name__ == "__main__":
    unittest.main()
