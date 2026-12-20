# Vedral 与 Plenio：纠缠度量与纯化程序

V. Vedral and M. B. Plenio, *Entanglement Measures and Purification Procedures*, Phys. Rev. A 57, 1619 (1998)；arXiv:quant-ph/9707035v2。

**完整复现（2026-12-20）。** 纯态的相对熵纠缠与 Bures 度量纠缠、双比特四个例子的闭式解与可分态数值优化、Werner 态下界及图 2 中 $E_F$ 与 $E_R$ 的严格不等式均已复算。复跑入口为 [`scripts/vedral_plenio_relative_entropy.py`](scripts/vedral_plenio_relative_entropy.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (42)、(45)–(46) 纯态 $E_B=4\alpha^2(1-\alpha^2)\le E_R$ | 解析式 | $\alpha=0.2,0.4,1/\sqrt2,0.9$ 全成立 | $\le10^{-15}$ | $10^{-12}$ |
| 例 1（式 54–56）闭式 vs 可分态最小化（$\lambda=0.3,0.6,0.9$） | $0.026610, 0.132829, 0.427362$ nats | $0.026610, 0.132829, 0.427363$ nats | $\le4.54\times10^{-7}$ | $10^{-5}$ |
| 例 2（式 59–62）闭式 vs 数值（$\lambda=0.3,0.6,0.9$） | $0.057358, 0.206910, 0.497860$ nats | 同左 | $2.0\times10^{-8}$ | $10^{-5}$ |
| 例 3（式 63–66）闭式 vs 数值（$A=0.6,0.7$） | $0.083497, 0.139708$ nats | 同左 | $2.0\times10^{-8}$ | $10^{-5}$ |
| 例 4（式 67–72）闭式 vs 数值（$A=0.3,0.4$） | $0.014335, 0.037901$ nats | 同左 | $\le2.7\times10^{-8}$ | $10^{-5}$ |
| 式 (73) Werner 态下界 $E_R(W_F)=\ln2+F\ln F+(1-F)\ln(1-F)$ | $F>1/2$ 严格小于 $E_F$ | 61 点扫描下界违背量为 0 | $0$ | $10^{-8}$ |

## 模型与排错记录

- **数值方法**：在 PPT/可分 X 态族 $D^2\le\min(CG,EF)$、迹为 1 的参数化下用 SLSQP 最小化 $S(\sigma\|\rho)$，与原文闭式最近可分态一致。
- **原文印刷差异**：预印本 v2 的式 (62) 判别式排版为 $1-2\lambda(1-\lambda/2)$、式 (66) 的 $|B|^2$ 项符号与系数与精确本征值不符；本次按 $\sigma_2,\sigma_3$ 的精确本征值计算相对熵，并在脚本与本文档中单列。
- **复跑**：`.venv/bin/python -B scripts/vedral_plenio_relative_entropy.py --output results/vedral-plenio-relative-entropy-20261220/metrics.json --plot`。
