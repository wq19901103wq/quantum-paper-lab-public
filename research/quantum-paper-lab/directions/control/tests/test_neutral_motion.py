"""Numerical checks for the supplied 2005 Fig. 3D equations."""
import json
import math
import random
import unittest

from scripts.neutral_motion import _evolve, simulate


def scalar_branch(a, dt, phases, subset, T):
    """Independent standard-library RK4, one explicitly selected branch."""
    active = [p for i, p in enumerate(phases) if subset & (1 << i)]
    n = len(active)
    h = T / math.ceil(T / dt)
    norm = math.sqrt(T / 5 * math.sqrt(math.pi / 2) * math.erf(5 / math.sqrt(2)))

    def rhs(t, y):
        f = math.exp(-((t - T / 2) / (T / 5))**2) / norm
        g = [3 + math.sin(t / 6 + p) for p in active]
        return ([-y[0] / 2 - sum(g[i] * y[i+1] for i in range(n)) - f]
                + [g[i] * y[0] - a * y[i+1] for i in range(n)]
                + [2 * a * sum(v*v for v in y[1:n+1]), (f+y[0])**2])

    y = [0.] * (n + 3)
    for j in range(math.ceil(T / dt)):
        k1 = rhs(j*h, y)
        k2 = rhs(j*h+h/2, [v+h*k/2 for v, k in zip(y, k1)])
        k3 = rhs(j*h+h/2, [v+h*k/2 for v, k in zip(y, k2)])
        k4 = rhs(j*h+h, [v+h*k for v, k in zip(y, k3)])
        y = [v+h*(p+2*q+2*r+s)/6
             for v, p, q, r, s in zip(y, k1, k2, k3, k4)]
    return y[-2], y[-2]+y[-1]+sum(v*v for v in y[:n+1])-1


class NeutralMotionTests(unittest.TestCase):
    def test_independent_scalar_and_empty_branch(self):
        phases = [0.2, 1.1, 2.3, 3.7, 5.2]
        for a in (1., .5):
            loss, balance = _evolve(a, .01, [phases], T=10.)
            for subset in (0, 1, 3, 10, 31):
                expected = scalar_branch(a, .01, phases, subset, 10.)
                self.assertAlmostEqual(loss[1, subset], expected[0], places=12)
                self.assertAlmostEqual(balance[1, subset], expected[1], places=12)
            self.assertEqual(loss[1, 0], 0.)

    def test_full_ensemble_convergence(self):
        for a in (1., .5):
            coarse = simulate(a, .05)
            fine = simulate(a, .025)
            json.dumps(fine, allow_nan=False)
            self.assertEqual(set(fine), {2, 3, 4, 5})
            for n in fine:
                self.assertEqual(len(fine[n]['moving']), 32)
                self.assertLess(fine[n]['balance'], 1e-6)
                self.assertLess(coarse[n]['balance'], 1e-6)
                self.assertLess(abs(coarse[n]['static']-fine[n]['static']), 1e-6)
                for x, y in zip(coarse[n]['moving'], fine[n]['moving']):
                    self.assertTrue(0 <= y <= 1)
                    self.assertLess(abs(x-y), 1e-6)
            rng = random.Random(505054)
            phase = [[rng.uniform(0, 2*math.pi) for _ in range(5)]]
            loss, _ = _evolve(a, .025, phase)
            for n in fine:
                self.assertAlmostEqual(fine[n]['moving'][0],
                                       float(loss[1, :2**n].mean()), places=12)
                self.assertAlmostEqual(fine[n]['static'],
                                       float(loss[0, :2**n].mean()), places=12)

    def test_invalid_inputs(self):
        for args in ((-1, .05), (1, 0), (1, float('nan')), (float('inf'), .05)):
            with self.assertRaises(ValueError):
                simulate(*args)
        with self.assertRaises(ValueError):
            simulate(1, .05, samples=0)


if __name__ == '__main__':
    unittest.main()
