# Quantum Communication Through an Unmodulated Spin Chain 对照协议

2026-12-19。登记并复算 Sougato Bose，[Quantum Communication Through an Unmodulated Spin Chain](https://doi.org/10.1103/PhysRevLett.91.207901)，Physical Review Letters 91, 207901 (2003)；arXiv:quant-ph/0212041v2。依据 [arXiv:quant-ph/0212041 源包](https://arxiv.org/src/quant-ph/0212041) 中的 TeX 与矢量图源文件复算，未使用作者未公开的计算脚本。

## 物理模型与主指标

- **物理模型**：一维铁磁海森堡自旋链、单激发量子行走与 DCT/Bessel 解析传播。
- **复现范围**：复算 Bose 未调制自旋链在 t0∈[0,4000/J] 内的最大传态保真度与共享纠缠，对照图 2 的 79 个柱状值和 320 个曲线顶点，并核对解析极限。
- **主指标**：图 2（N=2..80）最大保真度柱、最大共享纠缠曲线，N=2,4,8,80 的数值结论，四自旋环完美传态与 Airy 渐近式。
- **允许偏差**：矢量图按原图刻度线标定，坐标量化舍入容差取 1–5 个 EPS 整数单位；解析恒等式与矩阵谱/保真度对照容差 $10^{-11}$ 至 $10^{-12}$。无训练、抽样或选模。

## 2026-12-20 复核说明

图 2 计数按 N 去重，79 根柱和 79 个纠缠坐标。原判据保留，实算范围见[本次对照](../../BOSE_SPIN_CHAIN_COMPARISON.md)。
