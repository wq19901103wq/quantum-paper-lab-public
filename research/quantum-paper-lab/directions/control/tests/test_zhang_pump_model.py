import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zhang_pump_model as m


class PumpTest(unittest.TestCase):
    def test_bounds_by_direct_inversion(self):
        data = m.load()
        for e in (.019, .021):
            for (p, s), (_, a) in zip(data[10, "squeezed"], data[10, "anti"]):
                b2, h2 = m.bounds(p, s, a, e)
                t = m.tolerance(10)
                for ds in (-t, 0, t):
                    for da in (-t, 0, t):
                        u = 1-10**((s+ds)/10)
                        v = 10**((a+da)/10)-1
                        eta = u*v/(v-u)
                        q = m.C*m.T/eta
                        x = 2*math.sqrt(e*p*.001)/q
                        b = 4*eta*x/u-(1+x)**2
                        for value, limits in ((b, b2), (b*q*q, h2)):
                            self.assertLessEqual(limits[0]-1e-12, value)
                            self.assertLessEqual(value, limits[1]+1e-12)

    def test_independent_loss(self):
        models = m.calculate()["models"]
        for e, counts in (("0.019", (6, 0, 6)), ("0.021", (3, 6, 1))):
            test = models[e]["independent"]
            excluded = {**test["b2"]["excluded_mw"], **test["h2"]["excluded_mw"]}
            self.assertEqual(tuple(len(excluded[k]) for k in ("HWHM", "FWHM", "length")), counts)
            self.assertLess(test["h2"]["common"][1], m.H**2)

    def test_forward(self):
        d = m.calculate()
        self.assertFalse(d["paper_reproduced"])
        self.assertEqual(len(d["extrapolated_gain_mw"]), 2)
        for e, n in (("0.019", 15), ("0.021", 4)):
            r = d["models"][e]["fig7"]
            self.assertEqual((r["gain"]["passed"], r["gain"]["total"]), (n, 32))
            self.assertEqual(r["clipped"][1], 140.)
            self.assertEqual(r["HWHM"]["triangle"]["passed"], 1)
        r = d["models"]["0.019"]["doubled"]["FWHM"]
        self.assertEqual([r[k]["passed"] for k in ("squeezed", "anti", "triangle")], [5, 4, 7])

    def test_holdout(self):
        data = m.load()
        pairs = [(p, s, a) for (p, s), (_, a) in
                 zip(data[10, "squeezed"], data[10, "anti"])]
        before = m.forward(data, pairs, .019, False)
        changed = [(p, s+1, a-1) for p, s, a in pairs]
        after = m.forward(data, changed, .019, False)
        for name in ("HWHM", "FWHM", "length"):
            self.assertEqual(before[name]["triangle"], after[name]["triangle"])
