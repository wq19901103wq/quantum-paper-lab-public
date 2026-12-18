import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import cat_outer_flag as module
from cat_capacity import conditional_information, two_flags


class OuterFlagTests(unittest.TestCase):
    def test_merging_cannot_raise_information(self):
        inner, outer, f = 2, 2, 0.83
        erased = module.merged_flags(inner, outer, f, False)
        complete = list(two_flags(inner, outer, f))
        self.assertAlmostEqual(sum(m * sum(p) for m, p in erased), 1.0, places=13)
        self.assertAlmostEqual(sum(m * sum(p) for m, p in complete), 1.0, places=13)
        self.assertLessEqual(
            conditional_information(erased), conditional_information(complete) + 1e-13
        )

    def test_one_outer_bit_equals_complete_record(self):
        for sort in (True, False):
            self.assertAlmostEqual(
                module.rate(3, 1, 0.81, sort),
                conditional_information(two_flags(3, 1, 0.81)) / 3,
                places=14,
            )

    def test_sorted_erasure_sums_both_completions(self):
        # two_flags groups sorted inner records by multiplicity. Adjacent
        # pairs differ only in the final bit of their outer syndrome.
        complete = iter(two_flags(3, 3, 0.83))
        pairs = []
        for (m, a), (n, b) in zip(complete, complete):
            self.assertEqual(m, n)
            pairs.append((m, tuple(x + y for x, y in zip(a, b))))
        self.assertAlmostEqual(
            conditional_information(pairs) / 9, module.rate(3, 3, 0.83, True), places=14
        )
        self.assertGreater(
            module.rate(3, 3, 0.83, True), module.rate(3, 3, 0.83, False)
        )

    def test_original_values_and_output_rows(self):
        result = module.calculate()
        self.assertEqual(len(result["comparisons"]), 6)
        self.assertEqual(
            {r["method"] for r in result["comparisons"]},
            {"cat_3x5", "cat_5x3", "cat_5x5"},
        )
        self.assertAlmostEqual(
            result["comparisons"][0]["calculated"], 0.811125707864, places=11
        )
        for row in result["comparisons"]:
            self.assertFalse(row["passed"])
            self.assertTrue(0.75 < row["calculated"] < 1)
            self.assertEqual(row["tolerance"], 5e-6)


if __name__ == "__main__":
    unittest.main()
