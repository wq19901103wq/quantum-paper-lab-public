"""BBPSSW recurrence, corrected twirl, optimal stopping and printed Fig. 1."""
import collections
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from bbpssw import (PHIM, PHIP, PSIP, ROTATIONS, SINGLET, apply, entropy, formation,
                    projector, simulate, step, twirl, werner)
from bbpssw_compare import compare, formula_checks, summarize, vertices


class BBPSSWTest(unittest.TestCase):
    def test_erratum_for_nondiagonal_input(self):
        rho = projector(np.eye(4)[0])
        old = (rho + sum(apply(r, rho) for r in ROTATIONS))/4
        self.assertAlmostEqual(np.max(abs(old-werner(0))), 7/24)
        np.testing.assert_allclose(twirl(rho), werner(0), rtol=0, atol=1e-15)
        psi = np.array([1, 2, 3j, 4])/np.sqrt(30)
        f = abs(SINGLET @ psi)**2
        np.testing.assert_allclose(twirl(projector(psi)), werner(f), rtol=0, atol=1e-15)

    def test_both_parallel_measurement_branches(self):
        # Each of 00, 11 has probability 1/2 for two input singlets.
        success, rho = step(werner(1))
        self.assertAlmostEqual(success, 1)
        np.testing.assert_allclose(rho, werner(1), atol=1e-15)
        self.assertAlmostEqual(step(werner(.5))[0], 5/9)

    def test_modified_keeps_the_unequal_components(self):
        p, rho = step(werner(.75), modified=True)
        self.assertAlmostEqual(p, 13/18)
        spectrum = [v @ rho @ v for v in (SINGLET, PHIP, PHIM, PSIP)]
        np.testing.assert_allclose(spectrum, np.array([41, 9, 1, 1])/52)
        np.testing.assert_allclose(twirl(rho), step(werner(.75))[1], atol=1e-15)

    def test_formation_endpoints(self):
        for f, expected in ((.5, 0), (1., 1)):
            ent, mixed = formation(f)
            self.assertEqual(len(ent), 8)
            np.testing.assert_allclose(ent, expected, atol=2e-15)
            np.testing.assert_allclose(mixed, werner(f), atol=1e-15)

    def test_optimal_switch_matches_long_enumeration(self):
        for method in ('DM', 'DR'):
            for f in (.6, .8, .9):
                values = []
                rho, weight = werner(f), 1
                for _ in range(20):
                    values.append(weight*(1-entropy(rho)))
                    p, rho = step(rho, modified=method == 'DM')
                    weight *= p/2
                self.assertLess(weight, max(values))
                self.assertEqual(simulate(f, method), (max(values), int(np.argmax(values))))

    def test_analytic_grid_and_clipped_frame(self):
        original = list(vertices())
        self.assertEqual(collections.Counter(m for m, x, y in original),
                         {'D0': 26, 'DR': 31, 'DM': 36, 'E': 21})
        self.assertEqual(len(original), len(set(original)))
        rows = [compare(*v) for v in original]
        results = summarize(rows, [formula_checks(k/200) for k in range(100, 201)])
        self.assertTrue(results['formulas_pass'])
        self.assertFalse(results['paper_reproduced'])
        self.assertEqual(sum(r['rounded'] for r in rows), 110)
        self.assertEqual([(r['method'], r['F']) for r in rows if not r['visual']], [('DM', .6)])
        for method in ('DM', 'DR', 'E'):
            self.assertLess(abs(results['frame_diagnostics'][method]['delta']), 5e-6)
        d0 = results['frame_diagnostics']['D0']
        self.assertLess(abs(d0['x_at_001'] - d0['x_print']), .002)
        self.assertLess(abs(d0['x_delta']), 5e-7)


if __name__ == '__main__':
    unittest.main()
