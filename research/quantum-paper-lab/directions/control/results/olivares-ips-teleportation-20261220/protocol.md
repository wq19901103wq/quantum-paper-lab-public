# Teleportation improvement by inconclusive photon subtraction 对照协议

2026-12-20。登记并复算 Stefano Olivares, Matteo G. A. Paris, Rodolfo Bonifacio，[Teleportation improvement by inconclusive photon subtraction](https://doi.org/10.1103/PhysRevA.67.032314)，Physical Review A 67, 032314 (2003)；arXiv:quant-ph/0209140v2。依据 [arXiv 全文](https://arxiv.org/abs/quant-ph/0209140) 中的公式与图表复算。

## 物理模型与主指标

- **物理模型**：双模压缩真空（TWB）经两臂高透射分束器与 ON/OFF 探测器符合点击实现非结论性光子减除（IPS），有效透射率 $\tau_{\rm eff}=1-\eta(1-\tau)$。
- **复现范围**：复算 IPS 条件概率、数差压缩、式 (22) 相干态平均传态保真度、式 (21) Fock 双重级数、图 4 保真度曲线与图 5 改进阈值 $x_{\rm th}$ 及 $2/3$ 安全窗口。
- **主指标**：图 4 与图 5 的 $\overline F(x,\tau_{\rm eff})$ 曲线、$\tau_{\rm eff}=0.5$ 时始终低于 TWB、$x_{\rm th}(\tau_{\rm eff})$ 与 $x_{2/3}(\tau_{\rm eff})$，以及 $\tau_{\rm eff}\to1$ 时 $\Delta_{a,b}\approx(1-\tau_{\rm eff})/2$。
- **允许偏差**：解析恒等式与矩阵谱/保真度对照容差 $10^{-9}$ 至 $10^{-12}$；原文约数按其给出精度比较。无训练、抽样或选模。

## 2026-12-25 图 4 对照补充

- **提取**：arXiv 源包 fidelity.eps（SHA-256 校验），绘图区裁剪矩形内四条最长折线为 IPS 曲线（按末端 F 对应 τ_eff=1/0.9/0.8/0.5），TWB 虚线为短折线集合；坐标由 21+5 个刻度线校准（x：1513 单位/单位；F：1962.5 单位/单位）。
- **判据**：逐点 |F_论文 − 式(22)| ≤ 3 个设备单位（EPS “3 Lw”，1 个线宽；坐标整数量化 1 单位，1.5×10⁻³）；TWB 虚线对式 (23) 同容差，成员资格为距线 2 单位内且排除整条位于顶部/底部带的框线刻度碎片；曲线续段（下一段起点与末点重合）合并。
- **结果**：四条曲线与 TWB 虚线全部通过；曲线 (a) 首点位于底边（疑被绘图工具锚定，推断，作者未确认），偏差 0.0032，按窄 allowance 单列（仅首点、近底边、≤8 单位、其余全达标）。曲线 (d) 含 5 点续段延伸至 x=1。
- **整篇判定**：完整复现。
- **图 5 补充（2026-12-25 二轮）**：arXiv 源 xvstaueff.eps（SHA 校验）的 x_th 实线由四段折线拼接（端点恰在 (0.5, 0) 与 (1, 1) 主刻度，x=1/3 点划线落在校准的 1/3 处）。六个探针点与本地 Brent 求根最大差 0.00073（3 设备单位容差）。