import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_alice as alice


class BilateralAncillaTests(unittest.TestCase):
    def test_scope_and_branch_enumeration(self):
        result = alice.evaluate()
        self.assertEqual(result["cases"], 16 * 16)
        self.assertEqual(result["expected_nonzero_branch_failures"], 0)
        self.assertEqual(result["maximum_other_branch_leakage"], 0)

    def test_printed_a_zero_mismatch_is_retained(self):
        result = alice.evaluate()
        self.assertAlmostEqual(
            result["a0000_printed_codeword_max_difference"], 0.25, places=12
        )

    def test_fidelity_after_recovery_and_alternative_labels(self):
        result = alice.evaluate()
        self.assertTrue(result["passed"])
        self.assertLessEqual(result["maximum_fidelity_error"], alice.TOL)
        for a in range(16):
            cases = [r for r in result["rows"] if int(r["ancilla"], 2) == a]
            self.assertEqual(len(cases), 16)
            self.assertEqual(sum(abs(r["Fe_eq73"] - 1) < alice.TOL for r in cases), 6)
            self.assertEqual(
                sum(abs(r["Fe_unknown"] - 1) < alice.TOL for r in cases), 4 if a else 16
            )
            for r in cases:
                self.assertEqual(r["expected_b"], r["nonzero_b"])
                self.assertAlmostEqual(
                    abs(complex(*r["corrected_scalar"])), 1, places=12
                )
                if r["error"] in ("I", "X1"):
                    self.assertEqual(
                        int(r["nonzero_b"], 2), a ^ (1 if r["error"] == "I" else 3)
                    )
        self.assertEqual(result["negative_control_conflicting_b_values"], 16)
        self.assertEqual(result["unknown_recovered"], 5**2 * 3 + 1)
        self.assertAlmostEqual(result["unknown_uniform_mean_Fe"], 76 / 256)

    def test_wrong_index_and_unexpected_leakage_are_detected(self):
        from unittest.mock import patch

        refs = alice.f.references()
        refs[0]["initial"], refs[1]["initial"] = refs[1]["initial"], refs[0]["initial"]
        with patch.object(alice.f, "references", return_value=refs):
            result = alice.evaluate()
        self.assertEqual(result["expected_nonzero_branch_failures"], 32)
        self.assertGreater(result["maximum_other_branch_leakage"], 0.99)
        self.assertFalse(result["passed"])


if __name__ == "__main__":
    unittest.main()
