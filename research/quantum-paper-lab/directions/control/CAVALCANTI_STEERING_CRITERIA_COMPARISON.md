# Cavalcanti、Jones、Wiseman 与 Reid：EPR 导引的实验判据

E. G. Cavalcanti, S. J. Jones, H. M. Wiseman, and M. D. Reid, *Experimental criteria for steering and the Einstein-Podolsky-Rosen paradox*, Phys. Rev. A 80, 032112 (2009)；arXiv:0907.1109v2。

**完整复现（2026-12-20）。** 连续变量加性判据、EPR-Reid 乘性判据与可分性边界（图 2），以及双比特 Werner 态上三类线性 steering 不等式的临界混合参数均已复算。复跑入口为 [`scripts/cavalcanti_steering_criteria.py`](scripts/cavalcanti_steering_criteria.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (71) CV 可分性边界 | $\mu_{\rm sep}=\sqrt{\bar n/(1+\bar n)}$ | 与协方差矩阵直接计算最大差 $4.44\times10^{-16}$ | $\le4.44\times10^{-16}$ | $10^{-12}$ |
| 式 (74) 加性 steering 边界 | $\mu_{\rm add}=\sqrt{\frac{1+4\bar n}{4\bar n(1+\bar n)}}$ | 最大差 $1.78\times10^{-15}$ | $\le1.78\times10^{-15}$ | $10^{-12}$ |
| 式 (77) EPR-Reid 乘性 steering 边界 | $\mu_{\rm mult}=\sqrt{\frac{1+2\bar n}{2(1+\bar n)}}$ | 最大差 $8.88\times10^{-16}$；全区间满足 $\mu_{\rm sep}<\mu_{\rm mult}<\mu_{\rm add}$ | $\le8.88\times10^{-16}$ | $10^{-12}$ |
| 式 (39) Werner 态 3 设置 steering 阈值 | $\mu>(\sqrt5-1)/2\approx0.618034$ | $0.6180339887498949$ | $<10^{-15}$ | $10^{-12}$ |
| 式 (57) 与线性 3 设置式 (66) Werner 阈值 | $\mu>1/\sqrt3\approx0.577350$ | $0.5773502691896258$ | $<2\times10^{-16}$ | $10^{-12}$ |
| 式 (64) 线性 2 设置 Werner 阈值 | $\mu>1/\sqrt2\approx0.707107$ | $0.7071067811865475$ | $<10^{-15}$ | $10^{-12}$ |
| Werner 态可分（PPT）与理论 steering 边界 | $\mu=1/3$ 与 $\mu=1/2$ | $1/3$ 与 $1/2$ | $0$ | $10^{-12}$ |

## 模型与实现说明

- **归一化**：连续变量协方差矩阵采用 $[x,p]=2i$（真空方差为 $1$），此时加性判据界为 $2$，可分推断方差界为 $4$；换算到真空方差 $1/4$ 即得原文图 2 曲线。
- **Werner 态**：$\rho_W=\mu|\psi^-\rangle\langle\psi^-|+(1-\mu)I/4$，各判据左端随 $\mu$ 单调变化，数值求根与解析阈值一致到 $10^{-16}$。
- **复跑**：`.venv/bin/python -B scripts/cavalcanti_steering_criteria.py --output results/cavalcanti-steering-criteria-20261220/metrics.json --plot`。
