"""Tests for the Duan-Wang-Kimble (2005, quant-ph/0505054) neutral-static gate.

Runs from directions/control with:

    python3 -B -m unittest discover -s tests -p 'test_neutral_*.py'

All integration uses only the standard library (RK4 + trapezoid).  The energy
residual ("balance") and the dt->dt/2 convergence are both asserted against the
1e-6 target.
"""

import math
import unittest

from scripts.neutral_static import branch, gate, TOL

# Main integration step.  At DT=0.02 the energy residual is ~1e-11 (well below
# the 1e-6 target) and the dt-convergence of every observable is < ~1e-10.
DT = 0.02
# Coarser step used as the base of the dt/2 convergence comparison.
DT_LOOSE = 0.1

T210 = 210.0
T100 = 100.0


def _grid_norm(y, h):
    integrand = [x * x for x in y]
    return math.sqrt(h * (0.5 * (integrand[0] + integrand[-1]) + sum(integrand[1:-1])))


def _manual_empirical(N, g):
    w = [math.comb(N, n) / (1 << N) for n in range(N + 1)]
    return sum(w[n] / (1.0 + n * g * g) for n in range(1, N + 1))


class InputOutputConsistencyTest(unittest.TestCase):
    def test_incident_normalised_and_both_ends(self):
        for n in (0, 1, 2):
            r = branch(n, 3.0, T210, 1.0, DT)
            t = r["t"]
            self.assertEqual(len(t), len(r["incident"]))
            self.assertEqual(len(t), len(r["reflected"]))
            self.assertEqual(t[0], 0.0)
            self.assertAlmostEqual(t[-1], T210, places=12)
            h = t[1] - t[0]
            self.assertLess(abs(_grid_norm(r["incident"], h) - 1.0), 1e-6)

    def test_figA_waveforms_n012(self):
        # Fig. 3A needs the T=210 n=0,1,2 reflected waveforms.
        for n, want_flip in ((0, True), (1, False), (2, False)):
            r = branch(n, 3.0, T210, 1.0, DT)
            self.assertLess(abs(r["balance"]), TOL)
            if n == 0:
                self.assertEqual(r["loss"], 0.0)  # no excited atoms, no loss
            # n=0 branch reflects with a sign flip, n>0 preserves the sign.
            self.assertEqual(r["overlap"] < 0.0, want_flip)
            self.assertGreater(abs(r["overlap"]), 0.9)
            # Pulse turns off at the boundaries.
            self.assertLess(abs(r["reflected"][0]), 1e-2)
            self.assertLess(abs(r["reflected"][-1]), 1e-2)
            # Carrier sign in the centre of the pulse.
            mid = len(r["t"]) // 2
            self.assertGreater(r["incident"][mid], 0.05)
            self.assertEqual(
                r["reflected"][mid] * r["incident"][mid] < 0.0, want_flip
            )
            # Equal-length time series for all three return channels.
            self.assertEqual(len(r["t"]), len(r["incident"]))
            self.assertEqual(len(r["incident"]), len(r["reflected"]))

    def test_energy_balance_branches(self):
        for T in (T100, T210):
            for a in (1.0, 0.5):
                for n in (0, 1, 2, 3):
                    for g in (2.0, 3.0, 6.0):
                        r = branch(n, g, T, a, DT)
                        self.assertLess(abs(r["balance"]), TOL)

    def test_static_empty_cavity(self):
        # n=0: the atoms decouple; c follows c' = -c/2 - f, loss is exactly 0.
        r = branch(0, 3.0, T210, 1.0, DT)
        self.assertEqual(r["loss"], 0.0)
        self.assertLess(r["overlap"], 0.0)  # empty-cavity reflection is flipped

    def test_argument_validation(self):
        for args in [(-1, 3.0, T210, 1.0, DT), (1, 3.0, -1.0, 1.0, DT),
                     (1, 3.0, T210, 1.0, 0.0)]:
            with self.assertRaises(ValueError):
                branch(*args)
        with self.assertRaises(ValueError):
            gate(-1, 3.0, T210, 1.0, DT)
        with self.assertRaises(ValueError):
            gate(2.5, 3.0, T210, 1.0, DT)


class GateTest(unittest.TestCase):
    def test_gate_T_and_N_fixed_g3(self):
        for T in (T100, T210):
            for N in (2, 3, 4, 5):
                r = gate(N, 3.0, T, 1.0, DT)
                self.assertLess(abs(r["balance"]), TOL)
                self.assertGreaterEqual(r["fidelity"], 0.0)
                self.assertLessEqual(r["fidelity"], 1.0)
                self.assertGreaterEqual(r["loss"], 0.0)
                self.assertGreaterEqual(r["empirical"], 0.0)
                self.assertAlmostEqual(r["empirical"], _manual_empirical(N, 3.0),
                                       places=12)

    def test_gate_loss_monotone_in_N(self):
        losses = {}
        for N in (2, 3, 4, 5):
            losses[N] = gate(N, 3.0, T210, 1.0, DT)["loss"]
        # More atoms concentrate amplitude in loss-free high-n branches.
        for N in (2, 3, 4):
            self.assertGreater(losses[N], losses[N + 1])

    def test_gate_g_sweep(self):
        losses = {}
        for g in (2.0, 3.0, 4.0, 5.0, 6.0):
            r = gate(2, g, T210, 1.0, DT)
            self.assertLess(abs(r["balance"]), TOL)
            self.assertLessEqual(r["fidelity"], 1.0)
            self.assertGreater(r["fidelity"], 0.9)
            losses[g] = r["loss"]
        # Stronger coupling suppresses spontaneous emission (Fig. 3C trend).
        for g in (2.0, 3.0, 4.0, 5.0):
            self.assertGreater(losses[g], losses[g + 1])

    def test_a_diagnostic(self):
        # a = 0.5 is the diagnostic variant: less atomic decay -> smaller loss.
        full = gate(2, 3.0, T210, 1.0, DT)
        half = gate(2, 3.0, T210, 0.5, DT)
        self.assertLess(abs(full["balance"]), TOL)
        self.assertLess(abs(half["balance"]), TOL)
        self.assertGreater(full["loss"], half["loss"])
        self.assertGreater(half["loss"], 0.0)


class ConvergenceTest(unittest.TestCase):
    def test_convergence_branch(self):
        for T in (T100, T210):
            base = branch(1, 3.0, T, 1.0, DT_LOOSE)
            fine = branch(1, 3.0, T, 1.0, 0.5 * DT_LOOSE)
            self.assertLess(abs(base["overlap"] - fine["overlap"]), TOL)
            self.assertLess(abs(base["loss"] - fine["loss"]), TOL)
            self.assertLess(abs(base["balance"] - fine["balance"]), TOL)

    def test_convergence_gate(self):
        base = gate(3, 3.0, T210, 1.0, DT_LOOSE)
        fine = gate(3, 3.0, T210, 1.0, 0.5 * DT_LOOSE)
        for key in ("fidelity", "loss", "empirical", "balance"):
            self.assertLess(abs(base[key] - fine[key]), TOL)


if __name__ == "__main__":
    unittest.main()
