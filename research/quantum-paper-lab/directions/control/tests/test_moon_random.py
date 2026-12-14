"""Tests for the Moon AutoDot uniform random-search baseline (moon_random.py)."""
import csv
import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

s = importlib.util.spec_from_file_location(
    "moon_random", Path(__file__).resolve().parents[1] / "scripts/moon_random.py"
)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)

# Exact per-seed values produced by the fixed Mersenne-Twister seeds.  They are
# asserted here to pin reproducibility of the pure standard-library model.
EXPECTED = {
    424242: {"peak_passed": 139, "no_peak": 361, "poor": 112, "nice": 27},
    424243: {"peak_passed": 118, "no_peak": 382, "poor": 92, "nice": 26},
    424244: {"peak_passed": 136, "no_peak": 364, "poor": 98, "nice": 38},
    424245: {"peak_passed": 145, "no_peak": 355, "poor": 107, "nice": 38},
    424246: {"peak_passed": 138, "no_peak": 362, "poor": 104, "nice": 34},
}
TOTAL_PEAK = sum(e["peak_passed"] for e in EXPECTED.values())          # 676
TOTAL_NICE = sum(e["nice"] for e in EXPECTED.values())                 # 163


def assert_finite(obj):
    if isinstance(obj, float):
        assert math.isfinite(obj), obj
    elif isinstance(obj, dict):
        for v in obj.values():
            assert_finite(v)
    elif isinstance(obj, list):
        for v in obj:
            assert_finite(v)


