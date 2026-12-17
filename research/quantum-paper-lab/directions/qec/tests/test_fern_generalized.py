import importlib.util
import pathlib
import unittest


SCRIPT = pathlib.Path(__file__).parents[1] / "scripts" / "fern_generalized.py"
SPEC = importlib.util.spec_from_file_location("fern_generalized", SCRIPT)
fg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fg)


class GeneralizedFernTests(unittest.TestCase):
    def test_probability_kernel_and_even_tie(self):
        self.assertAlmostEqual(fg.g(1, 0.2), 0.2)
        self.assertAlmostEqual(fg.g(2, 0.2), 0.2)
        self.assertAlmostEqual(fg.g(3, 0.2), 0.104)
        self.assertAlmostEqual(fg.g(4, 0.2), 0.104)

    def test_bloch_conversion_and_independent_polynomials_f1_to_f6(self):
        for n, polynomial in (
            (1, lambda t: t),
            (2, lambda t: t),
            (3, lambda t: (3 * t - t**3) / 2),
            (4, lambda t: (3 * t - t**3) / 2),
            (5, lambda t: (15 * t - 10 * t**3 + 3 * t**5) / 8),
            (6, lambda t: (15 * t - 10 * t**3 + 3 * t**5) / 8),
        ):
            for t in (0.0, 0.13, 0.4, 0.81, 1.0):
                self.assertAlmostEqual(fg.f(n, t), polynomial(t), places=13)
        self.assertAlmostEqual(fg.f(3, 0.4), 0.568)
        self.assertNotAlmostEqual(fg.f(3, 0.4), fg.g(3, (1 - 0.4) / 2))

    def test_both_composition_orders_for_each_pair(self):
        x, z = 0.4, 0.6
        for a, b in ((3, 3), (5, 5), (3, 5)):
            self.assertEqual(
                fg.right_then_left(a, b, x, z),
                (fg.f(b, x**a), fg.f(a, z) ** b),
            )
            self.assertEqual(
                fg.left_then_right(a, b, x, z),
                (fg.f(b, x) ** a, fg.f(a, z**b)),
            )
        self.assertNotEqual(
            fg.right_then_left(3, 5, x, z), fg.left_then_right(3, 5, x, z)
        )

    def test_original_nine_bit_formula_is_inverse_order_expression(self):
        x, z = 0.4, 0.6
        printed = fg.nine_as_printed(x, z)
        self.assertAlmostEqual(printed[0], fg.f(3, x) ** 3, places=14)
        self.assertAlmostEqual(printed[1], fg.f(3, z**3), places=14)
        self.assertAlmostEqual(printed[0], fg.left_then_right(3, 3, x, z)[0], places=14)
        self.assertAlmostEqual(printed[1], fg.left_then_right(3, 3, x, z)[1], places=14)
        self.assertNotEqual(printed, fg.right_then_left(3, 3, x, z))

    def test_threshold_is_strict_interior_and_side_iterations_are_retained(self):
        threshold = fg.axis_threshold(lambda t: t + 2 * (t - 0.5) * t * (1 - t))
        self.assertTrue(threshold["strict_interior"])
        self.assertTrue(threshold["left_converges_to_zero"])
        self.assertTrue(threshold["right_converges_to_one"])
        self.assertAlmostEqual(threshold["minus_start"], threshold["fixed_point"] - 1e-6)
        self.assertAlmostEqual(threshold["plus_start"], threshold["fixed_point"] + 1e-6)

    def test_exact_decimal_brackets(self):
        expected = {"(5,5)_x": 1, "(5,5)_z": -1, "(3,5)_x": -1, "(3,5)_z": 1}
        for key, mid in expected.items():
            self.assertEqual(fg.printed_intervals()[key]["sign_at_printed_half_and_full_unit"],
                             [-1, mid, 1])

    def test_metrics_compare_each_direction_without_using_diagonal_grid(self):
        metrics, rows = fg.calculate()
        self.assertEqual(len(rows), 7)
        self.assertEqual(sum(row["x_pass"] is not None for row in rows), 2)
        self.assertEqual(metrics["maps"]["(3,5)_pf_after_bf"]["paper_x_c"], 0.794438)
        self.assertIsNone(metrics["maps"]["(3,5)_bf_after_pf"]["paper_z_c"])
        self.assertEqual(
            metrics["maps"]["(3,3)_bf_after_pf"]["x_axis"]["fixed_point"],
            metrics["maps"]["nine_original_printed"]["x_axis"]["fixed_point"],
        )


if __name__ == "__main__":
    unittest.main()
