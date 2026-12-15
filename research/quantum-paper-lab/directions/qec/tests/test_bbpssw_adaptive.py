"""Run with python3 -B -m unittest discover -s tests -p test_bbpssw_adaptive.py.

Independent checks for the unified adaptive-sampling audit: analytic Bell
maps, the coarse 25-point grid, the D0 onset bisection, the retained
boundary chords, the full 114-vertex audit at the pre-registered delta, the
tight-budget reproduction of the archived grid samples, and in-memory /
--outdir outputs.
"""
import json
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bbpssw_adaptive as a
from bbpssw_grid import step, ROUND, WIDTH, within
sys.path.pop(0)

GRID_M = json.loads(
    (Path(__file__).resolve().parents[1]
     / "results/bbpssw-grid-20261215/metrics.json").read_text())
audit = lru_cache(maxsize=1)(a.audit)


class AdaptiveTests(unittest.TestCase):
    def test_coarse_grid(self):
        self.assertEqual(len(a.COARSE), 25)
        self.assertAlmostEqual(a.COARSE[0], 0.51, places=14)
        self.assertAlmostEqual(a.COARSE[-1], 1.0, places=14)
        self.assertEqual(a.COARSE, sorted(a.COARSE))
        self.assertAlmostEqual(a.COARSE[1]-a.COARSE[0], 49/2400, places=14)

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

    def test_d0_onset_positive_midpoint(self):
        first = a.first_positive(0.7958333333333334, 0.81625, "D0")
        self.assertAlmostEqual(first, 0.8111458333333333, places=13)
        pt = a.model_point(first, "D0")
        self.assertAlmostEqual(pt[0], 0.7052720238443525, places=12)
        self.assertAlmostEqual(pt[1], 0.04232604664919546, places=12)

    def test_d0_first_finite_vertex(self):
        m, rows = audit()
        key = m["key"]["d0_first_finite"]
        self.assertEqual(key["vertex"], 37)
        self.assertAlmostEqual(key["node_x"], 0.7052720238443525, places=12)
        self.assertTrue(key["visual"])
        self.assertTrue(key["rounded"])
        self.assertLess(abs(key["delta"]), ROUND)
        row = rows[37]
        self.assertTrue(row["visual"])
        self.assertTrue(row["rounded"])

    def test_dm_left_and_e_boundaries(self):
        m, _ = audit()
        dm = m["key"]["dm_left"]
        self.assertAlmostEqual(dm["poly_y"], 0.06600673148545014, places=12)
        self.assertLess(abs(dm["delta"]), ROUND)
        self.assertTrue(dm["visual"])
        self.assertTrue(dm["rounded"])
        self.assertTrue(m["key"]["e_left"]["visual"])
        self.assertTrue(m["key"]["e_left"]["rounded"])
        self.assertTrue(m["key"]["dr_bottom"]["visual"])

    def test_full_audit(self):
        m, rows = audit()
        self.assertEqual(len(rows), 114)
        self.assertEqual(m["points"], 114)
        self.assertEqual(m["primary_delta"],
                         dict(visual=113, rounded=83))
        self.assertEqual([(r["method"], r["x"]) for r in m["failures_visual"]],
                         [("D0", 0.704381)])
        self.assertEqual(m["tight_failures_rounded"],
                         [dict(vertex=36, method="D0", x=0.704381, y=0.0)])
        self.assertLess(m["max_bell_matrix_delta"], 1e-12)
        self.assertEqual(m["round_mismatches"], [])
        self.assertEqual(m["coarse_only"]["visual"],
                         sum(r["coarse_visual"] for r in rows))
        # determinism
        m2, _ = audit()
        self.assertEqual(json.dumps(m, sort_keys=True),
                         json.dumps(m2, sort_keys=True))

    def test_steep_and_tight_grid_subset(self):
        archived = {m: [x["F"] for x in GRID_M["grids"][m]]
                    for m in GRID_M["grids"]}
        steep = set(a.adaptive_fs("D0", 0.001))
        # Every archived D0 sample outside the top region is an adaptive node.
        missing_steep = [f for f in archived["D0"] if f < 0.98
                         and not any(abs(f-n) < 1e-12 for n in steep)]
        self.assertEqual(missing_steep, [])
        # At the tight budget the unified rule hits the archived samples.
        for method in ("DM", "D0", "DR", "E"):
            nodes = set(a.adaptive_fs(method, 5e-6))
            miss = [f for f in archived[method]
                    if not any(abs(f-n) < 1e-12 for n in nodes)]
            if method != "DR":
                self.assertEqual(miss, [])
            else:
                self.assertEqual(miss, [0.8360286458333334])

    def test_sweep_shape(self):
        m, _ = audit()
        self.assertEqual(m["sweep"]["0.001"]["visual"], 113)
        rnds = [m["sweep"][k]["rounded"] for k in
                ("0.002", "0.001", "0.0001", "5e-06", "1e-06")]
        self.assertEqual(rnds, sorted(rnds))
        self.assertEqual(m["sweep"]["5e-06"]["rounded"], 113)

    def test_boundary_chord_retained(self):
        # The retained coarse chord produces the DM/E left and DR bottom clips.
        seg = a.frame_segments(a.polyline_nodes(
            a.adaptive_fs("DM", 0.001), "DM", 0.001))[0]
        self.assertAlmostEqual(seg[0][0], 0.0, places=9)
        self.assertAlmostEqual(seg[0][1], 0.06600673148545014, places=12)

    def test_write_outputs(self):
        m, rows = audit()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"adaptive-out"
            out.mkdir()
            (out/"metrics.json").write_text(
                json.dumps(m, ensure_ascii=False, allow_nan=False))
            with (out/"comparison.csv").open("w", newline="") as fp:
                w = a.csv.DictWriter(fp, lineterminator="\n",
                                     fieldnames=list(rows[0]))
                w.writeheader()
                w.writerows(rows)
            with (out/"comparison.csv").open(newline="") as fh:
                restored = list(a.csv.DictReader(fh))
            self.assertEqual(len(restored), 114)
            self.assertNotIn("\r", (out/"comparison.csv").read_text())
            self.assertEqual(json.loads((out/"metrics.json").read_text())["points"],
                             114)


if __name__ == "__main__":
    unittest.main()
