import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import eisert_nems_entanglement as en
import eisert_switch as sw


class NemsCurves(unittest.TestCase):
    def test_fourier_and_sine_reductions(self):
        for geom, site in [('Open', 7), ('Circulant', 4)]:
            k = en.chain_K(8, .1, periodic=site == 4)
            times = np.arange(1, 61, 2.)
            full = [en.log_negativity_pair(g, 0, site, 8)/np.log(2)
                    for g in en._covariance_samples(k, times)]
            np.testing.assert_allclose(sw.Pair(k, site).curve(times), full, atol=1e-12)
            np.testing.assert_allclose(sw.long_pair(site+1, geom).curve(times), full, atol=1e-12)

    def test_linear_ramp_against_ode(self):
        from scipy.integrate import solve_ivp
        v = sw.Pair(en.chain_K(8, .1, False), 7)
        for duration in [.1, 2.4, 10]:
            transfer = sw.ramp(v.w, duration)
            for w, g in zip(v.w, transfer):
                def rhs(t, y):
                    return np.r_[y[2:], -(1+(w*w-1)*t/duration)*y[:2]]
                y = solve_ivp(rhs, (0.,duration), [1.,0.,0.,1.], method='DOP853',
                              rtol=1e-12, atol=1e-13).y[:,-1]
                np.testing.assert_allclose(g.ravel(), y, atol=1e-10, rtol=0)

    def test_clipping_and_tick_intervals(self):
        paths = json.loads((sw.BASE / 'heights.json').read_text())
        rows, results = sw.compare_quench(paths)
        self.assertEqual([s['visible'] for s in results], [400]*3 + [500]*3)
        self.assertEqual(sum(s['matches'] for s in results), 2695)
        self.assertEqual(sum(s['clipped_matches'] for s in results), 300)
        diag = sw.calibration(rows)
        self.assertEqual(diag['tick_matches'], 2699)
        self.assertLess(diag['joint_range'][0], diag['joint_range'][1])
        self.assertLessEqual(diag['residuals_at_midpoint_max'], 1)

    def test_first_peak_is_not_main_peak(self):
        pair = sw.Pair(en.chain_K(8, .1, periodic=False), 7)
        t1, first, tm, high, _ = sw.peaks(pair, sw.ramp(pair.w, .1))
        self.assertLess(t1, 25)
        self.assertLess(first, .002)
        self.assertGreater(tm, 50)
        self.assertGreater(high, .11)

    def test_nonzero_beyond_500(self):
        ref = sw.independent_check()
        self.assertLess(float(ref['nu']), 1.)
        value = sw.long_pair(501, 'Infinite', 8192).curve(2764.32)[0]
        self.assertAlmostEqual(value, float(ref['log2']), places=12)
        pair = sw.long_pair(504, 'Infinite')
        self.assertGreater(pair.curve(2780.25347)[0], 2e-6)

    def test_thermal_factor_on_covariance(self):
        g = en.evolve_cm(en.chain_K(8, .3, False), 21.7, .3)
        factor = 1 / np.tanh(3.819116/2)
        val = lambda a: en.log_negativity_pair(a, 0, 7, 8)/np.log(2)
        self.assertAlmostEqual(val(factor*g), val(g)-np.log2(factor), places=12)


if __name__ == '__main__':
    unittest.main()
