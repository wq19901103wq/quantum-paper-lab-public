"""Offline standard-library tests for the Zen independent channel scan."""
import csv
import itertools
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import zen_channels as zc
import zen_fault_orders as zf


class ZenChannelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = zc.run()
        cls.rules = {r["id"]: r for r in cls.result["rules"]}

    def test_matches_all_saved_baseline_points_and_probes(self):
        baseline = self.rules["after/after/joint"]
        saved = json.loads(zf.SAVED.read_text())
        for mode in ("flag", "msmt"):
            for actual, old in zip(baseline["modes"][mode]["points"], saved[mode]["points"]):
                self.assertAlmostEqual(actual["exact"] / old["exact"], 1, places=12)
                self.assertAlmostEqual(actual["acceptance"], old["acceptance"], places=13)
                self.assertEqual(actual["within_tolerance"], old["within_tolerance"])
            for actual, old in zip(baseline["modes"][mode]["low_p"], saved[mode]["low_p"]):
                self.assertAlmostEqual(actual["exact"] / old["exact"], 1, places=12)
        self.assertAlmostEqual(baseline["ratio"], 4.302300114177725, places=11)

    def test_positive_convolution_against_explicit_paths(self):
        offsets = [{0: 1, 1: 2}, {1: 1, 2: 2}, {0: 1, 3: 2}]
        for p in (0, .03, .5, 1):
            expected = [0.] * 4
            choices = []
            for counts in offsets:
                options = [(0, 1-p)]
                options += [(s, p*n/sum(counts.values())) for s, n in counts.items()]
                choices.append(options)
            for path in itertools.product(*choices):
                sig, prob = 0, 1.
                for s, weight in path:
                    sig ^= s
                    prob *= weight
                expected[sig] += prob
            actual = zc.distribution(offsets, p, 2)
            for a, b in zip(actual, expected):
                self.assertAlmostEqual(a, b, places=14)
            self.assertAlmostEqual(sum(actual), 1, places=14)
        with self.assertRaises(ValueError):
            zc.distribution(offsets, -.1, 2)

    def test_h_locations_and_channel_counts(self):
        fig = json.loads(zf.FIG.read_text())
        words = json.loads(zf.TABLE.read_text())["code_generators"]["Surface-17"]
        zs = [w for w in words if "Z" in w]
        for mode in ("flag", "msmt"):
            for cx in zc.CX:
                after = zc.channels(fig[mode], mode, zs, "after", "after", cx)
                before = zc.channels(fig[mode], mode, zs, "before", "before", cx)
                self.assertEqual(after, before)  # isotropic H commutes with its noise
                # Every start-H label has zero tracked signature, even for flags.
                self.assertTrue(all(c == {0: 3} for c in after[:4]))
                self.assertTrue(all(sum(c.values()) in (3, 15) for c in after))
                no_h = zc.channels(fig[mode], mode, zs, "ideal", "ideal", cx)
                self.assertEqual(len(no_h), len(fig[mode]["cx"]) * (1 if cx == "joint" else 2))
                # End-H noise reaches only ignored msmt readouts; no data or flags.
                if mode == "msmt":
                    self.assertTrue(all(c == {0: 3} for c in after[-4:]))

    def test_scan_is_complete_and_no_rule_simultaneously_passes(self):
        self.assertEqual(len(self.rules), 32)
        self.assertEqual(self.result["simultaneous_pass"], [])
        for rule in self.rules.values():
            self.assertFalse(rule["simultaneous_pass"])
            for mode in ("flag", "msmt"):
                data = rule["modes"][mode]
                self.assertEqual(len(data["points"]), 20)
                self.assertTrue(data["order_pass"])
                expected = 0 if rule["cx"] == "legs" else (13 if mode == "flag" else 20)
                self.assertEqual(data["passed_points"], expected)
                ref = self.rules["after/after/" + rule["cx"]]["modes"][mode]
                # This compares Q, not the potentially changed acceptance A.
                for a, b in zip(data["points"], ref["points"]):
                    self.assertAlmostEqual(a["exact"] / b["exact"], 1, places=12)

    def test_json_csv_in_same_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "nested" / "metrics.json"
            zc.write_output(self.result, output)
            self.assertEqual(len(json.loads(output.read_text())["rules"]), 32)
            with output.with_name("comparison.csv").open(newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1280)
            self.assertTrue(all(row["simultaneous_pass"] == "False" for row in rows))


if __name__ == "__main__":
    unittest.main()
