"""Tests for the independent Fig. 6 four-mode cavity-noise network."""
import json
import pathlib
import sys
import tempfile
import unittest

SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from broadband_network import (evaluate, network, scatter, symmetry_check,
                               write_csv)


class TestBroadbandNetwork(unittest.TestCase):
    def test_cavity_scattering(self):
        for epsilon in (0.0, 0.2, 0.6, 0.9, 1.0):
            for omega in (-2.0, -0.4, 0.3, 1.5):
                g, h = scatter(epsilon, omega)
                denominator = (1.0 - 1j * omega) ** 2 - epsilon * epsilon
                expected_g = (1.0 + epsilon * epsilon + omega * omega) / denominator
                expected_h = 2.0 * epsilon / denominator
                self.assertLess(abs(g - expected_g), 1e-13)
                self.assertLess(abs(h - expected_h), 1e-13)
                self.assertLess(abs(abs(g) ** 2 - abs(h) ** 2 - 1.0), 1e-12)
        with self.assertRaises(ZeroDivisionError):
            scatter(1.0, 0.0)

    def test_network_matches_closed_form_reference(self):
        for epsilon in (0.0, 0.1, 0.5, 0.9, 1.0):
            for omega in (-3.0, -0.2, 0.0, 0.4, 2.0):
                if epsilon == 1.0 and omega == 0.0:
                    continue
                gain, nx, np, value = network(epsilon, omega)
                a = (1.0 + epsilon) ** 2 + omega * omega
                b = (1.0 - epsilon) ** 2 + omega * omega
                expected_gain = (a * a - b * b) / (a * a + b * b)
                expected_f = 1.0 / (1.0 + 2.0 * a * b / (a * a + b * b))
                self.assertLessEqual(abs(gain - expected_gain), 1e-8)
                self.assertLessEqual(abs(value - expected_f), 1e-9)
                self.assertAlmostEqual(nx, np, delta=1e-12)
                self.assertAlmostEqual(value, 1.0 / (1.0 + nx), delta=1e-12)

    def test_symmetry_and_critical_limit(self):
        self.assertTrue(symmetry_check()["passed"])
        self.assertEqual(network(1.0, 0.0), (1.0, 0.0, 0.0, 1.0))
        self.assertEqual(network(0.0, 0.0), (0.0, 1.0, 1.0, 0.5))
        for epsilon, omega in ((1.0, 1e-4), (1.0 - 1e-6, 0.0)):
            gain, nx, np, value = network(epsilon, omega)
            self.assertGreater(value, 1.0 - 1e-6)
            self.assertAlmostEqual(gain, 1.0, delta=1e-3)
            self.assertAlmostEqual(nx, np, delta=1e-15)

    def test_invalid_inputs(self):
        for epsilon, omega in ((-0.1, 0.0), (1.1, 0.0), (0.5, float("inf")),
                               (0.5, float("nan")), (True, 0.0)):
            with self.assertRaises(ValueError):
                network(epsilon, omega)

    def test_end_to_end_and_deterministic_output(self):
        rows, metrics = evaluate()
        self.assertEqual(metrics["figures"]["fig6_quantum"]["points"], 398)
        self.assertEqual(metrics["figures"]["fig6_classical"]["points"], 25)
        self.assertTrue(all(row["within"] for row in rows))
        self.assertTrue(metrics["checks"]["scattering_identity"])
        self.assertTrue(metrics["checks"]["figure_6"])
        self.assertTrue(metrics["checks"]["peaks"])
        self.assertTrue(metrics["checks"]["symmetry"])
        self.assertTrue(metrics["checks"]["critical_limit"])
        self.assertFalse(metrics["checks"]["continuous_bandwidths"])
        self.assertEqual(metrics["summary"]["peaks_within"], 5)
        self.assertEqual(metrics["summary"]["continuous_bandwidths_within"], 1)
        self.assertEqual(metrics["summary"]["discrete_diagnostic_within"], 5)
        self.assertFalse(metrics["paper_reproduced"])
        self.assertEqual(evaluate()[1], metrics)
        text = json.dumps(metrics, ensure_ascii=False, allow_nan=False)
        self.assertNotIn("\r", text)
        self.assertNotIn("/private/", text)
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "comparison.csv"
            write_csv(path, rows)
            raw = path.read_bytes()
            self.assertNotIn(b"\r", raw)
            self.assertEqual(len(rows), 423)


if __name__ == "__main__":
    unittest.main()
