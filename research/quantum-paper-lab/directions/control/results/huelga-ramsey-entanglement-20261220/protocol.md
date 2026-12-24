# Improvement of Frequency Standards with Quantum Entanglement 对照协议

2026-12-24 登记并复核 Susana F. Huelga, Chiara Macchiavello, Thomas Pellizzari, Artur K. Ekert, Martin B. Plenio, Juan I. Cirac，[Improvement of Frequency Standards with Quantum Entanglement](https://doi.org/10.1103/PhysRevLett.79.3865)，Physical Review Letters 79, 3865 (1997)；arXiv:quant-ph/9707014。图 4 读数按印刷版图像对照，未使用作者代码。

## 物理模型与主指标

- **物理模型**：n 个两能级离子在退相位（off-diagonal 指数衰减率 γ）下估计失谐 Δ，总时长 T 与离子数 n 为资源。
- **复现范围**：式 (12)–(16) 无关联与 GHZ 制备的共同极限；式 (21)–(22) 广义 Ramsey（Sₓ 测量）优化；图 4 两条改进曲线（虚线：优化制备加 Sₓ 测量；实线：Braunstein–Caves 最优测量，按对称制备子空间的精确量子 Fisher 信息计算）；脚注 15 的 n=2 算例。
- **主指标**：频率不确定度 \|δω₀\|（γ = T = 1）；相对式 (14) 极限的改进百分比。
- **允许偏差**：式 (14) 共同极限 10⁻¹⁰。图 4 为离散点图，读数容差：虚线 0.6 个百分点、实线 0.8 个百分点（读图精度）。脚注 15 原文“2%”为约数，判据 1.5–2.5%。

## 核心主张与判据

| 主张 | 判据 |
|---|---|
| 式 (14)：两种制备达到同一最优极限 √(2e/(nτ_decT)) | 两种制备在各自最优单次时长处与式 (14) 差 < 10⁻¹⁰ |
| 图 3：退相位下纠缠无优势 | 同一极小值（上项覆盖） |
| 式 (21)–(22) + 图 4 虚线：对称部分纠缠制备加 Sₓ 测量可超越式 (14) | 优化改进百分比与图 4 虚线读数逐点差 < 0.6 个百分点；存下的最优参数回代式 (21) 残差 < 10⁻⁸ |
| 图 4 实线：优化测量带来额外改进 | 精确 QFI 优化改进与图 4 实线读数逐点差 < 0.8 个百分点 |
| 脚注 15：a=√0.3, b=√0.2 时约 2% 改进 | 实算 1.5–2.5% |

## 运行

```
python3 -B scripts/huelga_ramsey_entanglement.py --output results/huelga-ramsey-entanglement-20261220/metrics.json --plot
```

依赖 NumPy 与 SciPy（brentq、minimize）。BFGS 多种子优化，种子固定。测试：`python3 -B -m unittest tests.test_huelga_ramsey_entanglement`。
