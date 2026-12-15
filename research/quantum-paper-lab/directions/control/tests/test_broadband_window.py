import importlib.util
import math
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "window", Path(__file__).resolve().parents[1] / "scripts/broadband_window.py"
)
w = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(w)


class WindowTests(unittest.TestCase):
    def test_original_spectra_and_threshold_limit(self):
        for e in w.EPS:
            for x in (0.0, 0.1, 2.0, 10.0):
                a = (1 + e) ** 2 + x * x
                b = (1 - e) ** 2 + x * x
                self.assertAlmostEqual(w.noise(e, x, 5), b / a, places=13)
                self.assertAlmostEqual(
                    w.noise(e, x, 6), 2 * a * b / (a * a + b * b), places=13
                )
        self.assertEqual(w.noise(1.0, 0.0, 5), 0.0)
        self.assertAlmostEqual(w.noise(1.0, 0.0, 6), 0.0)

    def test_frequency_integral(self):
        for e in (0.1, 1.0):
            for f in (5, 6):
                for x in (0.0, 3.0):
                    numeric = w.numerical_covariance(e, x, x, f)
                    self.assertLess(abs(numeric - w.projected_noise(e, x, f)), 2e-8)
                self.assertLess(
                    abs(
                        w.numerical_covariance(e, 0.0, w.H, f)
                        - w.covariance(e, 0, 1, f)
                    ),
                    2e-8,
                )

    def test_infinite_window(self):
        for e in w.EPS:
            for f in (5, 6):
                self.assertLess(
                    abs(w.projected_noise(e, 2.0, f, 1e7) - w.noise(e, 2.0, f)), 1e-6
                )

    def test_correlations_are_not_discarded(self):
        self.assertGreater(abs(w.covariance(1.0, 0, 1, 5)), 1e-5)
        for f in (5, 6):
            for m in range(-4, 5):
                for n in range(-4, 5):
                    c = w.covariance(0.4, m, n, f)
                    self.assertLess(
                        abs(c - complex(w.covariance(0.4, n, m, f)).conjugate()), 1e-12
                    )
                    self.assertLessEqual(
                        abs(c) ** 2,
                        w.covariance(0.4, m, m, f) * w.covariance(0.4, n, n, f) + 1e-12,
                    )
            # Deterministic quadratic forms in the retained noise block.
            for phase in (0.0, 0.7, 2.0):
                v = [
                    complex(math.cos(i * phase), math.sin(i * phase)) for i in range(9)
                ]
                q = sum(
                    v[m + 4].conjugate() * w.covariance(0.4, m, n, f) * v[n + 4]
                    for m in range(-4, 5)
                    for n in range(-4, 5)
                )
                self.assertGreaterEqual(q.real, -1e-12)

    def test_cutoff_and_selection(self):
        for e in w.EPS:
            for f in (5, 6):
                r = w.cutoff(e, f, w.T)
                self.assertAlmostEqual(w.fidelity(e, r, f, w.T), 0.51, places=13)
                s = w.span(e, f)
                self.assertGreaterEqual(s["last_f"], 0.51)
                self.assertLess(s["next_f"], 0.51)
                self.assertAlmostEqual(s["span"], (s["count"] - 1) * w.H)


if __name__ == "__main__":
    unittest.main()
