import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_window as model


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "smith_window.py"


class SmithWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = model.calculate()

    def test_model_and_numerical_interval(self):
        result = self.result
        self.assertEqual(result["code"], "5 in 27")
        self.assertEqual(result["physical_qubits"], 135)
        lo, hi = result["interval"]["open_interval"]
        self.assertAlmostEqual(lo, 0.22708357027024, places=11)
        self.assertAlmostEqual(hi, 0.22749510649592, places=11)
        self.assertEqual(result["interval"]["lower"]["intersects"], "hashing")
        self.assertEqual(result["interval"]["upper"]["intersects"], "zero")
        for edge in (result["interval"]["lower"], result["interval"]["upper"]):
            self.assertLessEqual(edge["root"]["bracket_width"], 1e-11)
        self.assertTrue(
            all(lo < x["total_p"] < hi for x in result["fixed_p_comparisons"])
        )
        self.assertTrue(
            all(x["strict_advantage"] for x in result["fixed_p_comparisons"])
        )
        self.assertAlmostEqual(
            result["fixed_p_comparisons"][0]["rate_per_physical_qubit"],
            2.343470239872021e-5,
            places=16,
        )
        self.assertAlmostEqual(
            result["fixed_p_comparisons"][1]["rate_per_physical_qubit"],
            2.3365368697358123e-5,
            places=16,
        )

    def test_peak_and_scope_are_labeled_numerical(self):
        result = self.result
        peak = result["peak_advantage"]
        self.assertAlmostEqual(peak["total_p"], 0.22709219521934815, places=11)
        self.assertGreater(peak["advantage_over_max_baseline"], 0)
        self.assertEqual(peak["positive_samples"], 257)
        for key in ("lower", "upper"):
            edge = result["interval"][key]
            self.assertGreater(edge["other_margin"], 0)
            lo, hi = edge["root"]["bracket"]

            def gap(p):
                return model.rate(p) - max(0.0, model.hashing(p))

            self.assertLessEqual(gap(lo) * gap(hi), 0)
        self.assertFalse(result["paper_reproduced"])
        self.assertIn("no derivative bound", result["root_method"])

    def test_cli_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory(prefix="smith-window-") as directory:
            output = Path(directory) / "metrics.json"
            subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "--output", str(output)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                json.loads(output.read_text(encoding="utf-8")), self.result
            )
            raw = output.with_name("comparison.csv").read_bytes()
            self.assertNotIn(b"\r\n", raw)
            with output.with_name("comparison.csv").open(
                newline="", encoding="utf-8"
            ) as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(
                [row["row_type"] for row in rows],
                [
                    "endpoint_lower",
                    "endpoint_upper",
                    "fixed_p",
                    "fixed_p",
                    "peak_candidate",
                ],
            )


if __name__ == "__main__":
    unittest.main()
