"""Checks on the lossy cascaded evolution and Fig. 3 coordinate transform."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import cirac_loss as loss


class CiracLossTest(unittest.TestCase):
    def test_coordinates(self):
        paths = json.loads(loss.ARCHIVED.read_text())
        x, curves = loss.coordinates(paths)
        np.testing.assert_equal(x[[0,-1]], [0., .5])
        np.testing.assert_allclose(curves[:, -1], [.6791292, .6669427, .6224562], atol=1e-7)
        paths["0.05"][10][0] += 1
        with self.assertRaises(ValueError):
            loss.coordinates(paths)

    def test_flux_balance_off_trajectory(self):
        rng = np.random.default_rng(9611017)
        for t in [-2., 0., 3.]:
            y = rng.normal(size=7) + 1j*rng.normal(size=7)
            dy = loss.evolution(t, y, .13, 1/(1+.025j))
            self.assertTrue(np.all(dy[4:].real >= 0))
            self.assertAlmostEqual(2*np.vdot(y[:4], dy[:4]).real, -sum(dy[4:].real), places=12)

    def test_ideal_and_lossy(self):
        y = loss.propagate([0, .5, .5], [0, 0, .05])
        np.testing.assert_allclose(y[1,0], 1, atol=1e-10, rtol=0)
        np.testing.assert_allclose(y[5:,0], 0, atol=1e-13)
        np.testing.assert_allclose((abs(y[:4])**2).sum(axis=0)+y[4:].sum(axis=0), 1,
                                   atol=1e-10, rtol=0)
        self.assertGreater(y[6,2].real, 0)
        self.assertAlmostEqual(loss.observables(y)["probability"][1], .4201865, places=6)

    def test_observables_distinguish_phase(self):
        y = np.zeros(7, complex)
        y[1] = -1
        obs = loss.observables(y)
        self.assertEqual(obs["probability"], 1)
        self.assertEqual(obs["equal_overlap"], 0)
