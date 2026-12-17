import unittest

from scripts.duan_complex_clicks import build, one_case, roots


class ComplexClicksTests(unittest.TestCase):
    def test_root_solver_and_reconstruction(self):
        found, residual = roots([1 + 0j, 0j, 1 + 0j])
        self.assertLess(residual, 1e-10)
        self.assertLess(max(abs(z * z + 1) for z in found), 1e-10)

    def test_all_groups_and_phase_convention(self):
        result = build()
        self.assertTrue(result["all_checks_passed"], result)
        self.assertEqual([row["n"] for row in result["rows"]], list(range(2, 11)))
        for row in result["rows"]:
            self.assertEqual(row["enumerated_records"], 2 ** row["n"])
            self.assertAlmostEqual(row["phase_corrected_fidelity"], 1.0, places=10)
            self.assertAlmostEqual(row["physical_probability_total"], 1.0, places=10)
            self.assertGreater(row["conditional_preparation_probability"], 0.0)
            n = row["n"]
            self.assertAlmostEqual(row["real_ghz_probability"], 2 ** (1 - n) / (n + 1))
            self.assertAlmostEqual(
                row["unrotated_dicke_baseline_probability"], 1 / (n + 1)
            )
            self.assertAlmostEqual(
                row["conditional_preparation_probability"],
                row["physical_all_h_probability"],
            )
            self.assertEqual(row["phase_corrected_success_count"], 1)
            self.assertAlmostEqual(
                row["phase_corrected_success_probability"],
                row["conditional_preparation_probability"],
            )
            self.assertAlmostEqual(row["physical_delta_vs_archive"], 0, places=10)
            self.assertAlmostEqual(row["corrected_delta_vs_archive"], 0, places=10)

    def test_n2_known_phase_error_is_preserved(self):
        row = one_case(2)
        self.assertAlmostEqual(row["physical_fidelity"], 0.31508154242396774, places=9)
        self.assertAlmostEqual(row["phase_corrected_fidelity"], 1.0, places=10)


if __name__ == "__main__":
    unittest.main()
