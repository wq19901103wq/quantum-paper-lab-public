"""Check all schedules independently from the closed forms in the papers."""
from decimal import Decimal, localcontext
import json
from math import isclose
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_compare as m


def exact(label):
    p, cost = Decimal(".01"), Decimal(1)
    for letter in label:
        if letter == "A":
            accept = sum(c * p**i for i, c in enumerate(m.PAPER["accept"]))
            wrong = sum(c * p**i for i, c in enumerate(m.PAPER["single"]))
            cost *= 5/accept
        else:
            z = 1 - 2*p
            accept = (1 + 15*z**8)/16
            wrong = (1 - 15*z**7 + 15*z**8 - z**15)/32
            cost *= 15/accept
        p = wrong/accept
    return p, cost


class TestMEK(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ch, cls.both = m.channels()
        cls.paths = m.schedules(cls.ch, .01)
        cls.ref = json.loads((m.DATA/"reference.json").read_text())

    def test_postselection_polynomials_and_thresholds(self):
        self.assertEqual(m.powers(self.ch["A"].accepted), m.PAPER["accept"])
        self.assertEqual(m.powers(self.ch["A"].wrong), m.PAPER["single"])
        self.assertEqual(m.powers(self.both.wrong), m.PAPER["either"])
        for label, ref in [("A", .089), ("B", .141)]:
            self.assertAlmostEqual(self.ch[label].threshold(), ref, delta=.0005)
        for i in range(501):
            e = self.ch["A"].step(i/1000)[1]
            self.assertLessEqual(self.both.step(i/1000)[1], 2*e-e**2+1e-12)

    def test_every_schedule(self):
        with localcontext() as ctx:
            ctx.prec = 450
            self.assertEqual(len(self.paths), 63)
            for label, (p, cost) in self.paths.items():
                ref_p, ref_cost = exact(label)
                self.assertTrue(isclose(p, float(ref_p), rel_tol=1e-12), label)
                self.assertTrue(isclose(cost, float(ref_cost), rel_tol=1e-12), label)

    def test_unrounded_goal_and_counterexample(self):
        with localcontext() as ctx:
            ctx.prec = 450
            paths = {s: exact(s) for s in self.paths}
            for goal, best, paper in [("1e-5", "AA", "AA"), ("3e-8", "AB", "BA"),
                                      ("1e-25", "AAAB", "BAAA")]:
                for group, expected in [(paths, best), (m.TABLE, paper)]:
                    name = min((s for s in group if paths[s][0] <= Decimal(goal)),
                               key=lambda s: paths[s][1])
                    self.assertEqual(name, expected)
                    self.assertLess(paths[name][1], 5**6)
        rows = list(m.optimal_steps(self.paths))
        self.assertEqual(len(rows), 16)
        self.assertEqual(sum(r["saving_percent"] > 0 for r in rows), 6)
        self.assertEqual([r["sequence"] for r in m.table_rows(self.paths) if not r["passed"]],
                         ["AA", "AAA", "AAAA"])

    def test_original_vertices_and_clipping(self):
        for fig, n in [(5, 1085), (6, 553)]:
            rows = list(m.vertices(self.ch, self.ref, fig))
            self.assertEqual(len(rows), n)
            self.assertTrue(all(r["passed"] for r in rows))
            if fig == 6:
                self.assertTrue(all(r["cheapest"] == r["sequence"] and r["cost"] < 5**6 for r in rows))
        steps = list(m.steps(self.paths, self.ref))
        self.assertEqual(len(steps), 15)
        self.assertEqual(sum(r["passed_y"] for r in steps), 15)
        self.assertEqual(sum(r.get("passed_x", False) for r in steps), 13)


if __name__ == "__main__":
    unittest.main()
