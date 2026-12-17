"""Independent regressions for printed MEK b3 exhaustive comparison."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from mek_postselection import run_block
from mek_printed import PAPER, TOL, build, enumerate_weights


class PrintedMEKTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = build()

    def test_all_1024_patterns_and_fixed_outputs(self):
        self.assertEqual(self.result["enumerated_patterns"], 1024)
        self.assertEqual(len(self.result["fixed_p_points"]), 16)

    def test_fig4_recovers_section_iii_coefficients(self):
        fig4, _ = enumerate_weights("fig4")
        for metric, paper in PAPER.items():
            for actual, expected in zip((r[metric] for r in fig4), paper):
                self.assertAlmostEqual(actual, expected, delta=TOL)

    def test_printed_circuit_breaks_quadratic_suppression_at_weight_one(self):
        faults = self.result["single_fault_masks_breaking_quadratic_suppression"]
        self.assertEqual(faults, {
            "first": [1, 16, 32, 64, 128],
            "second": [2, 4, 8, 16, 32, 64, 128, 256, 512],
            "either": [1, 2, 4, 8, 16, 32, 64, 128, 256, 512],
        })

    def test_printed_output_errors_remain_symmetric(self):
        counts = [run_block("b3", 1<<bit)[0] for bit in range(10)]
        for key, expected in (("first", [0]*5+[2]*5), ("second", [0]+[1]*8+[2])):
            self.assertEqual(sorted(round(8*r[key]) for r in counts), expected)
            self.assertAlmostEqual(sum(r[key] for r in counts), 1.25, delta=TOL)
        self.assertLessEqual(
            self.result["output_symmetry_max_coefficient_difference"], TOL
        )

    def test_comparison_includes_all_weighted_metrics_and_differences(self):
        rows = self.result["comparison_rows"]
        self.assertEqual(len(rows), 44)
        self.assertTrue(all("difference" in r and "printed_minus_fig4" in r for r in rows))


if __name__ == "__main__":
    unittest.main()
