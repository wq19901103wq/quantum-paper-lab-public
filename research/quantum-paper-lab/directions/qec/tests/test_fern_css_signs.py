import unittest
from decimal import Decimal as D, localcontext
from scripts.fern_css_signs import (
    DIRECTIONS,
    calculate,
    coefficient_formula,
    constants,
    patterns,
)


class DirectionTests(unittest.TestCase):
    def test_analytic_coefficients(self):
        with localcontext() as c:
            c.prec = 70
            xc, k, base, _ = constants()
            self.assertEqual(coefficient_formula(xc, k, (D(1),) * 3), base)
            self.assertEqual(coefficient_formula(xc, k, DIRECTIONS["100"]), base / 3)
            self.assertLess(
                abs(coefficient_formula(xc, k, DIRECTIONS["110"]) - 2 * base / 3),
                D("1e-65"),
            )
            self.assertLess(
                abs(
                    coefficient_formula(xc, k, DIRECTIONS["1half1quarter"])
                    - D("1.06640625") * base / 3
                ),
                D("1e-65"),
            )

    def test_signs_and_permutations(self):
        result = calculate()
        self.assertTrue(result["symmetry_pass"])
        self.assertEqual(len(result["comparisons"]), 370)
        for d in result["directions"].values():
            errors = [abs(D(r["sixth_residual"])) for r in d["rows"]]
            self.assertTrue(all(big > small for big, small in zip(errors, errors[1:])))
            self.assertLess(errors[-1], D("0.01"))
        self.assertEqual(len(patterns(DIRECTIONS["100"])), 6)
        self.assertEqual(len(patterns(DIRECTIONS["110"])), 12)
        self.assertEqual(len(patterns(DIRECTIONS["111"])), 8)


if __name__ == "__main__":
    unittest.main()
