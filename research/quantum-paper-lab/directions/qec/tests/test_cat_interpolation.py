"""Offline tests; all generated files belong in the caller's temporary directory."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"scripts"
sys.path.insert(0, str(SCRIPTS))
import cat_interpolation as ci


class InterpolationTests(unittest.TestCase):
    def test_polynomial_stationary_roots(self):
        # Three roots, including a repeated root (no sign change).
        roots = ci.roots([-.125, .75, -1.5, 1], 1e-12)
        self.assertTrue(any(abs(t-.5) < 1e-10 for t in roots))
        roots = ci.roots([-.08, .66, -1.5, 1], 1e-12)
        for expected in (.2, .5, .8):
            self.assertTrue(any(abs(t-expected) < 1e-10 for t in roots))

    def test_exact_line_projection_and_endpoints(self):
        segments = ci.pchip([(0, 0), (1, 1), (2, 2)])
        self.assertAlmostEqual(ci.distance(1, 0, segments)[0], 1/math.sqrt(2), places=11)
        self.assertAlmostEqual(ci.distance(-1, -1, segments)[0], math.sqrt(2), places=11)

    def test_interpolates_and_preserves_shape(self):
        for p in range(1, 8):
            points = ci.plot_points(p)
            for index, (x, h, c) in enumerate(ci.pchip(points)):
                self.assertAlmostEqual(c[0], points[index][1], places=9)
                self.assertAlmostEqual(ci.evaluate(c, 1), points[index+1][1], places=9)
                values = [ci.evaluate(c, i/100) for i in range(101)]
                self.assertTrue(all(a >= b-1e-9 for a, b in zip(values, values[1:])))

    def test_distance_against_independent_dense_mesh(self):
        # Dense chord samples bound the true distance from above, with error
        # bounded by the maximum speed divided by twice the mesh resolution.
        for p in range(1, 8):
            segments = ci.pchip(ci.plot_points(p))
            for segment in (segments[0], segments[1], segments[-1]):
                x0, h, c = segment
                x, y = x0+.43*h+2, ci.evaluate(c, .43)+1
                exact, _ = ci.distance(x, y, [segment])
                n = 20000
                dense = min(math.hypot(x0+h*i/n-x, ci.evaluate(c, i/n)-y)
                            for i in range(n+1))
                speed_bound = math.hypot(h, abs(c[1])+2*abs(c[2])+3*abs(c[3]))
                self.assertLessEqual(exact, dense+1e-8)
                self.assertLessEqual(dense-exact, speed_bound/(2*n)+1e-8)

    def test_all_points_and_convergence(self):
        result, rows = ci.calculate()
        self.assertEqual([result["by_method"][f"cat_{p}"]["count"] for p in range(1, 8)],
                         [100, 262, 108, 289, 111, 285, 104])
        self.assertEqual(len({(r["method"], r["x"], r["y"]) for r in rows}), 1259)
        self.assertEqual(result["overall"]["continuous_outside"], 245)
        self.assertEqual(result["overall"]["polyline_outside"], 135)
        self.assertEqual(result["overall"]["outside"], 89)
        self.assertEqual(result["overall"]["classification_changes"], 0)
        self.assertLess(result["overall"]["max_convergence_change_ps"], 1e-7)
        self.assertFalse(result["explains_all"])
        self.assertEqual(sum(r["first_segment"] for r in rows), 209)

    def test_cli_deterministic_and_complete(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = [Path(tmp)/name/"metrics.json" for name in ("a", "b")]
            for output in outputs:
                subprocess.run([sys.executable, str(SCRIPTS/"cat_interpolation.py"),
                                "--output", str(output)], check=True)
            for filename in ("metrics.json", "comparison.csv"):
                self.assertEqual((outputs[0].parent/filename).read_bytes(),
                                 (outputs[1].parent/filename).read_bytes())
            result = json.loads(outputs[0].read_text())
            with outputs[0].with_name("comparison.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1259)
            self.assertEqual(sum(r["passed"] == "False" for r in rows), result["overall"]["outside"])
            self.assertNotIn(str(Path(tmp)), outputs[0].read_text())


if __name__ == "__main__":
    unittest.main()
