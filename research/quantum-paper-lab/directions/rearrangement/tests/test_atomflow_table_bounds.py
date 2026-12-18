import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "atomflow_table_bounds.py"
spec = importlib.util.spec_from_file_location("atomflow_table_bounds", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TableBoundsTests(unittest.TestCase):
    def test_fixed_five_summary_and_exact_center_bound(self):
        result = module.run()
        self.assertAlmostEqual(result["public_five_mean_ms"], 25.44)
        exact = result["exact_center_continuous_minimum"]
        self.assertAlmostEqual(
            exact["population"]["minimum_sd_ms"], (0.528 / 10) ** 0.5
        )
        self.assertAlmostEqual(exact["sample"]["minimum_sd_ms"], (0.528 / 9) ** 0.5)
        self.assertFalse(exact["population"]["paper_center_feasible"])

    def test_enumeration_is_nonempty_and_all_candidates_meet_windows(self):
        result = module.run()["grid_0_1ms_strict_non_decreasing_completions"]
        self.assertEqual(result["population"]["count"], 82)
        self.assertEqual(result["sample"]["count"], 36)
        for kind in result:
            for row in module.enumerate_grid()[kind]:
                values = [x / 10 for x in row]
                self.assertEqual(values, sorted(values))
                mean, sd = module.summarize(
                    module.KNOWN + tuple(values), sample=kind == "sample"
                )
                self.assertGreaterEqual(mean, 25.25)
                self.assertLess(mean, 25.35)
                self.assertGreaterEqual(sd, 0.15)
                self.assertLess(sd, 0.25)

    def test_continuous_minimum_witness(self):
        u, ss = module.continuous_bounds(25.3)
        self.assertAlmostEqual(u, 25.16)
        self.assertAlmostEqual(ss, 0.528)


if __name__ == "__main__":
    unittest.main()
