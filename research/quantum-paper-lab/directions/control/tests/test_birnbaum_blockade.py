"""Independent checks of excitation blocks and stationary photon statistics."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import qutip as qt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import birnbaum_blockade as bb


class BlockadeTest(unittest.TestCase):
    def test_dipole_sum_rule(self):
        ds = list(bb.dipoles())
        self.assertAlmostEqual(ds[-1][8, 19], 1)
        np.testing.assert_allclose(sum(d.dag()*d for d in ds).full(),
                                   np.diag([0.]*9+[1.]*11), atol=1e-14)

    def test_manifolds(self):
        ops = bb.operators(2)
        n, _, _, _, _, v, *_ = ops
        self.assertEqual(qt.commutator(qt.qdiags(n, 0), v).norm(), 0)
        for i, count in enumerate((9, 29, 49)):
            levels = bb.levels(ops, i)
            self.assertEqual(sum(d for _, d in levels), count)
            for (a, da), (b, db) in zip(levels, reversed(levels)):
                self.assertAlmostEqual(a, -b)
                self.assertEqual(da, db)
        with tempfile.TemporaryDirectory() as folder:
            check = bb.spectrum(Path(folder))
        self.assertTrue(check["passed"])
        self.assertEqual(check["printed_rows"], 19)
        self.assertEqual(check["groups"], [1, 13, 23])
        self.assertAlmostEqual(check["gaps"][0], 2-np.sqrt(2))

    def test_full_liouvillian(self):
        # Direct QuTiP solve, retaining *all* parity blocks; construct shifts by m' order.
        ops = bb.operators(2)
        n, m, e, _, _, v, a, b, ds = ops
        shifts = np.array([.18, .06, -.03, -.10, -.14, -.15, -.14, -.10, -.03, .06, .18])
        h = 33.9*(v+qt.qdiags(n, 0)) - 4.4*b.dag()*b - 43*qt.qdiags(e*shifts[m+5], 0)
        h += 1j*4.1*np.sqrt(.05)*(b.dag()-b)
        jumps = [np.sqrt(8.2)*c for c in (a, b)] + [np.sqrt(5.2)*c for c in ds]
        rho = qt.steadystate(h, jumps)
        ref = qt.expect((a*a).dag()*(a*a), rho) / qt.expect(a.dag()*a, rho)**2
        trial = bb.stationary(ops, -1, *bb.CORRECTED)
        self.assertTrue(bb.valid(trial))
        self.assertAlmostEqual(trial["g2"], ref, places=8)

    def test_reopening_pumped_mode(self):
        narrow, wide = [bb.stationary(bb.operators(4, (2, y)), -1, *bb.CORRECTED)
                        for y in (1, 2)]
        self.assertTrue(bb.valid(narrow) and bb.valid(wide))
        self.assertLess(abs(narrow["n_z"]/wide["n_z"]-1), .01)
        self.assertGreater(wide["factorial2"], 2*narrow["factorial2"])


if __name__ == "__main__":
    unittest.main()
