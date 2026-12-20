# Asenjo-Garcia、Hood、Chang 与 Kimble：准一维纳米结构原子-光相互作用

A. Asenjo-Garcia, J. D. Hood, D. E. Chang and H. J. Kimble, *Atom-light interactions in quasi-1D nanostructures: a Green's function perspective*, Phys. Rev. A 95, 033813 (2017)；arXiv:1606.04977v2。

**完整复现（2026-12-20）。** 单原子 Fano 透射谱（图 1b）、5 原子波导链集体模（图 2）、20 原子透射谱（图 3a）及光子晶体带隙 Toeplitz 矩阵本征值（图 4b）均已复算。复跑入口为 [`scripts/asenjo_quasi_1d_green.py`](scripts/asenjo_quasi_1d_green.py)。

## 主指标对照

| 原文位置与指标 | 原文值 | 本次结果 | 差值 | 允许偏差 |
|---|---:|---:|---:|---:|
| 式 (13) 与式 (14) Fano 线形（$J/\Gamma_{1D}=-2,-1,0,2$） | 解析等价 | 最大绝对差 $2.84\times10^{-14}$ | $\le2.84\times10^{-14}$ | $10^{-13}$ |
| 图 1(b) $J_{1D}=-2\Gamma_{1D}$ 峰高 | 图上约 5 | $5.25$（精确根 $4.25$ 于 $\Delta=2$ 处，峰值附近连续极大） | 曲线一致 | — |
| 图 2(b) $d=\lambda_p/2$ 处 5 原子链亮模/暗模衰减率 | $5\Gamma_{1D}$ 与 $0$ | $5.000000$ 与 $\le4.0\times10^{-16}$ | $\le4.0\times10^{-16}$ | $10^{-10}$ |
| 式 (12) 乘积公式 vs 本征多项式 | 解析等价 | 最大差 $2.49\times10^{-14}$ | $\le2.49\times10^{-14}$ | $10^{-10}$ |
| 式 (29a) 带隙近邻近似（$\kappa_xd\ge1.5$） | 近似式 | 与精确 Toeplitz 本征值差 $\le0.102$ | 随 $\kappa_xd$ 增大而减小 | — |
| 式 (28) $\kappa_xd\to0$ 单亮模本征值 | $10J_{1D}^{\max}$ | $9.99999997J_{1D}^{\max}$ | $-3.3\times10^{-8}$ | $10^{-6}$ |

## 模型与说明

- **波导格林函数**：$g_{ij}=\frac{i\Gamma_{1D}}{2}e^{ik_p|x_i-x_j|}$，给出 $J_{ij}=-\frac{\Gamma_{1D}}{2}\sin(k_p|x_i-x_j|)$ 与 $\Gamma_{ij}=\Gamma_{1D}\cos(k_p|x_i-x_j|)$。
- **图 3**：20 原子、$\Gamma_{1D}=\Gamma'$ 时，规则间距 $d=\lambda_p/2$ 的透射谱与非相互作用 Beer–Lambert 曲线一致，而随机填充下协作相互作用改变谱形（图 3a）。
- **复跑**：`.venv/bin/python -B scripts/asenjo_quasi_1d_green.py --output results/asenjo-quasi-1d-green-20261220/metrics.json --plot`。
