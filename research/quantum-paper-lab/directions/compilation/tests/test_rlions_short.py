"""Tests for the RLIonS 0.1 s reorder-distribution analysis (pure stdlib)."""

import importlib.util
import itertools
import json
import math
import os
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/rlions_short.py"
spec = importlib.util.spec_from_file_location("short", p)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def brute_force_hist(times, steps, opt, budget):
    """Enumerate every permutation with the true greedy selection rule."""
    n = len(times)
    hist = {}
    for perm in itertools.permutations(range(n)):
        cum = 0.0
        selected = []
        for idx in perm:
            if not selected:
                selected.append(idx)
                cum += times[idx]
            elif cum + times[idx] < budget:
                selected.append(idx)
                cum += times[idx]
            else:
                break
        gap = min(steps[i] for i in selected) - opt
        hist[gap] = hist.get(gap, 0) + 1
    return hist


def gen_case(seed, n, lo=0.045, hi=0.095):
    """Times in [lo, hi] so at most two rows fit under BUDGET=0.1."""
    rng = __import__("random").Random(seed)
    times = [round(rng.uniform(lo, hi), 4) for _ in range(n)]
    steps = [rng.randint(0, 4) for _ in range(n)]
    opt = min(steps)
    return times, steps, opt


class TestPairCounting(unittest.TestCase):
    def test_matches_brute_force(self):
        for seed in range(120):
            n = (seed % 6) + 2          # n in 2..7
            times, steps, opt = gen_case(seed, n)
            hist, denom = s.pair_count_histogram(times, steps, opt)
            self.assertEqual(denom, n * (n - 1))
            self.assertEqual(sum(hist.values()), denom)
            bhist = brute_force_hist(times, steps, opt, s.BUDGET)
            fact = math.factorial(n)
            for gap in set(hist) | set(bhist):
                self.assertAlmostEqual(
                    hist.get(gap, 0) / denom, bhist.get(gap, 0) / fact,
                    places=12, msg=f"seed={seed} gap={gap}")

    def test_exact_budget_edge(self):
        self.assertEqual(s.pair_count_histogram([.04, .06], [2, 1], 1), ({0: 1, 1: 1}, 2))

    def test_n1(self):
        hist, denom = s.pair_count_histogram([0.05], [3], 2)
        self.assertEqual(hist, {1: 1})
        self.assertEqual(denom, 1)

    def test_raises_when_three_rows_fit(self):
        with self.assertRaises(ValueError):
            s.pair_count_histogram([0.03, 0.03, 0.03], [1, 2, 3], 0, 0.1)

    def test_raises_negative_gap(self):
        with self.assertRaises(ValueError):
            s.pair_count_histogram([0.05], [1], 5)  # single row, gap -4

    def test_single_fast_second_row_only(self):
        # one very fast row fits a second; a third never fits
        times = [0.04, 0.045, 0.05, 0.095]
        steps = [4, 1, 3, 2]
        hist, denom = s.pair_count_histogram(times, steps, 0)
        bhist = brute_force_hist(times, steps, 0, s.BUDGET)
        self.assertEqual(sum(hist.values()), denom)
        fact = math.factorial(len(times))
        for gap in set(hist) | set(bhist):
            self.assertAlmostEqual(hist.get(gap, 0) / denom,
                                   bhist.get(gap, 0) / fact, places=12)


