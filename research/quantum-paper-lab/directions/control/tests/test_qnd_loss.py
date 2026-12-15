"""Tests for qnd_loss.py (Table II loss interpretations and Figs. 13-14)."""
import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_loss as L


class TestQndLoss(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = L.build()

    def test_minima_match_analytic(self):
        for key, block in self.metrics["table_minima"].items():
            for mode, row in block.items():
                self.assertLess(abs(row["mu_minus_analytic"]), 1e-4, (key, mode))
                self.assertLess(abs(row["p_minus_analytic"]), 1e-4, (key, mode))
        self.assertAlmostEqual(self.metrics["table_minima"]["0.0010"]["vo"]["mu"],
                               0.001 ** 0.25, places=5)
        self.assertAlmostEqual(self.metrics["table_minima"]["0.0096"]["sv"]["p"],
                               math.sqrt(0.1 / 0.0096), places=5)

    def test_printed_constraints_and_intersection(self):
        inv = self.metrics["table2_inversion"]
        lo, hi = inv["intersection"]
        self.assertAlmostEqual(lo, 1.0 / 10.05 ** 2, places=12)
        self.assertAlmostEqual(hi, 0.1 / 3.15 ** 2, places=12)
        self.assertTrue(lo <= 0.01 <= hi)
        self.assertLess(0.0096, lo)
        self.assertLess(0.0010, lo)
        self.assertEqual(inv["compatible_hypotheses"], [0.01])
        checks = inv["hypothesis_checks"]
        self.assertEqual(checks["0.0100"]["failures"], [])
        self.assertEqual(checks["0.0096"]["failures"], ["vo.mu", "vo.p"])
        self.assertEqual(checks["0.0010"]["failures"],
                         ["vo.mu", "vo.p", "sv.mu", "sv.p"])

    def test_each_interval_and_monotonicity(self):
        inv = self.metrics["table2_inversion"]
        cons = {(c["scheme"], c["quantity"]): c for c in inv["constraints"]}
        for key in (("vo", "mu"), ("sv", "mu")):
            c = cons[key]
            a, b = c["interval"]
            v, t = c["printed"], c["tolerance"]
            self.assertAlmostEqual(L.analytic_minimum(key[0], a)[0], v - t, places=12)
            self.assertAlmostEqual(L.analytic_minimum(key[0], b)[0], v + t, places=12)
        for key in (("vo", "p"), ("sv", "p")):
            c = cons[key]
            a, b = c["interval"]
            v, t = c["printed"], c["tolerance"]
            self.assertAlmostEqual(L.analytic_minimum(key[0], a)[1], v + t, places=12)
            self.assertAlmostEqual(L.analytic_minimum(key[0], b)[1], v - t, places=12)
        self.assertFalse(cons["conv", "mu"]["contains_loss"])
        self.assertTrue(cons["si", "mu"]["within_tolerance"])
        # Monotone directions at a sample loss.
        self.assertLess(L.analytic_minimum("vo", 0.009)[0],
                        L.analytic_minimum("vo", 0.01)[0])
        self.assertGreater(L.analytic_minimum("vo", 0.009)[1],
                           L.analytic_minimum("vo", 0.01)[1])

    def test_figures_nominal_and_points(self):
        figs = self.metrics["figures"]
        self.assertIsNone(figs["13"]["loss_constraint"])
        c14 = figs["14"]["loss_constraint"]
        lo, hi = c14["interval"]
        self.assertTrue(lo <= 0.0096 <= hi and lo <= 0.01 <= hi)
        self.assertFalse(lo <= 0.0010 <= hi)
        self.assertAlmostEqual(c14["exact_scale_loss"], 0.18 ** 4 / 0.1, places=12)
        self.assertEqual(c14["compatible_hypotheses"], [0.0096, 0.01])
        self.assertEqual((figs["13"]["count"], figs["13"]["passed"]), (303, 303))
        self.assertEqual((figs["14"]["count"], figs["14"]["passed"]), (505, 505))
        self.assertLess(figs["13"]["max_relative_error"], L.FIG_TOL)
        self.assertLess(figs["14"]["max_relative_error"], L.FIG_TOL)
        self.assertEqual(len(self.rows), 808)
        self.assertEqual({r[0] for r in self.rows}, {"13", "14"})

    def test_outputs_utf8_lf(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "metrics.json"
            L.write_outputs(self.metrics, self.rows, out)
            mb = out.read_bytes()
            cb = (Path(td) / "comparison.csv").read_bytes()
            self.assertNotIn(b"\r", mb)
            self.assertNotIn(b"\r", cb)
            self.assertEqual(json.loads(mb.decode("utf-8"))["status"], "passed")
            with (Path(td) / "comparison.csv").open(encoding="utf-8") as f:
                self.assertEqual(len(list(csv.reader(f))), 809)


if __name__ == "__main__":
    unittest.main(verbosity=2)
