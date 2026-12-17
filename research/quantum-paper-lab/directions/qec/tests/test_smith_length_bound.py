import json
from decimal import Decimal, localcontext
import unittest
from fractions import Fraction as F

from scripts.smith_length_bound import (
    ARCHIVE,
    STARTS,
    calculate,
    check_scan,
    four_layer_lower,
    ln_bounds,
)


class SmithLengthBoundTests(unittest.TestCase):
    def test_log_bounds_contain_known_identity(self):
        lo, hi = ln_bounds(F(2))
        self.assertLess(lo, hi)
        self.assertLess(lo, F(7, 10))
        self.assertGreater(hi, F(69, 100))

    def test_four_layer_mass_entropy_positive(self):
        lower, terms = four_layer_lower(129, F(273, 10000))
        self.assertEqual(len(terms), 4)
        self.assertTrue(all(term > 0 for term in terms))
        self.assertGreater(lower, 0)

    def test_exact_comparison_points_below_archive_and_certify(self):
        data = calculate()
        self.assertTrue(data["all_certificates_strict"])
        for case in data["cases"]:
            self.assertTrue(case["p_strictly_below_archived_bracket"])
            self.assertEqual(
                [x["m"] for x in case["four_layer_start_values"]], list(STARTS)
            )
            self.assertTrue(
                all(x["strict_negative"] for x in case["four_layer_start_values"])
            )

    def test_log_direction_and_range_reduction(self):
        with localcontext() as context:
            context.prec = 100
            for value in (2, F(17, 3), F(1, 9), F(1, 10**12), F(999, 1000)):
                lo, hi = ln_bounds(value)
                reference = F(
                    (Decimal(value.numerator) / Decimal(value.denominator)).ln()
                )
                self.assertLess(lo, reference)
                self.assertLess(reference, hi)
                self.assertLess(hi - lo, F(1, 10**15))

    def test_bracket_and_noise_orientation(self):
        scans = json.loads(ARCHIVE.read_text())["interpretations"]
        for case, (key, ratio, best) in zip(
            calculate()["cases"],
            [("qx_over_qz_9", 9, 33), ("qz_over_qx_9", F(1, 9), 1)],
            strict=True,
        ):
            scan = scans[key]
            lo = next(r["bracket_lo"] for r in scan["all_roots"] if r["m"] == best)
            x, z, p = map(F, (case["qx"], case["qz"], case["p"]))
            self.assertEqual(x / z, ratio)
            self.assertEqual(x + z - x * z, p)
            self.assertEqual(F(lo), F(case["archived_best_bracket_lo"]))
            self.assertTrue(0 < F(lo) - p < F(1, 10**10))
            self.assertEqual(
                case["m33_threshold"], scan["requested_lengths"]["33"]["root"]
            )
            self.assertTrue(case["hashing_below_caption_bound"])

    def test_incomplete_or_inconsistent_archive_rejected(self):
        scan = json.loads(ARCHIVE.read_text())["interpretations"]["qx_over_qz_9"]
        with self.assertRaises(ValueError):
            check_scan({**scan, "all_roots": scan["all_roots"][:-1]})
        with self.assertRaises(ValueError):
            check_scan({**scan, "best": scan["second"]})
        scan["all_roots"][0]["rate_hi"] = "0.1"
        with self.assertRaises(ValueError):
            check_scan(scan)

    def test_two_step_growth_is_above_one(self):
        for case in calculate()["cases"]:
            x, z = F(case["qx"]), F(case["qz"])
            a, b = x * (1 - x), (1 - 2 * z) ** 2
            for m in STARTS:
                central = F(case["central_two_step_growth_lower_bounds"][str(m)])
                self.assertGreater(central, 1)
                _, first = four_layer_lower(m, x)
                _, second = four_layer_lower(m + 2, x)
                for j, (v, u) in enumerate(zip(first, second, strict=True)):
                    w = m // 2 - j
                    growth = a / b**2 * (m + 2) * (m + 1) / ((w + 1) * (m + 1 - w))
                    self.assertEqual(u / v / b**2, growth)
                    self.assertGreaterEqual(growth, central)


if __name__ == "__main__":
    unittest.main()
