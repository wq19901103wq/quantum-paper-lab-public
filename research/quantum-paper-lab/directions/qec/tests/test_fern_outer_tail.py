import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fern_outer_tail as ft


class FernOuterTailTests(unittest.TestCase):
    def test_intervals(self):
        self.assertEqual(ft.intervals([1, 2, 4, 7, 8]), [[1, 2], [4, 4], [7, 8]])

    def test_reference_rows_fit_paper_and_are_best_in_range(self):
        result = ft.calculate()
        for row in result["rows"]:
            covered = [
                m for lo, hi in row["screened_intervals"] for m in range(lo, hi + 1)
            ]
            self.assertEqual(
                sorted(covered + row["unexcluded_candidates_1_to_512"]),
                list(range(1, 513)),
            )
        self.assertEqual(len(result["rows"]), 8)
        self.assertTrue(all(row["passed"] for row in result["rows"]))
        self.assertTrue(
            all(row["best_n2_1_to_512"] == row["paper_n2"] for row in result["rows"])
        )
        self.assertTrue(
            all(
                row["unexcluded_candidates_1_to_512"] == [row["paper_n2"]]
                for row in result["rows"]
            )
        )

    def test_tail_is_not_claimed_proven(self):
        self.assertFalse(ft.calculate()["infinite_tail_proven"])


if __name__ == "__main__":
    unittest.main()
