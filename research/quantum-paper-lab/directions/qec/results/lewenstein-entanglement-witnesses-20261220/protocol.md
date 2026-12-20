# Lewenstein–Kraus–Cirac–Horodecki 纠缠见证优化（Phys. Rev. A 62, 052310；arXiv:quant-ph/0005014）判据

## 原文模型与主指标
- 纠缠见证定义与最优性（定理 1–2、引理 5）：$\mathrm{Tr}(W\sigma)\ge0$ 对一切可分态成立，$\mathrm{Tr}(W\rho)<0$ 探测纠缠态；$W'(\lambda)=(W-\lambda P)/(1-\lambda)$ 仍为见证当且仅当 $\lambda\le\lambda_0=\inf_{|e\rangle}\lambda_{\min}(P_e^{-1/2}W_eP_e^{-1/2})$。
- 主对照：
  1. 式 (23) Horodecki $2\otimes4$ 边沿 PPT 纠缠态族 $\tilde\rho_b$（$0<b<1$）：验证 $\tilde\rho_b\ge0$、$\tilde\rho_b^{T_B}\ge0$、迹为 1，且在 $b=0,1$ 时可分、$0<b<1$ 时 PPT 纠缠。
  2. 式 (15)–(16) 与引理 6：构造 $W_b=P_1+P_1^T$（$P_1$ 为 $\tilde\rho_b$ 核投影），数值计算 $\epsilon_1=\inf_{|e,f\rangle}\langle e,f|W_b|e,f\rangle>0$，验证 $W_1\propto W_b-\epsilon_1\mathbb 1$ 为非可分见证且 $\mathrm{Tr}(W_1\tilde\rho_b)<0$（非可分见证）。
  3. 式 (10)–(11) 见证优化：对非最优见证 $W=W_{\rm Bell}+\eta P$ 计算 $\lambda_0$ 并构造更精细见证，验证优化后探测范围扩大。
  4. 式 (19)–(22) 正映射同构：验证 $\bar E_X(\rho)$ 出现负本征值当且仅当见证 $W_X$ 探测到 $\rho$。
  5. Bell 对角态最优见证：$2\otimes2$ 与 $2\otimes4$ 可分态随机采样 5000 组检验见证非负性。

## 允许偏差
- $\tilde\rho_b$ 本征值下界 $\ge-10^{-12}$；5000 组可分态上见证期望违背量 $\le 10^{-8}$；$\lambda_0$ 优化后见证范数严格增大；正负映射对应误差 $\le 10^{-12}$。

## 2026-12-20 复核说明

只完成首步候选 W₁。极小值的有限次搜索和积态抽样不能判定最优。原判据保留，实算范围见[本次对照](../../LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md)。
