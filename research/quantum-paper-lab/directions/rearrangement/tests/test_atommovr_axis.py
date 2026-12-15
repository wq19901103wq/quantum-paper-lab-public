"""Tests for the AtomMovr Fig. 3 lower-bound size compatibility check."""

import csv
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "atommovr_axis", BASE / "scripts/atommovr_axis.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class AxisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paper, cls.metrics_rows, cls.paired, cls.source = mod.load_inputs(BASE)
        cls.metrics = mod.analyze(
            cls.paper, cls.metrics_rows, cls.paired, resamples=300, seed=7
        )

    def test_zip_source_and_24_original_means(self):
        self.assertEqual(self.source["kind"], "shots_zip")
        self.assertTrue(self.source["paired_distances"])
        check = self.metrics["observed_check"]
        self.assertEqual(check["cells_checked"], 24)
        self.assertTrue(check["all_within_tolerance"])
        self.assertLess(check["max_abs_mean_difference_ms"], 1e-9)
        self.assertLess(check["max_abs_sd_difference_ms"], 1e-9)
        self.assertEqual(len(check["rows"]), 24)
        self.assertTrue(all(row["within_tolerance"] for row in check["rows"]))

    def test_mapping_sizes_and_shot_pairing(self):
        notebook = self.metrics["mappings"]["notebook"]
        same = self.metrics["mappings"]["same_target"]
        self.assertEqual(notebook["actual_n"], [100, 196, 324, 484, 676, 900])
        self.assertEqual(notebook["reservoir_side"], [15, 20, 26, 32, 37, 43])
        self.assertEqual(same["actual_n"], [49, 81, 144, 225, 324, 441])
        self.assertEqual(same["reservoir_side"], [10, 13, 17, 22, 26, 30])
        for mapping in ("notebook", "same_target"):
            self.assertEqual(len(self.paired[mapping]), 6)
            for pairs in self.paired[mapping]:
                self.assertEqual(len(pairs), 100)
                self.assertTrue(all(0 <= e <= m + 1e-12 for e, m in pairs))
        # Distances from the same initial state are strongly paired.
        euclid = [p[0] for p in self.paired["notebook"][0]]
        moves = [p[1] for p in self.paired["notebook"][0]]
        me, mm = mod.mean_and_sd(euclid), mod.mean_and_sd(moves)
        cov = sum((e - me[0]) * (m - mm[0]) for e, m in zip(euclid, moves))
        corr = cov / ((len(euclid) - 1) * me[1] * mm[1])
        self.assertGreater(corr, 0.9)

    def test_deltas_and_simultaneous_decision(self):
        notebook = self.metrics["mappings"]["notebook"]
        same = self.metrics["mappings"]["same_target"]
        self.assertTrue(notebook["simultaneous_compatible"])
        self.assertEqual(notebook["cells_outside_simultaneous_band"], 0)
        self.assertFalse(same["simultaneous_compatible"])
        self.assertEqual(same["cells_outside_simultaneous_band"], 12)
        self.assertAlmostEqual(
            notebook["max_abs_delta_ms"], 0.0032974235781663697, places=12
        )
        self.assertEqual(notebook["max_abs_delta_cell"]["target_sites"], 49)
        self.assertAlmostEqual(same["max_abs_delta_ms"], 0.11650028380363814, places=12)
        self.assertEqual(same["max_abs_delta_cell"]["target_sites"], 324)
        self.assertAlmostEqual(
            same["max_abs_relative_delta_percent"], 33.410245567266365, places=10
        )
        for summary in (notebook, same):
            rows = summary["rows"]
            self.assertEqual(len(rows), 12)
            self.assertGreater(summary["critical_value"], 2.0)
            for row in rows:
                self.assertAlmostEqual(
                    row["two_batch_se_ms"],
                    math.sqrt(2.0) * row["single_batch_se_ms"],
                    places=15,
                )
                inside = (
                    row["simultaneous_low_ms"]
                    <= row["paper_ms"]
                    <= row["simultaneous_high_ms"]
                )
                self.assertEqual(inside, row["paper_inside"])
        # Physical-time conversion: one 5 um grid spacing at 0.1 m/s is 0.05 ms.
        self.assertAlmostEqual(mod.GRID_STEP_MS, 0.05)
        row441 = next(
            r
            for r in notebook["rows"]
            if r["target_sites"] == 441 and r["distance"] == "Z*"
        )
        self.assertAlmostEqual(row441["paper_ms"], 0.37880440266178944, places=12)
        self.assertAlmostEqual(row441["delta_ms"], -0.0029334069632181, places=10)

    def test_counterexample_single_shift_rejected(self):
        synthetic = {}
        for mapping in ("notebook", "same_target"):
            synthetic[mapping] = []
            for i in range(len(mod.SIZES)):
                base_e, base_m = self.paper["Z*"][i], self.paper["Z* (grid)"][i]
                pairs = []
                for s in range(100):
                    rel = 0.01 * ((s % 5) - 2) / 2
                    pairs.append((base_e * (1 + rel), base_m * (1 + rel)))
                synthetic[mapping].append(pairs)
        summary, _ = mod.analyze_mapping(
            "same_target",
            "synthetic",
            synthetic,
            self.metrics_rows,
            self.paper,
            resamples=300,
            seed=11,
        )
        self.assertTrue(summary["simultaneous_compatible"])
        for i in range(len(mod.SIZES)):
            synthetic["same_target"][i] = [
                (e + (0.05 if i == 3 else 0.0), m)
                for e, m in synthetic["same_target"][i]
            ]
        summary, rows = mod.analyze_mapping(
            "same_target",
            "synthetic",
            synthetic,
            self.metrics_rows,
            self.paper,
            resamples=300,
            seed=11,
        )
        self.assertFalse(summary["simultaneous_compatible"])
        outside = [
            (r["target_sites"], r["distance"]) for r in rows if not r["paper_inside"]
        ]
        self.assertIn((225, "Z*"), outside)

    def test_missing_or_corrupt_zip_does_not_pass(self):
        import zipfile

        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "shots.zip"
            with self.assertRaises(FileNotFoundError):
                mod.load_inputs(BASE, zip_path=archive)
            archive.write_bytes(b"broken input")
            with self.assertRaises(zipfile.BadZipFile):
                mod.load_inputs(BASE, zip_path=archive)

    def test_cli_reproduces_committed_metrics_and_csv(self):
        result_dir = BASE / "results" / "atommovr-axis-20261216"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "metrics.json"
            command = [
                sys.executable,
                "-B",
                "scripts/atommovr_axis.py",
                "--output",
                str(out),
            ]
            proc = subprocess.run(
                command, cwd=BASE, check=True, capture_output=True, text=True
            )
            self.assertIn("compatible", proc.stdout)
            self.assertEqual(
                out.read_bytes(), (result_dir / "metrics.json").read_bytes()
            )
            self.assertEqual(
                out.with_name("comparison.csv").read_bytes(),
                (result_dir / "comparison.csv").read_bytes(),
            )
            with out.with_name("comparison.csv").open() as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 24)
            self.assertFalse(json.loads(out.read_text())["paper_reproduced"])


if __name__ == "__main__":
    unittest.main()