class TestAggregate(unittest.TestCase):
    def _problems(self):
        times1, steps1, opt1 = [0.045, 0.05, 0.095], [1, 2, 0], 0
        times2, steps2, opt2 = [0.046, 0.047, 0.09, 0.09], [3, 1, 2, 4], 1
        pp = [s.problem_distribution(times1, steps1, opt1),
              s.problem_distribution(times2, steps2, opt2)]
        for d in pp:
            self.assertAlmostEqual(sum(float(Fraction(c, d["denominator"]))
                                       for c in d["pair_count"].values()), 1.0)
            self.assertAlmostEqual(sum(d["category_prob"]), 1.0)
        return pp

    def test_aggregate_vs_full_enumeration(self):
        resamples = 2
        pp = self._problems()
        agg, _ = s.aggregate_stats(pp, resamples)
        n_events = len(pp) * resamples

        # brute force: enumerate every assignment of a gap to each resample
        events = []
        for d in pp:
            items = [(int(g), Fraction(c, d["denominator"]))
                     for g, c in sorted(d["pair_count"].items(),
                                        key=lambda kv: int(kv[0]))]
            for _ in range(resamples):
                events.append(items)
        exp_count = [Fraction(0)] * 4
        exp_sq_count = [Fraction(0)] * 4
        exp_gap = Fraction(0)
        exp_gap_sq = Fraction(0)
        for combo in itertools.product(*events):
            w = Fraction(1)
            gaps = []
            for gap, prob in combo:
                w *= prob
                gaps.append(gap)
            cnt = [0, 0, 0, 0]
            for g in gaps:
                cnt[0 if g == 0 else 1 if g == 1 else 2 if g == 2 else 3] += 1
            total_gap = sum(gaps)
            for c in range(4):
                exp_count[c] += w * cnt[c]
                exp_sq_count[c] += w * cnt[c] * cnt[c]
            exp_gap += w * total_gap
            exp_gap_sq += w * total_gap * total_gap

        for c in range(4):
            mean_pct = 100 * exp_count[c] / n_events
            var_pct = (100 / n_events) ** 2 * (exp_sq_count[c] -
                                               exp_count[c] ** 2)
            self.assertAlmostEqual(agg["expected_percent"][c],
                                   float(mean_pct), places=10)
            self.assertAlmostEqual(agg["std_percent"][c],
                                   float(math.sqrt(var_pct)), places=10)
        mean_avg = exp_gap / n_events
        var_avg = exp_gap_sq / (n_events ** 2) - (exp_gap / n_events) ** 2
        self.assertAlmostEqual(agg["expected_avg_gap"], float(mean_avg),
                               places=12)
        self.assertAlmostEqual(agg["std_avg_gap"], float(math.sqrt(var_avg)),
                               places=12)

    def test_exact_marginal_matches_moments(self):
        resamples = 3
        pp = self._problems()
        agg, dist = s.aggregate_stats(pp, resamples)
        polys = s.exact_count_distributions(dist, resamples)
        for c, poly in enumerate(polys):
            mean, std = s.poly_mean_std(poly)
            self.assertAlmostEqual(mean, agg["expected_count"][c], places=8)
            self.assertAlmostEqual(std * 100 / agg["n_events"],
                                   agg["std_percent"][c], places=8)
        self.assertEqual(len(polys[0]), len(pp) * resamples + 1)

    def test_total_gap_poly_matches_enumeration(self):
        resamples = 2
        pp = self._problems()
        agg, _ = s.aggregate_stats(pp, resamples)
        poly, clipped = s.total_gap_distribution_stdlib(pp, resamples, 10_000)
        self.assertEqual(clipped, 0.0)
        mean, std = s.poly_mean_std(poly)
        n_events = len(pp) * resamples
        self.assertAlmostEqual(mean / n_events, agg["expected_avg_gap"],
                               places=10)
        self.assertAlmostEqual(std / n_events, agg["std_avg_gap"],
                               places=10)
        # probabilities sum to 1
        self.assertAlmostEqual(sum(poly), 1.0, places=12)


class TestComparison(unittest.TestCase):
    def test_cells(self):
        pp = [s.problem_distribution([0.045, 0.05, 0.095], [1, 2, 0], 0)]
        agg, _ = s.aggregate_stats(pp, 5)
        cells = s.build_cells(agg["expected_percent_frac"],
                              Fraction(agg["expected_avg_gap_frac"]))
        self.assertEqual(len(cells), 5)
        self.assertEqual([c["metric"] for c in cells], list(s.METRICS_KEYS))
        for c in cells:
            self.assertEqual(c["row"], 0)
            self.assertEqual(c["seconds"], 0.1)
            self.assertTrue(s.math.isfinite(c["paper"]))
            self.assertTrue(s.math.isfinite(c["actual"]))
            self.assertIn(c["within_paper"], (True, False))


