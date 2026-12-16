"""Offline checks for the standard-library parts of the TCd5 grid script."""

import csv
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

QEC_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(QEC_DIR / "scripts"))
import graphqec_d5_nn_grid as g


def write_csv(path, header, rows):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)
    return path.read_bytes()


class EstimatorAndGridTest(unittest.TestCase):
    def test_grid_constants(self):
        self.assertEqual(len(g.GRID), 14)
        self.assertEqual(g.GRID[0], 0.001)
        self.assertEqual(g.GRID[-1], 0.0075)
        self.assertEqual(g.GRID_KEYS, [round(i / 2000, 4) for i in range(2, 16)])
        self.assertEqual(g.SEED, 424242)
        self.assertEqual(g.BATCH, 50)
        self.assertEqual(g.RMAX, 4)
        self.assertEqual(g.ROUNDS, 5)
        self.assertEqual(g.DEFAULT_SHOTS, 20000)
        self.assertEqual(g.FALLBACK_SHOTS, 10000)
        self.assertEqual(g.MODEL_SHA[:12], "ffb268bd14b9")

    def test_estimate_formula_and_se(self):
        for errors, shots in ((0, 10000), (120, 10000), (2500, 20000)):
            rate, se = g.estimate(errors, shots, 5)
            q = errors / shots
            self.assertAlmostEqual((1 - (1 - 2 * rate) ** 5) / 2, q, places=14)
            expected_se = math.sqrt(q * (1 - q) / (shots - 1)) * (
                (1 - 2 * q) ** (1 / 5 - 1) / 5
            )
            self.assertAlmostEqual(se, expected_se, places=15)
        with self.assertRaises(ValueError):
            g.estimate(5000, 10000, 5)
        with self.assertRaises(ValueError):
            g.estimate(-1, 10000, 5)
        with self.assertRaises(ValueError):
            g.estimate(1, 1, 5)
        with self.assertRaises(ValueError):
            g.estimate(0, 10000, 0)

    def test_speed_decision(self):
        keep = g.choose_shots(80.0)
        self.assertFalse(keep["reduced"])
        self.assertEqual(keep["shots_per_point"], 20000)
        reduce = g.choose_shots(80.0001)
        self.assertTrue(reduce["reduced"])
        self.assertEqual(reduce["shots_per_point"], 10000)
        self.assertIn("10000", reduce["reason"])


