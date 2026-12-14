"""Cross-check sparse steady states, spectra, and plot coordinates."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import boozer_laser as laser
from boozer_scaling import solve
from compare_boozer_scaling import ARCHIVE, conditions, interpolate, reference


class ScalingTest(unittest.TestCase):
    def test_short_cavity_against_original_solver(self):
        for i3, f in ((.1, 1.), (3., 1.), (48., .1)):
            old = laser.quantum(i3, f, 8)
            obs, checks = solve(i3, 3., f, 4.2, 8)
            self.assertLess(max(checks.values()), 1e-10)
            for key in laser.METRICS:
                self.assertAlmostEqual(old[key], obs[key], delta=1e-9, msg=key)

    def test_semiclassical_scaling(self):
        a, b = (laser.semiclassical_state(.9, f, i4=2.) for f in (1., 2500.))
        self.assertGreater(a['n'], 0.)
        self.assertAlmostEqual(a['normalized'], b['normalized'])
        self.assertAlmostEqual(a['n']*2500, b['n'])
        self.assertNotAlmostEqual(a['n'], laser.semiclassical_state(.9)['n'])
        self.assertEqual(conditions('4a', 'normalized', .9), (.9, 2., 2500))

    def test_quantum_regression(self):
        obs, checks = solve(.5, .5, 1., 4.2, 12, np.array([-21., -3., 0., 3., 21.]))
        self.assertLess(checks['time_zero'], 1e-12)
        self.assertLess(max(checks.values()), 1e-10)
        self.assertTrue(np.all(obs['spectrum'] > 0))
        np.testing.assert_allclose(obs['spectrum'], obs['spectrum'][::-1], rtol=1e-11)

    def test_long_cavity_cutoff(self):
        a, b, c = [solve(3., 3., 2500., 4., k)[0] for k in (49, 160, 200)]
        for key in laser.METRICS:
            self.assertAlmostEqual(b[key], c[key], delta=1e-6)
        self.assertGreater(c['n']-a['n'], 1.)
        self.assertGreater(c['Q']-a['Q'], .8)

    def test_log_axis_and_domain(self):
        curves = reference(ARCHIVE/'reference.csv')
        self.assertIsNone(interpolate(curves, '11b', '0.5', 1000))
        self.assertAlmostEqual(interpolate(curves, '11b', '0.5', -21.), .00039273423, places=10)
        self.assertAlmostEqual(interpolate(curves, '5c', 'n', 3.), 27.67221528, places=6)
        log = {('11b', '0.5'): np.array([[0., 2.], [1., .01]])}
        self.assertAlmostEqual(interpolate(log, '11b', '0.5', 1.), .1)
