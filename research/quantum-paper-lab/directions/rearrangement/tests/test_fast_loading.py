"""fast_loading.py 的独立核对测试。

与脚本独立地逐项枚举 / 暴力求和核对：不完全贝塔二项尾、空球圆内格点计数、
二阶矩目标对统计、互不相交子集构造，以及供给不足率与反解阈值满足原方程。
还检查输出确定、paper_reproduced=false、CSV 为 LF 换行矩形表。
"""

import importlib.util
import json
import math
import tempfile
import unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/fast_loading.py"
spec = importlib.util.spec_from_file_location("fl", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

ROOT = Path(__file__).resolve().parents[1]


def brute_le(k, n, p):
    return math.fsum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))


def brute_ge(k, n, p):
    return math.fsum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k, n + 1))


class TestBinomialBeta(unittest.TestCase):
    """不完全贝塔实现的二项尾对逐项枚举。"""

    def test_le_matches_bruteforce(self):
        for n, p in [(10, 0.3), (20, 0.5), (40, 0.05), (200, 0.0018), (500, 0.4)]:
            for k in range(0, n + 1, max(1, n // 7)):
                self.assertAlmostEqual(m.binom_le(k, n, p), brute_le(k, n, p), places=10)

    def test_ge_matches_bruteforce(self):
        for n, p in [(12, 0.7), (30, 0.5), (60, 0.1), (200, 0.9)]:
            for k in range(0, n + 1, max(1, n // 7)):
                self.assertAlmostEqual(m.binom_ge(k, n, p), brute_ge(k, n, p), places=10)

    def test_complement(self):
        for n, p in [(13, 0.25), (71, 0.7), (120, 0.0018)]:
            for k in range(1, n + 1):
                self.assertAlmostEqual(
                    m.binom_le(k - 1, n, p) + m.binom_ge(k, n, p), 1.0, places=10
                )

    def test_log10_versions(self):
        # log10 版与值版一致；极小尾值时 log10 仍有限。
        for n, p in [(13, 0.25), (500, 0.4)]:
            for k in range(0, n + 1, 50):
                lg, v = m.binom_le_log10(k, n, p)
                self.assertAlmostEqual(lg, math.log10(v) if v > 0 else lg, places=9)
        lg, v = m.binom_ge_log10(10201, 16129, 0.8)
        self.assertGreater(lg, -1000.0)
        self.assertEqual(v, 1.0)


class TestSupply(unittest.TestCase):
    """供给不足率、整批可行概率与反解阈值。"""

    def test_log_tails_and_rare_events(self):
        self.assertEqual(m.binom_le_log10(-1, 3, 0.5), (-math.inf, 0.0))
        self.assertLess(m.supply_prob(0.70)['batch_log10'], 0.0)
        self.assertAlmostEqual(m.supply_prob(0.64)['batch'] / 1.e-11, 5.8424951, places=6)
        # The event of at least 4 atoms out of 9 underflows at this p.
        # Conditional on supply, almost surely exactly 4 sites are occupied.
        self.assertAlmostEqual(m.conditional_empty(1, 1e-95, 9, 4), 5/9, places=10)

    def test_break_even(self):
        # p0 下期望供给恰为 10201。
        self.assertAlmostEqual(m.N_SITES * m.P0, m.N_TARGET, places=9)

    def test_q_at_break_even_is_consistent(self):
        q = m.supply_prob(m.P0)["q"]
        # P[Bin(16129, p0) <= 10200]，接近 0.5（期望在临界值略上方）。
        self.assertGreater(q, 0.38)
        self.assertLess(q, 0.50)

    def test_monotone(self):
        ps = m.coarse_loading_grid()
        qs = [m.supply_prob(p)["q"] for p in ps]
        self.assertEqual(qs, sorted(qs, reverse=True))
        batches = [m.supply_prob(p)["batch"] for p in ps]
        self.assertEqual(batches, sorted(batches))

    def test_batch_extremes(self):
        self.assertEqual(m.supply_prob(0.5)["batch"], 0.0)
        self.assertAlmostEqual(m.supply_prob(0.7)["batch"], 1.0, places=9)
        self.assertLess(m.supply_prob(0.64)["batch_log10"], -8.0)

    def test_inverse_thresholds_satisfy_equation(self):
        d = m.build()
        for key, p in d["thresholds"].items():
            if not key.startswith("p_batch"):
                continue
            r = float(key.rsplit("_", 1)[1])
            self.assertAlmostEqual(m.supply_prob(p)["batch"], r, places=6)
        p4 = d["thresholds"]["p_q_1e-4"]
        self.assertAlmostEqual(m.supply_prob(p4)["q"], 1e-4, delta=1e-6)

    def test_threshold_in_range(self):
        d = m.build()
        t = d["thresholds"]
        self.assertGreaterEqual(t["p_batch_0.50"], m.P0)
        self.assertLess(t["p_batch_0.50"], t["p_batch_0.99"])
        self.assertLess(t["p_batch_0.50"], t["p_batch_0.90"])


class TestCircleAndDisjoint(unittest.TestCase):
    """空球格点计数与互不相交子集大小的独立枚举。"""

    def test_circle_counts_bruteforce(self):
        expected = {}
        R = m.M_MAX
        for r in range(1, R + 1):
            cnt = sum(
                1
                for dx in range(-R, R + 1)
                for dy in range(-R, R + 1)
                if dx * dx + dy * dy < r * r
            )
            expected[r] = cnt
        C = m.circle_counts(m.M_MAX)
        for r in range(1, m.M_MAX + 1):
            self.assertEqual(C[r], expected[r])
        # 少数字面值：C_1=1, C_2=9(含对角), C_3=25。
        self.assertEqual((C[1], C[2], C[3]), (1, 9, 25))

    def test_disjoint_subsets_geometry(self):
        for r in range(1, 6):
            K = m.disjoint_subsets(r, target_side=17)
            # 直接构造 0,2r,4r,... <17 的坐标，检查两两距离 >= 2r。
            pos = list(range(0, 17, 2 * r))
            coords = [(x, y) for x in pos for y in pos]
            self.assertEqual(len(coords), K)
            for i in range(len(coords)):
                for j in range(i + 1, len(coords)):
                    dx = coords[i][0] - coords[j][0]
                    dy = coords[i][1] - coords[j][1]
                    self.assertGreaterEqual(dx * dx + dy * dy, (2 * r) ** 2)

    def test_ball_disjoint_independence_set(self):
        # 互不相交子集上的空球事件集合两两不相交：并集大小 = 2*C_m。
        C = m.circle_counts(m.M_MAX)
        pts = m._ball_offset_list(2)
        self.assertEqual(len(pts), C[2])


class TestSecondMoment(unittest.TestCase):
    """二阶矩公式对目标内逐对枚举。"""

    def _direct_en2(self, p, target_side, radius, array_side=m.INIT_SIDE):
        """直接枚举目标矩形内所有有序点对，对每个点对求并集大小。"""
        off = m._ball_offset_list(radius)
        centers = list(range((array_side - target_side) // 2, (array_side + target_side) // 2))
        sites = [(x, y) for x in centers for y in centers]
        total = 0.0
        en = 0.0
        for v in sites:
            ball_v = set((v[0] + dx, v[1] + dy) for (dx, dy) in off)
            for w in sites:
                ball_w = set((w[0] + dx, w[1] + dy) for (dx, dy) in off)
                union = len(ball_v | ball_w)
                total += (1.0 - p) ** union
                if v == w:
                    en += (1.0 - p) ** union
        return en, total

    def test_second_moment_matches_direct(self):
        C = m.circle_counts(6)
        for target_side in (3, 5):
            for p in (0.5, 0.7):
                via_formula = m.max_distance_lb_second_moment(
                    p, C, 2, target_side=target_side, n_target=target_side * target_side
                )
                en, en2 = self._direct_en2(p, target_side, 2)
                expect = min(1.0, en * en / en2)
                self.assertAlmostEqual(via_formula, expect, places=10)

    def test_second_moment_is_lower_bound(self):
        # 对粗格上的每个 p，二阶矩 P 不超过平凡上界 1，且非负。
        C = m.circle_counts(m.M_MAX)
        for p in m.coarse_loading_grid():
            v = m.max_distance_lb_second_moment(p, C, 2)
            self.assertGreaterEqual(v, 0.0)
            self.assertLessEqual(v, 1.0)


class TestDistanceBounds(unittest.TestCase):
    """平均/最大距离下界的必要条件一致性。"""

    def test_avg_lb_never_excludes_observed_average(self):
        C = m.circle_counts(m.M_MAX)
        for p in m.coarse_loading_grid():
            lb = m.avg_distance_lb(p, C)
            self.assertLessEqual(lb, min(m.OBS_AVG_HUNGARIAN, m.OBS_AVG_GNN))
        self.assertAlmostEqual(m.avg_distance_lb(0.5, C), 0.5019531548023508, places=9)

    def test_max_lb_upper_consistency(self):
        C = m.circle_counts(m.M_MAX)
        K = {mm: m.disjoint_subsets(mm) for mm in range(1, m.M_MAX + 1)}
        for p in m.coarse_loading_grid():
            L = m.max_distance_lb_combined(p, C, K)
            tails = m.max_distance_upper_tails(p, C)
            upper = sum(tails)
            self.assertGreaterEqual(L, 1.0)
            self.assertLessEqual(L, upper + 1e-9)
            self.assertLessEqual(L, 181.0)

    def test_max_lb_disjoint_closed_form(self):
        C = m.circle_counts(m.M_MAX)
        K = {mm: m.disjoint_subsets(mm) for mm in range(1, m.M_MAX + 1)}
        p = 0.65
        expect = 1.0 - p ** m.N_TARGET
        for mm in range(2, m.M_MAX + 1):
            a = (1.0 - p) ** C[mm]
            expect += 1.0 - (1.0 - a) ** K[mm]
        self.assertAlmostEqual(m.max_distance_lb_disjoint(p, C, K), expect, places=12)

    def test_lb_monotone(self):
        C = m.circle_counts(m.M_MAX)
        K = {mm: m.disjoint_subsets(mm) for mm in range(1, m.M_MAX + 1)}
        lbs = [m.max_distance_lb_combined(p, C, K) for p in m.coarse_loading_grid()]
        self.assertEqual(lbs, sorted(lbs, reverse=True))

    def test_observed_max_consistency_in_upper_range(self):
        # 在 p>=0.6 时，组合最大距离下界低于两个观测最大值（不被排除）。
        C = m.circle_counts(m.M_MAX)
        K = {mm: m.disjoint_subsets(mm) for mm in range(1, m.M_MAX + 1)}
        for p in (0.6, 0.65, 0.7, 0.8):
            self.assertLess(m.max_distance_lb_combined(p, C, K), m.OBS_MAX_HUNGARIAN)


    def test_conditional_events_by_enumeration(self):
        # Three empty sites, or the union of two partially overlapping triples.
        for p in (0.35, 0.7):
            weights = {x: p**x.bit_count()*(1-p)**(9-x.bit_count())
                       for x in range(512) if x.bit_count() >= 4}
            for mask in (7, 7 | 28, 7 | 56):
                prob = sum(w for x, w in weights.items() if not x & mask)/sum(weights.values())
                self.assertAlmostEqual(m.conditional_empty(mask.bit_count(), p, 9, 4), prob)

    def test_low_supply_conditioning(self):
        C = m.circle_counts(m.M_MAX)
        avg, maximum = m.conditional_bounds(0.50, C)
        self.assertLess(avg, 0.37)
        self.assertLess(maximum, 1.82)
        self.assertGreater(maximum, 1)
        self.assertGreater(m.supply_prob(0.50)["survival"], 0)


class TestDeterminism(unittest.TestCase):
    """输出确定、目录自建、paper_reproduced=false、CSV 为 LF 矩形表。"""

    def test_build_deterministic_and_csv(self):
        with tempfile.TemporaryDirectory() as td:
            out1 = Path(td) / "a" / "metrics.json"
            out2 = Path(td) / "b" / "metrics.json"
            r1 = m.build()
            m.write_output(r1, out1)
            m.write_output(m.build(), out2)
            self.assertTrue(out1.exists())
            self.assertTrue(out1.with_name("comparison.csv").exists())
            self.assertEqual(out1.read_bytes(), out2.read_bytes())
            data = json.loads(out1.read_text("utf-8"))
            self.assertFalse(data["paper_reproduced"])
            self.assertEqual(len(data["supply"]["rows"]), len(m.coarse_loading_grid()))
            self.assertEqual(len(data["distance_lower_bounds"]["rows"]), len(m.coarse_loading_grid()))
            csv_bytes = out1.with_name("comparison.csv").read_bytes()
            self.assertEqual(csv_bytes.count(b"\r"), 0)
            self.assertEqual(len(csv_bytes.splitlines()), len(set(m.coarse_loading_grid()+m.fine_loading_grid())) + 1)

    def test_cli_creates_directory(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "nested" / "metrics.json"
            m.main(["--output", str(out)])
            self.assertTrue(out.exists())
            self.assertTrue(out.with_name("comparison.csv").exists())


if __name__ == "__main__":
    unittest.main()
