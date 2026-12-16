import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import astra_atomflow_review as review


class AtomFlowReview(unittest.TestCase):
    def setUp(self):
        self.cost = review.costs(22, 16)

    def test_table_windows(self):
        t = review.timing()
        self.assertEqual((t["first_budget"], t["tail"]), (100000, 2130000))
        self.assertEqual(t["first_budget"] + t["tail"], t["rearrangement"])
        self.assertAlmostEqual(t["mean_tail_interval"] * 21, t["tail"])

    def test_serial_reads_once(self):
        self.assertEqual(self.cost["target_serial_only"], (25600, 76800))
        for key in ("target_serial_only", "divmod", "score_after_sort"):
            self.assertEqual(self.cost[key], review.costs(26, 32)[key])

    def test_division(self):
        self.assertEqual(self.cost["divmod"], (256, 16384))
        self.assertEqual(self.cost["target_plus_divmod"][1], 93184)

    def test_first_budget(self):
        low, high = self.cost["capacity_before_first_if_one_pass"]
        self.assertLess(low, review.timing()["first_budget"])
        self.assertGreater(high, review.timing()["first_budget"])

    def test_grid_and_zone(self):
        revised = review.costs(26, 32)
        self.assertEqual(revised["resize_clear"], (768, 131072))
        self.assertEqual(revised["active_per_move"], (13312, 26624))
        self.assertEqual(revised["nested_per_move"][0], 48*13312)

    def test_wire(self):
        self.assertEqual(self.cost["wire_ready"], (110, 110))
        self.assertEqual(review.costs(26, 16)["wire_ready"], (130, 130))
        self.assertEqual(self.cost["move_ddr_writeback"], (0, 0))

    def test_sorter_scenarios(self):
        self.assertEqual(self.cost["nested_per_move"], (180224, 360448))
        self.assertEqual(self.cost["capacity_per_move"], (1441792, 2883584))
        self.assertEqual(self.cost["nested_serial32"][0], 5767168)

    def test_tail_intervals(self):
        self.assertEqual(self.cost["consumer_tail_wait"], (0, 4200000))
        self.assertEqual(review.costs(26, 16)["consumer_tail_wait"], (0, 5000000))

    def test_prior_scope(self):
        data = review.review()
        self.assertEqual(data["gap_above_prior_upper"], 2177593)
        self.assertEqual([c["scenario_cycles"]["prior_loop_model"][1]
                          for c in data["cases"].values()], [52407, 52811, 56651])

    def test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            review.main(out)
            run = json.loads((out/"run.json").read_text())
            self.assertEqual((run["status"], run["exit_code"]), ("passed", 0))
            for name in ("metrics.json", "comparison.csv"):
                self.assertEqual(run["sha256"][str(review.RESULT/name)], review.digest(out/name))
            cases = json.loads((out/"metrics.json").read_text())["cases"]
            with (out/"comparison.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 3*(len(self.cost)+1))
            for row in rows:
                low, high = cases[row["case"]]["scenario_cycles"][row["mechanism"]]
                self.assertLessEqual(low, high)
                self.assertEqual([low, high], [int(row["low_cycles"]), int(row["high_cycles"])])
                self.assertEqual(int(row["can_reach_million"]), int(high >= 1000000))


if __name__ == "__main__":
    unittest.main()
