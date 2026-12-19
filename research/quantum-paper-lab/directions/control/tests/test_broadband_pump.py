import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import broadband_pump


class BroadbandPumpTest(unittest.TestCase):
    def test_continuous_model_matches_archived_bandwidths_and_peaks(self):
        for figure, expected in (
            (
                5,
                (
                    5.9966657402,
                    8.7086164228,
                    12.4643491607,
                    15.3153517753,
                    19.7989898732,
                ),
            ),
            (6, (1.2715558381, 2.6746417515, 4.2411575069, 5.3386445374, 6.9691134655)),
        ):
            actual = tuple(
                broadband_pump.bandwidth(figure, epsilon)
                for epsilon in broadband_pump.EPSILONS
            )
            for got, want in zip(actual, expected):
                self.assertAlmostEqual(got, want, places=8)

    def test_each_printed_value_has_an_independent_pump_interval(self):
        metrics, _ = broadband_pump.run()
        self.assertEqual(metrics["summary"]["groups_with_common_pump"], 3)
        self.assertEqual(metrics["summary"]["groups_total"], 5)
        self.assertEqual(
            [g["common_pump_exists"] for g in metrics["groups"]],
            [True, True, True, False, False],
        )
        for group in metrics["groups"][:3]:
            common = group["common_epsilon_interval"]
            self.assertLessEqual(common[0], common[1])
            for constraint in group["constraints"]:
                lo, hi = constraint["epsilon_interval"]
                self.assertLessEqual(lo, common[0])
                self.assertGreaterEqual(hi, common[1])

    def test_disjoint_groups_report_conflicting_constraints(self):
        metrics, _ = broadband_pump.run()
        self.assertEqual(
            [
                [(p["left"], p["right"]) for p in g["pairwise_conflicts"]]
                for g in metrics["groups"]
            ],
            [
                [],
                [],
                [],
                [
                    ("fig5_bandwidth", "fig6_bandwidth"),
                    ("fig5_peak", "fig6_bandwidth"),
                    ("fig6_bandwidth", "fig6_peak"),
                ],
                [
                    ("fig5_bandwidth", "fig5_peak"),
                    ("fig5_bandwidth", "fig6_bandwidth"),
                    ("fig5_bandwidth", "fig6_peak"),
                    ("fig5_peak", "fig6_bandwidth"),
                    ("fig6_bandwidth", "fig6_peak"),
                ],
            ],
        )

    def test_protocol_against_archived_results(self):
        source = (
            Path(__file__).resolve().parents[1] / "results/broadband-20261214/text.csv"
        )
        with source.open() as f:
            original = {
                (int(r["series"]), r["model"], float(r["x"])): r
                for r in csv.DictReader(f)
                if r["series"] in ("5", "6")
            }
        _, rows = broadband_pump.run()
        self.assertEqual(len(original), len(rows))
        for r in rows:
            fig = r["figure"]
            ref = original[fig, r["metric"], r["nominal_epsilon"]]
            self.assertEqual(r["old_tolerance"], float(ref["tolerance"]))
            self.assertEqual(r["printed"], float(ref["paper"]))
            self.assertAlmostEqual(
                r["at_nominal_epsilon"], float(ref["calculated"]), places=10
            )
            self.assertEqual(str(r["old_pass"]), ref["within"])
            for eps, target in zip(r["epsilon_interval"], r["rounding_interval"]):
                omega = target / 2 if r["metric"] == "bandwidth" else 0
                wanted = 0.51 if omega else min(target, 1)
                # Algebraically equivalent closed forms using the ratio 2e/(1+e²+w²).
                u = 2 * eps / (1 + eps**2 + omega**2)
                self.assertAlmostEqual(
                    (1 + (u if fig == 5 else u * u)) / 2, wanted, places=12
                )

    def test_nominal_pump_comparison_keeps_old_tolerance_result(self):
        metrics, rows = broadband_pump.run()
        self.assertEqual(
            (
                metrics["summary"]["old_fixed_pump_checks_passed"],
                metrics["summary"]["old_fixed_pump_checks_total"],
            ),
            (11, 20),
        )
        self.assertAlmostEqual(rows[0]["delta_at_nominal"], 0.1966657402, places=8)
        self.assertAlmostEqual(rows[1]["delta_at_nominal"], -0.0009900990, places=8)


if __name__ == "__main__":
    unittest.main()
