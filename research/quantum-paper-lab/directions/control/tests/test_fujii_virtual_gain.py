import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fujii_virtual_gain as gain


class VirtualGainTests(unittest.TestCase):
    def test_archive_has_96_groups_and_preserves_missing_markers(self):
        points, groups = gain.build()
        self.assertEqual(len(groups), 96)
        self.assertEqual(sum(g["status"] == "complete" for g in groups), 75)
        self.assertEqual(sum(g["status"] == "partial" for g in groups), 21)
        self.assertIsNone(points["PC", 1, 1, 3]["paper"])
        self.assertIsNotNone(points["PC", 1, 1, 3]["local"])

    def test_gain_and_adjacent_are_fixed_tau_size(self):
        points, groups = gain.build()
        g = next(x for x in groups if (x["task"], x["tau"], x["n"]) == ("STM", 1, 2))
        self.assertAlmostEqual(
            g["local_gain"],
            points["STM", 1, 50, 2]["local"] - points["STM", 1, 1, 2]["local"],
        )
        self.assertEqual(
            [(x["from_v"], x["to_v"]) for x in g["adjacent"]],
            [(1, 2), (2, 5), (5, 10), (10, 25), (25, 50)],
        )
        self.assertTrue(g["paper_max_v"])
        self.assertTrue(g["local_max_v"])

    def test_pair_mask_and_ties(self):
        points, groups = gain.build()
        self.assertEqual(sum(x["paper"] is None for x in points.values()), 28)
        pc = gain.paired_summary(groups, "PC")
        self.assertEqual(pc["matched_adjacent_pairs"], 211)
        self.assertEqual(pc["local"]["adjacent_directions"], {"up": 181, "down": 30})
        self.assertEqual(pc["paper"]["tied_maxima"], 1)
        self.assertEqual(pc["same_maximum_set"], 15)
        self.assertAlmostEqual(pc["mean_gain_difference"], -0.48293114)
        stm = gain.paired_summary(groups, "STM")
        self.assertEqual(stm["matched_adjacent_pairs"], 240)
        self.assertEqual(stm["paper"]["tied_maxima"], 4)
        self.assertAlmostEqual(stm["mean_gain_difference"], 1.16422843)

    def test_interval_direction_requires_strict_sign(self):
        self.assertEqual(gain.interval_direction(0.01, 0.5), "up")
        self.assertEqual(gain.interval_direction(-0.5, -0.01), "down")
        self.assertEqual(gain.interval_direction(-0.1, 0.1), "uncertain")
        self.assertEqual(gain.interval_direction(0, 0.1), "uncertain")


if __name__ == "__main__":
    unittest.main()
