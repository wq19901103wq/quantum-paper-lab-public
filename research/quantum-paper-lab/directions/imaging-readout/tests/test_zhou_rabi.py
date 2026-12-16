import csv
import importlib.util
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

IMG_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = IMG_ROOT / "scripts/zhou_rabi.py"
spec = importlib.util.spec_from_file_location("rabi", SCRIPT)
rabi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rabi)


def synthetic_points(frequency=0.024, amplitude=0.62, phase=0.23, offset=0.04):
    points = []
    for index in range(8):
        t = 7.0 * index
        value = (
            offset + amplitude * math.sin(math.tau * (frequency / 2.0) * t + phase) ** 2
        )
        points.append((t, value, 0.05 + 0.003 * index))
    return points


class ZhouRabiTests(unittest.TestCase):
    def test_synthetic_recovery_projection_and_mapping(self):
        points = synthetic_points()
        loss, coefs = rabi.project(points, 0.024, weighted=False)
        self.assertLess(loss, 1e-24)
        self.assertAlmostEqual(coefs[0], 0.04 + 0.31, places=11)
        self.assertAlmostEqual(coefs[1], -0.31 * math.cos(0.46), places=11)
        self.assertAlmostEqual(coefs[2], 0.31 * math.sin(0.46), places=11)

        weighted_loss, weighted_coefs = rabi.project(points, 0.024, weighted=True)
        self.assertLess(weighted_loss, 1e-22)
        for left, right in zip(coefs, weighted_coefs):
            self.assertAlmostEqual(left, right, places=9)

        for weighted in (False, True):
            fit = rabi.fit(points, weighted=weighted)
            p = fit["parameters"]
            self.assertAlmostEqual(p["frequency_kHz"], 24.0, places=6)
            self.assertAlmostEqual(p["nu_per_us"], 0.012, places=6)
            self.assertAlmostEqual(p["period_us"], 1.0 / 0.024, places=6)
            self.assertAlmostEqual(p["amplitude_a"], 0.62, places=7)
            self.assertAlmostEqual(p["phi_rad"], 0.23, places=7)
            self.assertAlmostEqual(p["offset"], 0.04, places=7)
            self.assertLess(fit["objective"], 1e-18)
            self.assertTrue(fit["phase_identifiable"])

    def test_alias_harmonics_and_phase_periodicity(self):
        fit = rabi.fit(synthetic_points())
        nyquist_khz = 0.5 / 7.0 * 1000.0
        alias = fit["alias"]
        self.assertGreater(alias["frequency_kHz"], nyquist_khz)
        self.assertAlmostEqual(
            alias["frequency_kHz"], (1.0 / 7.0 - 0.024) * 1000.0, places=6
        )
        self.assertLess(abs(alias["objective_difference"]), 1e-14)

        harmonics = fit["harmonics"]
        self.assertGreater(harmonics["half_objective_difference"], 1e-6)
        self.assertGreater(harmonics["double_objective_difference"], 1e-6)

        phase = 0.23
        shifted = synthetic_points(phase=phase + math.pi)
        for (t1, y1, _), (t2, y2, _) in zip(synthetic_points(phase=phase), shifted):
            self.assertEqual(t1, t2)
            self.assertAlmostEqual(y1, y2, places=14)
        first = rabi.fit(synthetic_points(phase=phase))["parameters"]
        second = rabi.fit(shifted)["parameters"]
        for name in ("frequency_kHz", "amplitude_a", "phi_rad", "offset"):
            self.assertAlmostEqual(first[name], second[name], places=6)
        self.assertAlmostEqual(
            rabi.normalize_phase(phase + math.pi),
            rabi.normalize_phase(phase),
            places=14,
        )

    def test_weighting_requirement_and_uniform_grid(self):
        points = synthetic_points()
        with self.assertRaises(ValueError):
            rabi.fit([(t, y, None) for t, y, _ in points], weighted=True)
        bad = list(points)
        bad[3] = (bad[3][0] + 1.0, bad[3][1], bad[3][2])
        with self.assertRaises(ValueError):
            rabi.fit(bad)

    def test_forged_fit_parameters_do_not_change_fits(self):
        original = rabi.ROOT / "references/zhou-readout/fig3a.csv"
        with original.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        forged_rows = []
        for row in rows:
            row = dict(row)
            if row["section"] == "fit_parameter" and row["parameter"] in {
                "a",
                "nu_per_us",
                "period_us",
                "phi_rad",
                "offset",
            }:
                row["value"] = "123.456789"
            forged_rows.append(row)
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            fake_path = Path(temp) / "fig3a.csv"
            with fake_path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
                writer.writeheader()
                writer.writerows(forged_rows)
            self.assertEqual(
                rabi.read_data_points(original), rabi.read_data_points(fake_path)
            )
            real_result, _ = rabi.run()
            fake_result, _ = rabi.run(temp)

        def fitted_only(result):
            output = {}
            for key, group in result["groups"].items():
                output[key] = {}
                for fit_key, fit_result in group["fits"].items():
                    if fit_result is None:
                        output[key][fit_key] = None
                    else:
                        output[key][fit_key] = {
                            name: value
                            for name, value in fit_result.items()
                            if name != "differences_from_table"
                        }
            return output

        self.assertEqual(fitted_only(real_result), fitted_only(fake_result))

    def test_cli_deterministic_and_relative_outputs(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as temp:
            outputs = []
            for label in ("a", "b"):
                output = Path(temp) / label / "metrics.json"
                completed = subprocess.run(
                    [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                    cwd=IMG_ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                metrics_path = output
                comparison_path = output.parent / "comparison.csv"
                self.assertTrue(metrics_path.is_file())
                self.assertTrue(comparison_path.is_file())
                outputs.append(
                    (metrics_path.read_bytes(), comparison_path.read_bytes())
                )
            self.assertEqual(outputs[0], outputs[1])
            metrics_text = outputs[0][0].decode("utf-8")
            csv_text = outputs[0][1].decode("utf-8")
            self.assertNotIn(str(IMG_ROOT), metrics_text)
            self.assertNotIn(str(IMG_ROOT), csv_text)
            result = json.loads(metrics_text)
            self.assertEqual(result["status_scope"], "execution")
            self.assertFalse(result["paper_reproduced"])
            self.assertEqual(
                result["input"]["path"], "references/zhou-readout/fig3a.csv"
            )
            for group in result["groups"].values():
                self.assertEqual(group["n_points_full"], 8)
                self.assertEqual(group["n_points_to42"], 7)
                self.assertEqual(
                    group["fits"]["full_equal"]["time_window_us"], [0.0, 49.0]
                )
                self.assertEqual(
                    group["fits"]["to42_equal"]["time_window_us"], [0.0, 42.0]
                )
            self.assertEqual(len(csv_text.strip().splitlines()), 1 + 11 * 6)


if __name__ == "__main__":
    unittest.main()
