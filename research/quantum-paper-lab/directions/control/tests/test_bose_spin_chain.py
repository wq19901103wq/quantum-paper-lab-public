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

    def test_qualifying_segments(self):
        # N=2 transfers perfectly at every revival k*pi: many disjoint qualifying segments.
        segs2, a_max2 = bsc.qualifying_segments(2)
        self.assertAlmostEqual(a_max2, 1.0, places=9)
        self.assertGreater(len(segs2), 100)
        self.assertTrue(any(lo <= math.log10(math.pi) <= hi for lo, hi in segs2))
        # N=8: the qualifying set is a union of disjoint segments around separate peaks;
        # a merged first-to-last range would incorrectly bridge non-qualifying times.
        segs8, amax8 = bsc.qualifying_segments(8)
        self.assertGreater(amax8, 0.99)
        # under the paper-bar F criterion the qualifying set splits into disjoint runs
        segs8f, _ = bsc.qualifying_segments(8, mode="fidelity", f_target=0.994)
        self.assertGreaterEqual(len(segs8f), 2)
        flat = [a for lo, hi in segs8f for a in (lo, hi)]
        self.assertGreater(max(flat) - min(flat), 0.05)
        # N=45 with the digitized Fig. 2 bar as target: the local maximum cannot reach the
        # displayed F to 3 decimals, so the qualifying set must be empty (no fallback).
        segs45, _ = bsc.qualifying_segments(45, mode="fidelity", f_target=0.727810650887574)
        self.assertEqual(segs45, [])

    def test_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = bsc.run(Path(tmp)/"metrics.json")
            self.assertTrue(res["paper_reproduced"])
            self.assertTrue(res["local_checks_passed"])
            self.assertTrue(res["fig3_all_points_pass"])
            self.assertEqual(res["fig3"]["fail_N"], [])
            # Secondary fidelity-rounding criterion: 5 points differ by one display ulp.
            self.assertEqual(res["fig3"]["fidelity_criterion_fail_N"], [45, 57, 60, 62, 79])
            self.assertEqual(res["num_curve_points"], 79)
            self.assertEqual(res["num_bars"], 79)
            self.assertLess(res["max_abs_F_diff"], 1e-3)
            self.assertLess(res["max_abs_E_diff"], 1e-3)


if __name__ == "__main__":
    unittest.main()
