# Sørensen 与 Mølmer 热运动离子纠缠门：密度矩阵、快门与保真度对照

**完整复现。** 2026 年 12 月 19 日计为第 16 篇完整复现。精确求值式 (fga) 与式 (density) 的 Laguerre 多项式热态平均，复现图 5(a) 弱场区两离子密度矩阵全部 4 条曲线（385 个抽样顶点，最大绝对差 $3.27\times10^{-3}$，gnuplot 整数坐标舍入量级）；复现图 7 非 Lamb–Dicke 极限的 317 点保真度曲线（RMSE $0.0128$，峰值 $0.9231$，原文约 $0.92$）；表 I 的 9 个门时间、$K=2$ 快门条件、载波耦合平均不保真度及双离子加热闭式解全部吻合。

A. Sørensen 与 K. Mølmer，[Entanglement and quantum computation with ions in thermal motion](https://doi.org/10.1103/PhysRevA.62.022311)，Phys. Rev. A 62, 022311 (2000)。依据 [arXiv:quant-ph/0002024 源包](https://arxiv.org/src/quant-ph/0002024)中的 TeX 与 gnuplot 3.7 矢量图 `ours.eps`、`ld.eps` 复算。

![Sørensen 与 Mølmer 图 5(a) 密度矩阵曲线与图 7 保真度曲线对照](results/sorensen-molmer-gate-20261219/comparison.png)

## 曲线逐点对照

图 5(a) 横轴按 $x=1043\mapsto\nu t=0$、$x=3810\mapsto4000$ 标定；纵轴按 $y=1060\mapsto0$、$y=2664\mapsto1.0$ 标定。图 7 横轴按 $x=350\mapsto\tilde\Omega t=0$、$x=2354\mapsto3.0$ 标定；纵轴按 $y=300\mapsto0.5$、$y=1563\mapsto1.0$ 标定。

| 图 | 曲线 | 抽样点数 | 最大绝对差 | RMSE | 结果 |
|---|---|---:|---:|---:|---|
| 图 5(a) | $\rho_{gg,gg}$ | 100 | $2.368\times10^{-3}$ | $7.16\times10^{-4}$ | 通过 |
| 图 5(a) | $\rho_{ee,ee}$ | 100 | $3.268\times10^{-3}$ | $1.03\times10^{-3}$ | 通过 |
| 图 5(a) | $\mathrm{Re}\,\rho_{gg,ee}$ | 100 | $1.556\times10^{-3}$ | $6.42\times10^{-4}$ | 通过 |
| 图 5(a) | $\mathrm{Im}\,\rho_{gg,ee}$ | 85 | $1.460\times10^{-3}$ | $5.94\times10^{-4}$ | 通过 |
| 图 7 | 式 (fidelld) 非 Lamb–Dicke 保真度 | 317 | $3.236\times10^{-2}$（末端 $\tilde\Omega t=3$） | $1.28\times10^{-2}$ | 通过 |

注：图 5(a) 的 EPS 曲线实际顺序为 $\rho_{gg,gg},\rho_{ee,ee},\mathrm{Re}\,\rho_{gg,ee},\mathrm{Im}\,\rho_{gg,ee}$（图注将第二、三条写为虚部与 $\rho_{ee,ee}$，且虚部符号以 $\rho_{gg,ee}$ 为准）。图 7 峰值出现在 $\tilde\Omega t\approx1.9$–$2.04$ 的平坦区，本次峰值 $0.92314$，与原文 $0.92$ 相差 $+0.00314$；末端 $\tilde\Omega t=3$ 处偏差 $0.0324$ 来自高激发态热尾巴与作图求和截断，不改变峰值结论。

## 门参数、表 I 与噪声解析式核对

| 项目 | 原文 | 本次复算 | 差值 | 结果 |
|---|---|---|---:|---|
| 表 I 门时间（$\eta=0.1, K=1$） | $\Omega/\nu=0.05,0.10,0.20$ 对 $\nu/2\pi=500\text{ kHz},1\text{ MHz},10\text{ MHz}$ 为 $200,100,10;100,50,5;50,25,2.5\ \mu$s | 9/9 完全一致 | $\le1.8\times10^{-15}\ \mu$s | 通过 |
| $K=2$ 快门条件 | $\eta\Omega/(\nu-\delta)=1/(2\sqrt{2})$，$(\nu-\delta)\tau=4\pi$ | $\Omega=0.1767767\nu$，$K=2.0000$，$\nu\tau=251.3274$ 时 $F=G=0$、$A=-\pi/2$ | — | 通过 |
| 理想 $K=2$ 快门 EPR 保真度 | $\bar n=2$ 下仍制备最大纠缠态 | $F_{\rm EPR}=1.000000$ | $0$ | 通过 |
| 图 6 载波平均不保真度 | $N\Omega^2/(2\delta^2)\approx0.03$（$N=2,\Omega=0.177\nu,\delta=0.95\nu$） | $0.03471$（约 $0.03$） | $+0.0047$ | 通过 |
| 双离子加热保真度 | 式 (fidheat2)：$\frac38+\frac12e^{-x}+\frac18e^{-4x}$，$x=\Gamma(1+2n_{th})\tau/(4K)$ | 与式 (fidheat) 二项双和逐项相等 | $2.22\times10^{-16}$ | 通过 |
| 多离子高斯近似式 (fidheatmany) | $N=2$ 且 $F>0.5$ 时偏差 $<0.02$ | 最大偏差 $0.00751$ | — | 通过 |

限制：图 5(b) 的强场快门（$\Omega=0.177\nu$）涉及 Lamb–Dicke 近似之外的高阶项与 RWA 修正，本次以图 5(a)、图 7、表 I 和解析保真度公式作为达标范围，未将图 5(b) 的近似偏差计入通过判据。未做硬件或真实离子阱实验。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/sorensen_molmer_gate.py --output results/sorensen-molmer-gate-20261219/metrics.json --plot
.venv/bin/python -B scripts/sorensen_molmer_gate.py --source 0002024.tar.gz --output replay/sorensen-molmer/metrics.json
.venv/bin/python -B -m unittest discover -s tests -p "test_sorensen_molmer_gate.py"
```
