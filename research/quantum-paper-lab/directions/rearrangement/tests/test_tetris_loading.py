import importlib.util
import math
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "scripts/tetris_loading.py"
SPEC = importlib.util.spec_from_file_location("loading", PATH)
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


class LoadingTests(unittest.TestCase):
    def test_tail_against_enumeration(self):
        for n in range(1, 18):
            for k in range(n):
                for p in (.1, .5, .9):
                    exact = math.fsum(math.comb(n, j) * p**j * (1-p)**(n-j)
                                      for j in range(k+1))
                    self.assertAlmostEqual(math.exp(m.logcdf(n, k, p)), exact, places=13)

    def test_extreme_log_tail(self):
        self.assertAlmostEqual(m.logcdf(10000, 0, .5), -10000*math.log(2), places=9)
        self.assertEqual(m.logcdf(10, -1, .5), -math.inf)

    def test_cp_boundaries_and_tail_equations(self):
        self.assertEqual(m.cp(0, 10)[0], 0)
        self.assertEqual(m.cp(10, 10)[1], 1)
        for k in (0, 3, 10):
            a, b = m.cp(k, 10)
            if k:
                self.assertAlmostEqual(math.exp(m.logcdf(10, 10-k, 1-a)), m.ALPHA, places=12)
            if k < 10:
                self.assertAlmostEqual(math.exp(m.logcdf(10, k, b)), m.ALPHA, places=12)

    def test_full_fixed_configuration(self):
        r = m.calculate()
        self.assertEqual(len(r["points"]), 27)
        self.assertTrue(r["retains_50"])
        self.assertAlmostEqual(r["windows"]["points28"]["rate_at_50"],
                               3826.7721174613202/280000, places=11)
        for w in r["windows"].values():
            self.assertFalse(w["overlaps_simultaneous_interval"])
        self.assertEqual(r["most_sensitive"], {"group": "staggered", "L": 46})
        for row in r["points"]:
            h = 1e-6
            derivative = (m.q(row, .5-h)-m.q(row, .5+h))/(2*h)
            self.assertAlmostEqual(derivative, row["sensitivity_at_50"], delta=1e-6)


if __name__ == "__main__":
    unittest.main()
