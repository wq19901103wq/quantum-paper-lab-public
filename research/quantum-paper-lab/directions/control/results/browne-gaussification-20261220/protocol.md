# Driving non-Gaussian to Gaussian states with linear optics 对照协议

2026-12-20。登记并复算 Daniel E. Browne, Jens Eisert, Stefan Scheel, Martin B. Plenio，[Driving non-Gaussian to Gaussian states with linear optics](https://doi.org/10.1103/PhysRevA.67.062320)，Physical Review A 67, 062320 (2003)；arXiv:quant-ph/0211173v1。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0211173) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：两份全同双模态经本地 50:50 分束器混合并对两臂输出作真空投影（Gaussification），Schmidt 系数递推式 (6) 与一般二维递推式 (23)。
- **复现范围**：复算初态 $|0,0\rangle+\lambda|1,1\rangle$ 在迭代 $i=1,2,3$ 步后的总成功概率与对目标双模压缩真空（$q=\lambda$）的保真度（图 2–3）、比值 $\alpha_{1,1}/\alpha_{0,0}=\lambda$ 不变性与向 $\lambda^n$ 的收敛（式 12–18），以及一般二维初态一步消去奇次项并收敛于 $\hat Q(\Gamma)|0,0\rangle$（式 23、40）。
- **主指标**：原文结论：$\alpha_{n,n}\to\lambda^n$；$\lambda=0.5$ 时 3 步后总成功概率仍高于 0.5、保真度接近 1；奇次项 $m+n$ 为奇数时一步迭代后为零。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。
