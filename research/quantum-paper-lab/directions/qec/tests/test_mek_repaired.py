import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mek_repaired import build, to_power_basis, to_weight_basis


class RepairedMEKTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = build()

    def test_basis_transforms_round_trip(self):
        for coeff in (
            [1, -10, 58, -192, 400, -544, 480, -256, 64],
            [0, 0, 9, -56, 160, -256, 240, -128, 32],
        ):
            recovered = to_power_basis(to_weight_basis(coeff))
            for actual, expected in zip(recovered, coeff):
                self.assertAlmostEqual(actual, expected, delta=1e-10)

    def test_full_enumeration_and_paper_polynomials(self):
        self.assertEqual(self.result["enumerated_patterns"], 1024)
        self.assertTrue(self.result["weight_basis_pass"])
        self.assertTrue(self.result["independent_power_basis_pass"])
        self.assertLessEqual(self.result["max_abs_weight_basis_difference"], 1e-10)
        self.assertLessEqual(self.result["max_abs_power_basis_difference"], 1e-10)

    def test_repaired_embedded_curve_matches_fig4_and_not_printed(self):
        checks = self.result["mask_comparisons"]
        self.assertEqual(checks["fig4"]["disagreements"], 0)
        self.assertEqual(checks["printed"]["disagreements"], 1024)
        for row in self.result["comparison_rows"]:
            self.assertLessEqual(abs(row["repaired_minus_fig4"]), 1e-10)

    def test_p_001_matches_section_iii_values(self):
        values = self.result["p_0_01"]
        self.assertAlmostEqual(
            values["accept"]["paper"], 0.9056119460774463, delta=1e-12
        )
        self.assertAlmostEqual(
            values["first"]["paper"], 0.0009337052612719046, delta=1e-12
        )
        self.assertAlmostEqual(
            values["either"]["paper"], 0.00134963275979166, delta=1e-12
        )
        for row in values.values():
            self.assertAlmostEqual(row["repaired"], row["paper"], delta=1e-10)


if __name__ == "__main__":
    unittest.main()
