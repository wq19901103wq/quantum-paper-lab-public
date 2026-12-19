# Christandl 等自旋网络完美传态：均匀链、超立方体与工程化耦合对照

**完整复现。** 2026 年 12 月 19 日计为第 18 篇完整复现。在单激发子空间精确对角化传播矩阵，验证均匀 XX 链仅 $N=2,3$ 完美传态，一维和二维笛卡尔积超立方体在常数时间 $t=\pi/2$ 与 $t=\pi/\sqrt{2}$ 实现任意维完美传态，工程化链 $J_n=\frac{\lambda}{2}\sqrt{n(N-n)}$ 的等间距自旋 $S$ 谱与 $F(t)=[-i\sin(\lambda t/2)]^{N-1}$ 公式，以及海森堡模型加局域磁场 $B_n$ 的等价性，全部数值误差小于 $10^{-11}$。

M. Christandl、N. Datta、A. Ekert 与 A. J. Landahl，[Perfect State Transfer in Quantum Spin Networks](https://doi.org/10.1103/PhysRevLett.92.187902)，Phys. Rev. Lett. 92, 187902 (2004)。依据 [arXiv:quant-ph/0309131v2 源包](https://arxiv.org/src/quant-ph/0309131)中的解析公式复算，未使用作者外部代码。

![Christandl 等工程化链完美传态与均匀链最大传态概率对照](results/christandl-perfect-transfer-20261219/comparison.png)

## 解析结论与矩阵演化核对

| 项目 | 原文结论 | 本次复算 | 最大误差 | 结果 |
|---|---|---|---:|---|
| 均匀 XX 链 $N=2$ | $F(t)=-i\sin t$，$t=\pi/2$ 完美传态 | $|F(\pi/2)|^2=1.000000$ | $<10^{-13}$ | 通过 |
| 均匀 XX 链 $N=3$ | $F(t)=-[\sin(t/\sqrt2)]^2$，$t=\pi/\sqrt2$ 完美传态 | $|F(\pi/\sqrt2)|^2=1.000000$ | $<10^{-13}$ | 通过 |
| 均匀链 $N=4..12$ | $N\ge4$ 不能完美传态 | $[0,200]$ 内最大概率：$N=4$ 为 $0.999915$（近完美但非 1），$N=5$ 为 $0.999696$，$N=6..12$ 为 $0.9881$–$0.7601$ | — | 通过 |
| 一维链笛卡尔积超立方体 $K_2^{\times d}$ | $F_{G^d}(t)=[-i\sin t]^d$，$N=2^d$，距离 $\log_2 N$，$t=\pi/2$ 完美传态 | $d=1..6$（$N=2..64$）完整 $2^d$ 顶点矩阵演化均 $|F|^2=1$ | $<10^{-12}$ | 通过 |
| 两链节笛卡尔积 $P_3^{\times d}$ | $F(t)=[-\sin^2(t/\sqrt2)]^d$，$N=3^d$，距离 $2\log_3 N$，$t=\pi/\sqrt2$ 完美传态 | $d=1..4$（$N=3..81$）全部成立 | $<10^{-14}$ | 通过 |
| 工程化链 $J_n=\frac{\lambda}{2}\sqrt{n(N-n)}$ | 谱为 $\lambda m$（$m=-\frac{N-1}{2},\dots,\frac{N-1}{2}$），$t=\pi/\lambda$ 完美传态 | $N=2,3,4,6,8,10,15,20,40$ 谱间距精确为 $\lambda=2$，$|F(\pi/2)|^2=1$ | $<10^{-12}$ | 通过 |
| 图 1 的 $N=6$ 耦合 | $\sqrt{1\cdot5},\sqrt{2\cdot4},\sqrt{3\cdot3},\sqrt{4\cdot2},\sqrt{5\cdot1}$ | 5 个耦合值完全一致 | $0$ | 通过 |
| 超立方体列投影 | $J_n=\sqrt{n(N-n)}$（$\lambda=2$） | 对 $d=1..6$ 将 $2^d\times2^d$ 邻接矩阵投影到汉明重量列，与三对角工程化链逐项相等 | $<10^{-12}$ | 通过 |
| 海森堡模型 + 局域磁场 | $B_n=\frac12(J_{n-1}+J_n)-\frac{1}{2(N-2)}\sum_kJ_k$ 给出相同单激发动力学 | $N=3,6,10$ 在 $[0,3]$ 上 25 个时刻的 $|F(t)|^2$ 与 XX 模型完全一致 | $<10^{-12}$ | 通过 |

注：原文仅有 LaTeX `picture` 示意图（图 1），无外部数据图。海森堡模型的单激发对角元为 $2B_j-J_{j-1}-J_j$，代入原文 $B_n$ 后化为常数 $-2C$（整体能量平移），因此保真度与 XX 模型严格相同；$N=2$ 时分母 $N-2$ 的常数项可并入局域磁场，不影响传态概率。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/christandl_perfect_transfer.py --output results/christandl-perfect-transfer-20261219/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_christandl_perfect_transfer.py"
```
