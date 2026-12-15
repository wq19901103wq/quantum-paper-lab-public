"""Small offline tests for the independently implemented archived RLIonS replay.

Source/conditions: arXiv:2605.22463v1; author archive at
61cc190395ff237ec31de9d72a8d596ee711270a; supplied ae/wstate examples.
No upstream implementation, external packages, network or training required.
"""
import copy
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "rlions_mqt.py"
SPEC = importlib.util.spec_from_file_location("rlions_mqt", SCRIPT)
mqt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mqt)


def example():
    return {"name": "ae_indep_opt3_3", "ions": 3, "ops": 3,
            "circuit": [[0, 1], [0, 1], [2, 1], [2, 1],
                        [0, 2], [0, 2], [0, 2], [2, 0]],
            "stacks": [[], [], [2, 1, 0], []],
            "actions": [8, 8, 9, 10, 8, 2, 11, 5],
            "duration": 8, "heuristic": 10, "sat": 8,
            "rl_s": 1.017, "heuristic_s": .002, "sat_s": .61}


class ReplayTests(unittest.TestCase):
    def test_real_ae(self):
        result, traces = mqt.replay(example())
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["first_completion_step"], 8)
        self.assertEqual(result["executed_ops"], 3)
        self.assertEqual(len(traces), 8)
        self.assertEqual(sum(t["gate"] is not None for t in traces), 3)

    def test_real_wstate(self):
        case = example()
        case.update(name="wstate_indep_opt3_4", ions=4, ops=6,
                    stacks=[[], [], [0, 1, 3, 2], []],
                    circuit=[[3, 2], [2, 1], [1, 0], [2, 3], [1, 2], [0, 1], [0, 1]],
                    actions=[8, 8, 10, 8, 11, 5, 10, 9, 8, 8, 10, 2, 11, 5],
                    duration=14, heuristic=18)
        result, _ = mqt.replay(case)
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["first_completion_step"], 14)

    def test_bilateral_preprocessing(self):
        self.assertEqual(mqt.preprocess([[0, 1], [1, 2], [0, 1], [1, 0]]),
                         [(0, 1), (1, 2), (0, 1)])

    def test_noncontiguous_labels(self):
        case = example()
        labels = {0: 4, 1: 11, 2: 19}
        case["circuit"] = [[labels[a], labels[b]] for a, b in case["circuit"]]
        case["stacks"] = [[labels[a] for a in s] for s in case["stacks"]]
        self.assertEqual(mqt.replay(case)[0]["errors"], [])

    def test_duration_is_not_result(self):
        case = example()
        case["duration"] = 99
        result, _ = mqt.replay(case)
        self.assertEqual(result["first_completion_step"], 8)
        self.assertEqual(result["duration_difference"], -91)
        self.assertTrue(result["errors"])

    def test_invalid_actions_and_incomplete(self):
        for actions in ([12], [-1], [True], [0], [8, 8, 8], [8]):
            with self.subTest(actions=actions):
                case = example()
                case["actions"] = actions
                result, _ = mqt.replay(case)
                self.assertTrue(result["errors"])
                self.assertIsNone(result["first_completion_step"])

    def test_bad_labels_and_counts(self):
        for change in ({"ions": 4}, {"stacks": [[], [], [2, 1, 1], []]},
                       {"circuit": [[0, 7]]}, {"stacks": [[], [], [2, 1], [0]]},
                       {"ops": 4}):
            with self.subTest(change=change):
                case = example()
                case.update(change)
                self.assertTrue(mqt.replay(case)[0]["errors"])

    def test_trailing_actions_retained_and_reported(self):
        case = example()
        case["actions"].append(6)
        result, traces = mqt.replay(case)
        self.assertEqual(result["first_completion_step"], 8)
        self.assertEqual(len(traces), 9)
        self.assertIn("actions continue after first completion", result["errors"])


