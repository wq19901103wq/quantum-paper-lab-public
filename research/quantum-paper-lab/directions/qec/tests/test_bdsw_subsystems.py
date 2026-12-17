import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_subsystems as s


class SubsystemTests(unittest.TestCase):
    def test_partial_trace_keeps_requested_bit(self):
        v = [0j] * 32
        v[16] = 1
        self.assertEqual(s.reduced(v, v, (0,)), [[0, 0], [0, 1]])
        self.assertEqual(s.reduced(v, v, (4,)), [[1, 0], [0, 0]])

    def test_every_one_and_two_qubit_subset_is_indistinguishable(self):
        metrics, rows = s.analyze()
        self.assertEqual(len(rows), 62)
        for result in metrics["subsystem_results"].values():
            self.assertTrue(result["all_subsets_up_to_two_indistinguishable"])
            self.assertEqual(result["minimum_distinguishable_size"], 3)
            counts = [
                sum(
                    len(row["subset"]) == k and row["distinguishable"]
                    for row in result["subsets"]
                )
                for k in range(1, 6)
            ]
            self.assertEqual(counts, [0, 0, 10, 5, 1])
            self.assertEqual(result["first_witness_by_size"]["3"]["subset"], [1, 2, 3])

    def test_only_coherence_distinguishes(self):
        x, y = [0j] * 32, [0j] * 32
        x[0] = x[31] = y[0] = 2**-0.5
        y[31] = -x[31]
        self.assertEqual(s.reduced(x, x, (1,)), s.reduced(y, y, (1,)))
        self.assertAlmostEqual(s.maxabs(s.reduced(x, y, (1,))), 0.5)

    def test_printed_label_violation_and_preserved_column_gap(self):
        metrics, _ = s.analyze()
        self.assertAlmostEqual(
            metrics["printed_vs_figure18_max_amplitude_difference"], 0.25
        )
        self.assertFalse(metrics["printed_column_match"])
        for check in metrics["single_error_conditions"].values():
            self.assertEqual(check, dict(ordered_pairs=256, eq89_max="0", eq90_max="0"))


if __name__ == "__main__":
    unittest.main()
