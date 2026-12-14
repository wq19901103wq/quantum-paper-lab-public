"""Tests for the non-uniform 2M-path bounds (scripts/duan_paths.py)."""

import sys
import unittest
from fractions import Fraction
from itertools import combinations
from math import comb, factorial, perm
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from duan_paths import (  # noqa: E402
    ENUM_CASES,
    binomial_ratio_interval,
    composition_points,
    elementary,
    enumeration_case,
    example_rows,
    global_bounds,
    joint_error_floor,
    newton_ratio_ub,
    uniform_model,
)


def poly_multiply(a, b):
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return out


def poly_power(base, power, degree):
    out = [Fraction(1)]
    for _ in range(power):
        out = poly_multiply(out, base)
        del out[degree + 1:]
    return out


class UniformModelTest(unittest.TestCase):
    def test_ten_atom_example(self):
        u = uniform_model(10, 50, "0.70")
        self.assertLess(abs(float(u["succ"]) - 0.017743866644760277), 1e-15)
        self.assertLess(abs(float(u["en_counted"]) - 0.017722807525690797), 1e-15)
        self.assertLess(abs(float(u["en_printed"]) - 0.01770921065521973), 1e-15)
        self.assertLess(abs(float(u["endpoint"]) - 1.052955953474024e-05), 1e-18)
        self.assertEqual(u["direct"], u["direct"][::-1])

    def test_five_atom_example(self):
        u = uniform_model(5, 10, "0.20")
        self.assertLess(abs(float(u["succ"]) - 0.000186048), 1e-18)
        self.assertLess(abs(float(u["en_counted"]) - 0.00018), 1e-18)
        self.assertLess(abs(float(u["en_printed"]) - 0.00017442), 1e-18)
        self.assertEqual(
            u["counts"],
            [comb(5, k) * perm(10, k) * perm(10, 5 - k) for k in range(6)],
        )

    def test_counts_formula(self):
        for n, m in [(2, 1), (3, 2), (4, 2), (10, 50), (5, 10)]:
            u = uniform_model(n, m, "0.5")
            self.assertEqual(
                u["counts"],
                [
                    comb(n, k) * perm(m, k) * perm(m, n - k)
                    for k in range(n + 1)
                ],
            )
            self.assertEqual(sum(u["counts"]), perm(2 * m, n))


class GlobalBoundTest(unittest.TestCase):
    def test_success_bound_is_uniform_success(self):
        for n, m, eta in [(10, 50, "0.70"), (5, 10, "0.20"), (2, 2, "1"), (3, 3, "0.3")]:
            u = uniform_model(n, m, eta)
            succ_ub, en_ub = global_bounds(n, m, eta)
            self.assertEqual(succ_ub, u["succ"])
            self.assertEqual(en_ub, u["en_counted"])

    def test_en_bound_identity(self):
        # N![C(2M,N)-2C(M,N)]/(2^N M^N) == sum_{k=1}^{N-1} C(N,k)(M)_k(M)_{N-k}/(2M)^N.
        for n, m in [(10, 50), (5, 10), (2, 2), (3, 2)]:
            lhs = Fraction(
                factorial(n) * (comb(2 * m, n) - 2 * comb(m, n)), (2**n) * m**n
            )
            rhs = sum(
                Fraction(comb(n, k) * perm(m, k) * perm(m, n - k), (2 * m) ** n)
                for k in range(1, n)
            )
            self.assertEqual(lhs, rhs)

    def test_middle_sum_increasing_in_ab(self):
        # [t^N](1+t+AB t^2)^M is increasing in AB in [0, 1/4] (all coefficients >= 0).
        for n, m in [(2, 2), (3, 2), (4, 3), (5, 4)]:
            coeffs = []
            for ab in (Fraction(0), Fraction(1, 9), Fraction(1, 4)):
                poly = poly_power([Fraction(1), Fraction(1), ab], m, n)
                coeffs.append(poly[n] if n < len(poly) else Fraction(0))
            self.assertLessEqual(coeffs[0], coeffs[1])
            self.assertLessEqual(coeffs[1], coeffs[2])

    def test_small_grid_bounds_tight(self):
        for n, m, denom in [(2, 1, 6), (3, 2, 4)]:
            case = enumeration_case(n, m, denom)
            self.assertLessEqual(case["succ_max"], case["succ_ub"] + 1e-12)
            self.assertLessEqual(case["en_max"], case["en_ub"] + 1e-12)
            self.assertTrue(case["succ_tight"])
            self.assertTrue(case["en_tight"])
            self.assertTrue(case["binomial_unreachable"])


