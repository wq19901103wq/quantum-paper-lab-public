"""Analytic certificates and independent expectation regression tests."""
import importlib.util
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/'scripts'
sys.path.insert(0, str(SCRIPTS))
import cpf_conditional as cpf


def row(T, N, D=(1., 0., 0.)):
    return dict(T=T, projection=N, trace=N, survival=D)


class ConditionalTests(unittest.TestCase):
    def test_expectation_is_not_ratio_of_expectations(self):
        N, D = (0., 1., 0.), (1., 1., 0.)
        conditional = sum(cpf.survival.evaluate(N, D, p) for p in (0., 1.))/2
        pooled = .5/1.5
        self.assertAlmostEqual(conditional, .25)
        self.assertNotAlmostEqual(conditional, pooled)

    def test_exact_second_derivative(self):
        self.assertEqual(cpf.curvature((0., 0., 1.), (1., 0., 0.)), 2.)
        self.assertEqual(cpf.curvature((0., 1., 0.), (1., 1., 0.)), 2.)
        self.assertAlmostEqual(cpf.curvature((0., 1., 0.), (1., 1., 0.), .5, 1.), 2/1.5**3)
        with self.assertRaises(ValueError):
            cpf.curvature((1., 0., 0.), (0., 1., 0.))

    def test_chord_and_haar_bounds(self):
        r = row(1, (0., 0., 1.))
        data = cpf.sample(r, 'projection', 8)
        self.assertLessEqual(abs(data['haar']-1/3), data['haar_error']+1e-15)
        for k in range(8):
            mid = (k+.5)/8
            chord = (data['values'][k]+data['values'][k+1])/2
            self.assertLessEqual(abs(mid**2-chord), data['chord_error']+1e-15)

    def test_single_range_excludes_arbitrary_measures(self):
        result = cpf.certificate([row(1, (0., 0., 1.))],
                                 'projection', [1.1], .01)
        self.assertEqual(result['status'], 'infeasible')
        self.assertAlmostEqual(result['gap'], .09)

    def test_pair_exclusion_despite_individual_ranges(self):
        rows = [row(1, (0., 1., 0.)), row(2, (1., -1., 0.))]
        result = cpf.certificate(rows, 'projection', [.8, .8], .01)
        self.assertEqual(result['status'], 'infeasible')
        self.assertEqual(result['kind'], 'pair_support')
        u, v = result['normal']
        for k in range(1001):
            p = k/1000
            self.assertLessEqual(u*p+v*(1-p), result['curve_upper'])
        self.assertGreater(result['rectangle_min'], result['curve_upper'])

    def test_intersecting_hull_is_unresolved_not_feasible(self):
        rows = [row(1, (0., 1., 0.)), row(2, (1., -1., 0.))]
        result = cpf.certificate(rows, 'projection', [.5, .5], .01)
        self.assertEqual(result['status'], 'unresolved')

    def test_curved_support_covers_dense_curve(self):
        rows = [row(1, (0., 1., 0.)), row(2, (0., 0., 1.))]
        result = cpf.certificate(rows, 'projection', [.5, .1], .001, 16)
        self.assertEqual(result['status'], 'infeasible')
        u, v = result['normal']
        for k in range(10001):
            p = k/10000
            self.assertLessEqual(u*p+v*p*p, result['curve_upper'])

    def test_physical_baseline_and_steps(self):
        fine = cpf.survival.solve(1., 120)
        coarse = cpf.survival.solve(1., 120, h=.025)
        self.assertAlmostEqual(cpf.survival.evaluate(
            fine['projection'], fine['survival'], .5), .99084651, places=7)
        for metric in ('projection', 'trace'):
            self.assertGreaterEqual(cpf.curvature(fine[metric], fine['survival']), 0)
            for k in range(17):
                self.assertLess(abs(cpf.survival.evaluate(fine[metric], fine['survival'], k/16)
                    -cpf.survival.evaluate(coarse[metric], coarse['survival'], k/16)), 1e-7)


if __name__ == '__main__':
    unittest.main()