class ReferenceParsingTest(unittest.TestCase):
    def make_table(self, path, updated=False):
        if updated:
            header = [
                "profile",
                "code",
                "decoder",
                "rmax",
                "physical_error_rate",
                "total_sampled_shots",
                "failed_logical_qubits",
            ]
            pcol, ncol, kcol = (
                "physical_error_rate",
                "total_sampled_shots",
                "failed_logical_qubits",
            )
        else:
            header = [
                "profile",
                "code",
                "decoder",
                "rmax",
                "p",
                "sampled shots",
                "failed qubits",
            ]
            pcol, ncol, kcol = "p", "sampled shots", "failed qubits"
        rows = []
        # Distractor rows must be ignored by the [[19,1,5]] GraphQEC filter.
        rows.append(
            {
                "profile": "[[7,1,3]]",
                "code": "ColorCode",
                "decoder": "GraphQEC",
                "rmax": "2",
                pcol: "0.005",
                ncol: "80000",
                kcol: "1000",
            }
        )
        rows.append(
            {
                "profile": "[[19,1,5]]",
                "code": "ColorCode",
                "decoder": "BPOSD",
                "rmax": "4",
                pcol: "0.005",
                ncol: "80000",
                kcol: "1000",
            }
        )
        for i in range(2, 18 if updated else 16):
            p = i / 2000
            rows.append(
                {
                    "profile": "[[19,1,5]]",
                    "code": "ColorCode",
                    "decoder": "GraphQEC",
                    "rmax": "4",
                    pcol: f"{p:.4f}",
                    ncol: str(80000),
                    kcol: str(500 + i),
                }
            )
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=header, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        return path.read_bytes()

    def test_initial_and_v2_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for updated in (False, True):
                path = root / ("v2.csv" if updated else "initial.csv")
                data = self.make_table(path, updated=updated)
                table = g.parse_reference(
                    path, updated=updated, expected_sha=g.digest(data)
                )
                self.assertEqual(sorted(table), g.GRID_KEYS)
                self.assertEqual(table[0.005]["line"], 12)
                self.assertEqual(table[0.005]["shots"], 80000)
                self.assertEqual(table[0.005]["errors"], 510)
                with self.assertRaises(ValueError):
                    g.parse_reference(path, updated=updated, expected_sha="0" * 64)

    def test_duplicate_or_missing_rows_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "initial.csv"
            data = self.make_table(path, updated=False)
            table = g.parse_reference(path, updated=False, expected_sha=g.digest(data))
            self.assertEqual(len(table), 14)
            lines = path.read_text().splitlines()
            # Drop one GraphQEC row -> 13 rows must fail.
            limited = [line for line in lines if "0.0075" not in line]
            self.assertEqual(len(lines) - len(limited), 1)
            p2 = root / "missing.csv"
            p2.write_text("\n".join(limited) + "\n")
            with self.assertRaises(ValueError):
                g.parse_reference(p2, updated=False, expected_sha=g.digest(p2.read_bytes()))
            # Duplicate a GraphQEC row -> must fail.
            duplicate = lines + [lines[-1]]
            p3 = root / "duplicate.csv"
            p3.write_text("\n".join(duplicate) + "\n")
            with self.assertRaises(ValueError):
                g.parse_reference(p3, updated=False, expected_sha=g.digest(p3.read_bytes()))

    def test_archived_partial_if_present(self):
        if not g.DEFAULT_PARTIAL.is_file():
            self.skipTest("archived partial inputs not present")
        partial = g.parse_archived_initial(g.DEFAULT_PARTIAL)
        self.assertEqual(len(partial), 10)
        self.assertEqual(sorted(partial), g.GRID_KEYS[:10])
        self.assertEqual(
            (partial[0.005]["line"], partial[0.005]["shots"], partial[0.005]["errors"]),
            (269, 80000, 5401),
        )

    def test_figure_parser_requires_graphqec_d5(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            header = [
                "method",
                "distance",
                "p",
                "per_round",
                "x_pt_per_decade",
                "y_pt_per_decade",
            ]
            rows = [
                ["ConcatMatching", "5", f"{p:.4f}", "0.01", "218.12", "33.95"]
                for p in g.GRID
            ] + [
                ["GraphQEC", "5", f"{p:.4f}", f"{0.002 + 0.0001 * i}", "218.12", "33.95"]
                for i, p in enumerate(g.GRID)
            ]
            path = root / "figure.csv"
            write_csv(path, header, rows)
            fig = g.parse_figure(path)
            self.assertEqual(sorted(fig), g.GRID_KEYS)
            self.assertEqual(len(fig), 14)
            # A Concat-Matching-only file must be rejected, not reused.
            bad = root / "cm.csv"
            write_csv(bad, header, rows[:14])
            with self.assertRaises(ValueError):
                g.parse_figure(bad)
            # A d=3 file with the same p values must also be rejected.
            d3 = root / "d3.csv"
            write_csv(
                d3,
                header,
                [["GraphQEC", "3", f"{p:.4f}", "0.02", "218.12", "33.95"] for p in g.GRID],
            )
            with self.assertRaises(ValueError):
                g.parse_figure(d3)


class ComparisonRowsTest(unittest.TestCase):
    def test_verdict_thresholds(self):
        inside = g.verdict(100, 20000, 400, 80000)
        self.assertEqual(inside["status"], "within")
        self.assertTrue(inside["within"])
        self.assertAlmostEqual(inside["delta"], 0.0, places=15)
        self.assertAlmostEqual(
            inside["limit"],
            3 * math.hypot(
                g.estimate(100, 20000)[1], g.estimate(400, 80000)[1]
            ),
            places=15,
        )
        outside = g.verdict(500, 20000, 400, 80000)
        self.assertEqual(outside["status"], "outside")
        self.assertFalse(outside["within"])
        self.assertGreater(abs(outside["delta"]), outside["limit"])
        tie = g.verdict(0, 10000, 0, 10000)
        self.assertEqual(tie["status"], "tie")
        self.assertIsNone(tie["within"])
        self.assertEqual(tie["limit"], 0.0)

    def test_row_not_run_truthful(self):
        local = None
        initial = {"line": 269, "shots": 80000, "errors": 5401}
        row = g.make_row(
            0.005, local, initial, None, None, "archived_threshold_inputs_partial"
        )
        self.assertEqual(row["status"], "not_run")
        self.assertIsNone(row["shots"])
        self.assertIsNone(row["local_errors"])
        self.assertIsNone(row["local_per_round"])
        self.assertIsNone(row["delta_vs_initial"])
        self.assertEqual(row["initial_errors"], 5401)
        self.assertAlmostEqual(
            row["initial_per_round"], g.estimate(5401, 80000)[0], places=15
        )
        self.assertEqual(row["table1_printed"], 0.0143)
        self.assertIsNone(row["delta_vs_print"])

    def test_row_local_and_figure_fields(self):
        local = {"errors": 100, "shots": 20000}
        initial = {"line": 1, "shots": 20000, "errors": 100}
        v2 = {"line": 2, "shots": 20000, "errors": 100}
        figure = {
            "p": 0.005,
            "per_round": g.estimate(100, 20000)[0],
            "x_pt_per_decade": 218.12,
            "y_pt_per_decade": 33.95,
        }
        row = g.make_row(0.005, local, initial, v2, figure, "full_acc_results")
        self.assertEqual(row["status"], "within")
        self.assertEqual(row["within_initial"], True)
        self.assertEqual(row["within_v2"], True)
        self.assertAlmostEqual(row["delta_vs_initial"], 0.0, places=15)
        self.assertAlmostEqual(row["delta_vs_figure"], 0.0, places=15)
        self.assertAlmostEqual(row["figure_dx_pt"], 0.0, places=15)
        self.assertAlmostEqual(row["delta_vs_print"], g.estimate(100, 20000)[0] - 0.0143)

    def test_full_comparison_grid_with_partial(self):
        partial = {
            key: {"line": 261 + i, "shots": 80000, "errors": 500 + i}
            for i, key in enumerate(g.GRID_KEYS[:10])
        }
        rows = g.build_comparison({}, {}, partial, {}, {})
        self.assertEqual(len(rows), 14)
        self.assertEqual([r["p"] for r in rows], g.GRID)
        self.assertTrue(all(r["status"] == "not_run" for r in rows))
        self.assertTrue(all(r["shots"] is None for r in rows))
        self.assertEqual(sum(r["initial_errors"] is not None for r in rows), 10)
        self.assertEqual(
            rows[0]["initial_source"], "archived_threshold_inputs_partial"
        )

    def test_comparison_with_local_record(self):
        rows_by_key = {
            0.005: {"errors": 100, "shots": 20000},
        }
        partial = {0.005: {"line": 269, "shots": 20000, "errors": 100}}
        rows = g.build_comparison(rows_by_key, {}, partial, {}, {})
        by_p = {r["p"]: r for r in rows}
        self.assertEqual(by_p[0.005]["status"], "within")
        self.assertEqual(by_p[0.001]["status"], "not_run")


class BlockedCliTest(unittest.TestCase):
    def test_blocked_report_has_no_fabricated_points(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "out"
            cmd = [
                sys.executable,
                "-B",
                str(QEC_DIR / "scripts/graphqec_d5_nn_grid.py"),
                "--upstream",
                str(root / "missing-src"),
                "--folder",
                str(root / "missing-weights"),
                "--initial",
                str(root / "missing.csv"),
                "--output",
                str(output),
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 2, proc.stderr)
            metrics = json.loads((output / "metrics.json").read_text())
            run = json.loads((output / "run.json").read_text())
            with (output / "comparison.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(metrics["status"], "blocked_missing_inputs")
            self.assertEqual(run["status"], "blocked_missing_inputs")
            self.assertEqual(run["exit_code"], 2)
            self.assertEqual(metrics["summary"]["completed_points"], 0)
            self.assertEqual(metrics["summary"]["shots_added"], 0)
            self.assertEqual(metrics["rows"], [])
            self.assertEqual(len(rows), 14)
            self.assertEqual([float(r["p"]) for r in rows], g.GRID)
            self.assertTrue(all(r["status"] == "not_run" for r in rows))
            for r in rows:
                self.assertEqual(r["shots"], "")
                self.assertEqual(r["local_errors"], "")
                self.assertEqual(r["local_per_round"], "")
            self.assertGreaterEqual(len(run["missing_required"]), 3)


class ArchivedOutputsTest(unittest.TestCase):
    def test_output_files_are_consistent(self):
        output = QEC_DIR / "results/graphqec-d5-nn-grid-20261217"
        metrics_path = output / "metrics.json"
        comparison_path = output / "comparison.csv"
        run_path = output / "run.json"
        if not (metrics_path.is_file() and comparison_path.is_file() and run_path.is_file()):
            self.skipTest("result artifacts not written yet")
        metrics = json.loads(metrics_path.read_text())
        run = json.loads(run_path.read_text())
        with comparison_path.open() as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 14)
        self.assertEqual([float(r["p"]) for r in rows], g.GRID)
        if run["status"] == "passed":
            self.assertEqual(metrics["status"], "complete")
            self.assertEqual(metrics["summary"]["v2_reference_points"], 14)
            self.assertEqual(metrics["summary"]["figure_reference_points"], 14)
            self.assertTrue(all(r["within_initial"] == r["within_v2"] == "True" for r in rows))
        else:
            self.assertEqual(metrics["status"], run["status"])
        self.assertFalse(metrics["paper_reproduced"])
        self.assertEqual(len(metrics["comparison"]), 14)
        if metrics["status"] == "blocked_missing_inputs":
            self.assertEqual(run["exit_code"], 2)
            self.assertEqual(metrics["summary"]["completed_points"], 0)
            self.assertEqual(metrics["summary"]["shots_added"], 0)
            self.assertEqual(metrics["rows"], [])
            for row in rows:
                self.assertEqual(row["status"], "not_run")
                self.assertEqual(row["shots"], "")
                self.assertEqual(row["local_errors"], "")
                self.assertEqual(row["local_per_round"], "")
            self.assertEqual(
                sum(bool(row["initial_errors"]) for row in rows), 10
            )
        else:
            self.assertIn(metrics["status"], ("complete", "partial"))
            self.assertEqual(
                metrics["summary"]["completed_points"], len(metrics["rows"])
            )
            for row in metrics["rows"]:
                self.assertEqual(sum(row["histogram"]), row["shots"])
                self.assertEqual(row["histogram"][1], row["errors"])
                self.assertIn(row["shots"], (10000, 20000))
                self.assertEqual(
                    len(row["block_errors"]),
                    math.ceil(row["shots"] / 1000),
                )
                self.assertEqual(sum(row["block_errors"]), row["errors"])
                self.assertAlmostEqual(
                    row["per_round"],
                    g.estimate(row["errors"], row["shots"])[0],
                    places=15,
                )
        # Every recorded digest matches the final repository file.
        expected = {
            "scripts/graphqec_d5_nn_grid.py": QEC_DIR
            / "scripts/graphqec_d5_nn_grid.py",
            "tests/test_graphqec_d5_nn_grid.py": QEC_DIR
            / "tests/test_graphqec_d5_nn_grid.py",
            "results/graphqec-d5-nn-grid-20261217/protocol.md": QEC_DIR
            / "results/graphqec-d5-nn-grid-20261217/protocol.md",
            "results/graphqec-d5-nn-grid-20261217/metrics.json": metrics_path,
            "results/graphqec-d5-nn-grid-20261217/comparison.csv": comparison_path,
        }
        for key, path in expected.items():
            self.assertIn(key, run["sha256"])
            self.assertEqual(run["sha256"][key], g.digest(path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
