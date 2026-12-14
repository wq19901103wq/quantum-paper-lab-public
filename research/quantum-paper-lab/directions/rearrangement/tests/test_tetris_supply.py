import importlib.util
import itertools
import json
import math
import tempfile
import unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/tetris_supply.py"
s = importlib.util.spec_from_file_location("ts", p)
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
ROOT = Path(__file__).resolve().parents[1]


def brute_ge(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))


def brute_le(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))


class TestBinomialBeta(unittest.TestCase):
    """独立地用逐项枚举核对不完全贝塔实现的二项尾。"""

    def test_ge_matches_bruteforce(self):
        for n, p in [(10, 0.3), (20, 0.5), (5, 0.9), (40, 0.05), (30, 0.5), (200, 0.0018)]:
            for k in range(0, n + 1, 2):  # 抽查一半 k
                self.assertAlmostEqual(m.binom_ge(k, n, p), brute_ge(k, n, p), places=10)

    def test_le_matches_bruteforce(self):
        for n, p in [(10, 0.3), (20, 0.5), (40, 0.05), (200, 0.0018)]:
            for k in range(0, n + 1, 3):
                self.assertAlmostEqual(m.binom_le(k, n, p), brute_le(k, n, p), places=10)

    def test_tail_complement(self):
        for n, p in [(13, 0.25), (71, 0.7), (120, 0.0018)]:
            for k in range(1, n + 1):
                self.assertAlmostEqual(
                    m.binom_ge(k, n, p) + m.binom_le(k - 1, n, p), 1.0, places=10
                )

    def test_small_p_binomial_direct(self):
        # p 很小而 k 远大于均值的情形，另用逐项枚举刻对
        n, p = 500, 0.01
        for k in (5, 10, 15):
            self.assertAlmostEqual(m.binom_ge(k, n, p), brute_ge(k, n, p), places=8)


class TestArchivedConsistency(unittest.TestCase):
    """重建归档 28 点，逐一核对几何、不足概率、观测不足数与期望。"""

    @classmethod
    def setUpClass(cls):
        cls.metrics = json.loads(
            (ROOT / "results/tetris-fig3-20261211/metrics.json").read_text("utf-8")
        )
        cls.fit = json.loads(
            (ROOT / "results/tetris-fig3-20261211/fit-loading.json").read_text("utf-8")
        )
        cls.points = m.compute_points(cls.metrics, cls.fit)

    def test_hash_integrity(self):
        h = (
            __import__("hashlib")
            .sha256((ROOT / "results/tetris-fig3-20261211/metrics.json").read_bytes())
            .hexdigest()
        )
        self.assertEqual(h, self.fit["baseline_sha256"])

    def test_all_28_points(self):
        self.assertEqual(len(self.points), 28)
        group_counts = {g: 0 for g in ("compact", "staggered", "sequential")}
        seen = set()
        for pt in self.points:
            group_counts[pt["group"]] += 1
            key = (pt["group"], pt["L"])
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(pt["trials"], 10000)
        self.assertEqual(group_counts, {"compact": 8, "staggered": 13, "sequential": 7})

    def test_geometry_reconstruction(self):
        for pt in self.points:
            n, side = m.forecast_geometry(pt["group"], pt["L"])
            self.assertEqual((n, side), (pt["N"], pt["side"]))
            self.assertEqual(side * side, pt["sites"])

    def test_shortage_matches_archived(self):
        for pt in self.points:
            ref = next(x for x in self.fit["groups"][pt["group"]]["shortage"] if x["N"] == pt["N"])
            self.assertAlmostEqual(pt["insuff_prob"], ref["probability"], delta=1e-9)
            self.assertEqual(pt["observed"], ref["observed"])
            self.assertAlmostEqual(pt["expected"], ref["expected"], delta=1e-7)

    def test_aggregate_observed_totals(self):
        aggs = m.compute_aggregates(self.points)
        by = {a["group"]: a for a in aggs}
        self.assertEqual(by["compact"]["observed"], 298)
        self.assertEqual(by["staggered"]["observed"], 3084)
        self.assertEqual(by["sequential"]["observed"], 439)
        self.assertEqual(by["all"]["observed"], 3821)
        self.assertEqual(by["all"]["draws"], 280000)

    def test_expected_matches_bernoulli_model(self):
        # 在 Bernoulli(0.5) 假设下，各组观测与期望只差不到 0.4σ
        for a in m.compute_aggregates(self.points):
            self.assertLess(abs(a["z"]), 0.4, a["group"])


