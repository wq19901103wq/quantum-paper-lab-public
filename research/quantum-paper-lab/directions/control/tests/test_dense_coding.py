"""Independent capacity and precision checks, PRA 61, 042302."""
from decimal import Decimal, localcontext
from math import exp, log, log1p, sinh
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import dense_coding as dc


class DenseCodingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid, cls.cases, cls.metrics = dc.evaluate()

    def test_budget_and_capacities(self):
        self.assertEqual([row["n"] for row in self.grid], [i/20 for i in range(201)])
        for row in self.grid:
            n = row["n"]
            self.assertGreaterEqual(row["sigma2"], 0.)
            self.assertAlmostEqual(row["sigma2"] + sinh(row["r"])**2, n, delta=1e-12)
            for k in ("r", "squeezed_r"):
                self.assertAlmostEqual(row[k], log(2*n+1)/2, delta=1e-6)
            targets = (log(n*n+n+1), (1+n)*log(1+n) - (n*log(n) if n else 0),
                       log(1+n), log(1+2*n))
            for k, value in zip(("dense", "thermal", "coherent", "squeezed"), targets):
                self.assertAlmostEqual(row[k], value, delta=1e-9)
        self.assertTrue(all(self.metrics["order"].values()))

    def test_independent_thermal_root_and_rounding(self):
        with localcontext() as ctx:
            ctx.prec = 50
            lo, hi = Decimal(1), Decimal(2)
            for _ in range(150):
                n = (lo+hi)/2
                if (n*n+n+1).ln() > (1+n)*(1+n).ln()-n*n.ln():
                    hi = n
                else:
                    lo = n
            r = (2*n+1).ln()/2
            root = self.metrics["crossings"]["thermal"]
            self.assertAlmostEqual(root["values"]["n"]["actual"], float(n), delta=1e-12)
            self.assertAlmostEqual(root["values"]["r"]["actual"], float(r), delta=1e-6)
            self.assertEqual(round(n, 3), Decimal("1.883"))
            self.assertEqual(round(r, 4), Decimal("0.7809"))
            self.assertEqual(round(((2*round(r, 4)).exp()-1)/2, 3), Decimal("1.884"))
        self.assertTrue(root["change_of_sign"])
        self.assertEqual([k for k, v in root["values"].items() if not v["passed"]], ["n"])
        self.assertFalse(self.metrics["paper_reproduced"])

    def test_nonzero_squeezed_root(self):
        root = self.metrics["crossings"]["squeezed"]
        self.assertTrue(root["change_of_sign"])
        self.assertAlmostEqual(root["values"]["n"]["actual"], 1., delta=1e-9)
        self.assertAlmostEqual(root["capacity"], log(3), delta=1e-9)
        self.assertTrue(self.metrics["checks"]["squeezed"])

    def test_integral_and_phase(self):
        self.assertEqual(len(self.cases), 9)
        for row in self.cases:
            for key in ("optics", "paired", "integral", "phase_only", "swap_only"):
                sign = -1 if key.endswith("_only") else 1
                expected = log1p(row["sigma2"]*exp(2*sign*row["r"]))
                self.assertAlmostEqual(row[key], expected, delta=1e-9)

    def test_asymptotes(self):
        limit = self.metrics["asymptotes"]
        self.assertTrue(limit["passed"])
        for row in limit["points"]:
            n = row["n"]
            self.assertAlmostEqual(row["thermal"], log1p(n)+n*log1p(1/n), delta=1e-10)
            self.assertAlmostEqual(row["dense"], log1p(n+n*n), delta=1e-10)
            self.assertLess(row["ratio"], 2)
