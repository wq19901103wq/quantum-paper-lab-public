import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import yan_coverage_shift as y


class CoverageShiftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.counts = json.loads((y.SOURCE / "counts.json").read_text())

    def test_measured_mixture_reproduces_recorded_means(self):
        for d in (3, 5):
            r = y.derive(d, self.counts[str(d)])
            self.assertAlmostEqual(
                r["observed_seen_fraction"], r["observed_seen_count"] / r["selection_n"]
            )
            self.assertIsNotNone(r["common_feasible_p"])

    def test_constraints_jointly_apply_mlp_mwpm_and_seed_range(self):
        for d in (3, 5):
            r = y.derive(d, self.counts[str(d)])
            lo, hi = r["common_feasible_p"]
            self.assertTrue(
                all(
                    a - 1e-12 <= lo <= hi <= b + 1e-12
                    for a, b in [
                        r["mean_band_p"],
                        r["mwpm_band_p"],
                        *r["per_seed_range_bands_p"],
                    ]
                )
            )

    def test_sample_already_inside_band(self):
        from unittest.mock import patch

        with patch.object(y, "linear_band", return_value=(0.0, 1.0)):
            self.assertEqual(
                y.derive(3, self.counts["3"])["nearest_sample_count_change"], 0
            )

    def test_observed_errors_and_integer_endpoints(self):
        for d, mean, expected in [
            (3, 1.82, [47881, 47996]),
            (5, 8.928, [10917, 11874]),
        ]:
            j = self.counts[str(d)]
            count = sum(sum(g["errors"]) for g in j["selection"].values())
            self.assertAlmostEqual(count / 1500, mean)
            self.assertEqual(y.derive(d, j)["feasible_seen_count_integer"], expected)

    def test_integer_count_shift_is_nearest_feasible(self):
        for d in (3, 5):
            r = y.derive(d, self.counts[str(d)])
            a, b = r["feasible_seen_count_integer"]
            delta = r["nearest_sample_count_change"]
            self.assertIn(r["observed_seen_count"] + delta, range(a, b + 1))
            if delta < 0:
                self.assertEqual(abs(delta), r["observed_seen_count"] - b)
            elif delta > 0:
                self.assertEqual(delta, a - r["observed_seen_count"])
            else:
                self.assertTrue(a <= r["observed_seen_count"] <= b)

    def test_unavailable_constraint_returns_no_interval(self):
        self.assertIsNone(y.intersect([None, (0.0, 1.0)]))
        self.assertIsNone(y.intersect([None, None]))
        self.assertIsNone(y.linear_band(0, 0, 1, 2))


if __name__ == "__main__":
    unittest.main()
