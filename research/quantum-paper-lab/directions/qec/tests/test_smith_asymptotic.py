import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_asymptotic as s


class SmithAsymptoticTests(unittest.TestCase):
    def test_log_pmf_against_enumeration(self):
        for m in range(1, 9):
            q = 0.37
            # Group explicit physical strings by their m-1 measured parities.
            groups = {}
            for bits in range(1 << m):
                k = bits.bit_count()
                first = bits & 1
                syndrome = tuple(((bits >> j) & 1) ^ first for j in range(1, m))
                groups.setdefault(syndrome, [0.0, 0.0])[first] += q**k * (1 - q) ** (
                    m - k
                )
            direct = sum((x + y) * s.h2(y / (x + y)) for x, y in groups.values())
            self.assertAlmostEqual(s.hx(m, q), direct, places=14)

    def test_root_and_model(self):
        for qz in s.QZS:
            qx = s.solve_qx(qz)
            self.assertAlmostEqual(s.h2(qx) + s.h2(qz), 1, places=14)
            self.assertAlmostEqual(s.values(qz, 1, qx)[3], 0, places=14)
            self.assertLessEqual(s.hx(1, qx), 1)

    def test_all_integer_tail(self):
        data = s.calculate()
        self.assertEqual(sum(x["m_count"] for x in data["results"]), 3600)
        self.assertTrue(all(x["tail_excluded"] for x in data["results"]))
        self.assertEqual([x["maximum_rate_m"] for x in data["results"]], [6, 9, 16, 25])
        self.assertEqual(
            [x["entropy_min_m"] for x in data["results"]], [20, 37, 83, 155]
        )
        for r in data["representative_points"]:
            self.assertLessEqual(r["rate_per_physical_bit"], r["one_bit_ceiling"])
            if r["point"] == "inverse_qz":
                self.assertLess(r["one_bit_ceiling"], r["asymptotic_rate"])

    def test_small_scan_representatives(self):
        result = s.calculate((0.2,))
        self.assertEqual(result["results"][0]["m_count"], 10)
        self.assertEqual(len(result["representative_points"]), 3)
        self.assertFalse(result["budget"]["threshold_search_per_m"])


if __name__ == "__main__":
    unittest.main()
