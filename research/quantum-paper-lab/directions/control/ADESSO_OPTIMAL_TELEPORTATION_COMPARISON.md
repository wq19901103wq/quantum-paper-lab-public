# Adesso 与 Illuminati 连续变量最优传态：纠缠与最优保真度等价对照

**完整复现。** 2026 年 12 月 19 日计为第 15 篇完整复现。复算双模及 $N$ 模对称高斯资源的最优相干态传态保真度 $\mathcal F_N^{\rm opt}=(1+\eta_N)^{-1}$，与原图 `finopt.eps` 主图 6 条曲线（$N=2,3,4,8,20,50$）共 152 个矢量顶点、插图 $N=3$ 最优曲线 30 个顶点逐点吻合，最大绝对差分别为 $2.05\times10^{-3}$ 和 $9.63\times10^{-4}$（PScript 整数坐标舍入量级）。最优增益 $g_N^{\rm opt}$、双模非对称压缩 $d^{\rm opt}$、纠缠形成度 $E_F$、传态纠缠 $E_T$ 与三体残余纠缠 $E_\tau$ 的解析关系均核对成立。

G. Adesso 与 F. Illuminati，[Equivalence between Entanglement and the Optimal Fidelity of Continuous Variable Teleportation](https://doi.org/10.1103/PhysRevLett.95.150503)，Phys. Rev. Lett. 95, 150503 (2005)。依据 [arXiv:quant-ph/0412125v4 源包](https://arxiv.org/src/quant-ph/0412125)中的 TeX 公式与 PScript 矢量图 `finopt.eps` 复算。

![Adesso 与 Illuminati 图 1 的 6 条最优保真度曲线与 N=3 插图对照](results/adesso-optimal-teleportation-20261219/comparison.png)

## 曲线逐点对照

主图横轴按 $x=952\mapsto0$ dB、$x=3237\mapsto20$ dB 标定；纵轴按 $y=2030\mapsto0.5$、$y=588\mapsto1.0$ 标定。插图横轴 $4.9$–$5.1$ dB，纵轴 $0.72$–$0.73$。PScript 每个整数坐标在主图约对应 $3.5\times10^{-4}$ 保真度。

| 图 | 资源与 $N$ | 顶点数 | 最大绝对差 | RMSE | 结果 |
|---|---|---:|---:|---:|---|
| 图 1 主图 | 纯态等噪声最优资源，$N=2$ | 25 | $2.046\times10^{-3}$ | $6.82\times10^{-4}$ | 通过 |
| 图 1 主图 | $N=3$ | 25 | $1.077\times10^{-3}$ | $6.44\times10^{-4}$ | 通过 |
| 图 1 主图 | $N=4$ | 25 | $1.321\times10^{-3}$ | $7.05\times10^{-4}$ | 通过 |
| 图 1 主图 | $N=8$ | 25 | $1.374\times10^{-3}$ | $7.67\times10^{-4}$ | 通过 |
| 图 1 主图 | $N=20$ | 25 | $1.565\times10^{-3}$ | $7.87\times10^{-4}$ | 通过 |
| 图 1 主图 | $N=50$ | 27 | $1.589\times10^{-3}$ | $6.53\times10^{-4}$ | 通过 |
| 图 1 插图 | $N=3$ 最优实线 | 30 | $9.626\times10^{-4}$ | $5.58\times10^{-4}$ | 通过 |
| 图 1 插图 | 虚线/点线合并点集对 $N=3$ 等压缩公式 | 124 | $3.236\times10^{-3}$ | $1.54\times10^{-3}$ | 通过 |

## 解析关系与极限核对

| 项目 | 原文公式/结论 | 本次复算 | 差值 | 结果 |
|---|---|---|---:|---|
| 双模最优压缩分配 | $d^{\rm opt}=(r_1-r_2)/2=\frac14\ln(n_1/n_2)$（式 (fidd) 对 $d$ 求极小） | 数值极小点与解析式一致 | $4.07\times10^{-10}$ | 通过 |
| 多用户最优增益 | $g_N^{\rm opt}=1-N/[(N-2)+2e^{4\bar r}n_2/n_1]$（式 (avrel) 对 $g$ 求极小） | 数值极小点与解析式一致 | $0$ | 通过 |
| $N=2$ 归约 | $\eta_2=\sqrt{n_1n_2}\,e^{-2\bar r}$（$\bar r=(r_1+r_2)/2$） | 与式 (fidn) 完全一致 | $1.11\times10^{-16}$ | 通过 |
| 纠缠形成度等价 | $E_F(\sigma)=\max\{0,f(\eta)\}$，$E_F^{\rm loc}=f[(1-E_T)/(1+E_T)]$ | 在 $r\in[0,3]$ 上逐点恒等 | $\le1.71\times10^{-13}$ | 通过 |
| $N=3$ 最优资源保真度 | 任意 $\bar r>0$ 均非经典（$>1/2$） | $\bar r\to0^+$ 时 $\mathcal F_3^{\rm opt}\to0.5^+$，$r>0$ 严格 $>0.5$ | — | 通过 |
| 等压缩资源 $N\ge30$ 极小值 | 可跌破经典阈值 $1/2$ | $N=30$ 极小值 $0.499850$（与多部位传态网络论文一致） | $-1.50\times10^{-4}$ | 通过 |
| 传态纠缠 $E_T$ | $E_T=\max\{0,(1-\eta_N)/(1+\eta_N)\}$，可分态为 0 | $E_T=0$ 时 $E_\tau=0$；$E_T=0.5,0.8$ 时 $E_\tau=1.0623,4.8901$ | — | 通过 |

注：源包 TeX 中式 (dopt) 印为 $d_N^{\rm opt}=\bar r+\frac14\log\{N/[(N-2)+2e^{4\bar r}n_2/n_1]\}$；若按字面同时代入 $\bar r\to\infty$ 的混合噪声方差，单臂压缩会趋于有限值，与式 (fidn) 的 $\mathcal F_N^{\rm opt}\to1$ 极限不一致。本复现以原文主图直接绘制的闭式公式 (fidn) 和可独立验证的 $g_N^{\rm opt}$、$d_2^{\rm opt}$ 为准，未对该印刷细节作额外假设。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/adesso_optimal_teleportation.py --output results/adesso-optimal-teleportation-20261219/metrics.json --plot
.venv/bin/python -B scripts/adesso_optimal_teleportation.py --source 0412125.tar.gz --output replay/adesso-optimal/metrics.json
.venv/bin/python -B -m unittest discover -s tests -p "test_adesso_optimal_teleportation.py"
```
