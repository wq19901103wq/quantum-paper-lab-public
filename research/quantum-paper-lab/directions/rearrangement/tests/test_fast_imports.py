"""fast_imports.py 的独立核对测试。

独立核对：(1) 势 h 的和恒等式、位置相关、等于到目标外沿的欧氏距离；
(2) 小阵列上穷举/随机装载配置，用精确最小一一分配校验
    总位移 >= sum h(空格)，且平均位移和最大位移 >= L；
(3) 固定 S 的条件期望/有限总体方差对子集穷举；
(4) 截断二项（logpmf 归一）的全方差公式与枚举符合，Cantelli 公式；
(5) Monte-Carlo 均值/方差与解析一致且固定种子可复现；
(6) 输出确定、目录自建、paper_reproduced=false、CSV 为 LF 矩形表。
"""

import importlib.util
import itertools
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "scripts/fast_imports.py"
spec = importlib.util.spec_from_file_location("fi", p)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


# ---------------------------------------------------------------- helpers
def hungarian(cost):
    """标准 O(n^3) 匈牙利算法，求方阵最小完美匹配代价。"""
    n = len(cost)
    u = [0.0] * (n + 1)
    v = [0.0] * (n + 1)
    p = [0] * (n + 1)
    way = [0] * (n + 1)
    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [math.inf] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = math.inf
            j1 = 0
            for j in range(1, n + 1):
                if not used[j]:
                    cur = cost[i0 - 1][j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(0, n + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break
    return -v[0]


def min_assignment_cost(loaded, targets, init_side):
    """S 个装载格到 K 个目标格的最小一一分配总位移（多余原子零成本吸收）。"""
    k, t = len(loaded), len(targets)
    if k < t:
        return None
    txy = [divmod(tt, init_side) for tt in targets]
    cost = []
    for site in loaded:
        x, y = divmod(site, init_side)
        row = [math.hypot(x - tx, y - ty) for (tx, ty) in txy]
        row += [0.0] * (k - t)
        cost.append(row)
    return hungarian(cost)


def max_displacement(loaded, targets, init_side):
    """S==K 时最优分配的单原子最大位移（仅用于小方阵穷举核对）。"""
    k, t = len(loaded), len(targets)
    if k != t:
        return None
    txy = [divmod(tt, init_side) for tt in targets]
    xy = [divmod(s, init_side) for s in loaded]
    best = math.inf
    best_ids = None
    for atom_ids in itertools.permutations(range(k), t):
        cost = sum(math.hypot(xy[i][0] - tx, xy[i][1] - ty)
                   for i, (tx, ty) in zip(atom_ids, txy))
        if cost < best:
            best = cost
            best_ids = atom_ids
    return max(math.hypot(xy[i][0] - txy[j][0], xy[i][1] - txy[j][1])
               for j, i in enumerate(best_ids))


def target_indices(init_side, target_side):
    off = (init_side - target_side) // 2
    return [x * init_side + y
            for x in range(off, off + target_side)
            for y in range(off, off + target_side)]


class TestHungarian(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(hungarian([[0, 1], [1, 0]]), 0.0)
        self.assertEqual(hungarian([[1, 2], [2, 4]]), 4.0)
        self.assertEqual(hungarian([[3, 8], [5, 6]]), 9.0)


# ---------------------------------------------------------------- potential
class TestPotential(unittest.TestCase):
    def test_sum_h_identity_127(self):
        self.assertEqual(m.S1, sum(k * k for k in range(1, m.TARGET_SIDE + 1, 2)))

    def test_sum_h_identity_small_odd_sides(self):
        for side in (1, 3, 5):
            h = m.flat_potential(side, side)
            self.assertEqual(int(math.fsum(h)), sum(k * k for k in range(1, side + 1, 2)))

    def test_formula_and_zero_outside(self):
        # (全局 x, y) -> 期望 h（127 阵列、101 目标，偏移 13）。
        cases = [(63, 63, 51), (13, 13, 1), (113, 113, 1),
                 (38, 38, 26), (63, 13, 1), (13, 63, 1)]
        for x, y, expect in cases:
            self.assertEqual(m.potential_site(127, 101, x, y), expect)
        for x, y in ((0, 0), (0, 63), (63, 0), (126, 126), (0, 126), (126, 0)):
            self.assertEqual(m.potential_site(127, 101, x, y), 0)
        h = m.flat_potential(127, 101)
        self.assertEqual(h[63 * 127 + 63], 51)
        self.assertEqual(h[38 * 127 + 38], 26)

    def test_h_equals_distance_to_outside(self):
        init, tgt = 5, 3
        h = m.flat_potential(init, tgt)
        targets = target_indices(init, tgt)
        outside = [i for i in range(init * init) if i not in set(targets)]
        for site in targets:
            x, y = divmod(site, init)
            dmin = min(math.hypot(x - ox, y - oy)
                       for ox, oy in (divmod(o, init) for o in outside))
            self.assertAlmostEqual(h[site], dmin, places=9)
            self.assertEqual(h[site], m.potential_site(init, tgt, x, y))

    def test_center_empty_next_to_loaded_still_boundary_distance(self):
        # 中心空格且 8 邻、邻近外圈都“已装载”时，势仍等于到目标外沿距离。
        off = (127 - 101) // 2
        cx = cy = off + 50
        loaded = [(cx + dx, cy + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        for (dx, dy) in ((2, 0), (0, 2), (2, 2)):
            x, y = cx + dx, cy + dy
            if 0 <= x < 127 and 0 <= y < 127:
                loaded.append((x, y))
        for (x, y) in loaded:
            if (x, y) == (cx, cy):
                continue
            if 13 <= x <= 113 and 13 <= y <= 113:
                self.assertGreaterEqual(m.potential_site(127, 101, x, y), 1)
        # 中心自身势 = 51 = 到 101² 外沿的欧氏距离，与相邻是否装载无关。
        self.assertEqual(m.potential_site(127, 101, cx, cy), 51)
        self.assertEqual(m.H[cx * 127 + cy], 51)


# ---------------------------------------------------------------- assignment bound
class TestSmallBruteforceBound(unittest.TestCase):
    def test_exhaustive_4x4_target22(self):
        init, tgt = 4, 2
        targets = target_indices(init, tgt)
        h = m.flat_potential(init, tgt)
        self.assertEqual([h[t] for t in targets], [1] * 4)
        for loaded in itertools.combinations(range(16), 4):
            bound = sum(h[t] for t in targets if t not in loaded)
            cost = min_assignment_cost(list(loaded), targets, init)
            self.assertGreaterEqual(cost + 1e-12, bound, (loaded, cost, bound))
            nt = len(targets)
            self.assertGreaterEqual(cost / nt, (bound / nt) - 1e-12)   # 平均 >= L
            dmax = max_displacement(list(loaded), targets, init)
            self.assertGreaterEqual(dmax + 1e-12, bound / nt)          # 最大 >= L

    def test_exhaustive_surplus_atoms_4x4(self):
        init, tgt = 4, 2
        targets = target_indices(init, tgt)
        h = m.flat_potential(init, tgt)
        for loaded in itertools.combinations(range(16), 5):
            bound = sum(h[t] for t in targets if t not in loaded)
            cost = min_assignment_cost(list(loaded), targets, init)
            self.assertGreaterEqual(cost + 1e-12, bound)

    def test_random_and_specific_5x5_target33(self):
        init, tgt = 5, 3
        targets = target_indices(init, tgt)
        h = m.flat_potential(init, tgt)
        center = 2 * init + 2  # local (1,1) -> global (2,2)
        self.assertEqual(h[center], 2)
        rng = random.Random(7)
        checks = []
        for size in (9, 10, 11, 12):
            for _ in range(50):
                checks.append(list(rng.sample(range(25), size)))
        # 中心空、其余目标已装，外加一个目标外原子（对角 / 贴边）。
        checks.append([t for t in targets if t != center] + [0])
        checks.append([t for t in targets if t != center] + [2 * init])
        for loaded in checks:
            bound = math.fsum(h[t] for t in targets if t not in loaded)
            cost = min_assignment_cost(loaded, targets, init)
            self.assertIsNotNone(cost)
            self.assertGreaterEqual(cost + 1e-9, bound, (loaded, cost, bound))
            nt = len(targets)
            self.assertGreaterEqual(cost / nt, (bound / nt) - 1e-9)


# ---------------------------------------------------------------- conditional formulas
class TestConditionalFormulas(unittest.TestCase):
    def _enum_stats(self, init, tgt):
        targets = target_indices(init, tgt)
        h = m.flat_potential(init, tgt)
        n = init * init
        k = len(targets)
        s1 = math.fsum(h[t] for t in targets)
        s2 = math.fsum(h[t] * h[t] for t in targets)
        groups = {}
        for mask in range(1 << n):
            S = mask.bit_count()
            L = math.fsum(h[t] for t in targets) / k
            for t in targets:
                if mask & (1 << t):
                    L -= h[t] / k
            groups.setdefault(S, []).append(L)
        return n, k, s1, s2, groups

    def test_cond_moments_vs_enumeration(self):
        n, k, s1, s2, groups = self._enum_stats(4, 2)
        for S, vals in groups.items():
            e, v = m.cond_moments(S, n, k, s1, s2)
            em = math.fsum(vals) / len(vals)
            vm = math.fsum((x - em) ** 2 for x in vals) / len(vals)
            self.assertAlmostEqual(e, em, places=12)
            self.assertAlmostEqual(v, vm, places=12)

    def test_marginal_moments_vs_enumeration(self):
        init, tgt, p = 4, 2, 0.5
        n, k, s1, s2, groups = self._enum_stats(init, tgt)
        total_w = 0.0
        em_w = 0.0
        for S, vals in groups.items():
            if S < k:
                continue
            w = math.comb(n, S) * p ** S * (1 - p) ** (n - S)
            total_w += w
            em_w += w * (math.fsum(vals) / len(vals))
        mu = em_w / total_w
        var = math.fsum(
            p ** S * (1 - p) ** (n - S) * (x - mu) ** 2
            for S, vals in groups.items() if S >= k for x in vals
        ) / total_w
        em, vm, p_feas, _, _ = m.marginal_moments(p, n, k, s1, s2, s_min=k)
        self.assertAlmostEqual(mu, em, places=12)
        self.assertAlmostEqual(var, vm, places=12)
        self.assertAlmostEqual(p_feas, total_w, places=12)

    def test_feasible_supply(self):
        _, _, p_feas_64, _, _ = m.marginal_moments(0.645, m.N_SITES, m.N_TARGET, m.S1, m.S2)
        _, _, p_feas_50, _, _ = m.marginal_moments(0.50, m.N_SITES, m.N_TARGET, m.S1, m.S2)
        self.assertGreater(p_feas_64, 0.9)
        self.assertLess(p_feas_50, 1e-30)

    def test_cantelli_formula(self):
        cb = m.cantelli_upper_bound(2.0, 1.0, 1.0)
        self.assertAlmostEqual(cb, (1.0 / 1024) / (1.0 / 1024 + 1.0), places=12)
        self.assertIsNone(m.cantelli_upper_bound(2.0, 1.0, 2.5))
        self.assertIsNone(m.cantelli_upper_bound(2.0, 1.0, 2.0))


# ---------------------------------------------------------------- simulation
class TestSimulation(unittest.TestCase):
    def test_reproducible_seed(self):
        a = m.simulate(0.80, 1216, n=64)
        b = m.simulate(0.80, 1216, n=64)
        self.assertEqual(a, b)

    def test_sim_matches_analytic(self):
        for p, seed in m.SIM_SEEDS:
            mu, var, _, _, _ = m.marginal_moments(p, m.N_SITES, m.N_TARGET, m.S1, m.S2)
            vals = m.simulate(p, seed)
            n = len(vals)
            sm = math.fsum(vals) / n
            sv = math.fsum((x - sm) ** 2 for x in vals) / (n - 1)
            self.assertAlmostEqual(sm, mu, delta=3.0 * math.sqrt(var / n))
            self.assertAlmostEqual(sv, var, delta=0.5 * var)


# ---------------------------------------------------------------- output
class TestOutput(unittest.TestCase):
    def test_files_deterministic_rectangular(self):
        with tempfile.TemporaryDirectory() as td:
            out1 = Path(td) / "a" / "metrics.json"
            out2 = Path(td) / "b" / "metrics.json"
            m.main(["--output", str(out1)])
            m.main(["--output", str(out2)])
            self.assertTrue(out1.exists())
            self.assertTrue(out1.with_name("comparison.csv").exists())
            self.assertEqual(out1.read_bytes(), out2.read_bytes())
            data = json.loads(out1.read_text("utf-8"))
            self.assertFalse(data["paper_reproduced"])
            self.assertEqual(len(data["levels"]), 8)
            self.assertIn("monte_carlo", data)
            csv_bytes = out1.with_name("comparison.csv").read_bytes()
            self.assertEqual(csv_bytes.count(b"\r"), 0)
            self.assertEqual(len(csv_bytes.splitlines()), 8 * 4 + 1)

    def test_all_cantelli_finite_and_differences_negative(self):
        data = m.build()
        mu_lo = min(lv["expected_L_mu"] for lv in data["levels"])
        self.assertGreater(mu_lo, 1.94)  # 高于最大论文值+半末位
        for lv in data["levels"]:
            for r in lv["cantelli"]:
                self.assertIsNotNone(r["cantelli_upper_bound"])
                self.assertGreater(r["cantelli_upper_bound"], 0.0)
                self.assertLess(r["cantelli_upper_bound"], 1e-4)
                self.assertLess(r["difference_paper_minus_mu"], 0.0)


if __name__ == "__main__":
    unittest.main()
