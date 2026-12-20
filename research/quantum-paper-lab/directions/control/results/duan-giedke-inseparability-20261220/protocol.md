# Inseparability criterion for continuous variable systems 对照协议

2026-12-20。登记并复算 Lu-Ming Duan, G. Giedke, J. I. Cirac, P. Zoller，[Inseparability criterion for continuous variable systems](https://doi.org/10.1103/PhysRevLett.84.2722)，Physical Review Letters 84, 2722 (2000)；arXiv:quant-ph/9908056v2。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/9908056) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：EPR 型算符 $\hat u=|a|\hat x_1+\hat x_2/a$、$\hat v=|a|\hat p_1-\hat p_2/a$ 的总方差下界 $a^2+a^{-2}$；高斯态标准形 I/II；热损耗通道中的双模压缩真空。
- **复现范围**：复算式 (3) 可分下界、热损耗 TMSV 总方差与式 (20) 临界时间 $t_{\rm crit}$、大 $\bar n$ 渐近公式，并与 Simon/PPT 部分转置辛本征值判据在 123 组参数点上对照。
- **主指标**：式 (3) 总方差下界 $a^2+a^{-2}$（$a=1$ 时为 2）；式 (20) $t<\frac{1}{2\eta}\ln(1+\frac{1-e^{-2r}}{2\bar n})$ 时纠缠，$\bar n\gg1$ 时 $t_{\rm crit}\approx\frac{1-e^{-2r}}{4\eta\bar n}$。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../DUAN_GIEDKE_INSEPARABILITY_COMPARISON.md)。
