# Exploring quantum dynamics in an open many-body system: Transition to superradiance 对照协议

2026-12-20。登记并复算 Alexander Volya, Vladimir Zelevinsky，[Exploring quantum dynamics in an open many-body system: Transition to superradiance](https://doi.org/10.1088/1464-4266/5/3/385)，Journal of Optics B 5, S385 (2003)；arXiv:quant-ph/0303078v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0303078) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：开放双自旋非厄米有效哈密顿量（式 15–16）与 $N=4$ 费米子在 $\Omega=8$ 等间距轨道上的混沌二体相互作用模型（式 17–24）。
- **复现范围**：复算双自旋模型在 $\gamma=2\alpha$ 处的 Exceptional Point：弱衰减下两宽度相等、强衰减下实部兼并且宽度分离为 $\Gamma_+\to\gamma,\Gamma_-\to0$；并在 70 维多体模型上核对宽度求和定则 $\sum_j\Gamma_j=35\gamma$（式 19）与强衰减下的快/慢态分离（式 22）。
- **主指标**：原文结论：$\gamma=2\alpha$ 为相变点；$\sum_j\Gamma_j=-2\mathrm{Im}\mathrm{Tr}\mathcal H=35\gamma$；${\cal N}_\Gamma=\binom{7}{3}=35$ 个态获得快衰减宽度，其余 35 个态趋于稳定。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md)。
