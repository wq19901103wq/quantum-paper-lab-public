import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import duan_ghz_counts as counts


class DuanGHZCountsTests(unittest.TestCase):
    def test_roots_and_factor_polynomial(self):
        for n in range(2, 13):
            for ratio in (1.0, 2.0):
                factors = counts.polynomial_factors(n, ratio)
                self.assertEqual(len(factors), n)
                product = [1 + 0j]
                for a, b in factors:
                    nxt = [0j] * (len(product) + 1)
                    for k, z in enumerate(product):
                        nxt[k] += a * z
                        nxt[k + 1] += b * z
                    product = nxt
                scale = product[0]
                self.assertLess(abs(product[-1] / scale - ratio), 1e-10)
                for k in range(1, n):
                    self.assertLess(abs(product[k] / scale), 1e-10)

    def test_full_enumeration_and_formula(self):
        for n in range(2, 13):
            ghz = counts.enumerate_target(n, 1.0)
            unequal = counts.enumerate_target(n, 2.0)
            b0 = counts.baseline(n, 1.0)
            b2 = counts.baseline(n, 2.0)
            self.assertAlmostEqual(ghz["total_probability"], 1.0, delta=1e-10)
            self.assertAlmostEqual(unequal["total_probability"], 1.0, delta=1e-10)
            self.assertAlmostEqual(
                ghz["fixed_h_probability"], 2 ** (1 - n) / (n + 1), delta=1e-10
            )
            self.assertAlmostEqual(b0["fixed_h_probability"], 1 / (n + 1), delta=1e-10)
            self.assertAlmostEqual(b2["fixed_h_probability"], 1 / (n + 1), delta=1e-10)
            self.assertEqual(ghz["accepted_count"], 2 ** (n // 2) if n % 2 == 0 else 1)
            self.assertAlmostEqual(
                ghz["success_probability"],
                ghz["accepted_count"] * 2 ** (1 - n) / (n + 1),
                delta=1e-10,
            )
            expected_unequal = 5 / ((n + 1) * (1 + 2 ** (2 / n)) ** n)
            self.assertEqual(unequal["accepted_records"], ["h" * n])
            self.assertAlmostEqual(unequal["fixed_h_fidelity"], 1, delta=1e-10)
            patterns = (
                {"h" * n}
                if n % 2
                else {"".join(t) * 2 for t in itertools.product("hv", repeat=n // 2)}
            )
            self.assertEqual(set(ghz["accepted_records"]), patterns)
            self.assertAlmostEqual(
                unequal["success_probability"], expected_unequal, delta=1e-10
            )
            self.assertEqual(b0["accepted_count"], 0)
            self.assertEqual(b2["accepted_count"], 0)


if __name__ == "__main__":
    unittest.main()
