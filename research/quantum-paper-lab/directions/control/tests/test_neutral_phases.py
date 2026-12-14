import csv
from fractions import Fraction
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phases", ROOT/"scripts/neutral_phases.py")
phases = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phases)


class JointPhases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        cls.output = Path(cls.tmp.name)/"new/metrics.json"
        cls.result = phases.run(cls.output)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_independent_archive_and_certificates(self):
        # Decimal archive values are independently read as exact rationals.
        with (phases.ARCHIVE/"motion.csv").open() as f:
            raw = {(r["model"], int(r["draw"]), int(r["N"])): Fraction(r["loss"])
                   for r in csv.DictReader(f)}
        with (phases.ARCHIVE/"curves.csv").open() as f:
            references = {(r["model"], int(float(r["x"]))):
                          (Fraction(r["paper"]), Fraction(r["tolerance"]))
                          for r in csv.DictReader(f) if r["panel"] == "D" and r["curve"] == "moving"}
        for model, record in self.result["models"].items():
            target = [references[model, n][0] for n in range(2, 6)]
            tol = [references[model, n][1] for n in range(2, 6)]
            vectors = [[raw[model, d, n] for n in range(2, 6)] for d in range(32)]
            for j in range(4):
                self.assertAlmostEqual(float(sum(p[j] for p in vectors)/32),
                                       record["equal_mean"][j], places=15)
            hits = [i for i, p in enumerate(vectors)
                    if all(abs(v-q) <= t for v, q, t in zip(p, target, tol))]
            self.assertEqual(hits, record["simultaneous_draws"])
            cert = record["mixture"]
            if cert["status"] == "feasible":
                weights = list(map(Fraction, cert["weights"]))
                self.assertTrue(all(w >= 0 for w in weights))
                self.assertAlmostEqual(float(sum(weights)), 1, places=13)
                weights = [w/sum(weights) for w in weights]
                for j in range(4):
                    value = sum(w*p[j] for w, p in zip(weights, vectors))
                    self.assertLessEqual(abs(value-target[j]), tol[j])
            else:
                self.assertEqual(cert["status"], "infeasible")
                a = list(map(Fraction, cert["normal"]))
                support = min(sum(x*y for x, y in zip(a, p)) for p in vectors)
                box = sum(x*q+abs(x)*t for x, q, t in zip(a, target, tol))
                self.assertGreater(support, box)
        self.assertEqual(self.result["models"]["half"]["mean_pass"], [True, False, False, False])
        self.assertEqual(self.result["models"]["half"]["marginal_hits"], [4, 2, 3, 10])

    def test_synthetic_geometry(self):
        feasible = phases.mixture([[0., 1.], [1., 0.], [0., 0.]],
                                  [.3, .3], [.001, .001])
        self.assertEqual(feasible["status"], "feasible")
        # Each coordinate's range contains the target but the joint hull does not.
        impossible = phases.mixture([[0., 1.], [1., 0.]], [.1, .1], [.01, .01])
        self.assertEqual(impossible["status"], "infeasible")
        self.assertGreater(impossible["gap"], 0)
        self.assertEqual(phases.mixture([[0.], [1.]], [.5], [.01], budget=0)["status"], "feasible")

    def test_cli_determinism_rectangular_lf(self):
        other = Path(self.tmp.name)/"second/metrics.json"
        subprocess.run([sys.executable, "-B", str(ROOT/"scripts/neutral_phases.py"),
                        "--output", str(other)], check=True, cwd=ROOT)
        for name in ("metrics.json", "comparison.csv"):
            one = (self.output.parent/name).read_bytes()
            self.assertEqual(one, (other.parent/name).read_bytes())
            self.assertNotIn(b"\r", one)
        with (other.parent/"comparison.csv").open(newline="") as f:
            rows = list(csv.reader(f))
        self.assertEqual(len(rows), 17)
        self.assertEqual({len(row) for row in rows}, {8})
        self.assertEqual(json.loads(other.read_text()), self.result)


if __name__ == "__main__":
    unittest.main()
