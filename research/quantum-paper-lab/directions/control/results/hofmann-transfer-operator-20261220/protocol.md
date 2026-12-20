# Fidelity and information in the quantum teleportation of continuous variables 对照协议

2026-12-20。登记并复算 Holger F. Hofmann, Toshiki Ide, Takayoshi Kobayashi, Akira Furusawa，[Fidelity and information in the quantum teleportation of continuous variables](https://doi.org/10.1103/PhysRevA.62.062304)，Physical Review A 62, 062304 (2000)；arXiv:quant-ph/0003053v3。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0003053) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：有限压缩双模纠缠资源下的连续变量传态转移算符 $\hat T(\beta)$，在 $[x,y]=i/2$（真空方差 $1/4$）单位制下用位移光子数基与相干态表示。
- **复现范围**：复算式 (7) Fock 基转移算符、式 (13) 相干态积分表示（64x64 Gauss–Hermite 积分对照）、式 (18) 八端口零差有效测量基，以及式 (10) 相干态平均保真度与测量信息（$\beta$ 的经典 Fisher 信息）随压缩参数 $q$ 的消长。
- **主指标**：原文公式：相干态平均保真度 $\bar F=(1+q)/2$；$q=0$ 时 $\bar F=0.5$，$q\to1$ 时 $\bar F\to1$；八端口零差投影到 $\gamma=\beta+q(\alpha-\beta)$。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

保留原 64×64 的失败结果。另以 160 点求积和 81 个 Fock 态检验同一容差。原判据保留，实算范围见[本次对照](../../HOFMANN_TRANSFER_OPERATOR_COMPARISON.md)。
