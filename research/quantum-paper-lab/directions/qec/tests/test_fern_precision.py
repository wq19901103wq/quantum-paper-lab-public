import unittest
from decimal import Decimal as D, localcontext

from scripts.fern_precision import PRINT, derived, evaluate, row


class Precision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = evaluate()

    def test_roots(self):
        codes = self.data["codes"]
        self.assertEqual(codes[9]["xz"][::-1], self.data["nine_printed_formula"])
        self.assertLess(codes[15]["diagonal"], codes[25]["diagonal"])
        rows = self.data["comparison"]
        self.assertEqual([r["metric"] for r in rows if r["passed"]], ["25x", "15z", "b", "theta"])
        x, k, c, b, theta = [r["value"] for r in rows[4:]]
        self.assertLess(abs(x-((D(57).sqrt()-3)/6).sqrt()), D("1e-26"))
        self.assertLess(abs(k-7*(1-x*x)), D("1e-26"))
        self.assertLess(abs(c-D("6.147275747473")), D("5e-13"))
        self.assertLess(abs(b-self.data["b3"][str(x)]), D("1e-18"))
        self.assertLess(abs(theta-D(".383571771271")), D("5e-13"))

    def test_precision(self):
        trials = self.data["trials"]
        self.assertEqual(len(trials), 54)
        self.assertEqual(min(len(t["misses"]) for t in trials), 3)
        self.assertGreater(derived(D(".8708075"))[0], PRINT["k"]+D("5e-7"))
        self.assertGreater(self.data["derivative_check"]["gap"], D("4.66e-7"))
        self.assertLess(D(".02786130"), self.data["printed_cross"])
        self.assertLess(self.data["printed_cross"], D(".02786131"))
        self.assertEqual(self.data["row"]["level"], 14)
        self.assertTrue(self.data["row"]["success"])
        self.assertGreater(self.data["row"]["norm2"], 1)
        with localcontext() as ctx:
            ctx.prec = 70
            for e, ok in [(".02786130", False), (".02786131", True)]:
                self.assertEqual(row(PRINT["x"], D(e))["success"], ok)
