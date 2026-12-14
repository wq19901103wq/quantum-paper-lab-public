"""连续变量传态的相位、单位、探测损耗与读图约定。"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import braunstein_kimble as bk


class TeleportationTest(unittest.TestCase):
    def test_added_noise(self):
        for r in bk.CASES.values():
            for eta2 in (1, .99, .5):
                variance = (np.exp(-2*r) + 1/eta2 - 1) / 2
                np.testing.assert_allclose(bk.noise(r, eta2), np.eye(2)*variance, atol=1e-14)

    def test_parity_and_normalization(self):
        for sign in (-1, 1):
            state = bk.cat(24, sign)
            w0 = bk.qt.wigner(state, [0.], [0.], g=2)[0, 0]
            self.assertAlmostEqual(w0, sign * 2/np.pi)
            self.assertAlmostEqual(w0, bk.analytic(0., 0., 0., sign))

    def test_phase_space_and_displacement_agree(self):
        grid, fields, scores = bk.simulate(24, 6, .05)
        x, p = np.meshgrid(grid, grid)
        for key, r in bk.CASES.items():
            s = bk.width(r)
            self.assertAlmostEqual(scores[key], bk.displacement_fidelity(s), places=9)
            self.assertAlmostEqual(scores[key], bk.closed_fidelity(s), places=9)
            self.assertAlmostEqual(fields[key].sum() * .05**2, 1., places=6)
            np.testing.assert_allclose(fields[key], bk.analytic(x, p, s), atol=1e-8)
        self.assertLess(fields["quantum"].min(), 0)
        self.assertGreater(fields["classical"].min(), -1e-12)
        # 放大纵幅虽会加深负谷，却破坏保迹性。
        scaled = fields["quantum"] * (1 + 2*bk.width(bk.CASES["quantum"]))
        self.assertGreater(scaled.sum() * .05**2, 1.2)

    def test_steep_edge_discrete_vs_segment(self):
        target = np.where(bk.U > 0, 40., 0.)
        source = np.where(bk.U == 0, 20., target)
        self.assertEqual(bk.distances(source, target)[0].max(), 20.)
        self.assertLess(bk.segment_max(source, target), 1.)
