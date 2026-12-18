import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import graphqec_bb_subsets as bb


class BBSubsetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups, cls.ps = bb.load()

    def test_original_selection_values_and_14_points(self):
        result = bb.evaluate(self.groups, self.ps, set(self.ps))
        self.assertEqual(result["points_per_curve"], [14, 14, 14, 11])
        self.assertAlmostEqual(result["thresholds"]["BPOSD"], 0.007875737259, places=9)
        self.assertAlmostEqual(
            result["thresholds"]["GraphQEC"], 0.007329306618, places=9
        )

    def test_masks_common_and_minimum_three_points(self):
        self.assertIsNone(bb.evaluate(self.groups, self.ps, set(self.ps[:2])))
        result = bb.evaluate(self.groups, self.ps, set(self.ps) - {self.ps[3]})
        self.assertEqual(result["points_per_curve"], [13, 13, 13, 10])

    def test_exhaustive_counts_and_single_deletions(self):
        summaries, reps, singles = bb.scan(self.groups, self.ps)
        self.assertEqual([r["deleted_count"] for r in summaries], list(range(12)))
        self.assertEqual(summaries[0]["available_masks"], 1)
        self.assertEqual(summaries[1]["available_masks"], 14)
        self.assertEqual(len(singles), 14)
        self.assertEqual(
            sum(r["available_masks"] for r in summaries), 8 * (2**11 - 1 - 11 - 55)
        )
        self.assertEqual(sum(r["joint_hits"] for r in summaries), 0)
        self.assertAlmostEqual(min(x["worst"] for x in reps), 0.000004443, places=9)
        self.assertEqual(reps[0]["mask"], "")


if __name__ == "__main__":
    unittest.main()
