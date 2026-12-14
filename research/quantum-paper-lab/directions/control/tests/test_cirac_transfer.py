"""双腔传态的初值、波形、前向演化与读图容差。"""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cirac_transfer as ct


class TransferTest(unittest.TestCase):
    def test_center_constraints(self):
        self.assertEqual(ct.initial_values()["printed_radicand"], -1.)
        for g in (.2, 1., 4.):
            v = ct.initial_values(g)
            self.assertAlmostEqual(v["norm"], 1.)
            self.assertAlmostEqual(v["dark"], 0.)
            self.assertGreater(v["flipped_beta_dark"], 0.)

    def test_probability_current(self):
        state = np.array([.23+.4j, .35j, -.3+.05j, .5, 0])
        for d in (0., .5, 1.):
            derivative = ct.evolution(-2., state, detuning=d)
            self.assertAlmostEqual(derivative[-1], 2*abs(state[2]+state[3])**2)
            self.assertAlmostEqual(2*np.vdot(state, derivative).real + derivative[-1], 0.)

    def test_full_propagation_vs_half_solution(self):
        t = np.linspace(-10., 10., 501)
        forward = ct.propagate(40.)
        target = ct.half_model(t, 0.)
        actual = ct.observables(forward(t))
        np.testing.assert_allclose(actual**2, target[:3], atol=1e-10, rtol=0)
        np.testing.assert_allclose([abs(ct.pulse(x)) for x in t], target[3], atol=1e-10)
        np.testing.assert_allclose(actual[:, 250], [.5, .5, -1/ct.SQ2], atol=1e-10)
        zero = 2*np.pi/(3*ct.SQ3)
        self.assertAlmostEqual(forward([zero])[0, 0], 0., places=10)
        self.assertAlmostEqual(forward([40.])[1, 0], 1., places=10)

    def test_magnitude_changes_transfer(self):
        self.assertLess(ct.pulse(-4.), 0.)
        end = ct.propagate(40., magnitude=True)([40.])[:, 0]
        self.assertGreater(end[4], .1)
        self.assertAlmostEqual(end[1]**2 + end[4], 1., places=9)

    def test_vertical_gap_accounts_for_turns_and_both_directions(self):
        x = np.array([-1., 0., 1.])
        y = np.array([0., 1., 0.])
        self.assertAlmostEqual(ct.vertical_gaps(np.array([.01]), np.array([1.]), x, y)[0], 0.)
        # 只查原图的两个端点会漏掉两点之间的峰。
        result, gaps = ct.compare((x[::2], y[::2]), x, y, y[::2])
        self.assertEqual(gaps.max(), 0.)
        self.assertEqual(result["model_to_paper"], 1.)
        self.assertFalse(result["shape_passed"])


if __name__ == "__main__":
    unittest.main()
