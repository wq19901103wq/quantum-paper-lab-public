"""Pure-standard-library tests for yan_mlp_ptq.py (no torch/numpy needed).

The numerical post-processing helpers are tested on small matrices; blocked
artifact generation is tested in a temporary directory so no workspace file is
modified by the tests.
"""
from pathlib import Path
import contextlib
import csv
import io
import json
import sys
import tempfile
import types
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yan_mlp_ptq as m


class QuantizationTests(unittest.TestCase):
    def test_per_output_channel_symmetric_quantization(self):
        # Each row has its own scale: row 0 peak=70 -> scale=10; row 1 peak=.7 -> scale=.1.
        rows = [[70.0, 10.0], [0.7, 0.1]]
        got = m.symmetric_quantize_rows(rows, 4)
        expected = [[70.0, 10.0], [0.7, 0.1]]
        for got_row, want_row in zip(got, expected):
            for got_value, want_value in zip(got_row, want_row):
                self.assertAlmostEqual(got_value, want_value, places=12)

    def test_quantization_is_reversible_on_grid_and_bounded(self):
        rows = [[1.0, -0.9, 0.1], [3.0, 0.0, -1.5], [0.0, 0.0, 0.0]]
        qmax = 7  # W4 symmetric range [-7, 7]
        got = m.symmetric_quantize_rows(rows, 4)
        for original_row, quantized_row in zip(rows, got):
            peak = max(abs(v) for v in original_row)
            scale = max(peak, 1e-12) / qmax
            for original, value in zip(original_row, quantized_row):
                self.assertLessEqual(abs(value), peak + 1e-12)
                self.assertLessEqual(abs(value - original), scale / 2 + 1e-12)
                self.assertAlmostEqual(value / scale, round(value / scale), places=9)

    def test_zero_row_stays_zero_and_invalid_bits_rejected(self):
        got = m.symmetric_quantize_rows([[0.0, 0.0], [1.0, -1.0]], 8)
        self.assertEqual(got[0], [0.0, 0.0])
        with self.assertRaises(ValueError):
            m.symmetric_quantize_rows([[1.0]], 1)


class PruningTests(unittest.TestCase):
    def test_global_magnitude_pruning_protects_output_layer(self):
        rows = [
            [1.0, -2.0, 0.5, 0.1],
            [0.05, 3.0, -0.02, 0.0],
            [9.0, 8.0, 7.0, 6.0],  # output layer, must stay intact
        ]
        pruned, removed, pooled = m.global_magnitude_prune_rows(rows, 0.5)
        self.assertEqual((removed, pooled), (4, 8))
        expected_hidden = [
            [1.0, -2.0, 0.5, 0.0],
            [0.0, 3.0, 0.0, 0.0],
        ]
        for got_row, want_row in zip(pruned[:2], expected_hidden):
            for got, want in zip(got_row, want_row):
                self.assertAlmostEqual(got, want, places=12)
        self.assertEqual(pruned[2], rows[2])

    def test_pruning_without_protection_and_edge_cases(self):
        rows = [[1.0, 2.0], [3.0, 4.0]]
        pruned, removed, pooled = m.global_magnitude_prune_rows(
            rows, 0.5, protect_last=False
        )
        self.assertEqual((removed, pooled), (2, 4))
        self.assertEqual(pruned, [[0.0, 0.0], [3.0, 4.0]])
        untouched, removed_zero, _ = m.global_magnitude_prune_rows(rows, 0.0)
        self.assertEqual(untouched, rows)
        self.assertEqual(removed_zero, 0)
        with self.assertRaises(ValueError):
            m.global_magnitude_prune_rows(rows, 1.0)
        with self.assertRaises(ValueError):
            m.global_magnitude_prune_rows(rows, -0.1)


