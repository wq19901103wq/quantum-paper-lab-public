"""Offline joint-envelope tests, including archived full-data regression."""
import csv
import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import fujii_joint as joint


def polynomial(lo, hi):
    # mean=c; zero variance, tolerance=(hi-lo)/2.
    return (0., -1., 0., 0., 0., (hi+lo)/2, 0., (hi-lo)/2)


class JointTests(unittest.TestCase):
    def test_axis_intersection(self):
        a = joint.bg.intervals(polynomial(10., 20.))
        b = joint.bg.intervals(polynomial(20., 30.))
        self.assertEqual(joint.bg.intersect(a, b), [[20., 20.]])
        self.assertTrue(joint.possible([[20., 20.]], 0., 20.))
        self.assertFalse(joint.possible([[20., 20.]], 21., 40.))

    def test_hall_conflict_and_shared_coefficient(self):
        # Both paper vertices can only use simulation vertex 0.
        edges = [[[[[0., 1.]], []], [[[0., 1.]], []]]]
        self.assertEqual(joint.bound(edges, 0., 501.)["upper"], 1)
        # Each diagonal edge is feasible, but at disjoint coefficients.
        edges = [[[[[0., 10.]], []], [[], [[490., 501.]]]]]
        p = polynomial(0., 10.)
        q = polynomial(490., 501.)
        polys = [[[[p, p], [p, p]], [[q, q], [q, q]]]]
        self.assertEqual(joint.bound(edges, 0., 501.)["upper"], 2)
        result = joint.search(edges, polys, bins=2, budget=8)
        self.assertEqual((result["lower"], result["upper"]), (1, 1))

    def test_small_graphs_against_switchpoint_enumeration(self):
        options = ([], [[0., 100.]], [[100., 501.]])
        p = polynomial(0., 100.)
        q = polynomial(100., 501.)
        for choices in itertools.product(range(3), repeat=4):
            edges = [[[options[choices[2*u+v]] for v in range(2)]
                      for u in range(2)]]
            polys = [[[[p, p] if choices[2*u+v] == 1 else [q, q]
                       for v in range(2)] for u in range(2)]]
            exact = max(joint.total(joint.solve(joint.graph(edges, c, c, polys)))
                        for c in (0., 50., 100., 300., 501.))
            result = joint.search(edges, polys, bins=2, budget=8)
            self.assertLessEqual(result["lower"], exact)
            self.assertGreaterEqual(result["upper"], exact)
            if result["tight"]:
                self.assertEqual(result["lower"], exact)

    def test_closed_singleton_and_unresolved_budget(self):
        p = polynomial(250.5, 250.5)
        edges = [[[[[250.5, 250.5]]]]]
        result = joint.search(edges, [[[[p, p]]]], bins=2, budget=0)
        self.assertEqual((result["lower"], result["upper"]), (1, 1))
        # Zero-width interior opportunity may remain unprobed: report a gap.
        p = polynomial(100., 100.)
        result = joint.search([[[[[100., 100.]]]]], [[[[p, p]]]],
                              bins=1, budget=0)
        self.assertEqual((result["lower"], result["upper"], result["gap"]), (0, 1, 1))
        self.assertFalse(result["tight"])

    def test_archive_and_deterministic_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"metrics.json"
            m = joint.run(output)
            before = (output.read_bytes(), output.with_name("comparison.csv").read_bytes())
            self.assertEqual(joint.run(output), m)
            self.assertEqual(before, (output.read_bytes(),
                                     output.with_name("comparison.csv").read_bytes()))
            self.assertEqual(json.loads(before[0]), m)
            rows = list(csv.DictReader(before[1].decode().splitlines()))
            self.assertEqual(len(rows), 681)
            for rule, expected in (("A", (63, 63, 92)), ("B", (618, 618, 622))):
                r = m["rules"][rule]
                self.assertEqual(tuple(r[k] for k in
                                       ("lower", "upper", "relaxed_upper")), expected)
                self.assertEqual(sum(c["maximum"] for c in r["certificates"]), r["lower"])
                self.assertEqual(r["intervals"][0]["lo"], 0.)
                self.assertEqual(r["intervals"][-1]["hi"], 501.)
                self.assertTrue(all(a["hi"] == b["lo"] for a, b in
                                    zip(r["intervals"], r["intervals"][1:])))
                for row in (x for x in rows if x["rule"] == rule):
                    self.assertEqual(float(row["c"]), r["c"])
                    for axis in ("stm", "pc"):
                        delta = float(row[axis+"_delta"])
                        self.assertAlmostEqual(delta, float(row[axis+"_simulation"])-
                                               float(row[axis+"_paper"]))
                        self.assertLessEqual(abs(delta), float(row[axis+"_tolerance"])+1e-10)
            self.assertFalse(m["paper_reproduced"])
            self.assertNotIn(b"\r", before[0]+before[1])


if __name__ == "__main__":
    unittest.main()
