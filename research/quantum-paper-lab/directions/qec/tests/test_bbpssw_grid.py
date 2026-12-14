"""Run with python3 -B -m unittest discover -s tests -p test_bbpssw_grid.py."""
import importlib.util
import io
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "grid", Path(__file__).resolve().parents[1]/"scripts/bbpssw_grid.py")
g = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(g)


class GridTests(unittest.TestCase):
    def test_bell_step(self):
        for f in (.5, .6, .8, 1.):
            r = (1-f)/3
            p, q = g.step((f, r, r, r), False)
            self.assertAlmostEqual(p, f*f+2*f*r+5*r*r, places=14)
            self.assertAlmostEqual(q[0], (f*f+r*r)/p, places=14)
            self.assertAlmostEqual(sum(q), 1., places=14)
        p, q = g.step((.6, .1, .2, .1), True)
        for actual, expected in zip(q, (.37/p, .04/p, .05/p, .12/p)):
            self.assertAlmostEqual(actual, expected, places=14)

    def test_inference_excludes_frame_and_ordinates(self):
        points = g.load("vertices.csv")
        changed = [dict(r) for r in points]
        for r in changed:
            if float(r["x"]) in (0., 1.) or float(r["y"]) == 0:
                r["y"] = "999"
            elif r["method"] == "E":
                r["y"] = "-999"
        self.assertEqual(g.infer_step(changed), g.Fraction(49, 2400))
        self.assertEqual(g.infer_step(points), g.infer_step(changed))

    def test_clipping(self):
        self.assertEqual(g.intersect((-1., -1.), (1., 1.),
                                    ((0., 1.), (0., g.H))),
                         [(0., 0.), (g.H, g.H)])
        self.assertIsNone(g.intersect((-2., 0.), (-1., 1.),
                                     ((0., 1.), (0., g.H))))

    def test_full_archive(self):
        m, rows = g.audit()
        self.assertEqual(len(rows), 114)
        self.assertEqual(m["unmatched_grid"], [])
        self.assertLess(m["max_bell_matrix_delta"], 1e-12)
        self.assertEqual(m["round_mismatches"], [])
        self.assertEqual([(r["method"], r["x"]) for r in m["failures"]],
                         [("D0", .704381)])
        self.assertEqual(sum(r["rounded"] for r in rows), 113)
        self.assertEqual(sum(r["visual"] for r in rows), 113)
        # Regression: the independently reconstructed left-edge chord.
        self.assertAlmostEqual(rows[0]["poly_y"], .06600673148545, places=12)

    def test_in_memory_outputs(self):
        metrics, rows = g.audit()
        self.assertEqual(json.loads(json.dumps(metrics, allow_nan=False))["points"], 114)
        stream = io.StringIO()
        writer = g.csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        restored = list(g.csv.DictReader(io.StringIO(stream.getvalue())))
        self.assertEqual(len(restored), 114)
        self.assertEqual(sum(r["rounded"] == "True" for r in restored), 113)


if __name__ == "__main__":
    unittest.main()