class TestCLI(unittest.TestCase):
    def _write_upstream(self, root):
        data_dir = root / "Data" / "qv6_long"
        rl_dir = data_dir / "rlions"
        sat_dir = data_dir / "sat"
        rl_dir.mkdir(parents=True)
        sat_dir.mkdir(parents=True)
        rows = []
        problems = {
            "prob_a": ([0.045, 0.05, 0.095], [1, 2, 0], []),
            "prob_b": ([0.046, 0.047, 0.09, 0.09], [3, 1, 2, 4], [0]),
        }
        for name, (times, steps, movements) in problems.items():
            for k, (t, stp) in enumerate(zip(times, steps)):
                rows.append(["rlions", name, k, f"{t}", "True", stp])
            (sat_dir / f"{name}.json").write_text(
                json.dumps({"compiler_movements": movements,
                            "name": name}), encoding="utf-8")
        header = ["agent", "problem_name", "rollouts", "time", "solved",
                  "steps"]
        with (rl_dir / "long-qv6-qvls_x_50_b_fd_l4.csv").open(
                "w", newline="", encoding="utf-8") as f:
            writer = __import__("csv").writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)
        return root

    def test_pipeline_and_replay(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            upstream = self._write_upstream(root / "upstream")
            out1 = root / "r1" / "metrics.json"
            rc = s.main(["--upstream", str(upstream), "--output", str(out1),
                         "--resamples", "5", "--allow-sha-mismatch"])
            self.assertEqual(rc, 0)
            m1 = json.loads(out1.read_text(encoding="utf-8"))
            self.assertFalse(m1["paper_reproduced"])
            self.assertEqual(m1["aggregate"]["n_events"], 2 * 5)
            csv_path = out1.parent / "comparison.csv"
            self.assertTrue(csv_path.exists())
            lines = csv_path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0],
                             "row,method,seconds,metric,paper,actual,"
                             "old_local,delta_paper,delta_old_local,"
                             "within_paper,within_old_local")
            self.assertEqual(len(lines), 6)   # header + 5 cells
            self.assertFalse(csv_path.read_bytes().endswith(b"\r"))
            self.assertTrue(csv_path.read_bytes().endswith(b"\n"))

            # no NaN anywhere (including nested lists/dicts)
            self.assertTrue(s._finite(m1))

            # replay recomputes the same aggregate without upstream
            out2 = root / "r2" / "metrics.json"
            s.main(["--replay", str(out1), "--output", str(out2)])
            m2 = json.loads(out2.read_text(encoding="utf-8"))
            self.assertEqual(m2["aggregate"]["expected_percent"],
                             m1["aggregate"]["expected_percent"])
            self.assertEqual(m2["aggregate"]["expected_avg_gap"],
                             m1["aggregate"]["expected_avg_gap"])
            self.assertEqual(m2["comparison"]["cells"],
                             m1["comparison"]["cells"])
            self.assertEqual(m1, m2)
            self.assertTrue(s._finite(m2))

    def test_stdout_no_nan(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            upstream = self._write_upstream(root / "upstream")
            out1 = root / "m.json"
            s.main(["--upstream", str(upstream), "--output", str(out1),
                    "--resamples", "5", "--allow-sha-mismatch"])
            text = out1.read_text(encoding="utf-8")
            self.assertNotIn("nan", text, "metrics.json must not contain NaN")
            self.assertNotIn("NaN", text)
            self.assertNotIn("Infinity", text)

    def test_replay_rejects_missing_pair_count(self):
        with tempfile.TemporaryDirectory() as td:
            bad = {"per_problem": [{"n_rows": 3}]}
            with self.assertRaises(ValueError):
                s.replay_per_problem(bad)


class TestPoly(unittest.TestCase):
    def test_first_cdf_crossing(self):
        self.assertEqual(s.poly_quantiles([1., 0., 0.]), {.025: 0, .975: 0})
        self.assertEqual(s.poly_quantiles([.025, .9, .075, 0.]), {.025: 0, .975: 2})
        self.assertEqual(s.poly_quantiles([0., 1., 0.]), {.025: 1, .975: 1})

    def test_power_equals_repeated_product(self):
        base = [0.3, 0.5, 0.2]
        for exp in (1, 2, 3, 5, 8, 11):
            by_power = s.poly_power(base, exp)
            by_repeat = [1.0]
            for _ in range(exp):
                by_repeat = s.poly_convolve(by_repeat, base)
            self.assertEqual(len(by_power), len(by_repeat))
            for a, b in zip(by_power, by_repeat):
                self.assertAlmostEqual(a, b, places=12)

    def test_convolution_matches_naive(self):
        a = [1.0, 2.0, 3.0]
        b = [0.5, -1.0]
        out = s.poly_convolve(a, b)
        self.assertEqual(out, [0.5, 0.0, -0.5, -3.0])


class TestFenwick(unittest.TestCase):
    def test_prefix(self):
        f = s.Fenwick(5)
        for i in (1, 3, 3, 5):
            f.add(i, 1)
        self.assertEqual(f.prefix(0), 0)
        self.assertEqual(f.prefix(1), 1)
        self.assertEqual(f.prefix(2), 1)
        self.assertEqual(f.prefix(3), 3)
        self.assertEqual(f.prefix(5), 4)


if __name__ == "__main__":
    unittest.main()
