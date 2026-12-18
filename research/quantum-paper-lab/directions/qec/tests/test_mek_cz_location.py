from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import mek_cz_location as m


class CZLocation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = m.build()

    def test_all_single_edits_and_single_baseline(self):
        self.assertEqual(self.result["distinct_circuits"], 19)
        self.assertEqual(self.result["candidate_count_excluding_printed_baseline"], 18)
        baseline = [r for r in self.result["rows"] if r["is_printed_baseline"]]
        self.assertEqual(len(baseline), 1)
        self.assertEqual(baseline[0]["pair"], [0, 3])

    def test_paper_printed_identity_still_fails(self):
        for key in ("U", "K+", "K-", "code_U", "code_K+", "code_K-"):
            self.assertGreater(
                self.result["printed_comparison"][key]["to_block2"][
                    "phase_aligned_max_abs_residual"
                ],
                m.m.TOL,
            )

    def test_known_revision_does_not_relabel_paper_success(self):
        self.assertEqual(self.result["known_revision_pair"], [0, 2])
        self.assertTrue(
            all(
                self.result["known_revision"]["comparisons"][key]["matches_both"]
                for key in ("U", "K+", "K-", "code_U", "code_K+", "code_K-")
            )
        )
        self.assertIn("not counted", self.result["claim_scope"])

    def test_unique_against_both_and_encoding_restriction(self):
        for key in ("U", "K+", "K-", "code_U", "code_K+", "code_K-"):
            self.assertEqual(
                self.result["passing_pairs_against_both_references"][key], [[4, 0, 2]]
            )

    def test_phase_alignment_is_computed_from_matrices(self):
        r = m.phase_error([[1 + 0j]], [[0 + 1j]])
        self.assertEqual(r["max_abs_residual"], 2**0.5)
        self.assertLessEqual(r["phase_aligned_max_abs_residual"], m.m.TOL)


if __name__ == "__main__":
    unittest.main()
