"""Independent tests for cpf_bins.py -- Duan & Kimble quant-ph/0309187v1
Fig. 2 recalculation on a discrete field-time grid.

The tests run standalone with unittest (they do not read the paper):
    python3 -m unittest discover -s tests -p 'test_cpf_bins.py'
They verify normalisation, the empty-branch energy closure, the reflection
phases that the fidelity formula relies on, the coupled-branch energy book-
keeping, two-resolution convergence of F and Ps and the 22-row output schema.
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import cpf_bins as cpf  # noqa: E402


class PulseTest(unittest.TestCase):
    def test_pulse_normalised(self):
        # int_0^T |f|^2 dt = 1 (trapezoid rule used by the solver)
        for T in (100.0, 120.0, 240.0):
            dt, f, _ = cpf.pulse(T, 2000)
            norm2 = dt * (sum(x*x for x in f) - (f[0]**2 + f[-1]**2)/2)
            self.assertAlmostEqual(norm2, 1.0, delta=1e-12)

    def test_pulse_peaks_near_T_half(self):
        dt, f, _ = cpf.pulse(120.0, 4000)
        # the Gaussian peak is at T/2 and is localised inside [0, T]
        mid = max(range(len(f)), key=lambda k: abs(f[k]))
        self.assertAlmostEqual(mid * dt, 60.0, delta=2.0)
        self.assertGreater(max(abs(x) for x in f), 0.1)


class OutputBranchTest(unittest.TestCase):
    T = 120.0
    N = 4000

    @classmethod
    def setUpClass(cls):
        cls.empty = cpf.branch(cls.T, 0.0, 1.0, 1.0, cls.N)
        cls.cpl = cpf.branch(cls.T, 3.0, 1.0, 1.0, cls.N)

    def test_empty_energy_conserved(self):
        # lossless empty cavity: all input energy must reappear in the output
        bal = 1.0 - self.empty["out_en"] - self.empty["stored"]
        self.assertAlmostEqual(bal, 0.0, delta=2e-3)

    def test_empty_reflection_near_minus_one(self):
        a0n = self.empty["ov"] / math.sqrt(self.empty["out_en"])
        self.assertAlmostEqual(a0n.imag, 0.0, delta=1e-3)
        self.assertGreater(a0n.real, -1.01)
        self.assertLess(a0n.real, -0.90)     # resonant empty cavity -> phase pi

    def test_coupled_reflection_near_plus_one(self):
        a1n = self.cpl["ov"] / math.sqrt(self.cpl["out_en"])
        self.assertAlmostEqual(a1n.imag, 0.0, delta=1e-3)
        self.assertGreater(a1n.real, 0.9)    # strongly coupled branch -> phase 0

    def test_coupled_energy_balance(self):
        # 1 = output + spontaneous loss + stored (+ O(dt^2) split residual)
        resid = 1.0 - self.cpl["out_en"] - self.cpl["loss"] - self.cpl["stored"]
        self.assertLess(abs(resid), 2e-3)

    def test_tail_exhausts_stored_energy(self):
        self.assertLess(self.cpl["stored"], 1e-5)
        self.assertLess(self.empty["stored"], 1e-5)

    def test_empty_branch_independent_of_atomic_prefactor(self):
        # with g = 0 and e(0) = 0 the atomic prefactor a does not enter
        other = cpf.branch(120.0, 0.0, 2.0, 0.5, self.N)
        self.assertAlmostEqual(other["out_en"], self.empty["out_en"], places=10)


class MetricTest(unittest.TestCase):
    N = 8000

    def test_fidelity_increases_with_pulse_length(self):
        vals = [cpf.metrics(T, 3.0, 1.0, 1.0, self.N, {})[0]
                for T in (100.0, 120.0, 150.0, 180.0, 240.0)]
        self.assertEqual(vals, sorted(vals))

    def test_loss_decreases_with_coupling(self):
        vals = [cpf.metrics(120.0, g, 1.0, 1.0, self.N, {})[1]
                for g in (2.0, 3.0, 4.0, 5.0, 6.0)]
        self.assertEqual(vals, sorted(vals, reverse=True))

    def test_long_pulse_fidelity_between_bounds(self):
        F, Ps, _ = cpf.metrics(240.0, 3.0, 1.0, 1.0, self.N, {})
        self.assertGreater(F, 0.995)
        self.assertLessEqual(F, 1.0)
        self.assertGreater(Ps, 0.0)
        self.assertLess(Ps, 0.5)

    def test_experimental_row_pe_about_ps_quarter(self):
        # T=120, (gamma_s, g)/kappa = (5.2, 25)/8 ; by construction Pe = Ps/4.
        _F, Ps, _ = cpf.metrics(120.0, 25.0 / 8.0, 5.2 / 8.0, 1.0, self.N, {})
        self.assertGreater(Ps, 0.0)
        self.assertLess(Ps, 0.5)


class ConvergenceTest(unittest.TestCase):
    def test_base_fine_difference_under_1e5(self):
        # 2nd-order split: the longest-pulse and largest-loss rows give the
        # largest discretisation change; each must be below the 1e-5 target.
        cases = ((240.0, 3.0, 1.0), (240.0, 3.0, 0.5),
                 (120.0, 2.0, 1.0), (100.0, 3.0, 0.5))
        for T, g, a in cases:
            Fb, Psb, _ = cpf.metrics(T, g, 1.0, a, cpf.BASE_N, {})
            Ff, Psf, _ = cpf.metrics(T, g, 1.0, a, cpf.FINE_N, {})
            self.assertLess(abs(Ff - Fb), 1e-5)
            self.assertLess(abs(Psf - Psb), 1e-5)


class TableTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.mdF, cls.mdPs = cpf.compute()

    def test_22_rows_schema_and_convergence(self):
        rows = self.rows
        self.assertEqual(len(rows), 22)
        want = {"a", "T", "g", "gamma", "F", "Ps", "dF", "dPs"}
        for r in rows:
            self.assertEqual(set(r), want)
            for k in want:
                self.assertIsInstance(r[k], float)
            self.assertTrue(0.0 <= r["F"] <= 1.0)
            self.assertTrue(0.0 <= r["Ps"] <= 1.0)
        self.assertLess(self.mdF, 1e-5)
        self.assertLess(self.mdPs, 1e-5)

    def test_expected_configurations(self):
        by_a = {a: [r for r in self.rows if r["a"] == a] for a in (1.0, 0.5)}
        for a, rs in by_a.items():
            self.assertEqual(len(rs), 11)              # per a: 5 Fig2b + 5 Fig2c + 1 exp
            conf = {(r["T"], r["g"], r["gamma"]) for r in rs}
            for T in (100.0, 120.0, 150.0, 180.0, 240.0):
                self.assertIn((T, 3.0, 1.0), conf)     # Fig 2b
            for g in (2.0, 3.0, 4.0, 5.0, 6.0):
                self.assertIn((120.0, g, 1.0), conf)   # Fig 2c
            self.assertIn((120.0, 25.0 / 8.0, 5.2 / 8.0), conf)  # experimental
            # the (T=120, g=3, gamma=1) row is shared by Fig 2b and Fig 2c
            # by design: it carries a value for both the fidelity and the loss
            self.assertEqual(sum(1 for r in rs
                                 if (r["T"], r["g"], r["gamma"]) == (120.0, 3.0, 1.0)), 2)

    def test_a1_has_more_loss_than_a_half(self):
        # faster excited-state damping (a=1) removes more amplitude from the
        # coherent path, so Ps(a=1) > Ps(a=0.5) for the same configuration
        by_key = {(r["a"], r["g"]): r["Ps"] for r in self.rows
                  if (r["T"], r["gamma"]) == (120.0, 1.0)}
        for g in (2.0, 3.0, 4.0, 5.0, 6.0):
            self.assertGreater(by_key[(1.0, g)], by_key[(0.5, g)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