class BinomialImpossibilityTest(unittest.TestCase):
    def test_interval_empty_for_n_ge_2(self):
        for n, m in [(2, 2), (3, 2), (3, 3), (10, 50), (5, 10), (4, 3)]:
            lo, hi, empty, note = binomial_ratio_interval(n, m)
            self.assertTrue(empty, (n, m, lo, hi, note))
            self.assertGreater(lo, hi)

    def test_interval_empty_for_m_lt_n(self):
        lo, hi, empty, note = binomial_ratio_interval(3, 2)
        self.assertTrue(empty)
        self.assertIn("endpoints vanish", note)

    def test_newton_ratio_bound_holds(self):
        cases = [
            [1, 1, 1],
            [0, 1, 1, 1],
            [3, 0, 0, 0],
            [1, 2, 3, 4, 5],
            [1, 2, 3, 4, 5, 6],
        ]
        for vals in cases:
            v = [Fraction(x) for x in vals]
            for k in range(1, len(v)):
                if elementary(v, k - 1) == 0:
                    continue
                ratio = elementary(v, k) / elementary(v, k - 1)
                self.assertLessEqual(ratio, newton_ratio_ub(v, k))

    def test_newton_equality_only_at_uniform(self):
        v = [Fraction(1, 5)] * 5
        for k in (2, 3, 4):
            self.assertEqual(
                elementary(v, k) / elementary(v, k - 1), newton_ratio_ub(v, k)
            )


class EnumerationConsistencyTest(unittest.TestCase):
    def test_enum_cases_cover_uniform_and_no_binomial(self):
        for n, m, denom in ENUM_CASES:
            case = enumeration_case(n, m, denom)
            self.assertEqual((case["n"], case["m"]), (n, m))
            self.assertTrue(case["uniform_on_grid"])
            self.assertGreaterEqual(case["grid"], 7)
            self.assertTrue(case["succ_tight"])
            self.assertTrue(case["en_tight"])
            self.assertTrue(case["binomial_unreachable"])
            self.assertGreater(case["min_mae_binomial"], 0)

    def test_composition_points_sum_to_one(self):
        for pt in composition_points(4, 6):
            self.assertEqual(sum(pt), 1)


class JointRowTest(unittest.TestCase):
    def test_seventeen_joints_never_binomial(self):
        rows = example_rows(10, 50, "0.70") + example_rows(5, 10, "0.20")
        joints = [r for r in rows if r["kind"] == "joint"]
        self.assertEqual(len(joints), 17)
        self.assertEqual(sum(1 for r in joints if r["within_tol"]), 0)
        self.assertGreater(max(abs(r["delta"]) for r in joints), 1e-10)

    def test_error_floor(self):
        for n, m, eta in [(5, 10, "0.20"), (10, 50, "0.70")]:
            self.assertGreater(joint_error_floor(n, m, uniform_model(n, m, eta)["succ"]),
                               Fraction(1, 10**10))
        for n, m, denom in ENUM_CASES:
            target = global_bounds(n, m, 1)[0]
            for g in composition_points(2 * m, denom):
                errors = [abs(factorial(n) * elementary(g[:m], k) * elementary(g[m:], n-k)
                              - target * comb(n, k) / 2**n) for k in range(n+1)]
                self.assertGreaterEqual(max(errors), joint_error_floor(n, m, target))

    def test_all_kinds_present(self):
        rows = example_rows(10, 50, "0.70") + example_rows(5, 10, "0.20")
        kinds = {r["kind"] for r in rows}
        self.assertTrue({"joint", "bound", "trials", "impossibility"} <= kinds)


if __name__ == "__main__":
    unittest.main()
