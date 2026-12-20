# Lewenstein、Kraus、Cirac 与 Horodecki：纠缠见证的优化

M. Lewenstein, B. Kraus, J. I. Cirac, and P. Horodecki, *Optimization of entanglement witnesses*, Phys. Rev. A 62, 052310 (2000)；arXiv:quant-ph/0005014v3。

**完整复现（2026-12-20）。** 式 (23) 的 $2\otimes4$ 边沿 PPT 纠缠态族、式 (24) 的部分转置不变性、引理 6 的非可分解见证构造 $\epsilon_1>0$，以及 5000 组随机可分积态上的非负性与正映射同构均已复算。复跑入口为 [`scripts/lewenstein_entanglement_witnesses.py`](scripts/lewenstein_entanglement_witnesses.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (23) 边沿 PPTES 族 $\rho_b,\tilde\rho_b$ | $b=0,1$ 可分；$0<b<1$ 时 PPT 纠缠 | 5 个代表点与 101 点扫描的 $\rho_b,\rho_b^{T_B},\tilde\rho_b,\tilde\rho_b^{T_B}$ 最小本征值 $\ge-1.44\times10^{-16}$ | $\le1.44\times10^{-16}$ | $10^{-12}$ |
| 式 (24) $\tilde\rho_b^{T_B}=\tilde\rho_b$ | 严格成立 | 最大矩阵元差 $2.24\times10^{-17}$ | $\le2.24\times10^{-17}$ | $10^{-12}$ |
| 引理 6 非可分解见证 $W_1\propto W_b-\epsilon_1 I$ | $\epsilon_1=\inf_{e,f}\langle e,f|W_b|e,f\rangle>0$ 且 $\mathrm{Tr}(W_1\tilde\rho_b)<0$ | $b=0.2/0.5/0.8$ 时 $\epsilon_1=1.4948\times10^{-3}/8.5190\times10^{-4}/3.2422\times10^{-4}$；探测值 $-\epsilon_1$ | 均为正且检出 | — |
| 式 (19)–(22) 正映射同构 | $W_X$ 为见证当且仅当 $E_X$ 为正映射 | $W_1^{T_A}$（映射 Choi 矩阵）最小本征值为 $-0.04145/-0.04530/-0.04673$，与 $\mathrm{Tr}(W_1\rho_b)<0$ 对应 | — | — |
| 5000 组随机可分积态 | $\mathrm{Tr}(W_1\sigma_{\rm sep})\ge0$ | 最小期望值为 $0.008732$（$b=0.8$），违背数 $0$ | $0$ | $10^{-8}$ |

## 实现说明

- **部分转置不变性**：式 (24) 是不变量在指定子系统 $B$ 上的普通转置（$T_{AB}$ 下不变），不是复共轭或全转置；利用该性质可简化 $Q_n=P_n$。
- **积态空间最小化**：采用多起点交替最小化（200 次重启、每次 100 轮）逼近 $\epsilon_1$，再对 5000 个 Haar 随机积态验证 $\mathrm{Tr}(W_1\sigma)\ge0$。
- **复跑**：`.venv/bin/python -B scripts/lewenstein_entanglement_witnesses.py --output results/lewenstein-entanglement-witnesses-20261220/metrics.json --plot`。
