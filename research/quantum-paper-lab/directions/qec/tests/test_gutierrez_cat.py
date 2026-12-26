import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import gutierrez_cat as c
import gutierrez_pseudo_thresholds as old


def data_space(theta):
    """Independent 128-amplitude evolution. No syndrome compression for the seven data bits."""
    logical, decoders = old.steane_setup()
    plus = (logical[:, 0] + logical[:, 1])/math.sqrt(2)
    bits = (np.arange(128)[:, None] >> np.arange(6, -1, -1)) & 1
    z = 1-2*bits
    phase = np.exp(-.5j*theta*z)
    cat0 = np.exp(-.5j*theta)**8
    cat1 = cat0.conjugate()

    def measure(states):
        for k, qubits in enumerate(old.X_STABS*2):
            if k < 3:
                flip = sum(1<<(6-j) for j in qubits)
                u = cat0*states
                v = cat1*states[:, np.arange(128)^flip]
                states = np.concatenate([u+v, u-v], axis=0)/2
            states *= np.prod(phase[:, qubits], axis=1)
        return states

    first = measure((plus*phase.prod(axis=1))[None])
    second = measure(first).reshape(8, 8, 128)
    match = second[np.arange(8), np.arange(8)]
    agree = (math.cos(4*theta)**4+math.sin(4*theta)**4)**3
    retry = np.concatenate([match*math.sqrt(1-agree), second[~np.eye(8, dtype=bool)]])
    third = measure(retry).reshape(8, 64, 128)
    histories = np.concatenate([match[:,None,:]*math.sqrt(agree), third], axis=1)
    for i in range(1,8):
        histories[i] *= z[:,i-1]
    # Project onto all eight Z-error sectors using the legacy physical decoder.
    recovered = histories.reshape(-1,128) @ np.vstack(decoders[:8]).T
    out = recovered.reshape(-1,2) @ old.H
    return 2*out.T @ out.conj()


class CatChecks(unittest.TestCase):
    def test_data_space(self):
        for theta in (.005, .03, .061, .17):
            np.testing.assert_allclose(c.channel_map(theta), data_space(theta), atol=1e-12, rtol=0)

    def test_channels(self):
        for ch in c.TARGETS:
            for theta in (0., .0001, .03, .2):
                m = c.channel_map(theta, ch)
                np.testing.assert_allclose(m, m.conj().T, atol=1e-12, rtol=0)
                self.assertAlmostEqual(m.trace(), 2)
                self.assertAlmostEqual(m[0,1].real, 0)
                self.assertGreaterEqual(np.linalg.eigvalsh(m)[0], -1e-12)
                if not theta:
                    np.testing.assert_array_equal(m, np.diag([2,0]))

    def test_fault_pairs(self):
        for order in ('XXXZZZ', 'ZZZXXX', 'XZXZXZ', 'ZXZXZX'):
            seq = [order[:i].count(op)+(3 if op=='Z' else 0) for i,op in enumerate(order)]
            counts = c.coefficients(seq)
            rot = c.leading("RZC", order)[1]
            twirl = c.leading("PCa", order)[1]
            np.testing.assert_allclose([*rot, twirl[1]], [counts[k] for k in ("IZ","ZZ","PCa")],
                                       rtol=1e-7)
        self.assertEqual(c.coefficients(range(6))["malignant"],2359)
        self.assertEqual(c.coefficients(range(6))["IZ"],168)

    def test_perfect_recovery(self):
        t = 1.e-4
        rho = np.zeros((1,16,16),complex)
        rho[0,0,0] = 1
        chi = c.decode(c.noise(rho, range(7), *c.params(t, "RZC")))
        np.testing.assert_allclose([chi[0,1].imag/t**3, chi[1,1].real/t**4], [3.5, 7.875], rtol=1e-6)

    def test_roots(self):
        with tempfile.TemporaryDirectory() as d:
            m = c.run(Path(d)/"metrics.json")
            for points in m["line_intersections_mrad"].values():
                self.assertAlmostEqual(points["Fig5"], points["Fig6"], places=5)
            self.assertEqual(m["schedules"],120)
            self.assertEqual(m["within_5_percent"],dict(IZ=0, ZZ=4, PCa=0))
            for r in m["thresholds"]:
                if not r["measured"]:
                    self.assertEqual(r["metric"], "e")
                    continue
                t = r["measured"]/1000
                vals = []
                for angle in (.999*t, 1.001*t):
                    chi = c.channel_map(angle, r["channel"])
                    k = {"e":0,"trace":2,"diamond":4}[r["metric"]]
                    vals.append(c.metrics(chi[1,1].real/2, chi[0,1].imag/2)[k]
                                - c.metrics(*c.params(angle, "RZC"))[k])
                self.assertLess(vals[0], 0)
                self.assertGreater(vals[1], 0)
