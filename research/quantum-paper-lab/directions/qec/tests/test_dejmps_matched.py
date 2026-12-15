"""Independent Decimal trajectory and boundary-regression checks."""
import sys
import unittest
from decimal import Decimal as D, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import dejmps_matched as m
from dejmps_stopping import trajectory


class MatchedTests(unittest.TestCase):
    def test_normalized_matches_original(self):
        with localcontext() as ctx:
            ctx.prec = 70
            for e in ("0.000000000001", "0.001", "0.01", "0.05"):
                row = m.value(e)
                a = D("0.5")+D(e)
                ed, _, yd = list(trajectory(a, True, 10))[-1]
                bt = list(trajectory(a, False, 64, ed))
                self.assertEqual(row["bennett_rounds"], bt[-1][1])
                self.assertLess(abs(D(row["target"])-(1-ed)), D("1e-60"))
                self.assertLess(abs(D(row["ratio"])-yd/bt[-1][2]), D("1e-48"))
                self.assertTrue(all(error > ed for error, _, _ in bt[:-1]))

    def test_right_limit(self):
        limit = m.value(0)
        row = m.value("1e-25")
        self.assertEqual(limit["bennett_rounds"], row["bennett_rounds"])
        self.assertLess(abs(D(limit["ratio"])-D(row["ratio"])), D("1e-16"))
        self.assertEqual(D(limit["target"]), D("0.5"))

    def test_interval_encloses_point(self):
        for e in (0.0, 0.001, 0.03, 0.05):
            rd, yd, xd, _ = m.odds(e, e)
            with localcontext() as ctx:
                ctx.prec = 70
                x, y = m.evolution(D.from_float(e), D("0.5"), D(1))
            self.assertLessEqual(D.from_float(xd.lo), x)
            self.assertGreaterEqual(D.from_float(xd.hi), x)
            self.assertLessEqual(D.from_float(yd.lo), y)
            self.assertGreaterEqual(D.from_float(yd.hi), y)

    def test_interval_bennett_history(self):
        # Exercise both sides of the stationary gain, not only initial states.
        for lo, hi in ((0.0, 0.00001), (0.0088, 0.0089), (0.0499, 0.05)):
            _, _, _, r = m.odds(lo, hi)
            intervals = list(m.history(r))[:32]
            with localcontext() as ctx:
                ctx.prec = 70
                for e in (lo, (lo+hi)/2, hi):
                    for (n, x, y), (_, rb, yb, xb) in zip(
                            m.bennett(D.from_float(e), D("0.5"), D(1)), intervals):
                        fidelity = D("0.5")+D.from_float(e)*x
                        self.assertLessEqual(D.from_float(rb.lo), (1-fidelity)/fidelity)
                        self.assertGreaterEqual(D.from_float(rb.hi), (1-fidelity)/fidelity)
                        self.assertLessEqual(D.from_float(xb.lo), x)
                        self.assertGreaterEqual(D.from_float(xb.hi), x)
                        self.assertLessEqual(D.from_float(yb.lo), y)
                        self.assertGreaterEqual(D.from_float(yb.hi), y)

    def test_complete_coverage(self):
        leaves, groups, visited = m.cover()
        self.assertLessEqual(visited,50000)
        ranges = sorted([(l[0],l[1]) for l in leaves]+[tuple(g) for g in groups])
        self.assertEqual([0.0]+[r for _,r in ranges], [l for l,_ in ranges]+[.05])
        certificates = [m.boundary(*g) for g in groups]
        self.assertTrue(all(c["resolved"] for c in certificates))
        self.assertEqual([c["left_rounds"] for c in certificates], list(range(19,30)))
        for c in certificates:
            self.assertEqual(c["right_rounds"],c["left_rounds"]+1)
            self.assertGreater(c["ratio_lower"],1100)
        self.assertTrue(all(l[4][0]>1100 for l in leaves))

    def test_endpoint(self):
        row = m.value("0.05")
        self.assertEqual(row["bennett_rounds"], 30)
        self.assertTrue(D("1e7") < D(row["ratio"]) < D("1.1e7"))


if __name__ == "__main__":
    unittest.main()
