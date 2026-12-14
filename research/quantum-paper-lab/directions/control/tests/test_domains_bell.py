"""用双模协方差矩阵与解析驻点交叉核对位移宇称和 CHSH 最大值。"""

import numpy as np
import math
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from domains_bell import parity, chsh, optimize  # noqa: E402


def _s_ref(r, eta):
    """s± = 1 - eta + eta*exp(±2r)，返回 (s+, s-)。"""
    e2 = math.exp(2.0 * r)
    return 1.0 - eta + eta * e2, 1.0 - eta + eta / e2


def _parity_ref(r, eta, x1, p1, x2, p2):
    # 在物理端口构造协方差，真空方差取 1，x 相关、p 反相关。
    v = 1-eta+eta*math.cosh(2*r)
    c = eta*math.sinh(2*r)
    cov = np.array([[v, 0, c, 0], [0, v, 0, -c], [c, 0, v, 0], [0, -c, 0, v]])
    z = np.array([x1, p1, x2, p2])
    return math.exp(-2*z @ np.linalg.solve(cov, z))/math.sqrt(np.linalg.det(cov))


def _chsh_ref(r, eta, j):
    """式48 闭式：B(J) = (1 + 2*e^{-A J} - e^{-4J/s-}) / (s+ * s-)。"""
    sp, sm = _s_ref(r, eta)
    A = 1.0 / sp + 1.0 / sm
    return (1.0 + 2.0 * math.exp(-A * j) - math.exp(-4.0 * j / sm)) / (sp * sm)


def _jstar_ref(r, eta):
    """B'(J)=0 的解析驻点：J* = ln(2/(A*s-)) / (4/s- - A)。"""
    sp, sm = _s_ref(r, eta)
    A = 1.0 / sp + 1.0 / sm
    denom = 4.0 / sm - A
    if denom <= 0.0:
        return 0.0
    ratio = 2.0 / (A * sm)
    if ratio <= 1.0:
        return 0.0
    return math.log(ratio) / denom


# ---------- 图2 参数 ----------
FIG2_R = [0.1, math.log(2.0) / 2.0, 1.0, 2.0]
FIG2_J = [0.0, 0.01, 0.05, 0.1, 0.25, 0.5]
GRID = [(r, eta) for r in (0.1, 0.5, 1.0, 2.0, 5.0)
        for eta in (0.99, 0.90, 0.70, 0.50)]


class TestParity(unittest.TestCase):
    def test_vacuum_origin(self):
        # 任意 eta、r=0 时 s+=s-=1，原点是 1
        for eta in (1.0, 0.99, 0.7, 0.5):
            self.assertAlmostEqual(parity(0.0, eta, 0.0, 0.0, 0.0, 0.0),
                                   1.0, places=14)

    def test_vacuum_gaussian(self):
        # 真空（r=0, eta=1）: Π = exp(-2(x1²+p1²+x2²+p2²))
        for x1, p1, x2, p2 in [(0.3, -0.2, 0.1, 0.4), (-0.5, 0.7, -0.3, 0.2)]:
            self.assertAlmostEqual(
                parity(0.0, 1.0, x1, p1, x2, p2),
                math.exp(-2.0 * (x1 ** 2 + p1 ** 2 + x2 ** 2 + p2 ** 2)),
                places=13)

    def test_loss_origin(self):
        # Π(0,0,0,0) = 1/(s+ * s-)
        for r, eta in GRID:
            sp, sm = _s_ref(r, eta)
            self.assertAlmostEqual(parity(r, eta, 0.0, 0.0, 0.0, 0.0),
                                   1.0 / (sp * sm), places=14)

    def test_matches_47_with_nonzero_p(self):
        # 非零 p 与式47 独立对照
        pts = [(0.1, 0.2, -0.3, 0.4), (-0.2, 0.5, 0.7, -0.1),
               (0.3, -0.4, -0.2, 0.6), (0.0, 0.0, 0.0, 0.0)]
        for r, eta in GRID + [(0.0, 1.0)]:
            for x1, p1, x2, p2 in pts:
                self.assertAlmostEqual(
                    parity(r, eta, x1, p1, x2, p2),
                    _parity_ref(r, eta, x1, p1, x2, p2), places=12)

    def test_swap_symmetry_invariant(self):
        # 交换两路（1<->2）宇称不变（对称损耗两路同 η）
        r, eta = 0.8, 0.9
        val = parity(r, eta, 0.2, -0.3, 0.5, 0.1)
        self.assertAlmostEqual(val, parity(r, eta, 0.5, 0.1, 0.2, -0.3),
                               places=14)


