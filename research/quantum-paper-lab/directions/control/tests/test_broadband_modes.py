"""Independent finite-mode and interval checks, no external packages."""

import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/broadband_modes.py"
spec = importlib.util.spec_from_file_location("modes", SCRIPT)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ModesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = m.evaluate()

    def test_paper_input_and_cavity_spectrum(self):
        for row in self.data["rows"]:
            f, e = row["figure"], row["epsilon"]
            r = row["continuous"] / 2
            self.assertAlmostEqual(m.fidelity(f, e, r), 0.51, places=14)
            if f == 5:
                a = (1 + e) ** 2 + r * r
                self.assertAlmostEqual(
                    m.fidelity(f, e, r), 1 / (2 - 4 * e / a), places=14
                )
            else:
                a, b = (1 + e) ** 2 + r * r, (1 - e) ** 2 + r * r
                g = (a * a - b * b) / (a * a + b * b)
                # Independently propagate two noisy resources before optimal gain.
                v = ((g - 1) ** 2 * a / b + (g + 1) ** 2 * b / a) / 2
                self.assertAlmostEqual(m.fidelity(f, e, r), 1 / (1 + v), places=14)

    def test_actual_modes_and_display_equivalence(self):
        for row in self.data["rows"]:
            for phase, label in ((0.0, "integer"), (0.5, "half")):
                z = m.mode_summary(row["figure"], row["epsilon"], 0.1, phase)
                self.assertAlmostEqual(z["first"], -z["last"], places=12)
                self.assertAlmostEqual(z["count_width"] - z["span"], 0.1, places=12)
                self.assertGreaterEqual(z["edge_fidelity"], 0.51)
                self.assertLess(z["next_fidelity"], 0.51)
                self.assertEqual(z["count"] % 2, 1 if phase == 0 else 0)
            self.assertAlmostEqual(
                row["integer_span"], row["truncate_half_then_double"], places=12
            )
        self.assertEqual(self.data["passes_at_h01"]["half_count_width"], 4)
        self.assertEqual(self.data["passes_at_h01"]["integer_count_width"], 0)

    def test_interval_cells_and_actual_simulation(self):
        rules = self.data["rules"]
        interval = rules["integer_span"]["intervals"][0]
        self.assertFalse(interval["lower_closed"])
        self.assertTrue(interval["upper_closed"])
        self.assertLess(interval["lower"], 0.1)
        self.assertGreater(interval["upper"], 0.1)
        for name in ("integer_count_width", "half_span", "half_count_width"):
            self.assertEqual(rules[name]["intervals"], [])
        for h in (0.075, 0.09, 0.09999, 0.1, 0.1002, 0.1003, 0.15, 0.3, 0.5):
            ok = all(
                abs(
                    m.mode_summary(row["figure"], row["epsilon"], h, 0)["span"]
                    - row["paper"]
                )
                <= 0.05 + 1e-12
                for row in self.data["rows"]
            )
            self.assertEqual(ok, interval["lower"] < h <= interval["upper"])
        # Equality at r/(n+1) belongs to the next cell; preserve open endpoints.
        self.assertIsNone(m.intersect((1, 2, False, True), (0, 1, True, True)))

    def test_interpolation_bound_and_eps(self):
        z = self.data["interpolation"]
        self.assertGreater(z["bracket_lower_bound"], z["convex_above"])
        self.assertGreater(z["width_lower_bound"], z["allowed_upper"])
        for phase in (0.0, 0.5):
            for h in (0.001, 0.1, 0.5):
                self.assertGreaterEqual(
                    m.mode_summary(5, 1.0, h, phase)["interpolated"],
                    z["width_lower_bound"] - 1e-10,
                )
        eps = self.data["eps"]
        self.assertLess(
            eps["pair_gap"] + eps["pair_gap_error"],
            self.data["rules"]["integer_span"]["intervals"][0]["lower"],
        )
        self.assertTrue(
            all(
                c["integer_01_residual"] > 0.04 and c["half_01_residual"] > 0.04
                for c in eps["curves"]
            )
        )

    def test_frequency_and_replay(self):
        f = self.data["frequency"]
        self.assertAlmostEqual(f["at_h01_spacing_Hz"] * f["at_h01_window_seconds"], 1)
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "fresh" / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)], check=True
            )
            self.assertEqual(json.loads(out.read_text()), self.data)
            first = out.read_bytes()
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(out)], check=True
            )
            self.assertEqual(out.read_bytes(), first)
            self.assertEqual(
                len((out.parent / "comparison.csv").read_text().splitlines()), 11
            )


if __name__ == "__main__":
    unittest.main()
