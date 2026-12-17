import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_steane_distance as f


class SteaneDistanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = f.calculate()
        cls.rows = cls.result["rows"]

    def test_recovery_clears_every_syndrome(self):
        for x in range(128):
            self.assertEqual(f.syndrome(x ^ f.dec_mask(x)), 0)
        for bit in range(7):
            self.assertEqual(f.dec_mask(1 << bit), 1 << bit)

    def test_exact_weight_totals(self):
        self.assertEqual(
            [r["total_errors"] for r in self.rows], [1, 147, 10584, 497448, 17161956]
        )
        self.assertTrue(
            all(r["total_errors"] == r["independent_count"] for r in self.rows)
        )

    def test_weight_four_layer_failures_and_first_case(self):
        r = self.rows[4]
        self.assertEqual(r["fixed_decoder_failures"], 287091)
        self.assertEqual(r["logical_failures"], {"X": 138915, "Y": 9261, "Z": 138915})
        self.assertEqual(
            r["first_failure"]["pauli"],
            "IIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIIXXIIIIIXX",
        )
        self.assertEqual(r["first_failure"]["final_logical"], "X")
        self.assertTrue(all(x["fixed_decoder_failures"] == 0 for x in self.rows[:4]))

    def test_independent_distance_proof_and_joint_conflicts(self):
        proof = self.result["independent_distance_check"]
        self.assertEqual(
            (
                proof["inner_distance"],
                proof["outer_distance"],
                proof["concatenated_distance"],
            ),
            (3, 3, 9),
        )
        self.assertTrue(proof["therefore_no_joint_conflicts_through_weight_4"])
        self.assertTrue(all(r["joint_syndrome_conflicts"] == 0 for r in self.rows))

    def test_protocol_scope(self):
        self.assertEqual(
            self.result["local_code"],
            "[[7,1,3]] Steane CSS code, two levels [[49,1,9]]",
        )
        self.assertIsNone(self.result["paper_reported_counts"])


if __name__ == "__main__":
    unittest.main()
