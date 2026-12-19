"""Validate the fast finite-field solver against explicit frequency modes."""
from math import pi, sqrt
from pathlib import Path
import sys
import unittest

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import neutral_bath as nb


def dense(field, T, coupling, a):
    # Independent midpoint transform and one vector per mode, including phase.
    h = field.h
    omega = (np.arange(field.count)-field.count//2)*field.dw
    t = np.arange(h/2, T, h)
    raw = np.exp(1j*np.outer(omega, t))@np.exp(-((t-T/2)/(T/5))**2)
    initial = raw/np.linalg.norm(raw)
    x = np.r_[0j, 0j, initial]
    half = np.exp(-.5j*h*omega)
    m = np.zeros((len(x), len(x)))
    m[1, 0], m[0, 1], m[1, 1] = coupling, -coupling, -a
    m[2:, 0], m[0, 2:] = sqrt(field.dw/(2*pi)), -sqrt(field.dw/(2*pi))
    step = expm(h*m)
    for _ in t:
        x[2:] *= half
        x = step@x
        x[2:] *= half
    overlap = np.vdot(initial*np.exp(-1j*T*omega), x[2:])/np.linalg.norm(x[2:])
    return [overlap.real, 1-np.linalg.norm(x)**2, np.linalg.norm(x[:2])**2]


class NeutralBath(unittest.TestCase):
    def test_dense(self):
        field = nb.Field(3, 4, .025, 5)
        for g, a in [(0., 1.), (2., .5), (3., 1.)]:
            y = field.branch(g, a)
            np.testing.assert_allclose(y[:3], dense(field, 3, g, a), atol=1e-10, rtol=0.)
            self.assertLess(y[3], 1e-10)

    def test_no_spontaneous_decay(self):
        x = nb.Field(8, 16, .025).branch(2., 0.)
        self.assertLess(abs(x[1]), 1e-10)
        self.assertGreater(x[2], 0.)
        self.assertLessEqual(abs(x[0]), 1)

    def test_empty_branch_bound(self):
        field = nb.Field(100, 64, .0125)
        empty = field.branch(0., 1.)
        self.assertLess(empty[0], 0)
        self.assertLess(abs(empty[1]), 1e-9)
        for key, panel, target, tol, _ in nb.targets():
            _, T, N, _ = key
            if panel == "B" and T == 100:
                self.assertLess((1-(1-abs(empty[0]))/2**N)**2, target-tol)

    def test_targets(self):
        rows = list(nb.targets())
        self.assertEqual([sum(p == panel for _, p, *_ in rows) for panel in "BCD"], [16, 96, 8])
        self.assertEqual(len({(key, p) for key, p, *_ in rows}), 120)

    def test_discrete_normalization(self):
        stats, rows = nb.waveforms()
        self.assertEqual(len(rows), 4790)
        self.assertTrue(all(r["passed"] for r in rows))
        for k in (512, 2048):
            self.assertLess(sum(v["passed"] for v in stats[k].values()), 1000)
        b = nb.sampled_fidelities()
        self.assertEqual(len(b), 8)
        self.assertTrue(all(r["delta"] < -r["tolerance"] for r in b))


if __name__ == "__main__":
    unittest.main()
