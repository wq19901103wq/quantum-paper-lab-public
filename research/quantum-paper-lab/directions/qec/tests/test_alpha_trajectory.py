"""Offline logic tests; optional Stim integration uses only small fresh samples."""
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import alpha_trajectory as trajectory


class LogicTests(unittest.TestCase):
    def test_per_shot_mismatch_and_shape_guards(self):
        self.assertEqual(trajectory.mismatch_rows([[0, 1], [1, 0]],
                                                   [[1, 0], [1, 0]]), 1)
        with self.assertRaises(ValueError):
            trajectory.mismatch_rows([[0]], [])
        with self.assertRaises(ValueError):
            trajectory.mismatch_rows([[0]], [[0, 1]])

    def test_cli_outputs_and_preserves_existing_files(self):
        import csv
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch
        row = dict(p=0, seed=0, shots=4,
                   same_record_detector_mismatch_shots=0,
                   same_record_label_mismatch_shots=0,
                   parity_label_mismatch_shots=0,
                   inverted_label_mismatch_shots=4,
                   same_seed_sampler_label_mismatch_shots=0)
        with tempfile.TemporaryDirectory() as folder:
            args = ["--outdir", folder, "--p", "0", "--seeds", "0", "--shots", "4"]
            with patch.object(trajectory, "run_point", return_value=row), patch.dict(
                    sys.modules, {"stim": SimpleNamespace(__version__="mock"),
                                  "numpy": SimpleNamespace(__version__="mock")}):
                self.assertEqual(trajectory.main(args), 0)
                output = Path(folder) / "metrics.json"
                original = output.read_text()
                data = json.loads(original)
                self.assertEqual(data["stim_version"], "mock")
                self.assertEqual(data["points"], [row])
                with (Path(folder) / "comparison.csv").open() as stream:
                    self.assertEqual(len(list(csv.DictReader(stream))), 1)
                with self.assertRaises(FileExistsError):
                    trajectory.main(args)
                self.assertEqual(output.read_text(), original)

    def test_invalid_parameters(self):
        for p, seed, shots in [(float("nan"), 0, 1), (.51, 0, 1),
                               (-.1, 0, 1), (0, -1, 1),
                               (0, 2**64-1, 1), (0, 0, 0)]:
            with self.assertRaises(ValueError):
                trajectory.validate(p, seed, shots)
        trajectory.validate(.008, 42, 4096)

    def test_no_terminal_agreement_claims_intermediate_reuse(self):
        row = dict(same_record_detector_mismatch_shots=0,
                   same_record_label_mismatch_shots=0,
                   parity_label_mismatch_shots=0,
                   inverted_label_mismatch_shots=10, shots=10,
                   same_seed_sampler_label_mismatch_shots=0)
        summary = trajectory.summarize([row])
        self.assertTrue(summary["positive_controls_passed"])
        self.assertFalse(summary["intermediate_rounds_tested"])
        self.assertEqual(summary["direct_reuse_of_all_round_training_labels"],
                         "not_established")
        row["same_seed_sampler_label_mismatch_shots"] = 2
        self.assertEqual(trajectory.summarize([row])["terminal_pairing_observation"],
                         "same_seed_terminal_pairing_refuted")
        row["parity_label_mismatch_shots"] = 1
        self.assertEqual(trajectory.summarize([row])["terminal_pairing_observation"],
                         "controls_failed")


@unittest.skipUnless(importlib.util.find_spec("stim") and
                     importlib.util.find_spec("numpy"), "requires stim and numpy")
class StimTests(unittest.TestCase):
    def test_zero_noise_and_noisy_same_record_controls(self):
        for p in [0, .008]:
            row = trajectory.run_point(p, 42, 128)
            self.assertEqual(row["parity_label_mismatch_shots"], 0)
            self.assertEqual(row["same_record_detector_mismatch_shots"], 0)
            self.assertEqual(row["same_record_label_mismatch_shots"], 0)
            self.assertEqual(row["inverted_label_mismatch_shots"], 128)
            self.assertEqual(len(row["logical_record_indices"]), 3)
            if p == 0:
                self.assertEqual(row["logical_positive_count"], 0)
                self.assertEqual(row["different_seed_sampler_label_mismatch_shots"], 0)

    def test_observable_indices_reject_nonterminal_logical_line(self):
        import stim
        with self.assertRaises(ValueError):
            trajectory.observable_indices(stim.Circuit(
                "M 0 1 2\nOBSERVABLE_INCLUDE(0) rec[-1]"))


if __name__ == "__main__":
    unittest.main()
