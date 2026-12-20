import numpy as np
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verstraete_four_qubit_slocc as vs


class VerstraeteFourQubitSLOCC(unittest.TestCase):
    def test_orthogonality_convention(self):
        z = np.array([[0.8, 0.6], [-0.6, 0.8]])
        self.assertAlmostEqual(np.linalg.norm(z @ z.T - np.eye(2)), 0.0, places=12)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = vs.run(Path(tmp) / "metrics.json")
        self.assertTrue(res["paper_reproduced"])
        self.assertEqual(len(res["families"]), 9)
        self.assertEqual(res["w4_state"]["nonzero_slocc_eigs"], 2)
        self.assertAlmostEqual(res["w4_state"]["reduced_2qubit_concurrence"], 0.5, places=10)
        self.assertAlmostEqual(res["la4_a0_reduced_conc14"], 2.0 / 3.0, places=10)
        gf = res["generic_slocc_filter"]
        self.assertLess(gf["max_rho_I2_err"], 1e-8)
        self.assertGreater(gf["M1_after"], gf["M1_before"])
        self.assertGreater(gf["M4_after"], gf["M4_before"])
        self.assertTrue(gf["three_tangle_unitary_invariant"])


if __name__ == "__main__":
    unittest.main()
