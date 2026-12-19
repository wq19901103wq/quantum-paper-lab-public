# 热囚禁原子腔 QED 绝热单光子源：仿真对照协议

2026-12-19。首次登记并复算 L.-M. Duan、A. Kuzmich 与 H. J. Kimble，[Cavity QED and quantum-information processing with “hot” trapped atoms](https://doi.org/10.1103/PhysRevA.67.032305)，Phys. Rev. A 67, 032305 (2003)。原文依据[正式版 PDF](../../../references/kimble/fulltext/rfxj2-3k351/DUApra03.pdf)和 [arXiv:quant-ph/0208051v1 源包](https://arxiv.org/src/quant-ph/0208051)（SHA-256 `448b84b6…20fa17`）。未取得作者仿真代码或第三方实现。

## 物理模型与主指标

- 三能级 $\Lambda$ 原子（$|g\rangle, |s\rangle, |e\rangle$）耦合单模腔 $a$（强度 $g(\mathbf r)$）与同空间模式的驱动场 $\Omega(\mathbf r,t)$，腔输出用 $N$ 个离散自由空间模 $b_j$ 表示。初态为 $|g,0\rangle|\mathrm{vac}\rangle$。
- 精确数值模型为式 (20)–(23) 的线性常微分方程组，含暗态/亮态旋转项 $-\dot\theta c_b$、$+\dot\theta c_d$、激发态衰减 $(-i\Delta-\gamma_s/2)c_e$ 和有效耦合 $\kappa'=\sqrt{\kappa\delta\omega/(2\pi)}$。取 $\kappa=1$，驱动包络为高斯形 $\alpha(t)=\alpha_m e^{-(t-T/2)^2/t_w^2}$，$t_w=T/5$，峰值在 $T/2$。不采用绝热近似，用 DOP853（rtol=1e-9, atol=1e-11）积分，默认 $N=600$、带宽 $\omega_b=30\kappa$；测试中与 $N=1000$、$\omega_b=40\kappa$ 对照。
- 理想绝热曲线用式 (18) $f_{\rm id}(t)=\sqrt\kappa\sin\theta\,e^{-\frac\kappa2\int_0^t\sin^2\theta\,d\tau}$，实脉冲用式 (17) 的离散傅里叶和。噪声指标按式 (24)–(26) 计算 $P_{\rm spon}$、$P_{\rm tran}$ 和 $P_{\rm mis}$（未舍入值直接计算，不对输出脉冲再归一化来掩盖损耗）。另检验第 III D 节两组实验参数与经验式 $P_{\rm spon}\approx 1/(4d_{sc})$。

## 原文条件、推断设置与允许偏差

- **图 2、3、5、7、8 的理想虚线**：图 2 图注给出 $g=3\kappa$（及 $6\kappa$）、$\gamma_s=\kappa$、$\Delta=0$、$T=20/\kappa$、$t_w=T/5$；图 3 改为 $T=5/\kappa$；图 5 改为 $g=3\kappa$、$\Delta=\kappa$、$T=30/\kappa$；图 7、8 给出 $g(t)=6\kappa\sin(4\pi t/T+\varphi_0)$、$T=20/\kappa$。这些图注均未写驱动峰值 $\Omega_m$（或 $r_o\alpha_m$）。本复算从原图虚线形状反推 $\Omega_m/g$ 为图 2 = 3、图 3 = 20、图 5 = 2、图 7/8 = 5，并检查整组一致性。**这是推断设置，作者未确认。**
- **纵轴显示比例**：五张图的理想曲线及图 6 实线均满足“按 $\int_0^T|f|^2dt=1$ 归一后再乘 $\sqrt{T/255}$”的统一显示约定（对应 256 点时间网格上按单位间距归一的作图方式）。**这是推断的显示设置，不改变物理保真度或噪声计算。**
- **图 4**：$T=30/\kappa$、$\gamma_s=\kappa$、$\Delta=0$，$\bar g/\kappa=1,\dots,6$ 六个圆圈与经验虚线 $1/(4d_{sc})$。比较时沿用图 5 同档 $T=30/\kappa$ 推断的 $\Omega_m/g=2$。
- **图 6**：正式版图注明确给出 $(g,\Omega_m)=(3\kappa,15\kappa)$、$(6\kappa,30\kappa)$、$(6\kappa,15\kappa)$，$T=20/\kappa$（arXiv v1 TeX 图注为 $3\kappa,6\kappa,3\kappa$，两版不混用）。
- **允许偏差**：正文两位有效数字的概率按末位一半判定（如 4.0% 为 ±0.05 个百分点，3.33% 为 ±0.005 个百分点，0.04% 为 ±0.005 个百分点）。矢量曲线用 CorelDRAW 线宽 0.49975 pt 的一半（半线宽）和 1 个 EPS 点作为读图参照，同时报告全部 256 个顶点的 RMSE 与最大差值。含推断设置的部分单独标明，不据此认定整篇完整复现。
