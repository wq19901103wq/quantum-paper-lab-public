from pathlib import Path
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import smith_transitions as transitions


class SmithTransitionTests(unittest.TestCase):
    def test_both_directions_are_independently_dense_checked(self):
        for ratio in transitions.RATIOS:
            result = transitions.analyze(ratio)
            self.assertTrue(result["dense_grid_confirms_switch_sequence"])
            self.assertTrue(result["monotone_non_decreasing"])
            if ratio == "qz_over_qx_9":
                self.assertEqual(result["switch_count"], 0)
                self.assertEqual(result["dense_winner_sequence"], [1])
            else:
                self.assertEqual(result["dense_winner_sequence"], list(range(1, 34)))
                self.assertEqual(result["switch_count"], 32)
            for item in result["switches"]:
                self.assertTrue(item["left_order_flips"])
                self.assertGreater(item["rate"], 0)
                self.assertEqual(item["tied_m"], [item["from_m"], item["to_m"]])
                self.assertLessEqual(item["rate_difference"], 1e-10)


if __name__ == "__main__":
    unittest.main()
