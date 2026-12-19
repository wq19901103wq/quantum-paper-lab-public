import math
import sys
import unittest
from decimal import Decimal as D, localcontext
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_thresholds as ft


class TestFernThresholds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = ft.evaluate()
        cls.rows = {r["metric"]: r for r in cls.data["comparison"]}

    def test_decimal_grids(self):
        self.assertTrue(self.data["passed"], self.data["tests"])
        self.assertEqual({k for k,r in self.rows.items() if r["legacy_half"]},
                         {"25x", "15z", "b", "theta"})
        self.assertEqual([k for k,r in self.rows.items() if not r["raw_one"]], ["C"])
        for key, r in self.rows.items():
            self.assertEqual(r["display"], r["paper"])
            if key != "C":
                self.assertEqual(r["display_input"], r["value"])
        self.assertGreater(self.rows["C"]["delta"], D("1e-5"))
        self.assertLess(abs(self.rows["C"]["display_delta"]), D("1e-5"))

    def test_adjacent_outcomes(self):
        self.assertEqual(len(self.data["neighbors"]), 21)
        for key, r in self.data["brackets"].items():
            self.assertLess(r["high"]-r["low"], D("1e-15"))
            z = [v for v in self.data["neighbors"] if v["metric"] == key]
            self.assertEqual([v["offset"] for v in z], [-1, 0, 1])
            self.assertEqual([v["endpoint"] for v in z],
                             [1, 0, 0] if key == "theta" else [0, 1, 1] if key == "b" else [0, 0, 1])
            for v in z:
                if key in ft.CODES or key == "theta":
                    self.assertEqual(v["endpoint"], v["pauli_or_negative_theta"])
        self.assertAlmostEqual(math.acos(float(self.rows["b"]["value"])),
                               float(self.rows["theta"]["value"]), places=14)

    def test_full_row(self):
        v = tuple(map(D, (".87", ".03", "-.02", ".04")))
        for i, computed in enumerate(ft.signed(v)):
            a, b, c, d = v[i:]+v[:i]
            expected = (7*a**3-3*a**7-21*a**3*(b**4+c**4+d**4)+126*a*b*b*c*c*d*d)/4
            self.assertEqual(computed, -expected if i == 2 else expected)

    def test_real_endpoints_at_higher_precision(self):
        with localcontext() as ctx:
            ctx.prec = 105
            x = ((D(57).sqrt()-3)/6).sqrt()
            for r in self.data["sweeps"]:
                for key, endpoint in (("low", 0), ("high", 1)):
                    self.assertEqual(ft.css(x, r["epsilon"], r[key])[0], endpoint)
            e = D("1e-6")
            self.assertEqual(ft.css(x, e, self.rows["C"]["paper"])[0], 0)
            self.assertEqual(ft.css(x, e, D("6.14727"))[0], 0)
            self.assertEqual(ft.css(x, e, D("6.14728"))[0], 1)
            self.assertEqual(ft.css(x, e, 7)[0], 1)
            self.assertEqual(ft.css(self.rows["x"]["paper"], e, 7)[0], 0)
        self.assertGreater(self.data["c7"][-1]["norm2"], 1)
        self.assertEqual(self.data["c7"][-1]["level"], 14)

    def test_cannot_classify_an_unsettled_path(self):
        with self.assertRaises(ArithmeticError):
            ft.converge((D(".5"),), lambda v: v, 0)
        with self.assertRaises(ArithmeticError):
            ft.bracket(lambda t: (1, 1), 0, 1)
