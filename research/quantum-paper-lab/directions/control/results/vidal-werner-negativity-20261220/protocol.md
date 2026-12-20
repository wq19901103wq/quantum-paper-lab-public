# A computable measure of entanglement 对照协议

2026-12-20。登记并复算 G. Vidal, R. F. Werner，[A computable measure of entanglement](https://doi.org/10.1103/PhysRevA.65.032314)，Physical Review A 65, 032314 (2002)；arXiv:quant-ph/0102117v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0102117) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：任意二分体密度矩阵部分转置迹范数 $\|\rho^{T_A}\|_1$，负性 $\mathcal N=(\|\rho^{T_A}\|_1-1)/2$ 与对数负性 $E_{\mathcal N}=\log_2\|\rho^{T_A}\|_1$。
- **复现范围**：复算纯态 Schmidt 公式 (48)、$U\otimes U$ 对称同向/Werner 态（$d=2,3,4$）部分转置谱与可分=PPT 性质、传态单态距离/信道保真度上界式 (39)–(40) 及高斯态 PT 辛谱公式 (57)。
- **主指标**：原文公式：纯态 $\mathcal N=\frac12[(\sum c_\alpha)^2-1]$；同向态 $F_{\rm opt}\le(1+2\mathcal N)/m$，信道保真度 $\le2(\mathcal N+1)/(m+1)$；可分同向态 $\mathcal N=0$。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../VIDAL_WERNER_NEGATIVITY_COMPARISON.md)。
