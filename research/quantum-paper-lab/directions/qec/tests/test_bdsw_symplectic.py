"""Exhaustive symplectic diagnosis checks; keep the original matrix as control."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_symplectic as s


class BDSWSymplecticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result, cls.rows = s.evaluate()

    def test_paper_control_still_discrepant(self):
        self.assertEqual(self.result["control"]["table3_matches"], 14)
        self.assertEqual(self.result["control"]["recovery"],
                         dict(unique_syndromes=14, ambiguous_syndromes=2, recovered=12))
        self.assertEqual(self.result["control"]["agrees_with_circuit"], 512)

    def test_paper_not_symplectic_but_circuit_and_table3_are(self):
        lam = s.symplectic_form()
        paper = [list(map(int, row)) for row in s.b.MATRIX]
        self.assertFalse(s.is_symplectic(paper, lam))
        self.assertEqual(self.result["symplectic_check"]["paper_symplectic"],
                         s.is_symplectic(paper, lam))
        self.assertTrue(s.is_symplectic(s.circuit_matrix(), lam))
        recon, _, _ = s.reconstruct_table3()
        self.assertTrue(s.is_symplectic(recon, lam))

    def test_violating_pairs_all_involve_column_two(self):
        pairs = self.result["symplectic_check"]["violating_column_pairs"]
        self.assertEqual([(p["column_i"], p["column_j"]) for p in pairs],
                         [(2, 4), (2, 5), (2, 6), (2, 7), (2, 8), (2, 10)])
        self.assertTrue(all(p["expected"] == 0 and p["actual"] == 1 for p in pairs))
        self.assertEqual(self.result["symplectic_check"]["violating_columns"], [2, 4, 5, 6, 7, 8, 10])
        self.assertEqual(self.result["symplectic_check"]["paper_mtlm_diagonal"], [0] * 10)

    def test_table3_reconstruction_independent(self):
        recon = self.result["table3_reconstruction"]
        self.assertEqual(recon["offset"], "0000000001")
        self.assertTrue(recon["linear_consistent"])
        self.assertTrue(recon["equals_circuit"])
        self.assertTrue(recon["symplectic"])
        self.assertEqual([(d["row"], d["column"], d["paper"], d["reconstructed"])
                          for d in recon["differs_from_paper"]],
                         [(8, 2, 0, 1), (9, 2, 1, 0)])

    def test_no_symplectic_coordinate_rename_repairs(self):
        rename = self.result["coordinate_rename"]
        self.assertEqual(rename["permutations_tested"], 3840)
        for key in ("within_pair_repairs", "same_side_repairs",
                    "domain_repairs", "codomain_repairs",
                    "two_sided_symplectic", "conjugate_to_table3"):
            self.assertEqual(rename[key], 0, key)

    def test_minimum_edit_distance_cell_flips(self):
        single = self.result["min_edit_repairs"]["single_flip"]
        self.assertEqual(single["symplectic"], [])
        self.assertEqual(single["recoverable"], [[8, 2]])
        self.assertEqual(single["table3"], [])
        double = self.result["min_edit_repairs"]["double_flip"]
        self.assertEqual(double["symplectic_count"], 1)
        self.assertEqual(double["recoverable_count"], 65)
        self.assertEqual(double["table3_count"], 1)
        self.assertEqual(double["only_symplectic_count"], 0)
        self.assertEqual(double["only_recoverable_count"], 64)
        without_82 = [cells for cells in double["only_recoverable"] if [8, 2] not in cells]
        self.assertEqual(without_82, [[[4, 2], [8, 1]]])
        self.assertEqual(double["all_three"], [[[8, 2], [9, 2]]])

    def test_single_flip_repairs_recoverability_only(self):
        single = self.result["full_1024_checks"][1]
        self.assertEqual(single["implementation"], "single_flip_82")
        self.assertEqual(single["unique_outputs"], 1024)
        self.assertEqual(single["agrees_with_circuit"], 512)
        self.assertEqual(self.result["table3_matches_by_implementation"]["single_flip_82"], 14)

    def test_double_flip_restores_everything_and_full_1024(self):
        checks = {c["implementation"]: c for c in self.result["full_1024_checks"]}
        self.assertEqual(checks["double_flip_82_92"]["unique_outputs"], 1024)
        self.assertEqual(checks["double_flip_82_92"]["agrees_with_circuit"], 1024)
        self.assertEqual(checks["table3_reconstruction"]["agrees_with_circuit"], 1024)
        self.assertEqual(checks["paper_control"]["agrees_with_circuit"], 512)
        for impl in ("figure18", "table3_reconstruction", "double_flip_82_92"):
            self.assertEqual(self.result["table3_matches_by_implementation"][impl], 16)

    def test_comparison_rows_cover_five_implementations(self):
        from collections import Counter
        self.assertEqual(len(self.rows), 80)
        self.assertEqual(set(self.rows[0]), {"i", "implementation", "initial",
                                             "expected_final", "actual_final",
                                             "expected_measurement", "actual_measurement",
                                             "final_match", "measurement_match"})
        self.assertEqual(dict(Counter(r["implementation"] for r in self.rows)),
                         {"paper_control": 16, "figure18": 16,
                          "table3_reconstruction": 16, "single_flip_82": 16,
                          "double_flip_82_92": 16})


if __name__ == "__main__":
    unittest.main()
