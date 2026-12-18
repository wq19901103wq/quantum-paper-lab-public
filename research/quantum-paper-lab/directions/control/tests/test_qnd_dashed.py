import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qnd_dashed as q


class DashedTests(unittest.TestCase):
    def test_propagation(self):
        with q.SOURCE.open() as stream:
            for r in csv.DictReader(stream):
                x = float(r["x"])
                y = q.amplitude(x, r["curve"], .1)
                self.assertAlmostEqual(y/float(r["gwinc"]), 1, delta=1e-9)
                if r["curve"] == "fixed":
                    self.assertAlmostEqual(y/q.fig4_curve(x, "fixed"), 1, delta=1e-12)

    def test_envelope(self):
        for a, b in [(-1, -.4), (-.1, .01), (.5, 3)]:
            low, high = q.envelope(a, b, .08, .16)
            for i in range(21):
                for s in (.08, .1, q.ONE, .16):
                    y = q.amplitude(math.exp(a+(b-a)*i/20), "fixed", s)
                    self.assertTrue(low <= math.log(y) <= high)

    def test_feasible_is_not_excluded(self):
        rows = {r["line"]: r for r in q.compare(q.SOURCE, (0, 1, 0, 1))}
        points = [rows[i] for i in q.LINES]
        self.assertFalse(q.exclude(points, [q.ONE]*2, .00032)["excluded"])
        generated = [dict(r, paper=r["printed"]) for r in points]
        self.assertFalse(q.exclude(generated, [.1]*2)["excluded"])

    def test_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/"metrics.json"
            q.run(p)
            result = json.loads(p.read_text())
            with p.with_name("comparison.csv").open() as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), 610)
        self.assertFalse(result["paper_reproduced"])
        for name, n, passed, controls in (("eps",117,16,197), ("pdf",101,14,195)):
            data = result[name]
            self.assertEqual(data["fixed"]["printed"]["total"], n)
            self.assertEqual(data["fixed"]["printed"]["passed"], passed)
            self.assertEqual(data["others"]["printed"]["passed"], controls)
            self.assertEqual(data["fixed"]["R1_axes"]["passed"], n)
        self.assertLess(result["eps"]["fixed"]["R1_axes"]["max_relative"], .00032)
        self.assertEqual([p["count"] for p in result["pairs"]], [48, 37])
        lo, hi = result["allowed"]
        self.assertTrue(lo < .1 < hi < q.ONE)
        sensitive = result["coordinate_check"]
        self.assertTrue(sensitive["excluded"])
        self.assertLess(sensitive["allowed"][0], lo)
        self.assertGreater(sensitive["allowed"][1], hi)
        self.assertLess(sensitive["allowed"][1], q.ONE)
        self.assertTrue(result["printed_check"]["excluded"])
        self.assertTrue(result["paired_check"]["excluded"])
        self.assertTrue(all(r["excluded"] for r in result["shape_checks"]))
