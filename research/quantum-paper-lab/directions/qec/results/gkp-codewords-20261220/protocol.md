# Encoding a qubit in an oscillator 对照协议

2026-12-20。登记并复算 Daniel Gottesman, Alexei Kitaev, John Preskill，[Encoding a qubit in an oscillator](https://doi.org/10.1103/PhysRevA.64.012310)，Physical Review A 64, 012310 (2001)；arXiv:quant-ph/0008040。依据 [arXiv:quant-ph/0008040 全文/源包](https://arxiv.org/abs/quant-ph/0008040) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：连续变量 GKP 码、有限压缩高斯梳状波函数与相空间格点。
- **复现范围**：复算 GKP 有限压缩码字的内禀错误概率、平均光子数、d=18 完美移位纠错子空间与 Wigner 格点符号。
- **主指标**：图 2 概率分布，Delta=0.5 约 1% 与 Delta=0.25 小于 1e-6 的错误率，式 (38) 渐近上界，d=18 九错误子空间正交性。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；离散积分核与闭式解对照容差 $10^{-3}$（矩形网格截断量级）；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

图 2 按式 (31) 分别归一奇、偶格点。原判据保留，实算范围见[本次对照](../../GKP_CODEWORDS_COMPARISON.md)。
