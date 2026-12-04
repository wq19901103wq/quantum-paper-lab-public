"""Check the real pinned planner and the adapter's invalid-input/failure handling."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from run_baseline import run_case, run_suite, validate_case


class BaselineTests(unittest.TestCase):
    def test_real_upstream_suite(self):
        report = run_suite(ROOT / "configs/smoke.json", ROOT / "configs/hipars.cfg", ["sequential", "parallel"])
        self.assertFalse(report["paper_reproduction"])
        self.assertEqual(report["summary"], {"total": 14, "success": 10, "already_filled": 2, "insufficient_atoms": 2,
                                             "planner_failed": 0, "invalid_result": 0})
        for result in report["results"]:
            self.assertTrue(result["atom_count_conserved"])
            if result["status"] == "success":
                self.assertTrue(result["target_filled"])
                self.assertIsNotNone(result["moves"])
            if result["case_id"].startswith("filled"):
                self.assertFalse(result["planner_called"])
                self.assertEqual(result["initial_occupancy"], result["final_occupancy"])
                self.assertEqual(result["move_count"], 0)

    def test_invalid_inputs_rejected_before_native_call(self):
        good = {"id": "input", "occupancy": [[1, 0], [0, 1]], "target": [0, 1, 0, 1]}
        for target in ([-1, 1, 0, 1], [0, 3, 0, 1], [1, 1, 0, 1], [0, 1, 0, 1.0], [False, 1, 0, 1]):
            with self.subTest(target=target), self.assertRaises(ValueError):
                validate_case({**good, "target": target})
        for occupancy in ([], [[0, 2]], [[0.5, 1]], [[1], [0, 1]], [1, 0]):
            with self.subTest(occupancy=occupancy), self.assertRaises(ValueError):
                validate_case({**good, "occupancy": occupancy})
        with self.assertRaises(ValueError):
            validate_case({**good, "occupancy": [[0] * 65 for _ in range(65)]})

    def test_shortage_never_calls_planner(self):
        case = {"id": "short", "occupancy": [[1, 0], [0, 0]], "target": [0, 2, 0, 2]}
        for method in ("sequential", "parallel"):
            result = run_case(case, method, object())
            self.assertEqual(result["status"], "insufficient_atoms")
            self.assertEqual(result["initial_occupancy"], result["final_occupancy"])

    def test_input_unchanged_and_failure_retained(self):
        case = {"id": "failure", "occupancy": [[1, 0], [0, 0]], "target": [1, 2, 1, 2]}
        before = copy.deepcopy(case)
        class Failed:
            def sort_sequentially(self, *args):
                return None
        result = run_case(case, "sequential", Failed())
        self.assertEqual(result["status"], "planner_failed")
        self.assertEqual(case, before)
        self.assertIsNone(result["moves"])
        class Raised:
            def sort_sequentially(self, *args):
                raise RuntimeError("test planner failure")
        result = run_case(case, "sequential", Raised())
        self.assertEqual(result["status"], "planner_failed")
        self.assertIn("RuntimeError", result["error"])
        self.assertEqual(case, before)

    def test_already_filled_never_calls_planner(self):
        case = {"id": "filled", "occupancy": [[1, 0], [0, 0]], "target": [0, 1, 0, 1]}
        for method in ("sequential", "parallel"):
            result = run_case(case, method, object())
            self.assertEqual(result["status"], "already_filled")
            self.assertFalse(result["planner_called"])
            self.assertEqual(result["moves"], [])
            self.assertEqual(result["initial_occupancy"], result["final_occupancy"])

    def test_invalid_output_not_counted_as_success(self):
        case = {"id": "invalid", "occupancy": [[1, 0], [0, 0]], "target": [1, 2, 1, 2]}
        class Invalid:
            def sort_sequentially(self, state, *args):
                state[1, 1] = True  # A fabricated atom must fail conservation.
                return []
        self.assertEqual(run_case(case, "sequential", Invalid())["status"], "invalid_result")


if __name__ == "__main__":
    unittest.main()
