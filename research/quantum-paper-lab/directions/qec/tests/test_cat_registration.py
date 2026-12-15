"""Offline geometric bounds, global coverage, and full-population replay."""
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from cat_registration import distance_bounds, search, split
from cat_caps import inverse


class RegistrationTests(unittest.TestCase):
    def test_distance_encloses_known_line_and_degenerate(self):
        line = ((0., 0.), (1., 0.), (2., 0.), (3., 0.))
        for point, expected in (((1., 2.), 2.), ((4., 0.), 1.), ((0., 0.), 0.)):
            lo, hi = distance_bounds(point, [line])
            self.assertLessEqual(lo, expected)
            self.assertGreaterEqual(hi, expected)
            self.assertLess(hi-lo, 2.1e-6)
        self.assertEqual(split(line)[0][-1], (1.5, 0.))
        lo, hi = distance_bounds((3., 4.), [((0., 0.),)*4])
        self.assertLessEqual(lo, 5.)
        self.assertGreaterEqual(hi, 5.)

    def test_all_segments_and_loop(self):
        loop = ((0., 0.), (5., 7.), (-5., 7.), (0., 0.))
        lo, hi = distance_bounds((0., 4.), [loop])
        samples = []
        for i in range(10001):
            t = i/10000
            xy = tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
                       for a, b, c, d in zip(*loop))
            samples.append(math.dist((0., 4.), xy))
        self.assertLessEqual(lo, min(samples))
        self.assertLess(hi-lo, 2.1e-6)
        zero = ((0., 4.),)*4
        lo, hi = distance_bounds((0., 4.), [loop, zero])
        self.assertLessEqual(lo, 0.)
        self.assertLess(hi, 1e-7)

    def test_lipschitz_search_boundary_and_budget(self):
        def objective(point, radius):
            d = math.dist(point, (.5, -.5))+3
            return d, d
        result = search(objective, budget=4095)
        self.assertLessEqual(result["lower_ps"], 3.)
        self.assertGreaterEqual(result["upper_ps"], 3.)
        self.assertLess(result["gap_ps"], 1e-4)
        self.assertGreater(result["lower_ps"], 2.)
        limited = search(objective, budget=3, gap=1e-12)
        self.assertTrue(limited["budget_exhausted"])
        self.assertLessEqual(limited["lower_ps"], 3.)
        self.assertGreaterEqual(limited["upper_ps"], 3.)

    def test_translation_commutes_with_inverse(self):
        delta = (.25, -.375)
        for pair in (((0., 0.), (6., 8.)), ((0., 0.), (1., 1.)),
                     ((0., 0.), (4., 0.))):
            moved = tuple(tuple(x+d for x, d in zip(q, delta)) for q in pair)
            corrected, flag = inverse(pair)
            got, got_flag = inverse(moved)
            self.assertEqual(flag, got_flag)
            for q, r in zip(corrected, got):
                for a, b, d in zip(q, r, delta):
                    self.assertAlmostEqual(a+d, b)

    def test_cli_population_and_output(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            output = Path(tmp)/"metrics.json"
            script = Path(__file__).resolve().parents[1]/"scripts/cat_registration.py"
            subprocess.run([sys.executable, "-B", str(script), "--output", str(output)], check=True)
            metrics = json.loads(output.read_text(encoding="utf-8"))
            with output.with_name("comparison.csv").open(encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1259)
            self.assertEqual(metrics["baseline"]["continuous"]["outside"], 245)
            self.assertEqual(metrics["baseline"]["after"]["outside"], 1)
            self.assertAlmostEqual(metrics["baseline"]["after"]["max_distance_ps"], 2.009985149, places=7)
            self.assertEqual(metrics["status_counts"]["short_unresolved"], 70)
            self.assertEqual(metrics["status_counts"]["unpaired_unchanged"], 4)
            result = metrics["registration"]
            self.assertLessEqual(result["lower_ps"], result["upper_ps"])
            self.assertLessEqual(result["upper_ps"], result["full_check_upper_ps"])
            self.assertTrue(all(-.5 <= d <= .5 for d in result["offset"]))
            self.assertEqual(len({(r["dx"], r["dy"]) for r in rows}), 1)
            if result["decision"] == "feasible":
                self.assertEqual(result["full_check_inside"], 1259)
                self.assertTrue(all(float(r["distance_upper"]) <= 2 for r in rows))
            elif result["decision"] == "excluded":
                self.assertGreater(result["lower_ps"], 2)
            else:
                self.assertLessEqual(result["lower_ps"], 2)
                self.assertGreater(result["full_check_upper_ps"], 2)
            self.assertNotIn(tmp, output.read_text(encoding="utf-8"))
            self.assertNotIn(b"\r", output.read_bytes())
            self.assertNotIn(b"\r", output.with_name("comparison.csv").read_bytes())
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()),
                             ["comparison.csv", "metrics.json"])


if __name__ == "__main__":
    unittest.main()