class TestPaperRateQuantification(unittest.TestCase):
    """0.18% 能否被样本波动解释：精确二项尾与严格上界。"""

    @classmethod
    def setUpClass(cls):
        cls.metrics = json.loads(
            (ROOT / "results/tetris-fig3-20261211/metrics.json").read_text("utf-8")
        )
        cls.fit = json.loads(
            (ROOT / "results/tetris-fig3-20261211/fit-loading.json").read_text("utf-8")
        )
        cls.points = m.compute_points(cls.metrics, cls.fit)
        cls.aggs = m.compute_aggregates(cls.points)

    def test_chernoff_is_upper_bound(self):
        cases = []
        for a in self.aggs:
            cases.append((a["draws"], 0.0018, a["observed"]))
        for n, p, k in cases + [(1000, 0.001, 20), (500, 0.01, 15), (200, 0.0018, 5)]:
            exact_log10, exact = m.binom_ge_log10(k, n, p)
            bound = m.chernoff_ge_log10(n, p, k)
            if exact > 0.0:  # 精确值可表示时，严格上界必须不小于真值
                self.assertGreaterEqual(bound, exact_log10, (n, p, k))
            # 无上界不可能比精确对数更小（ψ=严格性）
            self.assertLessEqual(bound, 0.0)

    def test_observed_not_explainable_by_018(self):
        # 若真率是 0.18%，仅靠样本波动得到归档不足数（或更多）的概率
        for a in self.aggs:
            self.assertLess(a["paper_ge_log10"], -20, a["group"])
            self.assertAlmostEqual(a["paper_le_exact"], 1.0, places=10)

    def test_bernoulli_model_almost_never_reaches_018(self):
        # 归档几何下，泊松-二项总量低于等于 0.18%×draws 的概率（精确或严格上界）
        for a in self.aggs:
            if a["model_le_paper_exact"] > 0.0:
                self.assertLess(a["model_le_paper_exact"], 1e-6, a["group"])
            else:
                self.assertLess(a["model_le_paper_hoeffding_log10"], -10, a["group"])

    def test_redraw_once_relation(self):
        for pt in self.points:
            self.assertAlmostEqual(pt["redraw_fail_prob"], pt["insuff_prob"] ** 2, places=14)
            self.assertAlmostEqual(
                pt["expected_redraw_fail"], pt["trials"] * pt["redraw_fail_prob"], places=8
            )
        diag = {x["group"]: x for x in m.redraw_diagnostic(self.points)}
        for g in ("compact", "staggered", "sequential", "all"):
            self.assertLess(diag[g]["final_fail_rate"], diag[g]["redraw_event_rate"])


class TestConvolution(unittest.TestCase):
    """精确截断卷积与暴力枚举在小型泊松-二项上互对。"""

    def test_matches_bruteforce_small(self):
        specs = [(4, 0.3), (3, 0.5), (2, 0.9)]
        support = [range(n + 1) for n, _ in specs]
        pmf = {}
        for comb in itertools.product(*support):
            total = sum(comb)
            prob = 1.0
            for (n, p), k in zip(specs, comb):
                prob *= math.comb(n, k) * p**k * (1 - p) ** (n - k)
            pmf[total] = pmf.get(total, 0.0) + prob
        for c in range(0, 4 + 3 + 2 + 1):
            expect = sum(v for k, v in pmf.items() if k <= c)
            self.assertAlmostEqual(m.poisson_binomial_cdf_le(specs, c), expect, places=10)

    def test_log_tail_survives_underflow(self):
        self.assertAlmostEqual(
            m.log_cdf_le([(1500, 0.5), (1500, 0.5)], 1),
            math.log(3001) - 3000 * math.log(2),
            places=10,
        )
        self.assertAlmostEqual(m.chernoff_ge_log10(3, 0.25, 3), math.log10(0.25**3))
        self.assertAlmostEqual(m.poisson_binomial_cdf_le([(2, 1.0), (5, 0.5)], 2), 1 / 32)

    def test_pooled_redraw_weights(self):
        points = [
            dict(group=g, trials=100, expected=100 * p, expected_redraw_fail=100 * p * p)
            for g, p in zip(m.GROUP_ORDER, (0, 0.5, 1))
        ]
        self.assertAlmostEqual(m.redraw_diagnostic(points)[-1]["per_attempt_rate"], 275 / 450)

    def test_archived_tail_with_integer_counts(self):
        from decimal import Decimal as D, localcontext

        with localcontext() as ctx:
            ctx.prec = 50
            r = m.build(ROOT)
            s = [D(1)]
            err = 0
            for pt in r["points"]:
                n = pt["sites"]
                p = D(sum(math.comb(n, k) for k in range(pt["N"]))) / D(2**n)
                err = max(err, abs(float(p) - pt["insuff_prob"]))
                prob = (1 - p) ** 10000
                row = [prob]
                for i in range(1, 505):
                    row.append(row[-1] * (10001 - i) * p / i / (1 - p))
                s = [sum(pk * row[i - k] for k, pk in enumerate(s[: i + 1])) for i in range(505)]
            self.assertLess(err, 1e-9)
            estimate = r["aggregates"][-1]["model_le_paper_log10"]
            self.assertAlmostEqual(float(sum(s).log10()), estimate, places=7)

    def test_c_zero(self):
        specs = [(2, 0.5), (3, 0.2)]
        expect = ((0.5) ** 2) * ((0.8) ** 3)
        self.assertAlmostEqual(m.poisson_binomial_cdf_le(specs, 0), expect, places=12)


class TestDeterminism(unittest.TestCase):
    """输出确定、paper_reproduced=false、CSV 为 LF。"""

    def test_json_deterministic_and_csv_lf(self):
        with tempfile.TemporaryDirectory() as td:
            out1 = Path(td) / "a" / "metrics.json"
            out2 = Path(td) / "b" / "metrics.json"
            r1 = m.build(ROOT)
            m.write_output(r1, out1)
            r2 = m.build(ROOT)
            m.write_output(r2, out2)
            self.assertEqual(out1.read_bytes(), out2.read_bytes())
            data = json.loads(out1.read_text("utf-8"))
            self.assertFalse(data["paper_reproduced"])
            self.assertEqual(data["paper_insufficiency_rate_nominal"], 0.0018)
            csv_bytes = out1.with_name("comparison.csv").read_bytes()
            self.assertEqual(csv_bytes.count(b"\r"), 0)
            header = csv_bytes.splitlines()[0]
            self.assertTrue(header.startswith(b"kind,group,L,N,side,sites"))
            # CSV 行数 = 28 点 + 4 聚合 + 表头
            self.assertEqual(len(csv_bytes.splitlines()), 28 + 4 + 1)


if __name__ == "__main__":
    unittest.main()
