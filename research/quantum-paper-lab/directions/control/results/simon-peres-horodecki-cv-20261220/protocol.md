# Peres-Horodecki separability criterion for continuous variable systems 对照协议

2026-12-20。登记并复算 R. Simon，[Peres-Horodecki separability criterion for continuous variable systems](https://doi.org/10.1103/PhysRevLett.84.2726)，Physical Review Letters 84, 2726 (2000)；arXiv:quant-ph/9909044v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/9909044) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：双模 Wigner 相空间部分转置为镜像反射 $\Lambda=\mathrm{diag}(1,1,1,-1)$；$[x,p]=i$（真空方差 $1/2$）下协方差矩阵 $V+\frac{i}{2}\Omega\ge0$。
- **复现范围**：复算式 (14)/(34) 可分态协方差矩阵不变量判据、标准形 $4(ab-c_1^2)(ab-c_2^2)\ge(a^2+b^2)+2|c_1c_2|-1/4$、对易算符 $\hat X,\hat Y$ 总方差下界 4，以及 $\det C\ge0$ 可分引理；在 500 组随机物理双模协方差矩阵上与 PPT 最小辛本征值判据逐点对照。
- **主指标**：原文定理：高斯态可分当且仅当满足式 (34)（等价于部分转置后最小辛本征值 $\ge1/2$）；对易算符总方差 $\ge4$。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../SIMON_PERES_HORODECKI_CV_COMPARISON.md)。
