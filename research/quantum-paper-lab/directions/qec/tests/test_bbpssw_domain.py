"""Run with python3 -B -m unittest discover -s tests -p test_bbpssw_domain.py.

Independent checks for the visible-domain-entry adaptive audit: analytic Bell
maps, the coarse 25-point grid, the D0 rate=1e-3 entry bisection, the retained
boundary chords, the full 114-vertex audit at the pre-registered delta, the
claim that DM/DR/E are bitwise unchanged w.r.t. bbpssw_adaptive.py, the tight
budget sweep, the archived formula/gate cross-checks, and in-memory / --outdir
outputs.
"""
import json
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import bbpssw_domain as a
import bbpssw_adaptive as base
from bbpssw_grid import ROUND, WIDTH, within
sys.path.pop(0)

ROOT = Path(__file__).resolve().parents[1]
ADAPTIVE_M = json.loads((ROOT/"results/bbpssw-adaptive-20261215/metrics.json").read_text())
audit = lru_cache(maxsize=1)(a.audit)


class DomainTests(unittest.TestCase):
    def test_coarse_grid(self):
        self.assertEqual(len(a.COARSE), 25)
        self.assertAlmostEqual(a.COARSE[0], 0.51, places=14)
        self.assertAlmostEqual(a.COARSE[-1], 1.0, places=14)
        self.assertEqual(a.COARSE, sorted(a.COARSE))
        self.assertAlmostEqual(a.COARSE[1]-a.COARSE[0], 49/2400, places=14)
        self.assertEqual(a.VISIBLE, 0.001)

    def test_bell_step_analytic(self):
        for f in (.5, .6, .8, 1.):
            r = (1-f)/3
            p, q = a.step((f, r, r, r), False)
            self.assertAlmostEqual(p, f*f+2*f*r+5*r*r, places=14)
            self.assertAlmostEqual(q[0], (f*f+r*r)/p, places=14)
            self.assertAlmostEqual(sum(q), 1., places=14)
        p, q = a.step((.6, .1, .2, .1), True)
        for actual, expected in zip(q, (.37/p, .04/p, .05/p, .12/p)):
            self.assertAlmostEqual(actual, expected, places=14)

    def test_d0_visible_entry_lies_below_first_positive(self):
        entry = a.visible_entry(0.7958333333333334, 0.81625, "D0")
        first = a.first_positive(0.7958333333333334, 0.81625, "D0")
        self.assertIsNotNone(entry)
        self.assertAlmostEqual(entry, 0.8109838358561199, places=12)
        self.assertAlmostEqual(first, 0.8111458333333335, places=13)
        self.assertLess(entry, first)
        node = (a.x_at(entry), 0.0)
        self.assertAlmostEqual(node[0], 0.7049484427674066, places=12)
        self.assertEqual(node[1], 0.0)

    def test_d0_first_finite_vertex_and_bottom(self):
        m, rows = audit()
        key = m["key"]["d0_first_finite"]
        self.assertEqual(key["vertex"], 37)
        self.assertTrue(key["visual"])
        self.assertTrue(key["rounded"])
        self.assertAlmostEqual(key["poly_y"], 0.04204178113414357, places=12)
        bottom = m["key"]["d0_bottom"]
        self.assertEqual(bottom["paper_y"], 0.0)
        self.assertTrue(bottom["visual"])          # entry node now covers y=0
        self.assertFalse(bottom["rounded"])
        self.assertAlmostEqual(bottom["entry_x"], 0.704944291334526, places=12)
        self.assertAlmostEqual(bottom["entry_residual"],
                               0.0005632913345259283, places=12)
        self.assertEqual(bottom["node_entry"][1], 0.0)

    def test_full_audit(self):
        m, rows = audit()
        self.assertEqual(len(rows), 114)
        self.assertEqual(m["points"], 114)
        self.assertEqual(m["primary_delta"],
                         dict(visual=114, rounded=78))
        self.assertEqual(m["failures_visual"], [])
        self.assertEqual(m["coarse_only"],
                         dict(visual=101,
                              per_curve=dict(DM=36, D0=14, DR=30, E=21)))
        self.assertEqual(m["tight_failures_rounded"],
                         [dict(vertex=36, method="D0", x=0.704381, y=0.0)])
        self.assertLess(m["max_bell_matrix_delta"], 1e-12)
        self.assertEqual(m["round_mismatches"], [])
        for field in ("max_p_delta", "max_net_delta", "max_E_delta"):
            self.assertLessEqual(m["formula"][field], 1e-12)
        m2, _ = audit()
        self.assertEqual(json.dumps(m, sort_keys=True),
                         json.dumps(m2, sort_keys=True))

    def test_dm_dr_e_bitwise_unchanged(self):
        """The new entry rule only touches onset jumps (D0)."""
        m, _ = audit()
        for method in ("DM", "DR", "E"):
            self.assertEqual([f for f, _ in a.domain_fs(method, 0.001)],
                             base.adaptive_fs(method, 0.001))
            self.assertEqual(m["curves"][method]["visual"],
                             ADAPTIVE_M["curves"][method]["visual"])
            self.assertEqual(m["curves"][method]["rounded"],
                             ADAPTIVE_M["curves"][method]["rounded"])
            self.assertEqual(m["curves"][method]["nodes"],
                             ADAPTIVE_M["curves"][method]["nodes"])

    def test_d0_midpoints_fully_visible(self):
        m, _ = audit()
        d0 = m["midpoint_shapes"]["D0"]
        self.assertEqual(d0["segments"], 25)
        self.assertEqual(d0["visual"], 25)
        self.assertEqual(d0["fail_visual"], [])

    def test_sweep_shape(self):
        m, _ = audit()
        self.assertEqual(m["sweep"]["0.001"]["visual"], 114)
        self.assertEqual(m["sweep"]["5e-06"]["rounded"], 113)
        rnds = [m["sweep"][k]["rounded"] for k in
                ("0.002", "0.001", "0.0001", "5e-06", "1e-06")]
        self.assertEqual(rnds, sorted(rnds))

    def test_boundary_chord_retained(self):
        seg = a.frame_segments(a.polyline_points(a.domain_fs("DM", 0.001)))[0]
        self.assertAlmostEqual(seg[0][0], 0.0, places=9)
        self.assertAlmostEqual(seg[0][1], 0.06600673148545014, places=12)
        d0first = a.frame_segments(a.polyline_points(a.domain_fs("D0", 0.001)))[0]
        self.assertAlmostEqual(d0first[0][1], 0.0, places=12)
        self.assertTrue(0.70 < d0first[0][0] < 0.71)

    def test_write_outputs(self):
        m, rows = audit()
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)/"domain-out"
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
            saved = json.loads((out/"metrics.json").read_text())
            self.assertEqual(saved["points"], 114)
            self.assertEqual(saved["primary_delta"],
                             dict(visual=114, rounded=78))


if __name__ == "__main__":
    unittest.main()
