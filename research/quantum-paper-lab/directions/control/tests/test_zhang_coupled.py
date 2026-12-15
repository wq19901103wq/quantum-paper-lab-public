import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/zhang_coupled.py"
sys.path.insert(0, str(SCRIPT.parent))
import zhang_coupled as c
from zhang_coupled import D0, QMAX, n_at, pair_prove, q_interval


class CoupledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics, cls.rows = c.calculate()
        cls.points = [c.point(n, x, y, pr)
                      for n, x, y, pr in c.load_records() if round(x)]

    def test_baseline_preserved(self):
        self.assertEqual(len(self.rows), 62)
        counts = [s["passed"] for s in self.metrics["baseline"]]
        self.assertEqual(counts, [1, 7, 7, 2, 1, 1, 1, 7, 4])
        # Zero-power vacuum points pass for any (q,t): D0 lies inside the band.
        p0 = [c.point(n, x, y, pr) for n, x, y, pr in c.load_records()
              if not round(x)]
        self.assertEqual([p["key"] for p in p0], ["square@0", "triangle@0"])
        for p in p0:
            self.assertLessEqual(p["L"] - 1e-12, D0)
            self.assertLessEqual(D0, p["U"] + 1e-12)

    def test_quadratic_translation(self):
        # q in [q_lo, q_hi] <=> D(q,t)=D0+N(t)/q lies in the original band.
        for p in self.points:
            iv = q_interval(p, 0.9)
            if iv is None:
                continue
            qmid = (iv[0] + iv[1]) / 2.0
            dmid = D0 + n_at(p, 0.9) / qmid
            self.assertLessEqual(p["L"] - 1e-9, dmid)
            self.assertLessEqual(dmid, p["U"] + 1e-9)
            self.assertGreater(D0 + n_at(p, 0.9) / (iv[1] + 1e-4), p["U"])
            self.assertLess(D0 + n_at(p, 0.9) / (iv[0] - 1e-4), p["L"])

    def test_joint_formula_against_original_propagation(self):
        for series, x, f, pr in c.load_records():
            point = c.point(series, x, f, pr)
            for xi in (.972, .990):
                for t in (.65, .95, 1.):
                    expected = c.base.propagate(pr, xi, alpha=t*t)
                    self.assertAlmostEqual(expected, 2/(D0+n_at(point,t)/(.988*xi**2)), places=13)
        for pair in self.metrics["joint"]["repelling_pairs"]["all"]:
            self.assertLess(pair["analytic_gap_upper"], 0)
            self.assertAlmostEqual(pair["analytic_gap_upper"], pair["max_gap"], places=12)

    def test_global_empty_and_repelling_pairs(self):
        joint = self.metrics["joint"]
        self.assertFalse(joint["feasible"])
        self.assertLess(joint["full_set"]["supremum_gap"], 0.0)
        self.assertEqual(joint["full_set"]["binding_lower_q_lo"], ["triangle@60"])
        self.assertEqual(joint["full_set"]["binding_upper_q_hi"], ["square@60"])
        pairs = joint["repelling_pairs"]["all"]
        self.assertEqual(pairs[0]["points"], ["square@60", "triangle@20"])
        self.assertAlmostEqual(pairs[0]["max_gap"], -0.000873374847792, places=12)
        self.assertTrue(all(r["proof"]["proved"] for r in pairs))
        self.assertEqual(joint["full_set"]["boundary_at_t1"]["gap"],
                         joint["full_set"]["supremum_gap"])
        self.assertFalse(joint["recompute_originals"]["performed"])

    def test_proof_soundness(self):
        # A jointly feasible pair must not be proved globally infeasible.
        pts = {p["key"]: p for p in self.points}
        pair = pts["square@7"], pts["square@12"]
        self.assertGreater(c.pair_gap(pair[0], pair[1], 1.0), 0.0)
        result = pair_prove(pair[0], pair[1], budget=2000)
        self.assertFalse(result["proved"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                           check=True, capture_output=True, text=True)
            first = output.read_bytes()
            with output.with_name("comparison.csv").open("rb") as stream:
                blob = stream.read()
            self.assertEqual(len(list(csv.DictReader(blob.decode().splitlines()))), 62)
            self.assertNotIn(b"\r\n", blob)          # LF-only line endings
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                           check=True, capture_output=True, text=True)
            self.assertEqual(first, output.read_bytes())
            doc = json.loads(first)
            self.assertEqual(doc["input_sha256"], c.DIGEST)
            self.assertFalse(doc["joint"]["feasible"])


if __name__ == "__main__":
    unittest.main()
