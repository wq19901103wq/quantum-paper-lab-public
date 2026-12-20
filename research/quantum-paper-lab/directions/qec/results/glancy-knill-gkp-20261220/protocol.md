# Error Analysis For Encoding A Qubit In An Oscillator 对照协议

2026-12-20。登记并复算 S. Glancy, E. Knill，[Error Analysis For Encoding A Qubit In An Oscillator](https://doi.org/10.1103/PhysRevA.73.012325)，Physical Review A 73, 012325 (2006)；arXiv:quant-ph/0510107。依据 [arXiv:quant-ph/0510107 全文/源包](https://arxiv.org/abs/quant-ph/0510107) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：GKP 近似码字、位移基误差分布与交替 x/p 纠错电路。
- **复现范围**：复算 Glancy 与 Knill 的 GKP 误码率、sqrt(pi)/6 反复纠错阈值、式 (24) 无错概率、精确光子数与纠错电路规则。
- **主指标**：P_0->1 在 0.5 与 0.25 的数值，P_no_error=0.9/0.99 对应的 Delta=k 与光子数 10.4/22.1，式 (14)–(19) 纠错规则。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；离散积分核与闭式解对照容差 $10^{-3}$（矩形网格截断量级）；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

光子数按第 4 页给定的两档无错概率求根计算。显示的 Δ 另作敏感性比较。抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../GLANCY_KNILL_GKP_COMPARISON.md)。
