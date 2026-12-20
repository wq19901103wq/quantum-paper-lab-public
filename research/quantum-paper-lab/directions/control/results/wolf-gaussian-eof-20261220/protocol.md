# Gaussian Entanglement of Formation 对照协议

2026-12-20。登记并复算 M. M. Wolf, G. Giedke, O. Kruger, R. F. Werner, J. I. Cirac，[Gaussian Entanglement of Formation](https://doi.org/10.1103/PhysRevA.69.052320)，Physical Review A 69, 052320 (2004)；arXiv:quant-ph/0306177v2。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0306177) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：双模高斯态协方差矩阵（真空=1），纯高斯态分解 $\gamma_p = X \oplus X^{-1}$ 满足 $C_p^{-1} \le X \le C_q$；对称态最优纯态与 PT 最小辛本征值重合。
- **复现范围**：复算对称双模高斯态 $E_G = H(r_0)$ 闭式与一维 rim 参数化 $\det(C_q-X)=\det(X-C_p^{-1})=0$ 全局极小化的等价性（60 组随机物理态）、对称态可加性、图 2–3 损耗光纤对称/非对称传输对比（$r=1, \tau=0,1$）及图 4 纠缠随初始压缩饱和。
- **主指标**：原文结论：对称态闭式与可加性；$\tau=0$ 非对称传输始终占优；$\tau=1$ 时对称传输在中等距离反超（交叉点 $\ell/\ell_A\approx0.1$）；$\ell/\ell_A=0.2,0.5,1.0$ 时增大压缩的增益趋于饱和。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-20 复核说明

抽样按脚本固定种子执行，原记录中“无抽样”的表述有误。原判据保留，实算范围见[本次对照](../../WOLF_GAUSSIAN_EOF_COMPARISON.md)。