class MetricsTests(unittest.TestCase):
    def test_wilson_matches_archived_d3_seed17_interval(self):
        low, high = m.wilson(892, 50000)
        self.assertAlmostEqual(low, 0.01671624437953948, places=14)
        self.assertAlmostEqual(high, 0.01903783784018403, places=14)
        low0, high0 = m.wilson(0, 50000)
        self.assertEqual(low0, 0.0)
        self.assertGreater(high0, 0.0)
        self.assertLess(high0, 1.0)
        with self.assertRaises(ValueError):
            m.wilson(1, 0)

    def test_csv_row_units_and_differences(self):
        row = m.make_csv_row(
            3,
            17,
            "fp32",
            shots=50000,
            errors=892,
            mwpm_errors=795,
            paper_value_pct=1.78,
            status="passed",
            source="recomputed",
        )
        self.assertEqual(row["shots"], 50000)
        self.assertEqual(row["errors"], 892)
        self.assertAlmostEqual(row["ler"], 892 / 50000)
        self.assertAlmostEqual(row["ler_pct"], 1.784)
        self.assertAlmostEqual(row["mwpm_ler_pct"], 1.59)
        self.assertAlmostEqual(row["delta_vs_mwpm_pp"], 1.784 - 1.59)
        self.assertAlmostEqual(row["delta_vs_paper_pp"], 1.784 - 1.78)
        self.assertEqual(list(row), m.CSV_FIELDS)

    def test_blocked_row_has_no_invented_numbers(self):
        row = m.make_csv_row(
            3, 17, "w4", bits=4, prune_ratio=0.0,
            status="blocked_missing_artifacts", source="not_run"
        )
        for field in ("shots", "errors", "ler", "ler_pct", "delta_vs_mwpm_pp"):
            self.assertEqual(row[field], "")
        self.assertEqual(row["status"], "blocked_missing_artifacts")
        self.assertEqual(row["source"], "not_run")

    def test_condition_specs(self):
        specs = dict(m.condition_specs(0.8))
        self.assertEqual(list(specs), ["fp32", "w8", "w4", "prune80", "prune80_w8", "prune80_w4"])
        self.assertEqual(specs["w4"]["bits"], 4)
        self.assertEqual(specs["prune80_w4"]["prune_ratio"], 0.8)


class BlockedArtifactTests(unittest.TestCase):
    def test_blocked_outputs_keep_archived_fp32_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            archive = tmp_path / "archive"
            archive.mkdir()
            (archive / "metrics.json").write_text(
                json.dumps(
                    {
                        "records": [
                            {
                                "model": "mlp",
                                "seed": 17,
                                "best_epoch": 61,
                                "sets": {
                                    "final": {
                                        "shots": 50000,
                                        "errors": 892,
                                        "ler": 0.01784,
                                        "mwpm_errors": 795,
                                        "mwpm_ler": 0.0159,
                                    }
                                },
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            args = types.SimpleNamespace(
                source=tmp_path / "missing-source",
                archive=archive,
                output=tmp_path / "out",
                distance=3,
                seeds=[17, 29, 43],
                prune_ratio=0.8,
                threads=1,
                ratio=0.5,
                eval_batch=1024,
                no_protect_last=False,
                paper_reference_json=None,
            )
            with contextlib.redirect_stdout(io.StringIO()):
                code = m.write_blocked_outputs(
                    args, ["missing: best.pt"], "2026-12-17T00:00:00+00:00"
                )
            self.assertEqual(code, 2)
            metrics = json.loads((args.output / "metrics.json").read_text(encoding="utf-8"))
            run = json.loads((args.output / "run.json").read_text(encoding="utf-8"))
            self.assertEqual(metrics["status"], "blocked_missing_artifacts")
            self.assertEqual(metrics["records"], [])
            self.assertFalse(metrics["paper_reproduced"])
            self.assertEqual(run["exit_code"], 2)
            with (args.output / "comparison.csv").open(encoding="utf-8") as stream:
                rows = list(csv.DictReader(stream))
            seed17_fp32 = next(
                row for row in rows if row["seed"] == "17" and row["condition"] == "fp32"
            )
            self.assertEqual(seed17_fp32["errors"], "892")
            self.assertEqual(seed17_fp32["source"], "archived_metrics_not_reevaluated")
            seed17_w4 = next(
                row for row in rows if row["seed"] == "17" and row["condition"] == "w4"
            )
            self.assertEqual(seed17_w4["errors"], "")
            self.assertEqual(seed17_w4["source"], "not_run")

    def test_run_records_exclude_local_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            private = Path(tmp) / "unique-account-path"
            output = private / "out"
            with contextlib.redirect_stdout(io.StringIO()):
                code = m.main(["--source", str(private / "source"), "--archive", str(private),
                               "--output", str(output), "--seeds", "17", "--eval-batch", "123",
                               "--paper-reference-json=" + str(private / "ref.json")])
            self.assertEqual(code, 2)
            for filename in ("metrics.json", "run.json"):
                text = (output / filename).read_text()
                self.assertNotIn("unique-account-path", text)
                self.assertNotIn(str(private.resolve()), text)
            cmd = json.loads((output / "run.json").read_text())["command"]
            self.assertIn("<paper-reference-json>", cmd)
            self.assertEqual(cmd[cmd.index("--eval-batch") + 1], "123")
            self.assertIn("<archive>/mlp-seed17/best.pt", text)

    def test_missing_inputs_lists_absent_files_and_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            args = types.SimpleNamespace(
                source=tmp_path / "source",
                archive=tmp_path / "archive",
                seeds=[17],
            )
            missing = m.missing_inputs(args)
            self.assertTrue(any("__init__.py" in item for item in missing))
            self.assertTrue(any(item.endswith("best.pt") for item in missing))
            self.assertTrue(any(item.endswith("final.npz") for item in missing))


if __name__ == "__main__":
    unittest.main()
