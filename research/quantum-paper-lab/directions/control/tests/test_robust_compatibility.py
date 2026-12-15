"""Analytic geometry and full archived-grid checks; Python 3.11 stdlib."""
import importlib.util
import json
import math
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/robust_compatibility.py"
SPEC = importlib.util.spec_from_file_location("compat", SCRIPT)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class CompatibilityTest(unittest.TestCase):
    def test_circle_tangent(self):
        pts = m.candidates(((0., 1.), (0., 1.)), (1., 1.), (1., 1.))
        self.assertAlmostEqual(max(x+y for x, y in pts), math.sqrt(2))
        self.assertAlmostEqual(min(x+y for x, y in pts), 1.)

    def test_exact_target_reaches_zero_error(self):
        sq = [[(.79, .81)], [(.19, .21)], [(0., .001)], [(0., .001)]]
        reach, _, _ = m.solve(sq, [], 2)
        self.assertEqual(reach[0][0], -math.inf)

    def test_edge_circle(self):
        pts = m.candidates(((.2, .4), (0., 1.)), (.5, .5), (1., 0.))
        self.assertAlmostEqual(min(x for x, y in pts), .2)
        self.assertAlmostEqual(max(x for x, y in pts), .4)

    def test_signed_fidelity(self):
        sq = [[(1., 1.)], [(0., 0.)], [(0., 0.)], [(0., 0.)]]
        reach, overlap, c = m.solve(sq, [(.30, .302)], 0)
        self.assertIsNotNone(c)
        self.assertLess(c[0], 0)
        self.assertAlmostEqual(c[0], -1)
        self.assertEqual(len(reach), 2)
        self.assertTrue(overlap)

    def test_disconnected_union_gap(self):
        # c0^2=.25 or 1, cx=cy=0, cz^2=0 or .75.
        sq = [[(.25, .25), (1., 1.)], [(0., 0.)],
              [(0., 0.)], [(0., .75)]]
        reach, overlap, c = m.solve(sq, [(-.65, -.55)], 0)
        self.assertTrue(reach)
        self.assertEqual(overlap, [])
        self.assertIsNone(c)

    def test_impossible_norm(self):
        sq = [[(.3, .4)]]*4
        self.assertEqual(m.solve(sq, [(-6., 0.)], 5), ([], [], None))

    def test_line_annulus(self):
        xy = m.line_witness(((0., 1.), (0., 1.)), (.8, 1.), (1., 0.), .5)
        self.assertIsNotNone(xy)
        self.assertAlmostEqual(xy[0], .5)
        self.assertGreaterEqual(sum(v*v for v in xy), .8-m.EPS)

    def test_all_witnesses_and_missing(self):
        metrics, rows = m.evaluate()
        groups = m.load_reference(m.SOURCE/"reference.csv")
        self.assertEqual(len(rows), 869)
        self.assertEqual(metrics["results"]["training"]["total"], 187)
        self.assertEqual(metrics["results"]["training"]["missing_figure6"], 8)
        self.assertEqual(metrics["archived_propagation"]["training"]["paper_pulse"]["figure6_hits"], 59)
        for row in rows:
            self.assertEqual(bool(row["intersection_log10"]), row["witness"] is not None)
            if row["witness"] is None:
                continue
            c = row["witness"]
            data = groups[row["k"], row["delta"]]
            self.assertAlmostEqual(sum(v*v for v in c), 1., places=12)
            for value, key in zip(c, m.KEYS):
                self.assertTrue(m.contains(value*value, m.intervals(data[key], True), m.EPS))
            self.assertTrue(m.contains(row["witness_log10"],
                                      m.intervals(data["log10_error"])))

    def test_deterministic_output(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/"metrics.json"
            m.write(p)
            first = (p.read_bytes(), p.with_name("comparison.csv").read_bytes())
            m.write(p)
            self.assertEqual(first, (p.read_bytes(), p.with_name("comparison.csv").read_bytes()))
            self.assertNotIn(b"\r", b"".join(first))
            json.loads(first[0])


if __name__ == "__main__":
    unittest.main()
