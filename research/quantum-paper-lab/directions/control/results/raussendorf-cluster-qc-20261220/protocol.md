# Measurement-based quantum computation on cluster states 对照协议

2026-12-20。登记并复算 Robert Raussendorf, Daniel E. Browne, Hans J. Briegel，[Measurement-based quantum computation on cluster states](https://doi.org/10.1103/PhysRevA.68.022312)，Physical Review A 68, 022312 (2003)；arXiv:quant-ph/0301052v2。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0301052) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：图态/簇态稳定子 $K^{(a)}=\sigma_x^{(a)}\bigotimes_{b\in N(a)}\sigma_z^{(b)}$，Ising 相位纠缠 $S^{ab}$ 与单比特投影测量驱动单向量子计算。
- **复现范围**：复算式 (1)–(6) 簇态稳定子方程（1D 链与 2D 网格）、式 (25)–(31) 五比特链任意 $SU(2)$ 旋转与 Hadamard 门测量序列及随机副产物算符修正，以及簇态抗丢失持久性（persistency）。
- **主指标**：原文结论：单比特测量可确定性模拟任意 $SU(2)$ 旋转、Hadamard 与 $\pi/2$ 相位门；簇态具有持久纠缠。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../RAUSSENDORF_CLUSTER_QC_COMPARISON.md)。
