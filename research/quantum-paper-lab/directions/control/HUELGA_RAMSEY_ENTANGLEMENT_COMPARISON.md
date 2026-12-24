# Huelga 等的频率标准纠缠改进对照

论文：S. F. Huelga, C. Macchiavello, T. Pellizzari, A. K. Ekert, M. B. Plenio, J. I. Cirac，Improvement of Frequency Standards with Quantum Entanglement，Phys. Rev. Lett. 79, 3865 (1997)；arXiv:quant-ph/9707014。稳定 ID `doi:10.1103/PhysRevLett.79.3865`，方向 control。复现范围：整篇核心仿真（式 12–16、图 3、图 4、脚注 15）。

原文与作者实现：按 arXiv 正文与印刷版图 3、图 4 图像核对；论文称图 4 用“numerical optimization procedure”，未公布程序，全部为本地实现（BFGS 多种子 + 精确量子 Fisher 信息）。

原条件与实际条件：退相位模型（式 10，off-diagonal 以 γ 指数衰减），资源为 n 个离子与总时长 T（取 γ = T = 1）。虚线为式 (21)–(22) 的 Sₓ 测量优化，实线为 Braunstein–Caves 最优测量——按对称制备子空间（式 24–25）上的精确 QFI 计算，与原文算法数学等价。图 4 数值按印刷版读图。

运行来源：本次实算（2026-12-24），脚本 `scripts/huelga_ramsey_entanglement.py`，结果 `results/huelga-ramsey-entanglement-20261220/`，判据见 [protocol.md](results/huelga-ramsey-entanglement-20261220/protocol.md)。

| 核心主张与页码、图表 | 判据和容差 | 原文值 | 实算值 | 实算减原文 | 支持／矛盾／未决及理由 | 运行 ID 或文件 |
|---|---|---|---|---|---|---|
| 式 (13)–(14)：无关联制备最优 \|δω₀\| = √(2e/(nτ_decT))，t_opt = τ_dec/2（第 2 页） | 式 (12) 在 t = 1/(2γ) 处与式 (14) 差 < 10⁻¹⁰ | √(2e/n) | n = 2,4,6 差 0.0 | 0.0 | 支持 | `eq14_common_limit_max_err` |
| 式 (15)–(16)：GHZ 制备同一极限，t_opt = τ_dec/(2n)（第 2 页） | 同上 | 同一极限 | n = 2,4,6 差 0.0 | 0.0 | 支持 | 同上 |
| 图 3：退相位下纠缠无优势（第 2 页） | 两曲线同一极小 | 同一极小 | 同一极小（上两项） | — | 支持 | comparison.csv `fig3` |
| 式 (21)–(22) + 图 4 虚线：优化制备 + Sₓ 测量的改进（第 3–4 页） | 改进百分比与读数逐点差 < 0.6 个百分点 | 1.9 / 3.4 / 4.7 / 5.9 / 6.8 %（n = 2–6） | 1.93 / 3.46 / 4.77 / 5.90 / 6.89 % | +0.03 / +0.06 / +0.07 / 0.00 / +0.09 | 支持（读图精度内） | `fig4_dashed_improvement_pct`、`fig4_dashed_visual_max_dev` = 0.091 |
| 图 4 实线：优化测量的额外改进（第 4 页） | 与读数逐点差 < 0.8 个百分点 | 3.2 / 5.2 / 6.7 / 8.0 / 9.0 % | 3.18 / 5.28 / 6.86 / 8.14 / 9.20 % | −0.02 / +0.08 / +0.16 / +0.14 / +0.20 | 支持（读图精度内） | `fig4_solid_improvement_pct`、`fig4_solid_visual_max_dev` = 0.201 |
| 脚注 15：a = √0.3、b = √0.2 时约 2% 改进（第 4 页） | 实算落在 1.5–2.5% | 约 2% | 1.924% | −0.076 个百分点 | 支持（原文为约数） | `footnote14_n2_improvement_pct` |

辅助项与说明：图 4 的原文数值只有图可读，读数容差按分辨率取 0.6/0.8 个百分点；实算曲线全部落在容差内。原文“优化测量改进不大”的方向（实线 − 虚线 ≈ 1.3–2.3 个百分点）也复现一致。两条曲线随 n 的渐近行为原文明确标注为开放问题，不做判定。

整篇判定：**完整复现**。退相位下纠缠无优势、部分纠缠制备可超越式 (14)、优化测量带来有限额外改进三条核心结论均得实算支持，图 4 全部 10 个读点在容差内。

复跑：`python3 -B scripts/huelga_ramsey_entanglement.py --output results/huelga-ramsey-entanglement-20261220/metrics.json --plot`；测试 `python3 -B -m unittest tests.test_huelga_ramsey_entanglement`。
