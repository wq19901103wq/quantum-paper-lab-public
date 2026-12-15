"""Independent checks of common-weight projection and direct time trace."""
import math
from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import cpf_inputs as ci
import cpf_modes as cm


class InputsTests(unittest.TestCase):
    def test_ideal_and_endpoints(self):
        modes = ([-1., 0.], [1., 0.], [1., 0.], [1., 0.])
        coeff = ci.coefficients(modes, [1., 1.])
        for p in (0., .2, .5, 1.):
            for metric in ('projection', 'trace'):
                self.assertAlmostEqual(ci.evaluate(coeff[metric], p), 1.)
        self.assertEqual(ci.windows(coeff['projection'], 1., .0006), [[0., 1.]])
        with self.assertRaises(ValueError):
            ci.evaluate(coeff['trace'], 1.1)
        with self.assertRaises(ValueError):
            ci.coefficients(([0.], [1.], [1.], [1.]), [1.])

    def test_direct_orthogonal_coherence(self):
        # At p=.5 z has a common orthogonal contribution: trace > projection.
        modes = ([0., -1.], [1., 0.], [0., 1.], [1., 0.])
        coeff = ci.coefficients(modes, [1., 1.])
        self.assertAlmostEqual(ci.evaluate(coeff['projection'], .5), .25)
        self.assertAlmostEqual(ci.evaluate(coeff['trace'], .5), .5)

    def test_complex_explicit_integral(self):
        modes = ([1j, 1.], [1., 0.], [1., -1j], [1., 0.])
        w = [.5, 1.]
        coeff = ci.coefficients(modes, w)
        norms = [math.sqrt(cm.inner(u, u, w).real) for u in modes]
        for p in (0., .17, .5, 1.):
            q = (p/2, p/2, (1-p)/2, (1-p)/2)
            z = [sum(s*prob*u[k]/norm for s, prob, u, norm
                     in zip(ci.SIGNS, q, modes, norms)) for k in range(2)]
            f = [x/norms[1] for x in modes[1]]
            self.assertAlmostEqual(ci.evaluate(coeff['trace'], p), cm.inner(z, z, w).real)
            self.assertAlmostEqual(ci.evaluate(coeff['projection'], p), abs(cm.inner(f, z, w))**2)
            self.assertGreaterEqual(ci.evaluate(coeff['trace'], p)+1e-14,
                                    ci.evaluate(coeff['projection'], p))

    def test_windows_disconnected_tangent_empty(self):
        self.assertEqual(ci.windows([0., 0., 0.], 1., .01), [])
        self.assertEqual(ci.windows([0., 0., 1.], 0., 0.), [[0., 0.]])
        pieces = ci.windows([.25, -1., 1.], .16, 0.)
        self.assertEqual(len(pieces), 2)
        self.assertAlmostEqual(pieces[0][0], .1)
        self.assertAlmostEqual(pieces[1][0], .9)
        self.assertEqual(ci.intersect([[[0., .2]], [[.3, 1.]]]), [])
        self.assertEqual(ci.intersect([[[0., .2]], [[.2, 1.]]]), [[.2, .2]])

    def test_rk4_half_matches_modes_and_joint(self):
        row = ci.solve(1., 120)
        old = cm.solve(1., 120, 3)
        self.assertAlmostEqual(ci.evaluate(row['trace'], .5), old['F_branch'], places=12)
        modes, w, *_ = cm.waves(120, 3, 1., .0125)
        m = cm.inner(modes[1], modes[0], w).real / math.sqrt(cm.inner(modes[0], modes[0], w).real)
        n = cm.inner(modes[1], modes[2], w).real / math.sqrt(cm.inner(modes[2], modes[2], w).real)
        self.assertAlmostEqual(ci.evaluate(row['projection'], .5), ((2-m+n)/4)**2, places=12)
        coarse = ci.solve(1., 120, h=.025)
        self.assertLess(row['residual'], 1e-7)
        for metric in ('trace', 'projection'):
            self.assertLess(sum(abs(x-y) for x, y in zip(row[metric], coarse[metric])), 1e-6)


if __name__ == '__main__':
    unittest.main()
