import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_css_branches as f


class BranchTests(unittest.TestCase):
    def test_code_and_syndrome_recovery(self):
        self.assertEqual(len(f.WORDS), 8)
        for e in range(128):
            s = f.syndrome(e)
            self.assertEqual(f.syndrome(f.recover(s)), s)

    def test_every_physical_branch_and_trace_preservation(self):
        for angle in (0.0, f.PAPER_ANGLE, f.PAPER_ANGLE + 1e-7):
            d = f.eval_at(angle)
            self.assertEqual(len(d["branches"]), 8)
            self.assertLess(d["branch_probability_sum_max_error"], 2e-12)
            self.assertLess(d["branch_sum_trace_preservation_error"], 2e-12)

    def test_all_recovery_terms(self):
        data = f.evaluate()
        for point in data["points"]:
            self.assertEqual(len({(x["x"], x["z"]) for x in point["terms"]}), 64)
            for key in ("term_max_error", "forbidden_max_error", "sum_max_error"):
                self.assertLess(point[key], f.TOL)
        self.assertLess(data["points"][-2]["distance_after_120"], f.TOL)
        self.assertGreater(data["points"][-1]["distance_after_120"], 0.9)

    def test_syndrome_probabilities_are_input_independent(self):
        for branch in f.branch_data(f.PAPER_ANGLE):
            self.assertLess(branch["probability_input_spread"], 2e-12)


if __name__ == "__main__":
    unittest.main()
