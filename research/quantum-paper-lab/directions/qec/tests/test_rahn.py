import csv
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "rahn.py"
spec = importlib.util.spec_from_file_location("rahn_under_test", SCRIPT)
rahn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rahn)


def assert_no_absolute_paths(test_case, value):
    if isinstance(value, dict):
        for key, item in value.items():
            assert_no_absolute_paths(test_case, key)
            assert_no_absolute_paths(test_case, item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            assert_no_absolute_paths(test_case, item)
    elif isinstance(value, str):
        test_case.assertFalse(value.startswith("/"), value)
        if len(value) >= 3:
            looks_windows_absolute = (
                value[0].isalpha() and value[1] == ":" and value[2] in "\\/"
            )
            test_case.assertFalse(looks_windows_absolute, value)


class RahnComparisonTest(unittest.TestCase):
    def test_recursion_formulas_and_channel_conversion(self):
        x = 0.37
        self.assertAlmostEqual(rahn.shor_p(x), 1.5 * x**3 - 0.5 * x**9, places=15)
        self.assertAlmostEqual(
            rahn.shor_r(x), (1.5 * x - 0.5 * x**3) ** 3, places=15
        )
        self.assertAlmostEqual(
            rahn.shor_prime_xy(x),
            rahn.shor_r(rahn.shor_p(x)),
            places=15,
        )
        self.assertAlmostEqual(
            rahn.shor_prime_z(x),
            rahn.shor_p(rahn.shor_r(x)),
            places=15,
        )
        self.assertAlmostEqual(
            rahn.steane_s(x), 1.75 * x**3 - 0.75 * x**7, places=15
        )
        self.assertAlmostEqual(
            rahn.five_qubit_u(x), 2.5 * x**3 - 1.5 * x**5, places=15
        )
        for fn in (
            rahn.shor_p,
            rahn.shor_r,
            rahn.steane_s,
            rahn.five_qubit_u,
        ):
            self.assertEqual(fn(0.0), 0.0)
            self.assertEqual(fn(1.0), 1.0)

        for gamma_t in (0.0, 0.105, 0.2027, 0.5):
            channel_eigenvalue = math.exp(-gamma_t)
            p = 3.0 * (1.0 - channel_eigenvalue) / 4.0
            self.assertAlmostEqual(1.0 - 4.0 * p / 3.0, channel_eigenvalue, places=15)
            self.assertAlmostEqual(
                rahn.p_threshold_from_gamma(gamma_t), p, places=15
            )
            self.assertAlmostEqual(rahn.x_to_p(channel_eigenvalue), p, places=15)

    def test_interior_fixed_points_are_unstable_on_both_sides(self):
        recursions = {
            "P": rahn.shor_p,
            "R": rahn.shor_r,
            "S": rahn.steane_s,
            "U": rahn.five_qubit_u,
            "R(P)": rahn.shor_prime_xy,
            "P(R)": rahn.shor_prime_z,
        }
        for name, fn in recursions.items():
            with self.subTest(recursion=name):
                root = rahn.interior_fixed_point(fn)
                self.assertGreater(root, 0.0)
                self.assertLess(root, 1.0)
                self.assertLess(abs(fn(root) - root), 1e-12)

                below = root - 1e-6
                above = root + 1e-6
                for _ in range(80):
                    below = fn(below)
                    above = fn(above)

                # Below the unstable fixed point iterations fall to 0; above
                # them they rise to 1.
                self.assertLess(below, 1e-6)
                self.assertGreater(above, 0.999999)

    def test_composition_order_is_R_after_P_for_XY_and_P_after_R_for_Z(self):
        x = 0.8
        self.assertNotAlmostEqual(
            rahn.shor_prime_xy(x), rahn.shor_prime_z(x), places=3
        )

        root_xy, gamma_xy = rahn.fixed_point_and_gamma(rahn.shor_prime_xy)
        root_z, gamma_z = rahn.fixed_point_and_gamma(rahn.shor_prime_z)
        self.assertGreater(root_xy, root_z)
        self.assertLess(gamma_xy, gamma_z)
        self.assertAlmostEqual(gamma_xy, 0.1618, delta=5e-5)
        self.assertAlmostEqual(gamma_z, 0.2150, delta=5e-5)

        # The reversed compositions must not pass as the reported Shor' axes.
        _, reversed_for_xy = rahn.fixed_point_and_gamma(rahn.shor_prime_z)
        _, reversed_for_z = rahn.fixed_point_and_gamma(rahn.shor_prime_xy)
        self.assertGreater(abs(reversed_for_xy - 0.1618), 5e-5)
        self.assertGreater(abs(reversed_for_z - 0.2150), 5e-5)

    def test_table_i_and_in_text_estimates(self):
        result = rahn.calculate()
        rows = result["comparisons"]
        expected = [
            ("表 I：Shor X/Y γt*", 0.1050, 5e-5),
            ("表 I：Shor Z γt*", 0.3151, 5e-5),
            ("表 I：Shor′ X/Y γt*", 0.1618, 5e-5),
            ("表 I：Shor′ Z γt*", 0.2150, 5e-5),
            ("表 I：Steane γt*", 0.1383, 5e-5),
            ("表 I：五比特 γt*", 0.2027, 5e-5),
            ("表 I：Shor p_th", 0.0748, 5e-5),
            ("表 I：Shor′ p_th", 0.1121, 5e-5),
            ("表 I：Steane p_th", 0.0969, 5e-5),
            ("表 I：五比特 p_th", 0.1376, 5e-5),
            ("正文：Shor 二阶最低阶阈值", 0.0625, 5e-5),
            ("正文：Shor′ 二阶最低阶阈值", 0.0625, 5e-5),
            ("正文：Steane 二阶最低阶阈值", 0.0612, 5e-5),
            ("正文：五比特 二阶最低阶阈值", 0.1, 0.0),
            ("正文：Shor 相对精确阈值低估 (%)", 16.0, 0.5),
            ("正文：Shor′ 相对精确阈值低估 (%)", 44.0, 0.5),
            ("正文：Steane 相对精确阈值低估 (%)", 37.0, 0.5),
            ("正文：五比特 相对精确阈值低估 (%)", 27.0, 0.5),
        ]
        self.assertEqual(len(rows), len(expected))
        for row, (condition, paper, tolerance) in zip(rows, expected):
            with self.subTest(condition=condition):
                self.assertEqual(row["condition"], condition)
                self.assertEqual(row["paper"], paper)
                self.assertEqual(row["tolerance"], tolerance)
                self.assertAlmostEqual(
                    row["signed_difference"],
                    row["calculated"] - row["paper"],
                    places=15,
                )
                self.assertEqual(
                    row["passed"], abs(row["signed_difference"]) <= tolerance
                )
                self.assertTrue(row["passed"])

        self.assertEqual(result["summary"]["comparisons"], 18)
        self.assertEqual(result["summary"]["passed"], 18)
        self.assertEqual(result["summary"]["failed"], 0)
        self.assertEqual(result["summary"]["table_i_total"], 10)
        self.assertEqual(result["summary"]["table_i_passed"], 10)
        self.assertEqual(result["summary"]["body_total"], 8)
        self.assertEqual(result["summary"]["body_passed"], 8)
        self.assertFalse(result["full_paper_reproduced"])
        self.assertEqual(result["training_steps"], 0)

        expected_coefficients = {
            "Shor": 16.0,
            "Shor′": 16.0,
            "Steane": 49.0 / 3.0,
            "五比特": 10.0,
        }
        for entry in result["derived"]:
            self.assertEqual(
                entry["baseline_second_order_coefficient"],
                expected_coefficients[entry["code"]],
            )
            self.assertAlmostEqual(
                entry["baseline_threshold"],
                1.0 / entry["baseline_second_order_coefficient"],
                places=15,
            )
            self.assertAlmostEqual(
                entry["underestimation_percent"],
                100.0
                * (entry["p_threshold"] - entry["baseline_threshold"])
                / entry["p_threshold"],
                places=13,
            )

    def test_earliest_failing_axis_sets_threshold(self):
        result = rahn.calculate()
        by_code = {entry["code"]: entry for entry in result["derived"]}
        for code, expected_axis in (
            ("Shor", "X/Y"),
            ("Shor′", "X/Y"),
            ("Steane", "XYZ"),
            ("五比特", "XYZ"),
        ):
            entry = by_code[code]
            self.assertEqual(entry["earliest_axis"], expected_axis)
            min_gamma = min(axis["gamma_t_star"] for axis in entry["axes"])
            self.assertAlmostEqual(
                entry["p_threshold"],
                3.0 * (1.0 - math.exp(-min_gamma)) / 4.0,
                places=15,
            )

    def test_invalid_inputs_and_missing_interior_root(self):
        for fn in (
            rahn.shor_p,
            rahn.shor_r,
            rahn.shor_prime_xy,
            rahn.shor_prime_z,
            rahn.steane_s,
            rahn.five_qubit_u,
        ):
            with self.assertRaises(ValueError):
                fn(-0.01)
            with self.assertRaises(ValueError):
                fn(1.01)
            with self.assertRaises(ValueError):
                fn(float("nan"))
        with self.assertRaises(ValueError):
            rahn.p_threshold_from_gamma(-0.1)
        with self.assertRaises(ValueError):
            rahn.interior_fixed_point(lambda x: x)

    def test_cli_writes_metrics_and_same_directory_csv(self):
        with tempfile.TemporaryDirectory(prefix="rahn-test-") as directory:
            output = Path(directory) / "nested" / "metrics.json"
            completed = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertTrue(output.is_file())

            payload_text = output.read_text(encoding="utf-8")
            payload = json.loads(payload_text)
            self.assertNotIn(directory, payload_text)
            assert_no_absolute_paths(self, payload)
            self.assertEqual(payload["summary"]["comparisons"], 18)
            self.assertEqual(payload["summary"]["passed"], 18)
            self.assertEqual(payload["summary"]["failed"], 0)
            self.assertFalse(payload["full_paper_reproduced"])

            comparison = output.with_name("comparison.csv")
            self.assertTrue(comparison.is_file())
            with comparison.open(encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream)
                self.assertEqual(reader.fieldnames, rahn.CSV_FIELDS)
                csv_rows = list(reader)

            self.assertEqual(len(csv_rows), 18)
            for csv_row, metric_row in zip(csv_rows, payload["comparisons"]):
                self.assertEqual(csv_row["condition"], metric_row["condition"])
                self.assertEqual(float(csv_row["paper"]), metric_row["paper"])
                self.assertEqual(
                    float(csv_row["calculated"]), metric_row["calculated"]
                )
                paper = float(csv_row["paper"])
                calculated = float(csv_row["calculated"])
                delta = float(csv_row["signed_difference"])
                tolerance = float(csv_row["tolerance"])
                self.assertAlmostEqual(delta, calculated - paper, places=15)
                self.assertEqual(metric_row["signed_difference"], delta)
                self.assertEqual(metric_row["tolerance"], tolerance)
                self.assertLessEqual(abs(delta), tolerance)
                self.assertEqual(csv_row["passed"], "True")


if __name__ == "__main__":
    unittest.main()
