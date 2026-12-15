"""Physical invariants and observation-only controller checks."""
import inspect
import json
import math
from pathlib import Path
import random
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import ghz_retry as retry
import ghz_feedback as model


class RetryTests(unittest.TestCase):
    def assertState(self, actual, expected):
        self.assertLess(max(abs(a-b) for a, b in zip(actual, expected)), 1e-10)

    def test_all_basis_resets(self):
        for j in range(16):
            c = retry.Controller()
            c.estimate = [float(k == j) for k in range(16)]
            beta, _ = c.action(1)
            self.assertState(model.rotate([float(k == j) for k in range(16)],
                                          beta), [.25]*16)
            self.assertEqual(c.retries, 1)
            model.validate(beta)

    def test_coherent_success_and_phase_sensitive_recovery(self):
        c = retry.Controller()
        c.estimate = [1/math.sqrt(2)] + [0.]*14 + [1/math.sqrt(2)]
        for step in range(1, 8):
            beta, alpha = c.action(step)
            self.assertEqual(beta, model.ZERO)
            c.observe(alpha, 0.)
        self.assertEqual(c.retries, 0)
        self.assertAlmostEqual(model.fidelity(c.estimate), 1.)
        for m in range(8):
            c = retry.Controller()
            c.estimate = [0.]*16
            c.estimate[m] = 1/math.sqrt(2)
            c.estimate[15-m] = (-1)**m.bit_count()/math.sqrt(2)
            c.action(8)
            c.action(9)
            self.assertAlmostEqual(model.fidelity(c.estimate), 1.)

    def test_filter_matches_separate_physical_propagation(self):
        rng = random.Random(871)
        for _ in range(20):
            c, psi = retry.Controller(), [1.]+[0.]*15
            for step in range(10):
                beta, alpha = c.action(step)
                model.validate(beta)
                model.validate(alpha)
                psi = model.rotate(psi, beta)
                if step < 9:
                    psi, r = model.measure(psi, alpha, rng)
                    c.observe(alpha, r)
                self.assertState(c.estimate, psi)
        self.assertEqual(list(inspect.signature(retry.Controller.observe).parameters),
                         ["self", "alpha", "record"])
        self.assertEqual(list(inspect.signature(retry.Controller.action).parameters),
                         ["self", "step"])

    def test_timing_and_readout_replay(self):
        row = retry.trajectory(random.Random(918))
        self.assertEqual(len(row["actions"]), 10)
        self.assertEqual(len(row["records"]), 9)
        c = retry.Controller()
        c.observe(model.ZERO, row["reset_readout"])
        for step in range(10):
            beta, alpha = c.action(step)
            self.assertEqual(list(beta), row["actions"][step])
            if step < 9:
                c.observe(alpha, row["records"][step])
        self.assertEqual(c.retries, row["retries"])
        self.assertLess(row["norm_error"], 1e-10)

    def test_born_channel_by_independent_quadrature(self):
        # Integrate probability density times conditional density matrix:
        # diagonals unchanged, off-diagonal damping exp[-gamma*dt*(c0-c1)^2].
        alpha = (1., 0., 0., 0.)
        centers = model.eigenvalues(alpha)
        psi = [1/math.sqrt(2), 1/math.sqrt(2)] + [0.]*14
        var = 1/(8*model.GAMMA*model.DT)
        lo, hi, n = -18., 18., 6000
        totals = [0., 0., 0.]
        for k in range(n+1):
            r = lo+(hi-lo)*k/n
            density = sum(.5*math.exp(-(r-v)**2/(2*var))/
                          math.sqrt(2*math.pi*var) for v in centers[:2])
            state = model.posterior(psi, centers, r)
            weight = 1 if k in (0, n) else (4 if k % 2 else 2)
            for q, value in enumerate((state[0]**2, state[1]**2,
                                       state[0]*state[1])):
                totals[q] += weight*density*value*(hi-lo)/(3*n)
        self.assertAlmostEqual(totals[0], .5, places=10)
        self.assertAlmostEqual(totals[1], .5, places=10)
        self.assertAlmostEqual(totals[2],
                               .5*math.exp(-model.GAMMA*model.DT*4), places=10)

    def test_determinism_statistics_and_serialization(self):
        data = retry.run(64)
        self.assertEqual(data, retry.run(64))
        row = data["adaptive_retry"]
        self.assertEqual(sum(row["retry_counts"]), 64)
        self.assertEqual(sum(row["mask_counts"]), 64)
        self.assertEqual(sum(row["fidelity_bins_width_0p1"]), 64)
        self.assertAlmostEqual(row["se"], row["sd"]/8)
        self.assertAlmostEqual(row["ci95"][1]-row["fidelity"], 1.96*row["se"])
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"metrics.json"
            retry.write_outputs(data, p)
            first = p.read_bytes()
            retry.write_outputs(data, p)
            self.assertEqual(first, p.read_bytes())
            self.assertEqual(json.loads(first), data)
            self.assertNotIn(b"\r", first)
            self.assertNotIn(b"\r", p.with_name("comparison.csv").read_bytes())
            self.assertNotIn(tmp, first.decode())
        with self.assertRaises(ValueError):
            retry.run(1)


if __name__ == "__main__":
    unittest.main()
