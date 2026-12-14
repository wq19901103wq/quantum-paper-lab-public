"""Run with python3 -B -m unittest discover -s tests -p test_bbpssw_segments.py.

Independent checks: analytic single-round Bell maps, the D0 breeding
threshold root, the inferred spacing, the log-frame node construction, the
full 114-vertex audit and both legacy failure points, whole-segment
midpoint shapes, and in-memory output shape.
"""
import sys
from fractions import Fraction
from functools import lru_cache
import io
import json
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bbpssw_segments as s
from bbpssw_grid import step
sys.path.pop(0)
audit = lru_cache(maxsize=1)(s.audit)


class SegmentTests(unittest.TestCase):
    def test_bell_step_analytic(self):
        for f in (.5, .6, .8, 1.):
            r = (1-f)/3
            p, q = step((f, r, r, r), False)
            self.assertAlmostEqual(p, f*f+2*f*r+5*r*r, places=14)
            self.assertAlmostEqual(q[0], (f*f+r*r)/p, places=14)
            self.assertAlmostEqual(sum(q), 1., places=14)
        p, q = step((.6, .1, .2, .1), True)
        for actual, expected in zip(q, (.37/p, .04/p, .05/p, .12/p)):
            self.assertAlmostEqual(actual, expected, places=14)

    def test_d0_threshold_root(self):
        f = s.d0_threshold()
        self.assertTrue(.8107 < f < .81072)
        rate = 1-s.entropy((f,)+((1-f)/3,)*3)
        self.assertAlmostEqual(rate, 0., places=12)
        # printed figure start within half-line-width of the analytic root
        self.assertLess(abs(s.x_at(f)-0.704381), s.WIDTH)
        # the paper's 4-decimal text threshold reproduces the figure start
        self.assertLess(abs(s.x_at(.8107)-0.704381), s.ROUND)

    def test_inference_spacing(self):
        self.assertEqual(s.infer_step(s.load("vertices.csv")),
                         Fraction(49, 2400))

    def test_log_frame_node(self):
        spacing = s.infer_step(s.load("vertices.csv"))
        d0f = s.d0_threshold(.001)
        self.assertGreater(d0f, s.d0_threshold())
        value = s.simulate(d0f, "D0")[0]
        self.assertAlmostEqual(value, .001, places=13)
        self.assertAlmostEqual(s.ordinate(value), 0., places=11)
        fs, _ = s.full_grids(s.load("vertices.csv"), spacing)["D0"]
        nodes = s.polyline_nodes("D0", fs, d0f)
        # unified rule: D0 polyline starts at the analytic frame root
        self.assertEqual(nodes[0], (s.x_at(d0f), 0.0))
        self.assertLess(nodes[0][0], nodes[1][0])
        # matched first interior sample follows the figure
        self.assertAlmostEqual(nodes[1][0], 0.7052720238443525, places=9)

    def test_full_audit(self):
        m, rows = audit()
        self.assertEqual(len(rows), 114)
        self.assertEqual([(r["method"], r["x"]) for r in m["failures_visual"]], [])
        self.assertEqual([(r["method"], r["x"]) for r in m["failures_rounded"]],
                         [("D0", 0.704381)])
        self.assertLess(m["max_bell_matrix_delta"], 1e-12)
        self.assertEqual(m["round_mismatches"], [])
        self.assertEqual(sum(r["rounded"] for r in rows), 113)
        self.assertEqual(sum(r["visual"] for r in rows), 114)

    def test_legacy_failures_resolved(self):
        m, rows = audit()
        # continuous attempt missed the DM left end
        dm = next(r for r in rows if r["method"] == "DM" and r["x"] == 0.0)
        self.assertEqual(m["legacy"]["continuous"]["method"], "DM")
        self.assertTrue(dm["rounded"])
        self.assertTrue(dm["visual"])
        # grid attempt missed the D0 bottom start; now inside the curve
        d0 = next(r for r in rows if r["method"] == "D0" and r["x"] == 0.704381)
        self.assertEqual(m["legacy"]["grid"]["method"], "D0")
        self.assertTrue(d0["visual"])
        self.assertFalse(d0["rounded"])
        self.assertLess(abs(m["legacy"]["grid"]["residual_x"]), s.WIDTH)

    def test_no_interior_abscissae_except_E(self):
        m, rows = audit()
        misses = [r for r in rows if not r["uniform_visual"]]
        self.assertEqual({r["method"] for r in misses}, {"D0"})
        self.assertEqual(len(misses), 4)
        self.assertEqual(m["uniform_spacing_only"]["visual"], 110)

    def test_midpoint_shapes(self):
        _, rows = audit()
        m, _ = audit()
        for method, stats in m["midpoint_shapes"].items():
            segments = sum(1 for a, b in zip(
                [r for r in rows if r["method"] == method],
                [r for r in rows if r["method"] == method][1:]))
            self.assertEqual(stats["segments"], segments)
            self.assertEqual(stats["visual"], segments)
            self.assertEqual(stats["failures"], [])

    def test_in_memory_outputs(self):
        m, rows = audit()
        self.assertEqual(json.loads(json.dumps(m, allow_nan=False))["points"], 114)
        stream = io.StringIO()
        writer = s.csv.DictWriter(stream, lineterminator="\n",
                                  fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
        restored = list(s.csv.DictReader(io.StringIO(stream.getvalue())))
        self.assertEqual(len(restored), 114)
        self.assertEqual(len(set(len(r) for r in restored)), 1)
        # deterministic metrics across two audit calls
        m2, _ = s.audit()
        self.assertEqual(json.dumps(m, sort_keys=True),
                         json.dumps(m2, sort_keys=True))

    def test_write_outputs(self):
        m, rows = audit()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"nested"/"metrics.json"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(json.dumps(m, ensure_ascii=False, allow_nan=False))
            with out.with_name("comparison.csv").open("w", newline="") as fp:
                w = s.csv.DictWriter(fp, lineterminator="\n",
                                     fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            self.assertTrue(out.exists())
            self.assertTrue(out.with_name("comparison.csv").exists())
            self.assertNotIn("\r", out.with_name("comparison.csv").read_text())


if __name__ == "__main__":
    unittest.main()
