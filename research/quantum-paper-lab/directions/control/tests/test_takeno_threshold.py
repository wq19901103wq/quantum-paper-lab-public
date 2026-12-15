"""Independent identities, global-fit checks and fixed-measurement constraints."""

import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import takeno_threshold as t


class ThresholdTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = t.run()

    def test_joint_fit(self):
        results = self.metrics["loss_consistency"]
        for name, r in results.items():
            self.assertFalse(r["fixed"]["feasible"])
            self.assertGreater(
                r["fixed"]["target_moment"], r["fixed"]["moment_bounds"][1]
            )
            self.assertTrue(r["compatible"])
            self.assertTrue(all(178 <= value <= 182 for value in r["thresholds_mw"]))
            self.assertEqual(r["x"][5], t.MEASURED_X)
            fit = r["fit"]
            self.assertEqual(fit["losses"][5], 0.0038)
            self.assertLessEqual(fit["max_abs_db"], t.sq.TOL)
            axis = r["x"] if name == "gain" else [math.sqrt(p / 180) for p in t.sq.P]
            residuals = [y - 0.00249 - 0.00222 * x for x, y in zip(axis, fit["losses"])]
            self.assertAlmostEqual(sum(residuals), 0, places=12)
            self.assertAlmostEqual(
                sum(x * d for x, d in zip(axis, residuals)), 0, places=12
            )

    def test_same_nine_points(self):
        m = self.metrics
        self.assertTrue(m["same_nine_point_witness_accepted"])
        self.assertEqual(len(self.rows), 18)
        self.assertEqual([p["power_mw"] for p in m["points"]], list(t.sq.P))
        p = m["points"][5]
        self.assertEqual(p["gain"], 18.7)
        self.assertEqual(p["loss"], 0.0038)
        for pt in m["points"]:
            self.assertTrue(pt["projection"]["converged"])
            self.assertTrue(0 <= pt["loss"] <= 0.01)
            self.assertLessEqual(max(map(abs, pt["residual_db"])), t.sq.TOL + 1e-10)
            for a, b in zip(t.sq.spectrum(pt["x"], pt["loss"], 2 * math.pi), pt["db"]):
                self.assertAlmostEqual(a, b, places=12)

    def test_estimators_on_exact_curve(self):
        xs = [math.sqrt(p / 180) for p in t.sq.P]
        for value in t.estimate(xs):
            self.assertAlmostEqual(value, 180, places=10)
        self.assertTrue(t.certify(xs, 180)["global_unique"])
        self.assertFalse(t.certify(xs, 180, budget=0)["global_unique"])

    def test_fits_and_global_minimum(self):
        m = self.metrics
        self.assertTrue(m["direct_gain_certificate"]["global_unique"])
        xs = [p["x"] for p in m["points"]]
        for f in m["estimators"]:
            self.assertTrue(f["within_178_182"])
            self.assertAlmostEqual(
                sum(r * r for r in f["residuals"]), f["sum_squared_residuals"]
            )
        fitted = m["estimators"][2]

        def objective(th):
            return sum(
                ((1 - x) ** -2 - (1 - math.sqrt(p / th)) ** -2) ** 2
                for p, x in zip(t.sq.P, xs)
            )

        th = fitted["threshold_mw"]
        self.assertLess(objective(th), objective(th - 0.01))
        self.assertLess(objective(th), objective(th + 0.01))
        # Independent wide logarithmic scan supplements the interval argument.
        for i in range(1, 500):
            trial = 150 + math.exp(-4 + i * 0.03)
            self.assertLessEqual(objective(th), objective(trial) + 1e-8)
        # The former exact common-threshold requirement still fails.
        thresholds = [p["equivalent_threshold_mw"] for p in m["points"]]
        self.assertLess(min(thresholds), 178)
        self.assertGreater(max(thresholds), 182)

    def test_output_deterministic_and_lf(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "metrics.json"
            command = [
                sys.executable,
                "-B",
                str(ROOT / "scripts/takeno_threshold.py"),
                "--output",
                str(dest),
            ]
            subprocess.run(command, check=True)
            first = dest.read_bytes()
            table = dest.with_name("comparison.csv").read_bytes()
            subprocess.run(command, check=True)
            self.assertEqual(first, dest.read_bytes())
            self.assertEqual(table, dest.with_name("comparison.csv").read_bytes())
            self.assertNotIn(b"\r", first + table)
            self.assertNotIn(tmp.encode(), first + table)
            self.assertEqual(json.loads(first), self.metrics)
            with dest.with_name("comparison.csv").open(
                encoding="utf-8", newline=""
            ) as f:
                self.assertEqual(len(list(csv.DictReader(f))), 18)


if __name__ == "__main__":
    unittest.main()
