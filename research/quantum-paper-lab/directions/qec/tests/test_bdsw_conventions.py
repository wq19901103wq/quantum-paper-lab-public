import importlib
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
b = importlib.import_module("bdsw_conventions")


class ConventionTests(unittest.TestCase):
    def test_exactly_24_proper_cliffords(self):
        cs = list(b.cliffords())
        self.assertEqual(len(cs), 24)
        self.assertEqual(len(set(cs)), 24)

    def test_common_basis_does_not_repair_relative_conflicts(self):
        m = b.evaluate()
        self.assertTrue(
            m["printed_codeword_relation"]["circuit_columns_are_paper_columns_reversed"]
        )
        self.assertEqual(m["recovery"]["table3_then_table1_success"], 16)
        self.assertEqual(m["recovery"]["eq73_order_success"], 6)
        self.assertEqual(m["failed_shared_conventions"], 24)

    def test_conjugated_columns_and_labels(self):
        rows = b.evaluate()["clifford_results"]
        self.assertEqual(
            sum(r["fixed_phase_max_amplitude_gap"] == 0.25 for r in rows), 16
        )
        self.assertEqual(
            sum(r["fixed_phase_max_amplitude_gap"] == 2**0.5 / 4 for r in rows), 8
        )
        self.assertEqual(len(set(tuple(r["relative_pauli"]) for r in rows)), 6)
        for r in rows:
            self.assertEqual(r["relative_trace_abs"], 0)
            self.assertFalse(r["common_phase_equal"])
            self.assertEqual(
                (r["table3_table1_single_errors"], r["eq73_single_errors"]), (16, 6)
            )

    def test_direct_recovery_rows(self):
        m = b.evaluate()
        self.assertEqual(len(m["recovery"]["rows"]), 16)
        self.assertEqual(sum(r["table1_success"] for r in m["recovery"]["rows"]), 16)


if __name__ == "__main__":
    unittest.main()
