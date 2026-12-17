import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shor_twirl


class ShorTwirlTests(unittest.TestCase):
    def test_projective_clifford_group_is_24(self):
        self.assertEqual(len(shor_twirl.cliffords()), 24)

    def test_three_conventions_and_threshold_inputs(self):
        report = shor_twirl.run()
        self.assertEqual(report["clifford_representatives"], 24)
        self.assertEqual(len(report["cases"]), 4)
        by_name = {r["input"]: r for r in report["cases"]}
        self.assertFalse(by_name["asymmetric_bell_twisted_low"]["eligible_g_ge_fc"])
        self.assertTrue(by_name["asymmetric_bell_twisted_high"]["eligible_g_ge_fc"])
        self.assertFalse(by_name["schmidt_real_pure"]["eligible_g_ge_fc"])
        self.assertTrue(by_name["ideal_phi_plus"]["eligible_g_ge_fc"])
        for row in report["cases"]:
            for key in (
                "uUstar_Werner_max_matrix_error",
                "singlet_same_U_roundtrip_max_matrix_error",
                "uustar_f_minus_g",
                "singlet_f_minus_g",
            ):
                self.assertLessEqual(
                    abs(row[key]), shor_twirl.TOL, (row["input"], key, row[key])
                )
            self.assertGreater(row["uu_Werner_max_matrix_error"], 0.3)
            self.assertLess(row["uu_f_minus_g"], -0.3)

    def test_schmidt_overlap_formula(self):
        theta = 0.31
        g = (math.cos(theta) + math.sin(theta)) ** 2 / 2
        self.assertAlmostEqual(g, (1 + math.sin(2 * theta)) / 2, places=14)
        self.assertAlmostEqual(g, shor_twirl.run()["cases"][2]["g"], places=14)


if __name__ == "__main__":
    unittest.main()