class Tests(unittest.TestCase):
    def test_peak_check_strict_bounds(self):
        self.assertTrue(m.mock_peak_check(-500, -500))
        self.assertFalse(m.mock_peak_check(-1000.0, -500))
        self.assertFalse(m.mock_peak_check(0.0, -500))
        self.assertFalse(m.mock_peak_check(-500, -1000.0))
        self.assertFalse(m.mock_peak_check(-500, 0.0))
        self.assertFalse(m.mock_peak_check(-500, 500.0))
        self.assertFalse(m.mock_peak_check(500.0, -500))

    def test_score_and_zero_distance(self):
        dist = math.hypot(-600 - m.TARGET[0], -350 - m.TARGET[1])
        self.assertAlmostEqual(m.score_at(-600, -350), m.SCORE_SCALE / dist)
        with self.assertRaises(ValueError):
            m.score_at(-500, -250)

    def test_linear_quantile(self):
        self.assertEqual(m.linear_quantile([0, 10], 0.85), 8.5)
        self.assertEqual(m.linear_quantile([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(m.linear_quantile([3], 0.85), 3.0)
        self.assertEqual(m.linear_quantile([2, 4], 0.0), 2.0)
        self.assertEqual(m.linear_quantile([2, 4], 1.0), 4.0)
        v = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0]
        self.assertEqual(m.linear_quantile(v, 0.85), 9.5)
        with self.assertRaises(ValueError):
            m.linear_quantile([], 0.85)
        with self.assertRaises(ValueError):
            m.linear_quantile([1.0, 2.0], 1.5)

    def test_decide_stage(self):
        self.assertEqual(m.decide_stage(5.0, [], first=True), (2, None))
        self.assertEqual(m.decide_stage(5.0, []), (3, 0.001))
        self.assertEqual(m.decide_stage(0.0005, [1.0]), (2, 0.001))
        self.assertEqual(m.decide_stage(5.0, [1.0, 2.0, 3.0]), (3, 0.001))
        hist = list(range(1, 12))  # 11 previous peak scores
        self.assertEqual(m.decide_stage(10.0, hist), (3, 9.5))
        self.assertEqual(m.decide_stage(9.0, hist), (2, 9.5))

    def test_first_investigation_no_history(self):
        for seed in EXPECTED:
            r = m.run_round(1, seed, 500)
            first_peak = next(t for t in r["trials"] if t["peak_passed"])
            if first_peak["iteration"] == 0:
                self.assertEqual(first_peak["stage"], 2)
                self.assertIsNone(first_peak["threshold"])
            else:
                self.assertEqual(first_peak["stage"], 3)
                self.assertEqual(first_peak["threshold"], 0.001)

    def test_round_reproducible_counts(self):
        for seed, exp in EXPECTED.items():
            r = m.run_round(1, seed, 500)
            self.assertEqual(r["peak_passed"], exp["peak_passed"])
            self.assertEqual(r["stage_counts"]["1_no_peak"], exp["no_peak"], (seed,))
            self.assertEqual(r["stage_counts"]["2_poor_region"], exp["poor"], (seed,))
            self.assertEqual(r["stage_counts"]["3_nice_region"], exp["nice"], (seed,))
            self.assertEqual(r["stage_counts"]["0_no_pinch"], 0)
            # denominator: every one of the 500 iterations ends in exactly one stage
            self.assertEqual(sum(r["stage_counts"].values()), 500)
            self.assertEqual(r["highres_stage_entries"], exp["nice"])

    def test_round_reproducible_draws(self):
        a = m.run_round(1, 424242, 500)
        b = m.run_round(1, 424242, 500)
        self.assertEqual([t["coord0"] for t in a["trials"]],
                         [t["coord0"] for t in b["trials"]])
        self.assertEqual([(t["score"], t["stage"]) for t in a["trials"]],
                         [(t["score"], t["stage"]) for t in b["trials"]])

    def test_trial_invariants(self):
        trials = [t for r in (m.run_round(i, s, 500)
                              for i, s in enumerate(m.DEFAULT_SEEDS, start=1))
                  for t in r["trials"]]
        self.assertEqual(len(trials), 2500)
        self.assertEqual(sum(1 for t in trials if t["peak_passed"]), TOTAL_PEAK)
        self.assertEqual(sum(1 for t in trials if t["stage"] == 3), TOTAL_NICE)
        self.assertEqual(sum(1 for t in trials if t["stage"] == 1),
                         sum(r["no_peak"] for r in EXPECTED.values()))
        for t in trials:
            if t["stage"] == 1:
                self.assertFalse(t["peak_passed"])
                self.assertIsNone(t["score"])
                self.assertIsNone(t["threshold"])
                self.assertIsNone(t["distance"])
            else:
                self.assertTrue(t["peak_passed"])
                self.assertIsNotNone(t["score"])
                assert_finite(t["score"])
            assert t["coord0"] == m.GATE_LOW or m.GATE_LOW < t["coord0"] < m.GATE_HIGH or t["coord0"] == m.GATE_HIGH
        # stage-2 entries with a quantile threshold must have score < threshold
        for t in trials:
            if t["stage"] == 2 and t["threshold"] is not None:
                self.assertLess(t["score"], t["threshold"])
            if t["stage"] == 3:
                self.assertIsNotNone(t["threshold"])
                self.assertGreaterEqual(t["score"], t["threshold"])

    def test_theoretical_peak_fraction(self):
        data, _ = m.run()
        tot = data["totals"]
        self.assertEqual(tot["iterations"], 2500)
        self.assertAlmostEqual(tot["peak_fraction_observed"],
                               tot["peak_passed"] / 2500)
        self.assertEqual(tot["peak_expected"], 625)
        assert_finite(tot["peak_z_score"])
        # binomial(2500, 1/4), 5-sigma band
        sd = math.sqrt(m.THEORETICAL_PEAK_FRACTION * (1 - m.THEORETICAL_PEAK_FRACTION) / 2500)
        self.assertLess(abs(tot["peak_fraction_observed"] - m.THEORETICAL_PEAK_FRACTION),
                        5 * sd + 1e-12)
        for r in data["rounds"]:
            self.assertEqual(r["peak_passed"], EXPECTED[r["seed"]]["peak_passed"])
            self.assertEqual(r["peak_expected"], 125)
            assert_finite(r["peak_z_score"])
            self.assertLess(abs(r["peak_fraction_observed"] - m.THEORETICAL_PEAK_FRACTION),
                            5 * math.sqrt(0.25 * 0.75 / 500) + 1e-12)

    def test_full_run_comparison(self):
        data, trials = m.run()
        rows = {r["round"]: r for r in data["comparison_rows"]}
        self.assertTrue(data["strategy_comparison_available"])
        self.assertEqual(rows["total"]["strategy_highres_stage_entries"], 249)
        self.assertEqual(rows["total"]["random_highres_stage_entries"], TOTAL_NICE)
        self.assertEqual(rows["total"]["random_peak_passed"], TOTAL_PEAK)
        stored_strategy = {1: 45, 2: 42, 3: 58, 4: 50, 5: 54}
        for i in range(1, 6):
            self.assertEqual(rows[i]["strategy_highres_stage_entries"], stored_strategy[i])
            self.assertEqual(rows[i]["random_highres_stage_entries"],
                             EXPECTED[m.DEFAULT_SEEDS[i - 1]]["nice"])
        self.assertEqual(len(trials), 2500)
        assert_finite(data)

    def test_degraded_without_strategy_metrics(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertIsNone(m.load_strategy_metrics(results_dir=Path(td)))
            data, trials = m.run(results_dir=Path(td))
            self.assertFalse(data["strategy_comparison_available"])
            self.assertIsNone(data["comparison_rows"][0]["strategy_highres_stage_entries"])
            self.assertEqual(data["totals"]["highres_stage_entries"], TOTAL_NICE)
            self.assertEqual(len(trials), 2500)

    def test_outputs(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "metrics.json"
            m.main(["--output", str(out)])
            data = json.loads(out.read_text(encoding="utf-8"))
            self.assertIs(data["paper_reproduced"], False)
            self.assertEqual(data["totals"]["highres_stage_entries"], TOTAL_NICE)
            self.assertTrue(data["strategy_comparison_available"])
            self.assertEqual(data["trials_csv"], "trials.csv")
            self.assertEqual(data["comparison_csv"], "comparison.csv")
            assert_finite(data)

            comp = out.with_name("comparison.csv")
            txt = comp.read_text(encoding="utf-8")
            self.assertNotIn("\r", txt)
            self.assertEqual(len(txt.splitlines()), 7)  # header + 5 rounds + total
            with comp.open(newline="", encoding="utf-8") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[-1]["round"], "total")
            self.assertEqual(rows[-1]["strategy_highres_stage_entries"], "249")
            self.assertEqual(rows[-1]["random_highres_stage_entries"], str(TOTAL_NICE))
            self.assertEqual(rows[-1]["theoretical_peak_fraction"], "0.25")

            tr = out.with_name("trials.csv")
            ttxt = tr.read_text(encoding="utf-8")
            self.assertNotIn("\r", ttxt)
            self.assertEqual(len(ttxt.splitlines()), 2501)  # header + 2500 trials

            # paper device counts are listed separately and are not local counts
            ref = data["paper_reference"]
            self.assertEqual(data["paper_reproduced"], False)
            self.assertEqual(ref["supplement_table1"]["totals"]["device1_labellers"], [28, 37, 33])
            self.assertEqual(ref["supplement_table1"]["totals"]["device2_labellers"], [9, 26, 21])
            self.assertEqual(ref["figure5"]["device1"]["expected_hours_median"], 2.8)
            self.assertEqual(ref["figure5"]["device2"]["credible_80_percent_hours"], [0.9, 1.6])


if __name__ == "__main__":
    unittest.main()