class SelectionTests(unittest.TestCase):
    def test_filter_before_maximum_and_first_tie(self):
        small = example()
        large = dict(small, name="ae_indep_opt3_5", ions=5, sat=None)
        tie = dict(large, heuristic=999)
        two = dict(small, name="other_indep_opt3_2", ions=2)
        self.assertEqual(mqt.select_families([small, large, tie, two]), [large])
        self.assertEqual(mqt.select_supplement([two, small]), [small])
        self.assertEqual(mqt.select_families([small, large, tie, two], True), [small])

    def test_supplement_sat_rank_and_stable_ties(self):
        case = example()
        missing = dict(case, sat=None)
        worse = dict(case, sat=9)
        tie = dict(case, heuristic=999)
        self.assertEqual(mqt.select_supplement([missing, worse, case, tie]), [case])
        self.assertEqual(mqt.standard_name(case), "ae_3")

    def test_missing_sets_and_nulls(self):
        rows, summary = mqt.compare("supplement", {"x": [None, 8, 10]},
                                    {"x": [None, 8, 10], "y": [2, 2, 2]},
                                    ["SAT", "RL", "H"])
        self.assertEqual(summary["missing_local"], ["y"])
        self.assertFalse(summary["equal"])
        self.assertTrue(rows[0]["equal"])
        _, summary = mqt.compare("main", {"x": [8, 10]}, {"x": [9, 10]}, ["RL", "H"])
        self.assertEqual(summary["unequal_values"], 1)

    def test_full_archive_and_discrepancy(self):
        with gzip.open(SCRIPT.parents[1] / "references/rlions-mqt.json.gz", "rt") as f:
            data = json.load(f)
        metrics, comparisons, traces = mqt.analyze(data)
        self.assertEqual(metrics["case_count"], 422)
        self.assertEqual(metrics["input_checks"]["retained_ops"], 39007)
        self.assertEqual(metrics["input_checks"]["sat_sequences"], 178)
        self.assertEqual(metrics["input_checks"]["figure3_matched_n"], 27)
        self.assertTrue(metrics["all_replays_valid"])
        self.assertEqual(len(comparisons), 1239)
        self.assertTrue(all(r["equal"] for r in comparisons))
        self.assertEqual(traces, [])
        self.assertEqual(metrics["figure3"]["points"], 174)
        self.assertTrue(metrics["figure3"]["passed"])
        self.assertEqual([k for k, v in metrics["aggregate_checks"].items() if not v],
                         ["figure_heuristic_reduction_percent"])
        self.assertFalse(metrics["passes"])

    def test_analyze_and_cli(self):
        case = example()
        data = {"cases": [case], "main": {"ae_3": [8, 10]},
                "supplement": {"ae_3": [8, 8, 10]}}
        before = copy.deepcopy(data)
        metrics, comparisons, traces = mqt.analyze(data)
        self.assertEqual(data, before)
        self.assertTrue(metrics["all_replays_valid"])
        self.assertTrue(metrics["tables"]["main"]["equal"])
        self.assertAlmostEqual(metrics["aggregates"]["main_reduction_percent"], 20)
        self.assertEqual(metrics["figure_selected"][0]["archive_name"], case["name"])
        self.assertFalse(metrics["passes"])  # Tiny fixture does not match paper averages.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "input.json.gz"
            with gzip.open(source, "wt", encoding="utf-8") as stream:
                json.dump(data, stream)
            output = root / "output"
            command = [sys.executable, str(SCRIPT), "--input", str(source),
                       "--output", str(output), "--traces"]
            run = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads((output / "metrics.json").read_text()), metrics)
            self.assertEqual(len((output / "comparison.csv").read_text().splitlines()), 6)
            self.assertEqual(len((output / "traces.csv").read_text().splitlines()), 9)
            self.assertNotIn(str(root), (output / "metrics.json").read_text())


if __name__ == "__main__":
    unittest.main()
