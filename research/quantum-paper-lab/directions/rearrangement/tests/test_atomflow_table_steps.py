import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "atomflow_table_steps.py"
spec = importlib.util.spec_from_file_location("atomflow_table_steps", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TableStepsTests(unittest.TestCase):
    def test_total_to_rearrangement_and_step_transform(self):
        totals = [25.9, 25.1, 25.4, 25.4, 25.4]
        self.assertEqual(list(module.KNOWN), totals)
        self.assertEqual(
            [module.F(str(x)) - 3 for x in totals],
            [
                module.F("22.9"),
                module.F("22.1"),
                module.F("22.4"),
                module.F("22.4"),
                module.F("22.4"),
            ],
        )
        self.assertEqual((module.F("25.9") - 3) / 22, module.F("229/220"))

    def test_fixed_windows_and_half_open_boundary(self):
        self.assertEqual(
            module.window("25.3", "0.1"), (module.F("25.25"), module.F("25.35"))
        )
        self.assertTrue(
            module.window("1.01", "0.01")[0] < module.window("1.01", "0.01")[1]
        )

    def test_rounding_orders_are_distinct_and_run_has_both_sd_definitions(self):
        result = module.run()
        self.assertEqual(
            set(result["routes"]),
            {"divide_unrounded", "round_rearrangement_then_divide"},
        )
        for name, step, expected in [
            ("divide_unrounded", 6432, [41, 15]),
            ("round_rearrangement_then_divide", 8310, [82, 36]),
        ]:
            for mode, n in zip(["population_sd", "sample_sd"], expected):
                out = result["routes"][name][mode]
                self.assertEqual(
                    out["retained_by_stage"],
                    dict(
                        total_mean=8310,
                        rearrangement_mean=8310,
                        step_mean=step,
                        joint_sd=n,
                    ),
                )
                self.assertEqual(out["completion"]["count"], n)
        for modes in result["routes"].values():
            self.assertEqual(set(modes), {"population_sd", "sample_sd"})
            for row in modes.values():
                completion = row["completion"]
                self.assertGreaterEqual(completion["count"], 0)
                self.assertEqual(
                    len(completion["range_ms_by_sorted_position"] or []),
                    5 if completion["count"] else 0,
                )
                stages = row["retained_by_stage"]
                self.assertGreaterEqual(
                    stages["total_mean"], stages["rearrangement_mean"]
                )
                self.assertGreaterEqual(
                    stages["rearrangement_mean"], stages["step_mean"]
                )
                self.assertGreaterEqual(stages["step_mean"], stages["joint_sd"])


if __name__ == "__main__":
    unittest.main()
