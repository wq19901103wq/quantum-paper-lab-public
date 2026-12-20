# Christandl 等任意态完美传态：两链超立方体、经典 hitting time 与工程化链对照

**完整复现。** 2026 年 12 月 20 日计为第 27 篇完整复现。在单激发子空间精确对角化邻接矩阵，复现两链笛卡尔积 $P_3^{\times d}$ 在固定时间 $t_0=\pi/\sqrt2$ 的完美传态（通信距离 $2\log_3 N$）及式 (52)/(54) 经典连续时间随机游走平均 hitting time $t_{\rm cl}=2d-2+\frac43 3^d$ 的指数分离；复算均匀链 $N\ge4$ 不能完美传态的 $\cos(2\theta)/\cos\theta\notin\mathbb Q$ 条件，以及一链超立方体列投影所得工程化链 $J_i=\sqrt{i(N_C-i)}$ 在 $t=\pi/2$ 的任意长度完美传态。

M. Christandl、N. Datta、T. C. Dorlas、A. Ekert、A. Kay 与 A. J. Landahl，[Perfect Transfer of Arbitrary States in Quantum Spin Networks](https://doi.org/10.1103/PhysRevA.71.032312)，Phys. Rev. A 71, 032312 (2005)。依据 [arXiv:quant-ph/0411020v2 全文](https://arxiv.org/abs/quant-ph/0411020) 中的式 (21)、(27)、(33)、(52)–(60) 复算。本报告与其 2004 年 PRL 92, 187902 短文的完美传态复现分开登记。

![Christandl 等两链超立方体上量子常数时间与经典平均 hitting time 的指数分离](results/christandl-arbitrary-transfer-20261220/comparison.png)

## 两链超立方体：量子完美传态 vs 经典平均 hitting time

| 维数 $d$ | 节点数 $N=3^d$ | 量子时间 $t_0=\pi/\sqrt2$ | 量子传输概率 | 经典闭式 (52)/(54) | Markov 链基本矩阵精确解 | $t_{\rm cl}/t_0$ |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 2.221441469 | 1.000000000 | 4 | 4.000000 | 1.8006 |
| 2 | 9 | 2.221441469 | 1.000000000 | 14 | 18.000000 | 6.3022 |
| 3 | 27 | 2.221441469 | 1.000000000 | 40 | 55.285714 | 18.0063 |
| 4 | 81 | 2.221441469 | 1.000000000（$81\times81$ 矩阵演化） | 114 | —（按式 (52) 闭式） | 51.3180 |

注：原文式 (54) 采用长时间平稳分布近似 $P^{2n}_{A,B}\to a_0=\frac32 3^{-d}$，故闭式 $2d-2+\frac43 3^d$ 是精确解的下界近似，$d=2,3$ 时精确值略高（$18$ 与 $55.285714$），指数增长规律完全一致。

## 均匀链无理性与工程化链

- **均匀链 $N\ge4$**：取式 (27) 比值 $\cos(2\pi/(N+1))/\cos(\pi/(N+1))$，$N=4$ 时为黄金分割倒数相关无理数 $(3-\sqrt5)/2=0.3819660113$；$N=5$ 时为 $1/\sqrt3=0.5773502692$；$N=4..20$ 的最佳有理逼近（分母 $\le10^4$）误差均非零且最大达 $3.04\times10^{-8}$，符合原文代数次数论证。
- **工程化链**：$J_i=\sqrt{i(N_C-i)}$ 在 $N_C=2,3,4,6,10,20$ 时于 $t=\pi/2$ 的端到端传输概率均为 $1$（最大数值误差 $1.3\times10^{-15}$）。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/christandl_arbitrary_transfer.py --output results/christandl-arbitrary-transfer-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_christandl_arbitrary_transfer.py"
```