class TestChsh(unittest.TestCase):
    def test_zero_j(self):
        # B(0) = 2/(s+ * s-)
        for r, eta in GRID:
            sp, sm = _s_ref(r, eta)
            self.assertAlmostEqual(chsh(r, eta, 0.0), 2.0 / (sp * sm), places=14)

    def test_fig2_curves(self):
        # 图2：r=0.1, ln2/2, 1, 2，J∈[0,0.5]，误差 <= 1e-10
        for r in FIG2_R:
            for eta in (0.99, 0.90, 0.70, 0.50):
                for j in FIG2_J:
                    self.assertAlmostEqual(chsh(r, eta, j), _chsh_ref(r, eta, j), places=10)

    def test_loss_chsh_vs_closed_form(self):
        # eta<=.99 全网格（含 r=5 数值稳定）误差 <= 1e-10
        for r, eta in GRID:
            for j in (0.0, 0.01, 0.1, 0.5):
                self.assertAlmostEqual(chsh(r, eta, j), _chsh_ref(r, eta, j),
                                       places=10)

    def test_negative_j_raises(self):
        with self.assertRaises(ValueError):
            chsh(1.0, 1.0, -0.1)

    def test_numeric_stability_extreme(self):
        # 大 r 且高损耗：闭式项趋于 0/1，不应出现 NaN
        for r, eta in [(5.0, 0.99), (5.0, 0.5), (3.0, 0.99)]:
            for j in FIG2_J:
                b = chsh(r, eta, j)
                self.assertTrue(math.isfinite(b))
                self.assertAlmostEqual(b, _chsh_ref(r, eta, j), places=10)


class TestOptimize(unittest.TestCase):
    def test_r0_boundary(self):
        # 保留 r=0 边界：极大在 J=0；任意 eta 下 s+=s-=1
        for eta in (1.0, 0.99, 0.9, 0.7, 0.5, 0.0):
            jm, bm = optimize(0.0, eta)
            self.assertAlmostEqual(jm, 0.0, places=12)
            self.assertAlmostEqual(bm, 2.0, places=14)

    def test_optimize_matches_analytic_stationary(self):
        # 与 B 的解析驻点 + 闭式 B 对照，误差 <= 1e-10
        cases = [(0.1, 1.0), (math.log(2.0) / 2.0, 1.0), (1.0, 1.0), (2.0, 1.0),
                 (0.05, 0.99), (0.3, 0.99), (1.0, 0.9), (0.2, 0.7),
                 (1.0, 0.7), (2.0, 0.5), (0.8, 0.99), (5.0, 0.99)]
        for r, eta in cases:
            jref = _jstar_ref(r, eta)
            jm, bm = optimize(r, eta)
            self.assertAlmostEqual(jm, jref, places=10, msg=f"r={r},eta={eta}")
            self.assertAlmostEqual(bm, _chsh_ref(r, eta, jref), places=10,
                                   msg=f"r={r},eta={eta}")

    def test_optimize_is_local_maximum(self):
        # 在返回点附近 B 不高于 B_max（局部极大性，数值梯度验证）
        for r, eta in [(0.1, 0.99), (0.5, 1.0), (1.0, 0.9), (2.0, 0.7)]:
            jm, bm = optimize(r, eta)
            eps = 1e-6
            self.assertGreaterEqual(bm, chsh(r, eta, jm + eps) - 1e-12)
            self.assertGreaterEqual(bm, chsh(r, eta, max(0.0, jm - eps)) - 1e-12)

    def test_violation_with_and_without_loss(self):
        # 无/低损耗小 r 有量子违背 (>2)；强损耗大 r 违背消失 (<2)
        _, b1 = optimize(0.1, 1.0)
        self.assertGreater(b1, 2.0)
        _, b2 = optimize(0.1, 0.99)
        self.assertGreater(b2, 2.0)
        _, b3 = optimize(2.0, 0.99)
        self.assertLess(b3, 2.0)
        _, b4 = optimize(2.0, 0.5)
        self.assertLess(b4, 2.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
