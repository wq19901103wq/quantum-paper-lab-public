import csv
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import peters_selection as p


class SelectionTests(unittest.TestCase):
    def test_first_max_and_full_budget(self):
        name = "affine_11_nominal"
        log = p.read(p.TRAIN / "metrics.json")["seeds"][name]
        log.update(validation_mean_rewards=[0, 1, 1] + [0]*7,
                   selected_step=200000, mean_validation_reward=1)
        self.assertEqual(p.selection(log, name, "affine"), 200000)
        with self.assertRaises(ValueError):
            p.selection(dict(log, selected_step=300000), name, "affine")
        with self.assertRaises(ValueError):
            p.selection(dict(log, training_steps=1000000), name, "affine")

    def test_pool_by_survivors(self):
        means = np.array([[1., 2.], [5., 10.]])
        np.testing.assert_array_equal(p.pool(np.array([3, 1]), means), [2., 4.])

    def test_spacing(self):
        self.assertTrue(p.compare(1., 1. + np.spacing(1.), 0.)["passed"])
        self.assertFalse(p.compare(1., 1. + 2*np.spacing(1.), 0.)["passed"])

    def test_reject_other_figure_versions(self):
        with self.assertRaisesRegex(ValueError, "unexpected Fig4 PDF"):
            p.pdf_curves(p.FROZEN / "AuthorFig4.json")


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = p.rebuild()

    def test_original_protocol(self):
        old = p.read(p.TRAIN / "metrics.json")
        self.assertEqual(len(self.result["selection"]), 30)
        self.assertEqual(len(self.result["bars"]), 6)
        for key, group in self.result["bars"].items():
            for metric in ("energy", "retention"):
                self.assertTrue(group[metric]["passed"])
                for field in ("author", "trained", "delta", "tolerance"):
                    self.assertAlmostEqual(group[metric][field], old["bars"][key][metric][field], 9)
        for family in p.FAMILIES:
            curve = self.result["hot_curves"][family]
            self.assertEqual(len(curve["points"]), 100)
            expected = [0., .0273, 1.2285] if family == "affine" else []
            self.assertEqual(curve["outside_band_times_ms"], expected)
            for field in ("author", "trained", "delta", "tolerance", "author_sem", "trained_sem"):
                np.testing.assert_allclose([x[field] for x in curve["points"]],
                                           old["hot_curves"][family][field], rtol=0, atol=1e-9)
        self.assertTrue(self.result["winner_passed"])
        self.assertEqual([r["family"] for r in self.result["ranking"]],
                         ["mlp_large", "mlp", "particle", "differentiator", "affine", "kalman"])
        self.assertFalse(self.result["passed"])

    def test_output(self):
        output = MagicMock()
        stream = io.StringIO()
        output.with_name.return_value.open.return_value.__enter__.return_value = stream
        p.write(self.result, output)
        output.with_name.assert_called_once_with("comparison.csv")
        self.assertEqual(json.loads(output.write_text.call_args.args[0]), self.result)
        self.assertNotIn("\r", stream.getvalue())
        rows = list(csv.DictReader(stream.getvalue().splitlines()))
        self.assertEqual(len(rows), 318)
        self.assertEqual(sum(row["passed"] == "False" for row in rows), 3)

    def test_selected_rollouts(self):
        folder = p.ROOT / "peters-selection-20261219"
        with (folder / "selection.csv").open() as f:
            selected = list(csv.DictReader(f))
        logs = p.read(p.TRAIN / "metrics.json")["seeds"]
        self.assertEqual(sorted(row["policy"] for row in selected), sorted(logs))
        for row in selected:
            log = logs[row["policy"]]
            self.assertEqual(int(row["step"]), log["selected_step"])
            self.assertEqual(float(row["best_mean"]), max(log["validation_mean_rewards"]))
            self.assertEqual(float(row["replay_mean"]), float(row["best_mean"]))
            self.assertEqual(int(row["validation_episodes"]), 100)
            self.assertEqual(int(row["tests"]), 1000)
            self.assertEqual(int(row["retained"]), log["survived"])
            with np.load(p.TRAIN / "evaluations" / (row["policy"] + ".npz")) as arrays:
                self.assertEqual(int(row["identical_fields"]), len(arrays.files))

    def test_high_temperature_actions(self):
        with (p.ROOT / "peters-selection-20261219/actions.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["policy"] for r in rows], [f"affine_{i}_{p.HOT}" for i in p.SEEDS])
        for row in rows:
            self.assertEqual(int(row["retained"]), self.result["selection"][row["policy"]]["trained"])
            self.assertEqual(int(row["matched_export_calls"]), int(row["calls"]))
            self.assertEqual(int(row["tests"]), 1000)
            self.assertEqual(int(row["calls"]) - int(row["active"]), 7*1000)
            self.assertEqual(int(row["first_decisions"]), 1000)
            self.assertTrue(0 < int(row["changed_first_depth"]) <= 1000)
            self.assertTrue(0 < float(row["sum_abs_first_depth"])/1000 <= float(row["max_abs_first_depth"]) <= .999)
