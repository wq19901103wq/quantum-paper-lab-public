"""Physical and numerical checks; run from control:

python3 -B -m unittest discover -s tests -p test_boozer_laser.py

2026-12-15: all 26 fixed points at cutoffs 8 and 10 gave identical binary64
requested observables; maximum stationary residual 3.783e-16. This is
numerical convergence only; original figure digitization is done separately.
At I3=48,f=1, cutoff 2 changes g2 by 9.08348e-4 versus cutoff 8, while
cutoff 4 changes it by 1.873e-10. Thus the convergence test is sensitive
to a genuinely insufficient cutoff. No original-figure tolerances fitted.
"""
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import boozer_laser as laser


class BoozerLaserTests(unittest.TestCase):
    def test_all_figure_points_physical_and_cutoff(self):
        for f in (1, 1/99):
            for pump in laser.I3_POINTS:
                with self.subTest(f=f, i3=pump):
                    a = laser.quantum(pump, f, 8)
                    b = laser.quantum(pump, f, 10)
                    for key in laser.METRICS:
                        self.assertTrue(math.isfinite(a[key]), key)
                        self.assertLessEqual(abs(a[key]-b[key]), 1e-6, key)
                    for result in (a, b):
                        self.assertAlmostEqual(result['trace'], 1, places=12)
                        self.assertLess(result['residual'], 1e-11)
                        self.assertLess(result['hermiticity'], 1e-11)
                        self.assertGreaterEqual(result['min_eigenvalue'], -1e-11)
                        self.assertLess(result['top_probability'], 1e-12)
                        self.assertLess(result['balance_residual'], 1e-11)
                        self.assertAlmostEqual(sum(result[s] for s in laser.LEVELS), 1, places=12)
                        self.assertAlmostEqual(result['Q'], result['n']*(result['g2']-1), places=13)
                    self.assertLess(a['g2'], 1)
                    if f < 1:
                        self.assertLess(a['g2'], .02)

    def test_full_density_oracle(self):
        """Unprojected 12-state Liouvillian, separately assembled from matrices.

        This checks collective cavity jumps, the symmetry projection and
        all four branching rates, without invoking the block assembler.
        """
        d = 12
        h = [[0j]*d for _ in range(d)]
        for n in range(3):
            for i, j, v in ((4*n, 4*n+2, math.sqrt(5)),
                            (4*n+1, 4*n+3, math.sqrt(3))):
                h[i][j] = h[j][i] = v
            if n < 2:
                i, j = 4*n+2, 4*(n+1)+1
                h[i][j] = h[j][i] = (16/2.6)*math.sqrt(n+1)
        jumps = []
        cavity = [[0j]*d for _ in range(d)]
        for n in (1, 2):
            for s in range(4):
                cavity[4*(n-1)+s][4*n+s] = math.sqrt((4.2/2.6)*n)
        jumps.append(cavity)
        for t, s, rate in ((0, 2, 3/4), (1, 2, 1/4), (1, 3, 7/12), (0, 3, 5/12)):
            jump = [[0j]*d for _ in range(d)]
            for n in range(3):
                jump[4*n+t][4*n+s] = math.sqrt(rate)
            jumps.append(jump)
        products = [[[sum(jump[k][i].conjugate()*jump[k][j] for k in range(d))
                       for j in range(d)] for i in range(d)] for jump in jumps]
        a = [[0j]*(d*d) for _ in range(d*d)]
        for i in range(d):
            for j in range(d):
                for u in range(d):
                    for v in range(d):
                        value = -1j*(h[i][u]*(v == j)-(i == u)*h[v][j])
                        for jump, prod in zip(jumps, products):
                            value += 2*jump[i][u]*jump[j][v].conjugate()-prod[i][u]*(v == j)-(i == u)*prod[v][j]
                        a[d*i+j][d*u+v] = value
        original = a[0][:]
        a[0] = [complex(i == j) for i in range(d) for j in range(d)]
        x = laser._solve(a, [1]+[0]*(d*d-1))
        self.assertLess(abs(sum(v*w for v, w in zip(original, x))), 1e-12)
        result = laser.quantum(5, nmax=2)
        n = sum((i//4)*x[d*i+i].real for i in range(d))
        factorial = sum((i//4)*(i//4-1)*x[d*i+i].real for i in range(d))
        self.assertAlmostEqual(n, result['n'], places=12)
        self.assertAlmostEqual(factorial/n**2, result['g2'], places=11)
        for s, name in enumerate(laser.LEVELS):
            self.assertAlmostEqual(sum(x[d*i+i].real for i in range(s, d, 4)), result[name], places=12)

    def test_semiclassical_branch_and_scaling(self):
        for pump in (0, .1, .8, 1, 2, 3, 5, 6, 7, 10, 48):
            a = laser.semiclassical_state(pump)
            b = laser.semiclassical_state(pump, 1/99)
            self.assertLess(a['field_residual'], 1e-11)
            self.assertLess(a['residual'], 1e-11)
            self.assertAlmostEqual(a['normalized'], b['normalized'], places=11)
            self.assertAlmostEqual(a['n']/99, b['n'], places=12)
            self.assertAlmostEqual(sum(a[s] for s in laser.LEVELS), 1, places=12)
            self.assertTrue(all(a[s] >= -1e-12 for s in laser.LEVELS))
        self.assertEqual(laser.semiclassical(.1), 0)
        self.assertGreater(laser.semiclassical(1), 0)
        self.assertGreater(laser.semiclassical(5), 0)
        self.assertEqual(laser.semiclassical(7), 0)

    def test_dark_limit_and_validation(self):
        result = laser.quantum(0)
        self.assertAlmostEqual(result['g3'], 1, places=12)
        self.assertAlmostEqual(result['n'], 0, places=12)
        self.assertTrue(math.isnan(result['g2']))
        for i3, f in ((-1, 1), (1, 0), (math.nan, 1), (1, math.inf)):
            with self.assertRaises(ValueError):
                laser.quantum(i3, f)
            with self.assertRaises(ValueError):
                laser.semiclassical_state(i3, f)

    def test_eigenvalue_diagnostic(self):
        self.assertAlmostEqual(laser._minimum_eigenvalue([[.5, .6j], [-.6j, .5]]), -.1, places=12)
        self.assertAlmostEqual(laser._minimum_eigenvalue([[.5, .5j], [-.5j, .5]]), 0, places=12)

    def test_cutoff_sensitivity(self):
        low = laser.quantum(48, nmax=2)
        medium = laser.quantum(48, nmax=4)
        high = laser.quantum(48, nmax=8)
        self.assertGreater(abs(low['g2']-high['g2']), 1e-4)
        self.assertLess(abs(medium['g2']-high['g2']), 1e-6)


if __name__ == '__main__':
    unittest.main()
