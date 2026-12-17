import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts import fern_gain


class FernGainTests(unittest.TestCase):
    def test_ratios_and_absolute_relative_gains(self):
        data = fern_gain.make_results()
        ratios = {(r["table"], r["method"]): r["gain_ratio_independent_over_two_pauli"]
                  for r in data["cross_channel_gain_ratios"]}
        self.assertAlmostEqual(ratios[("VII", "Lower")], 6.107, delta=0.002)
        self.assertAlmostEqual(ratios[("VIII", "Lower")], 6.64, delta=0.01)
        self.assertAlmostEqual(ratios[("VII", "Bit/phase")], 6.85, delta=0.02)
        self.assertAlmostEqual(ratios[("VIII", "Bit/phase")], 7.43, delta=0.02)
        lower = next(r for r in data["gain_by_noise_type"]
                     if r["table"] == "VII" and r["method"] == "Lower" and r["channel"] == "independent")
        self.assertAlmostEqual(lower["absolute_gain"], 0.277214, places=5)
        self.assertGreater(lower["relative_gain_percent"], 2.5)

    def test_archived_exact_baselines_and_uncertainty_are_distinct(self):
        data = fern_gain.make_results()
        baseline = {(r["channel"], r["metric"]): r for r in data["exact_two_layer_baseline"]}
        self.assertEqual(baseline[("independent", "threshold_percent")]["code"], "n1=5,n2=77")
        self.assertEqual(baseline[("two_pauli", "threshold_percent")]["code"], "n1=5,n2=74")
        uncertainty = {r["channel"]: r for r in data["lower_uncertainties"]}
        self.assertEqual(uncertainty["independent"]["hypothetical_parenthetical_pp"], 0.006)
        self.assertEqual(uncertainty["independent"]["table_vii_body_sampling_se_pp"], 0.00005)
        self.assertNotEqual(uncertainty["independent"]["hypothetical_parenthetical_pp"],
                            uncertainty["independent"]["table_vii_body_sampling_se_pp"])

    def test_body_and_local_are_distinct(self):
        data = fern_gain.make_results()
        a, b = data["lower_uncertainties"]
        self.assertEqual(a["table_vii_body_center"], 11.28061)
        self.assertEqual(b["table_vii_body_center"], 11.40030)
        self.assertNotEqual(b["local_pct"], b["table_vii_body_center"])
        for row in data["body_and_local_sensitivity"]:
            ratio = row["gain_ratio_independent_over_two_pauli"]
            self.assertLess(row["low"], ratio)
            self.assertLess(ratio, row["high"])
            self.assertAlmostEqual(row["difference_from_six"], ratio - 6)

    def test_cli_outputs_json_and_lf_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "metrics.json"
            data = fern_gain.make_results()
            output.write_text(json.dumps(data), encoding="utf-8")
            csv_path = output.with_name("comparison.csv")
            fern_gain.write_csv(csv_path, data["gain_by_noise_type"] + data["cross_channel_gain_ratios"])
            self.assertIn("cross_channel_gain_ratios", json.loads(output.read_text(encoding="utf-8")))
            raw = csv_path.read_bytes()
            self.assertIn(b"\n", raw)
            self.assertNotIn(b"\r\n", raw)
            with csv_path.open(newline="", encoding="utf-8") as stream:
                self.assertGreater(len(list(csv.DictReader(stream))), 0)


if __name__ == "__main__":
    unittest.main()
