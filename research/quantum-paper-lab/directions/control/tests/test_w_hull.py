"""Diagnostics of directional majorants, sphere cover and deterministic CLI."""
import ast
import csv
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import w_hull as wh


class HullTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = wh.old.env.orth.wm.wo.output_matrix(12, 0)

    def test_eigen_majorant(self):
        rng = random.Random(738)
        for _ in range(50):
            a = [[rng.uniform(-1, 1) for _ in range(4)] for _ in range(4)]
            a = [[(a[i][j]+a[j][i])/2 for j in range(4)] for i in range(4)]
            cap, v = wh.eigen_upper(a, True)
            self.assertAlmostEqual(sum(x*x for x in v), 1., places=12)
            ray = sum(v[i]*a[i][j]*v[j] for i in range(4) for j in range(4))
            self.assertLessEqual(ray, cap)
            self.assertLess(cap-ray, 1e-6)
            for _ in range(30):
                z = [rng.uniform(-1, 1) for _ in range(4)]
                n = math.sqrt(sum(x*x for x in z))
                z = [x/n for x in z]
                self.assertLessEqual(sum(z[i]*a[i][j]*z[j]
                                         for i in range(4) for j in range(4)), cap)
        self.assertAlmostEqual(wh.eigen_upper([[float(i == j) for j in range(4)]
                                              for i in range(4)]), 1., places=6)

    def test_complex_support_and_cover_geometry(self):
        rng = random.Random(204)
        for f in range(6):
            for _ in range(12):
                x, y = rng.uniform(-.7, .7), rng.uniform(-.7, .7)
                u = wh.wd.direction(f, x, y)
                h = .2
                for sx, sy in itertools.product((-1, 1), repeat=2):
                    v = wh.wd.direction(f, x+sx*h, y+sy*h)
                    self.assertLessEqual(math.dist(u, v), math.sqrt(2)*h+1e-14)
                k = rng.choice(wh.SLOPES)
                b = wh.support(self.m, u, k)
                for _ in range(12):
                    z = [complex(rng.uniform(-1, 1), rng.uniform(-1, 1))
                         for _ in range(4)]
                    n = math.sqrt(sum(abs(a)**2 for a in z))
                    z = [a/n for a in z]
                    t = math.sqrt(sum(abs(z[i]*z[j])**2 for i, j in wh.PAIRS))
                    F = [abs(sum(row[j]*z[j] for j in range(4)))**2
                         for row in self.m]
                    self.assertLessEqual(sum(a*b for a, b in zip(u, F)), b+k*t)
        zero = wh.cover(self.m, .3, .8, budget=0)
        self.assertEqual(zero["leaves"], 6)
        self.assertGreaterEqual(zero["support_upper"], .8)
        with self.assertRaises(ValueError):
            wh.cover(self.m, .3, .8, budget=-1)

    def test_full_cli(self):
        ast.parse((SCRIPTS/"w_hull.py").read_text(), feature_version=(3, 11))
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)/"metrics.json"
            cmd = [sys.executable, "-B", str(SCRIPTS/"w_hull.py"), "--output", str(out)]
            subprocess.run(cmd, check=True, capture_output=True)
            data, table = out.read_bytes(), out.with_name("comparison.csv").read_bytes()
            result = json.loads(data)
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(out.read_bytes(), data)
            self.assertEqual(out.with_name("comparison.csv").read_bytes(), table)
            self.assertNotIn(b"\r", data+table)
            self.assertNotIn(str(out).encode(), data+table)
            with out.with_name("comparison.csv").open(newline="", encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 9)
            self.assertEqual(len(result["records"]), 9)
            self.assertEqual(result["newly_determined"], 0)
            self.assertEqual(result["determined"], 5)
            for row in result["records"]:
                self.assertLessEqual(row["lower"], row["upper"])
                self.assertGreaterEqual(row["gain"], 0)
                if row["R"] in (.1, .3, .4, .5):
                    self.assertGreater(row["gain"], 1e-5)
                    self.assertEqual(row["status"], "unknown")
            self.assertEqual([r["R"] for r in result["records"]
                              if r["status"] == "excluded"], [.6, .7, .8, .9])
            self.assertEqual(len(result["covers"]), 4)
            for support in result["added_supports"]:
                self.assertLessEqual(support["splits"], 22000)
                self.assertGreaterEqual(support["b"], support["sampled_max"])


if __name__ == "__main__":
    unittest.main()
