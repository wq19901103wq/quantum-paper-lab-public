"""Analytic and independent checks of the DP propagation and signed metric."""

import importlib.util
import math
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/robust_dopri.py"
SPEC = importlib.util.spec_from_file_location("robust_dopri", SCRIPT)
dp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dp)


class DormandPrinceTests(unittest.TestCase):
    def test_signed_constant_drive(self):
        for amp in (-0.7, 0.5, 2.0):
            z = math.pi * amp
            q, st = dp.integrate(
                lambda t, y: (-1j * z * y[1], -1j * z * y[0]), 1e-12, 1e-14
            )
            self.assertLess(
                max(abs(a - b) for a, b in zip(q, (math.cos(z), math.sin(z), 0, 0))),
                2e-11,
            )
            self.assertLessEqual(st["max_accepted_scaled_error"], 1)
            self.assertLessEqual(st["max_step"], 1 / 64)

    def test_detuned_rotating_drive(self):
        # Independent rotating-frame constant Hamiltonian solution,
        # with endpoint z rotations: a=e^-i*pi*d (cos r+i*pi*d*sin(r)/r).
        amp, delta = 0.83, 0.37
        curves = {
            (0, "A"): ([-0.5, 0.5], [amp, amp]),
            (0, "phase"): ([-0.5, 0.5], [0.0, 0.0]),
        }
        q, _ = dp.integrate(dp.rhs(curves, 0, delta), 1e-12, 1e-14)
        r = math.pi * math.hypot(amp, delta)
        e = complex(math.cos(math.pi * delta), -math.sin(math.pi * delta))
        a = e * complex(math.cos(r), math.pi * delta * math.sin(r) / r)
        expected = (a.real, math.pi * amp * math.sin(r) / r, 0.0, -a.imag)
        self.assertLess(max(abs(x - y) for x, y in zip(q, expected)), 2e-11)

    def test_rejections_and_convergence(self):
        f = lambda t, y: (-70j * y[1], -70j * y[0])
        loose, _ = dp.integrate(f, 1e-5, 1e-7, hmax=0.5)
        fine, st = dp.integrate(f, 1e-11, 1e-13, hmax=0.5)
        truth = (math.cos(70), math.sin(70), 0.0, 0.0)
        error = lambda q: max(abs(x - y) for x, y in zip(q, truth))
        self.assertLess(error(fine), error(loose) / 1000)
        self.assertGreater(st["rejected"], 0)

    def test_signed_fidelity_and_norm_drift(self):
        self.assertAlmostEqual(dp.observables((-1.0, 0.0, 0.0, 0.0), 0)[1], 2.0)
        vals, inf, drift, trace = dp.observables((1.00000001, 0.0, 0.0, 0.0), 0)
        self.assertEqual(inf, 0.0)
        self.assertGreater(drift, 0.0)
        self.assertGreater(trace, 0.0)
        self.assertEqual(vals["c0_sq"], 1.0)

    def test_disjoint_strokes(self):
        r = dict(low="0", high="1", low2="2", high2="3")
        self.assertFalse(dp.inside(1.5, dp.bands(r)))
        self.assertTrue(dp.inside(2.0, dp.bands(r)))

    def test_input_signs_and_interpolation(self):
        curves = dp.load_controls()
        self.assertEqual(len(curves), 22)
        self.assertTrue(
            any(min(y) < 0 for (k, v), (x, y) in curves.items() if v == "A")
        )
        self.assertEqual(dp.interpolate(([0.0, 1.0], [-2.0, 4.0]), 0.5), 1.0)


if __name__ == "__main__":
    unittest.main()
