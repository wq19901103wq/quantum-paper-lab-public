import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bdsw_cost


class SplitCostSearchTests(unittest.TestCase):
    def test_three_pair_space_is_exhausted_without_solution(self):
        result = bdsw_cost.exact_split(3)
        self.assertIsNone(result["winner"])
        self.assertEqual(result["covered_spaces"], result["total_spaces"])
        self.assertEqual(result["total_spaces"], 315)

    def test_five_pair_split_cost_result(self):
        all_results = bdsw_cost.evaluate()
        result = all_results['cost_first']
        secondary = all_results['bxor_first']
        self.assertEqual((secondary['cost'],secondary['bxors']), (11,6))
        for candidate in (result, secondary):
            self.assertEqual(candidate['complex_checks']['table1'], 16)
            self.assertEqual(candidate['cost'], sum(2 if gate[0]=='XRx' else 1
                                                     for gate in candidate['winner']['gates']))
        winner = result["winner"]
        self.assertEqual((result["cost"], result["bxors"]), (10, 7))
        self.assertEqual(len(winner["rows"]), 16)
        self.assertTrue(winner["eq74"])
        self.assertTrue(winner["eq75"])
        self.assertEqual(len({r["measurement"] for r in winner["rows"]}), 16)
        self.assertEqual(sum(g[0] == "XRx" for g in winner["gates"]), 0)
        self.assertEqual(sum(2 if g[0] == "XRx" else 1 for g in winner["gates"]), 10)
        # Pair labels are phase then amplitude; measured coordinates are the
        # amplitude bits of discarded pairs. Verify without swapping bit roles.
        by_input = {r["initial"]: r for r in winner["rows"]}
        self.assertEqual(by_input["0100000000"]["measurement"], "1001")
        self.assertEqual(by_input["1000000000"]["measurement"], "0010")
        self.assertEqual(by_input["1100000000"]["required_xor"], "11")


if __name__ == "__main__":
    unittest.main()
