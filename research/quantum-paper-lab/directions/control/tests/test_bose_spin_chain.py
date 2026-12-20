import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bose_spin_chain as bsc
import numpy as np


class BoseSpinChain(unittest.TestCase):
    def test_dct_basis_orthonormal(self):
        # The DCT eigenvectors in the paper resolve the identity at t=0 (f(0)=delta_{N,1}).
        for N in (2, 4, 9):
            self.assertAlmostEqual(bsc.transition_amplitude(N, 0.0).real, 0.0, places=12)
            _, _, w1, wn = bsc.chain_eigen(N)
            m = np.arange(1, N + 1)
            k = (m - 1) * np.pi / N
            a = np.where(m == 1, 1 / np.sqrt(N), np.sqrt(2 / N))
            basis = a[:, None] * np.cos(k[:, None] * (np.arange(N)[None, :] + 0.5))
            np.testing.assert_allclose(basis.T @ basis, np.eye(N), atol=1e-12)

    def test_optima_small_chains(self):
        amp2, _ = bsc.find_optimum(2)
        self.assertAlmostEqual(amp2, 1.0, places=9)
        amp8, _ = bsc.find_optimum(8)
        self.assertAlmostEqual(bsc.fidelity_from_amp(amp8), 0.99454, places=4)

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = bsc.run(Path(tmp)/"metrics.json")
            self.assertFalse(res["paper_reproduced"])
            self.assertTrue(res["local_checks_passed"])
            self.assertEqual(res["num_curve_points"], 79)
            self.assertEqual(res["num_bars"], 79)
            self.assertLess(res["max_abs_F_diff"], 1e-3)
            self.assertLess(res["max_abs_E_diff"], 1e-3)


if __name__ == "__main__":
    unittest.main()
