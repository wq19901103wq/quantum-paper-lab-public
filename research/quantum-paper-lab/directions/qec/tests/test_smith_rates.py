import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import smith_rates as smith


class SmithRatesTests(unittest.TestCase):
    def test_independent_small_code_enumeration(self):
        for item in smith.small_code_crosscheck():
            self.assertLess(item["max_entropy_difference"], 1e-14)

    def test_noise_ratio_readings_are_both_computed(self):
        qx_a, qz_a = smith.probabilities(0.2, "qz_over_qx_9")
        qx_b, qz_b = smith.probabilities(0.2, "qx_over_qz_9")
        self.assertAlmostEqual(qz_a / qx_a, 9, places=12)
        self.assertAlmostEqual(qx_b / qz_b, 9, places=12)
        self.assertAlmostEqual(qx_a + qz_a - qx_a * qz_a, 0.2, places=14)
        self.assertAlmostEqual(qx_b + qz_b - qx_b * qz_b, 0.2, places=14)

    def test_single_physical_bit_is_hashing_rate(self):
        for ratio in ("qz_over_qx_9", "qx_over_qz_9"):
            for p in (0.01, 0.1, 0.24):
                self.assertAlmostEqual(
                    smith.repetition_rate(1, p, ratio),
                    smith.hashing_rate(p, ratio),
                    places=14,
                )

    def test_coordinate_fit_and_reference_extent(self):
        intercept, slope = smith.fit_x_ticks()
        for x, p in zip(smith.TICKS_X, smith.TICKS_P):
            self.assertAlmostEqual(intercept + slope * x, p, delta=1.5e-5)
        self.assertEqual(len(smith.paper_coordinates()), 766)
        self.assertEqual(int(smith.paper_coordinates()[-1]["x"]), 4866)

    def test_both_threshold_sets_and_rule_of_thumb_are_reported(self):
        result = smith.calculate()
        self.assertEqual(
            set(result["interpretations"]), {"qz_over_qx_9", "qx_over_qz_9"}
        )
        self.assertTrue(
            result["caption_judgment"]["best_threshold_within_tolerance"][
                "qx_over_qz_9"
            ]
        )
        self.assertFalse(
            result["caption_judgment"]["best_threshold_within_tolerance"][
                "qz_over_qx_9"
            ]
        )
        self.assertTrue(
            all(
                result["caption_judgment"][
                    "hashing_is_strictly_below_claimed_bound"
                ].values()
            )
        )
        for name, data in result["interpretations"].items():
            self.assertEqual(len(data["length_roots"]), 33)
            self.assertTrue(0 < data["hashing_threshold"] < 0.30)
            self.assertTrue(0 < data["best_threshold"] < 0.30)
            self.assertAlmostEqual(
                result["rule_of_thumb"][name]["one_over_physical_pz"],
                1 / result["rule_of_thumb"][name]["physical_pz_at_best_threshold"],
                places=10,
            )
            self.assertEqual(data["right_plot_clip_marker"]["x"], smith.PLOT_RIGHT)
            self.assertTrue(any(r["outside_right_plot"] for r in data["coordinates"]))
        ordered = result["interpretations"]["qx_over_qz_9"]
        self.assertEqual(ordered["by_range"]["all"]["best_within"], 766)
        self.assertEqual(ordered["best_m_at_threshold"], 33)
        self.assertEqual(ordered["by_range"]["frame"]["vertices"], 765)
        self.assertFalse(result["paper_reproduced"])

    def test_cli_outputs_json_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "replay/smith-rates/metrics.json"
            smith.write_results(output, smith.calculate())
            loaded = json.loads(output.read_text())
            with output.with_name("comparison.csv").open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(loaded["reference_coordinate_count"], 766)
            self.assertEqual(len(rows), 1532)
            self.assertEqual(sum(r["right_clip_boundary"] == "True" for r in rows), 2)
            self.assertEqual(
                loaded["interpretations"]["qz_over_qx_9"]["right_plot_clip_marker"][
                    "x"
                ],
                smith.PLOT_RIGHT,
            )


if __name__ == "__main__":
    unittest.main()
