import unittest
from decimal import Decimal as D, localcontext

from scripts.fern_source import GRID, evaluate, step


class TestFernSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = evaluate()

    def test_signed_four_component_reference(self):
        def polynomial(a, b, c, d):
            return ((7*a**3-3*a**7-21*a**3*(b**4+c**4+d**4))/4
                    + 63*a*b*b*c*c*d*d/2)

        with localcontext() as ctx:
            ctx.prec = 90
            x = self.result["formulas"]["x"]
            for e in (*GRID, D("0.3")):
                a, b, c, d = x+7*e**4, e, e, e
                for _ in range(4):
                    primary, side = step(a, abs(b))
                    a, b, c, d = (polynomial(a, b, c, d), polynomial(b, c, d, a),
                                  -polynomial(c, d, a, b), polynomial(d, a, b, c))
                    self.assertLess(abs(a-primary), D("1e-85"))
                    for minor in (b, c, d):
                        self.assertLess(abs(abs(minor)-side), D("1e-85"))

    def test_limits_and_sixth_order(self):
        r = self.result
        self.assertEqual(tuple(v["epsilon"] for v in r["comparison"]), GRID)
        last = r["comparison"][-1]
        x, k = (r["formulas"][s] for s in ("x", "k"))
        for key, denom in (("delta_C", k), ("delta_M", k-1)):
            self.assertLess(abs(last[key]), D("1e-9"))
            self.assertLess(abs(last[key]/last["epsilon"]**2 + 63*x/(2*denom)), D("1e-8"))

    def test_first_step_is_not_final(self):
        rows = self.result["c7"]
        self.assertTrue(all(v["first_change"] < 0 and v["reached"] for v in rows))
        self.assertTrue(all(v["row_bound"] <= 1 for v in rows[:-1]))
        self.assertGreater(rows[-1]["row_bound"], 1)
        self.assertEqual(rows[-1]["level"], 14)

    def test_manuscript_is_separate(self):
        r = self.result
        self.assertEqual(r["original_pass"], ["25x", "15z", "b", "theta"])
        self.assertEqual(len(r["paper"]), 9)
        self.assertEqual(len(r["paths"]), 8)
        matches = [(v["truncate_x"], v["truncate_k"], v["rounding"])
                   for v in r["paths"] if v["both"]]
        self.assertEqual(matches, [(True, True, "ROUND_DOWN")])
        self.assertEqual(r["early_with_truncated_inputs"], {k: r["paper"][k] for k in
                         ("25x", "25z", "15x", "15z", "x", "k", "C")})
        self.assertNotEqual(r["single_truncation"]["b"], r["paper"]["b"])
        self.assertEqual(r["single_truncation"]["theta"], r["draft_theta"])
