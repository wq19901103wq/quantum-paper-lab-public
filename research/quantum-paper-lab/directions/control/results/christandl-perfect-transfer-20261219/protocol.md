# Perfect state transfer in quantum spin networks 对照协议

2026-12-19。登记并复算 Matthias Christandl, Nilanjana Datta, Artur Ekert, Andrew J. Landahl，[Perfect state transfer in quantum spin networks](https://doi.org/10.1103/PhysRevLett.92.187902)，Physical Review Letters 92, 187902 (2004)；arXiv:quant-ph/0309131v2。依据 [arXiv:quant-ph/0309131 源包](https://arxiv.org/src/quant-ph/0309131) 中的 TeX 与矢量图源文件复算，未使用作者未公开的计算脚本。

## 物理模型与主指标

- **物理模型**：XX 自旋网络、超立方体笛卡尔积、工程化耦合链与海森堡局域磁场补偿。
- **复现范围**：精确对角化单激发哈密顿量，核对 Christandl 等关于均匀链、超立方体、工程化链及海森堡补偿磁场的完美传态结论。
- **主指标**：均匀链仅 N=2,3 完美传态；超立方体在 t=pi/2 与 t=pi/sqrt(2) 完美传态且距离 2log3 N；工程化链 F(t)=[-i sin(lambda t/2)]^(N-1)。
- **允许偏差**：矢量图按原图刻度线标定，坐标量化舍入容差取 1–5 个 EPS 整数单位；解析恒等式与矩阵谱/保真度对照容差 $10^{-11}$ 至 $10^{-12}$。无训练、抽样或选模。
