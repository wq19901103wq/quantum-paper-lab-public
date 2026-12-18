import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import yan_shared_coverage as shared


class SharedCoverageTests(unittest.TestCase):
    def test_linear_band_handles_increasing_decreasing_and_constant(self):
        self.assertEqual(shared.band_for_rate(0, 10, 2, 8), [0.2, 0.8])
        self.assertEqual(shared.band_for_rate(10, 0, 2, 8), [0.2, 0.8])
        self.assertEqual(shared.band_for_rate(5, 5, 4, 6), [0.0, 1.0])
        self.assertIsNone(shared.band_for_rate(5, 5, 6, 7))

    def test_extrema_require_minimum_and_maximum_endpoint_bands(self):
        groups = {
            "seen": {"n": 50, "errors": [1, 2, 3], "mwpm": 2},
            "novel": {"n": 50, "errors": [9, 8, 7], "mwpm": 8},
        }
        original = shared.PAPER[3]
        shared.PAPER[3] = dict(
            original,
            mean=5.0,
            mwpm=5.0,
            mean_tol=20.0,
            mwpm_tol=20.0,
            y=(120.540824, 120.540824, 120.540824, 120.540824),
        )
        try:
            result = shared.analyze_split(3, groups)
        finally:
            shared.PAPER[3] = original
        self.assertTrue(
            result["minimum_endpoint_pct_band"][0]
            < result["minimum_endpoint_pct_band"][1]
        )
        self.assertTrue(
            result["maximum_endpoint_pct_band"][0]
            < result["maximum_endpoint_pct_band"][1]
        )
        self.assertIsInstance(result["joint_feasible_fraction_components"], list)

    def test_pdf_coordinates_and_all_integer_counts(self):
        counts = json.loads(shared.SOURCE.read_text())
        for d, paper in shared.PAPER.items():
            for key, y in zip(
                ("mean", "mwpm", "minimum", "maximum"), paper["y"], strict=True
            ):
                self.assertAlmostEqual(
                    shared.read_pct(y, paper["bounds"]), paper[key], places=10
                )
            for name in ("selection", "final"):
                groups = counts[str(d)][name]
                result = shared.analyze_split(d, groups)
                mn, mx = [
                    result[k + "_endpoint_pct_band"] for k in ("minimum", "maximum")
                ]
                n = result["n"]

                def rates(g):
                    return [100 * x / g["n"] for x in [*g["errors"], g["mwpm"]]]

                pairs = list(zip(rates(groups["novel"]), rates(groups["seen"])))
                feasible = []
                gaps = []
                for i in range(n + 1):
                    v = [a + (b - a) * i / n for a, b in pairs]
                    if (
                        abs(v[-1] - paper["mwpm"]) > paper["mwpm_tol"]
                        or abs(sum(v[:3]) / 3 - paper["mean"]) > paper["mean_tol"]
                    ):
                        continue
                    low, high = min(v[:3]), max(v[:3])
                    gap = max(0, mn[0] - low, low - mn[1], mx[0] - high, high - mx[1])
                    gaps.append(gap)
                    if gap == 0:
                        feasible.append(i)
                self.assertEqual(
                    feasible,
                    [
                        i
                        for start, end in result["joint_feasible_seen_count_integer"]
                        for i in range(start, end + 1)
                    ],
                )
                self.assertGreaterEqual(
                    min(gaps) + 1e-12,
                    result["minimum_additional_endpoint_tolerance_pp"],
                )
                self.assertLess(
                    min(gaps) - result["minimum_additional_endpoint_tolerance_pp"],
                    0.0004,
                )

    def test_command_generates_json_and_lf_csv_in_requested_tempdir(self):
        root = shared.ROOT
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "metrics.json"
            env = dict(os.environ)
            subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(root / "scripts/yan_shared_coverage.py"),
                    "--output",
                    str(output),
                ],
                cwd=root,
                env=env,
                check=True,
            )
            data = json.loads(output.read_text())
            self.assertEqual(set(data["distances"]), {"3", "5"})
            csv_data = output.with_name("comparison.csv").read_bytes()
            self.assertIn(b"\n", csv_data)
            self.assertNotIn(b"\r\n", csv_data)
            self.assertEqual(csv_data.count(b"\n"), 7)

    def test_archived_selection_and_test_sets_have_expected_feasibility(self):
        counts = json.loads(shared.SOURCE.read_text())
        d3_selection = shared.analyze_split(3, counts["3"]["selection"])
        d3_test = shared.analyze_split(3, counts["3"]["final"])
        d5_selection = shared.analyze_split(5, counts["5"]["selection"])
        d5_test = shared.analyze_split(5, counts["5"]["final"])
        self.assertEqual(d3_selection["joint_feasible_fraction_components"], [])
        self.assertEqual(d5_selection["joint_feasible_fraction_components"], [])
        self.assertEqual(d3_test["joint_feasible_seen_count_integer"], [[47798, 47809]])
        self.assertEqual(d5_test["joint_feasible_seen_count_integer"], [])
        self.assertAlmostEqual(
            d5_test["minimum_additional_endpoint_tolerance_pp"], 0.04119833049
        )
        self.assertAlmostEqual(
            d3_selection["minimum_additional_endpoint_tolerance_pp"],
            0.013419267882882948,
        )
        self.assertAlmostEqual(
            d5_selection["minimum_additional_endpoint_tolerance_pp"],
            0.07608827076145497,
        )


if __name__ == "__main__":
    unittest.main()
