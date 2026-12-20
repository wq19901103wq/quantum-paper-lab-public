# Gaussian transformations and distillation of entangled Gaussian states 对照协议

2026-12-20。登记并复算 Jaromir Furasek，[Gaussian transformations and distillation of entangled Gaussian states](https://doi.org/10.1103/PhysRevLett.89.137904)，Physical Review Letters 89, 137904 (2002)；arXiv:quant-ph/0204069v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0204069) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：高斯完全正映射的 Jamiołkowski 同构协方差矩阵 $\Gamma=(A,C;C^T,B)$ 与 Schur 补输出变换式 (7)、Bell 测量条件位移式 (8)。
- **复现范围**：复算式 (7) 输出协方差矩阵（与 Wigner 精度矩阵直接积分对照）、式 (8) 条件位移矢量的统计协方差，以及式 (11)–(13) 双拷贝最优高斯蒸馏协议（本地辛变换 + 单模真空投影）不能增加对数负性。
- **主指标**：原文定理：对给定高斯输入，概率性 LOCC 高斯映射可由确定性映射实现，因此单拷贝与双拷贝高斯 LOCC 协议均不能提纯纠缠。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md)。
