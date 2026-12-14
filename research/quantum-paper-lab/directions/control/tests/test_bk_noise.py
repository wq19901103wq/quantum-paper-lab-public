"""bk_noise 的单元测试：卷积、保真度闭式、误差界反演与确定性输出。

只使用 Python 标准库；运行请加 -B 避免生成 __pycache__。
"""
import csv
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import bk_noise as bk


class AnalyticBaseTest(unittest.TestCase):
    """输入猫态、闭式卷积与保真度的基本约定。"""

    def test_parity_and_normalization(self):
        # 奇猫态原点 W(0,0) = -2/π；无噪声保真度为 1。
        self.assertAlmostEqual(bk.center(0.0), -2.0 / math.pi, places=15)
        self.assertAlmostEqual(bk.fe_closed(0.0), 1.0, places=15)
        self.assertAlmostEqual(bk.wigner_input(0.0, 0.0), -2.0 / math.pi, places=15)
        # 输入归一化：数值积分 ∫ W_in dx dp = 1。
        step, extent = 0.05, 4.0
        n = int(round(extent / step))
        total = sum(bk.wigner_input(-extent + i * step, -extent + j * step)
                    for i in range(2 * n + 1) for j in range(2 * n + 1))
        self.assertAlmostEqual(total * step * step, 1.0, places=4)

    def test_known_values_from_paper_parameters(self):
        # 与 BRAUNSTEIN_KIMBLE_COMPARISON.md 已核对的数值一致。
        sq = bk.width(bk.R_Q)
        sc = bk.width(bk.R_C)
        self.assertAlmostEqual(sq, 0.11035985382381386, places=14)
        self.assertAlmostEqual(sc, 1.0101010101010102, places=14)
        self.assertAlmostEqual(bk.fe_closed(sq), 0.6284580043675211, places=13)
        self.assertAlmostEqual(bk.fe_closed(sc), 0.24874516359175428, places=13)
        self.assertAlmostEqual(bk.center(sq), -0.2205325541020594, places=13)

    def test_convolve_matches_analytic(self):
        # 可分离高斯卷积 vs 闭式：整面最大绝对误差与重叠积分误差。
        for s, fe in ((bk.width(bk.R_Q), bk.fe_closed(bk.width(bk.R_Q))),
                      (bk.width(bk.R_C), bk.fe_closed(bk.width(bk.R_C)))):
            grid, out = bk.gaussian_convolution(5.0, 0.1, s)
            n = len(grid)
            maxerr = 0.0
            overlap = 0.0
            for i, x in enumerate(grid):
                for j, pp in enumerate(grid):
                    maxerr = max(maxerr,
                                 abs(out[i][j] - bk.w_out_analytic(x, pp, s)))
                    overlap += bk.wigner_input(x, pp) * out[i][j]
            self.assertLess(maxerr, 1e-9)
            self.assertAlmostEqual(overlap * math.pi * 0.01, fe, places=9)

    def test_eq11_matches_closed(self):
        for s in (bk.width(bk.R_Q), bk.width(bk.R_C)):
            self.assertAlmostEqual(bk.fe_displacement(s, order=48),
                                   bk.fe_closed(s), places=9)

    def test_center_and_fe_monotonic(self):
        vals = (0.05, 0.1, 0.2, 0.4, 0.5)
        self.assertTrue(all(bk.center(vals[i]) < bk.center(vals[i + 1])
                            for i in range(len(vals) - 1)))
        self.assertTrue(all(bk.fe_closed(vals[i]) > bk.fe_closed(vals[i + 1])
                            for i in range(len(vals) - 1)))


class InversionTest(unittest.TestCase):
    """误差界反演与交叉验证。"""

    def test_inversion_roundtrip(self):
        for s in (0.06, 0.11, 0.2, 0.4):
            self.assertAlmostEqual(
                bk.invert_increasing(bk.center, bk.center(s), 0.0, 0.5), s,
                places=9)
        for s in (0.06, 0.11, 0.6, 1.01):
            self.assertAlmostEqual(
                bk.invert_decreasing(bk.fe_closed, bk.fe_closed(s), 0.0, 2.0),
                s, places=9)

    def test_f_q_inverts_to_paper_s(self):
        m = bk.build_metrics()
        inv = m["inversion"]
        sq = inv["s_from_F_quantum"]
        self.assertTrue(sq["lo"] <= sq["paper_param"] <= sq["hi"])
        sc = inv["s_from_F_classical"]
        self.assertTrue(sc["lo"] <= sc["paper_param"] <= sc["hi"])

    def test_two_fidelities_recover_same_eta_and_r(self):
        m = bk.build_metrics()
        inv = m["inversion"]
        self.assertTrue(inv["eta_squared_recovered"]["contains_paper_0.99"])
        self.assertTrue(inv["r_recovered"]["contains_paper_1.15"])

    def test_center_inconsistent_with_same_noise(self):
        m = bk.build_metrics()
        inv = m["inversion"]
        # 中心反演出的 s 低于 η=1 的物理下界，且与 F_q 的 s 区间不相交。
        self.assertTrue(inv["s_from_center_target_minus_0.270"]
                        ["below_physical_lower_bound"])
        sq_lo = inv["s_from_F_quantum"]["lo"]
        s_cen = inv["s_from_center_target_minus_0.270"]["value"]
        self.assertLess(s_cen, inv["s_from_center_target_minus_0.270"]
                        ["physical_lower_bound_s"])
        self.assertLess(s_cen, sq_lo)
        predicted = inv["center_predicted_from_F_q_interval"]
        self.assertAlmostEqual(predicted["observed_to_interval"],
                               predicted["lo"] - bk.CENTER_PAPER_READ)
        self.assertAlmostEqual(predicted["observed_to_interval"],
                               inv["required_reading_error_delta_star"])
        # 预定比较容差下中心不通过；需要约 5 倍容差的读图误差才能相交。
        self.assertFalse(m["recomputed"]["fig2b_center"]["within"])
        self.assertGreater(inv["required_reading_error_delta_star"], 0.04)


class DeterminismTest(unittest.TestCase):
    """输出确定性：重复构建与端到端运行结果一致。"""

    def test_build_metrics_deterministic(self):
        a = json.dumps(bk.build_metrics(), sort_keys=True)
        b = json.dumps(bk.build_metrics(), sort_keys=True)
        self.assertEqual(a, b)

    def test_run_writes_metrics_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub" / "metrics.json"
            bk.run(out)
            self.assertTrue(out.is_file())
            self.assertTrue((Path(tmp) / "sub" / "comparison.csv").is_file())
            parsed = json.loads(out.read_text())
            self.assertTrue(parsed["deterministic"])
            self.assertFalse(parsed["cross_validation_summary"][
                "fig2b_center_same_noise"])
            with out.with_name("comparison.csv").open() as stream:
                rows = {row["quantity"]: row for row in csv.DictReader(stream)}
            self.assertEqual(len(rows), 7)
            self.assertEqual(rows["fig2b_center"]["within"], "False")
            self.assertEqual(rows["F_classical"]["within"], "True")
            self.assertAlmostEqual(float(rows["eta_squared_recovered"]["estimate"]),
                                   1/parsed["inversion"]["s_from_F_classical"]["value"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
