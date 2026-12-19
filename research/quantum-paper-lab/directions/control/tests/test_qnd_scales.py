import math
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_scales as q


class ScaleTests(unittest.TestCase):
    def test_derivative_against_spectrum(self):
        for s in (q.LO, .1, q.HI):
            self.assertLess(q.slope(0, s), 0)
            self.assertGreater(q.slope(.01, s), 0)
            for r in (-1., 0., .01, .1, .2, 2.8, 4.):
                h = 1e-6
                above, below = [q.amplitude(math.exp(r+t), "fixed", s) for t in (h, -h)]
                self.assertAlmostEqual(q.slope(r, s), math.log(above/below)/(2*h), delta=1e-8)

    def test_endpoint_bounds(self):
        points = {r["line"]: r for r in q.vertices() if r["curve"] == "fixed"}
        small, large = q.tails(points)
        for s in (q.LO, .09, .1, .11, q.HI):
            high = 0
            for i in range(301):
                value = q.slope(i*small["r_max"]/300, s)
                if value > 0:
                    high = max(high, value)
                    self.assertGreaterEqual(value/high, small["theory_lower"])
            slopes = [q.slope(large["r_min"]+i/10, s) for i in range(101)]
            self.assertLessEqual(max(slopes)/min(slopes), large["theory_upper"])
        points[4766]["paper"] = points[4757]["paper"]
        with self.assertRaisesRegex(ValueError, "bracketed"):
            q.tails(points)

    def test_original_points_and_positive_scales(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/"metrics.json"
            data = q.run(path)
            self.assertEqual(len(path.with_name("comparison.csv").read_text().splitlines()), 315)
            with self.assertRaisesRegex(ValueError, "Fig4.eps"):
                q.vertices(path)
        self.assertEqual(data["fixed"]["passed"], 16)
        self.assertEqual(data["controls"]["passed"], 197)
        self.assertEqual(data["fixed"]["line"], 4770)
        self.assertLess(data["max_gwinc_relative"], 1e-9)
        self.assertEqual(sum(p["count"] for p in data["pairs"]), 85)
        self.assertLess(data["small"]["paper_upper"], .454)
        self.assertGreater(data["small"]["theory_lower"], .814)
        self.assertGreater(data["large"]["paper_lower"], 1.264)
        self.assertLess(data["large"]["theory_upper"], 1.004)
        self.assertTrue(data["middle"]["excluded"])
        self.assertTrue(data["all_scales_excluded"])
        self.assertFalse(data["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
