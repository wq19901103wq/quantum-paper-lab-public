import csv
import json
from decimal import Decimal as D, localcontext
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "broadband_joint.py"


class BroadbandJointTest(unittest.TestCase):
    def test_model_endpoints_and_old_comparisons(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(target)], check=True)
            data = json.loads(target.read_text(encoding="utf-8"))
            self.assertTrue(target.with_name("comparison.csv").is_file())
        self.assertEqual(data["summary"]["nominal_peak_checks_passed"], 10)
        self.assertEqual(data["summary"]["nominal_bandwidth_checks_passed_at_0.51"], 1)
        self.assertEqual(data["summary"]["step_0.1_checks_passed"], 10)
        self.assertAlmostEqual(data["groups"][0]["nominal"]["5"]["calculated_bandwidth_at_0.51"], 5.99666574022598, places=11)
        self.assertAlmostEqual(data["groups"][4]["nominal"]["6"]["calculated_bandwidth_at_0.51"], 6.969113465493595, places=11)

    def test_shared_peak_pump_and_joint_threshold_outer_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(target)], check=True)
            data = json.loads(target.read_text(encoding="utf-8"))
        expected = (
            (0.087261988819, 0.113237011459),
            (0.191806070183, 0.201512754624),
            (0.396736747875, 0.400276279467),
            (0.593070039596, 0.609507853979),
            (0.999955279641, 1.0),
        )
        for group, (lo, hi) in zip(data["groups"], expected):
            self.assertAlmostEqual(group["common_pump_interval"][0], lo, places=10)
            self.assertAlmostEqual(group["common_pump_interval"][1], hi, places=10)
        bound = data["all_five_joint_threshold_outer_bound"]
        self.assertEqual(bound["lower"]["source"], "6/1.0 lower")
        self.assertEqual(bound["upper"]["source"], "5/0.4 upper")
        self.assertAlmostEqual(bound["lower"]["value"], 0.5106075770891714, places=13)
        self.assertAlmostEqual(bound["upper"]["value"], 0.5101875199747299, places=13)
        self.assertAlmostEqual(bound["width"], -0.0004200571144414855, places=13)
        self.assertFalse(bound["nonempty_necessary_condition"])
        self.assertIn("not sufficient", bound["interpretation"])

    def test_same_pump_endpoints_against_closed_forms(self):
        # Independent inverse using z=2e/(1+e^2+w^2); F5=(1+z)/2, F6=(1+z^2)/2.
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(target)], check=True)
            data = json.loads(target.read_text(), parse_float=D)
        source = SCRIPT.parents[1] / "results/broadband-20261214/text.csv"
        with source.open() as f:
            ref = {(r["series"], r["model"], D(r["x"])): r for r in csv.DictReader(f)}

        def inverse(figure, value):
            if value >= 1:
                return D(1)
            z = 2*value-1
            if figure == "6":
                z = z.sqrt()
            return z/(1 + (1-z*z).sqrt())

        with localcontext() as ctx:
            ctx.prec = 50
            self.assertEqual(len(data["groups"]), 5)
            for group in data["groups"]:
                e = group["nominal_epsilon"]
                limits = []
                for fig in ("5", "6"):
                    peak, width = (ref[fig, key, e] for key in ("peak", "bandwidth"))
                    p, tol = D(peak["paper"]), D(peak["tolerance"])
                    self.assertEqual(p, group["paper"][fig]["peak"])
                    self.assertEqual(D(width["paper"]), group["paper"][fig]["bandwidth"])
                    limits.append((inverse(fig, p-tol), inverse(fig, p+tol)))
                low, high = max(a for a, _ in limits), min(b for _, b in limits)
                for pump, bound in zip((low, high), group["common_pump_interval"]):
                    self.assertLess(abs(pump-bound), D("1e-11"))
                r = group["paired_width5"]
                w = D(width["paper"])
                for pump, w6, w5 in zip((high, low), (w-D(".05"), w+D(".05")), r["range"]):
                    z5 = 2*pump/(1+pump*pump+(w5/2)**2)
                    z6 = 2*pump/(1+pump*pump+(w6/2)**2)
                    self.assertLess(abs(z5-z6*z6), D("1e-12"))
                self.assertEqual(r["overlap"], e < D(".6"))
            self.assertTrue(data["groups"][3]["joint_threshold_outer_bound"]["nonempty_necessary_condition"])
            self.assertGreater(data["groups"][3]["paired_width5"]["gap"], D(".19"))
            self.assertGreater(data["groups"][4]["paired_width5"]["gap"], D(".33"))

    def test_csv_rows_and_old_grid_endpoint_values(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "metrics.json"
            subprocess.run([sys.executable, "-B", str(SCRIPT), "--output", str(target)], check=True)
            with target.with_name("comparison.csv").open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["paper_peak"], "0.6")
        self.assertAlmostEqual(float(rows[0]["peak_delta"]), -0.000990099009900991, places=13)
        self.assertAlmostEqual(float(rows[-1]["bandwidth_delta_at_0.51"]), 0.16911346549359507, places=12)


if __name__ == "__main__":
    unittest.main()
