# 连续变量多部位纠缠与传态网络：保真度曲线与解析结论对照

**完整复现。** 复跑读取随结果保存的 reference.csv。重新提取 357 个矢量点需要原始 EPS 源包。图 1（$N$ 个等压缩单模态）和图 2（单压缩态加 $N-1$ 个真空）共 12 条曲线、357 个矢量顶点与原文公式逐点吻合，最大绝对差 $1.15\times10^{-5}$（EPS 坐标舍入量级）。$r=0$ 与 $r\to\infty$ 的保真度极限、最优辅助增益 $g^{(N)}$、以及 $N=27$ 出现极值、$N=30$ 极小值跌破 $1/2$ 的解析结论均复算成立。

P. van Loock 与 S. L. Braunstein，[Multipartite entanglement for continuous variables: A quantum teleportation network](https://doi.org/10.1103/PhysRevLett.84.3482)，Phys. Rev. Lett. 84, 3482–3485 (2000)。依据 [arXiv:quant-ph/9906021v2 源包](https://arxiv.org/src/quant-ph/9906021)中的 TeX 与 Mathematica EPS 矢量图复算。

![两幅图共 12 条保真度曲线与原文矢量顶点对照](results/multipartite-cv-20261219/comparison.png)

## 曲线逐点对照

横轴为压缩量（dB，按 $r = \text{dB}\cdot\ln10/20$ 换算），纵轴按各图 EPS 刻度线标定。差值为本次公式值减原图矢量读数。

| 图 | 物理资源 | $N$ | 顶点数 | RMSE | 最大绝对差 | 结果 |
|---|---|---:|---:|---:|---:|---|
| 图 1 | $N$ 个等压缩态 | 2, 3, 4, 8, 20 | 各 25–29 | $3.0$–$3.5\times10^{-6}$ | $\le1.16\times10^{-5}$ | 通过 |
| 图 1 | $N$ 个等压缩态 | 50（含极小值段） | 78 | $3.92\times10^{-6}$ | $7.54\times10^{-6}$ | 通过 |
| 图 2 | 1 个压缩态 + $N-1$ 个真空 | 2, 3, 4, 8, 20, 50 | 各 25 | $1.6$–$5.1\times10^{-6}$ | $\le1.08\times10^{-5}$ | 通过 |

对应公式：
- 图 1（式 (fidelity)）：$F_{\rm opt}=\{1+e^{-2r}\}^{-1/2}\{1+N/[2e^{2r}+(N-2)e^{-2r}]\}^{-1/2}$。其中 $N=3$ 与正文三体公式 $F_{\rm opt}=\{(1+e^{-2r})(1+3/(2e^{2r}+e^{-2r}))\}^{-1/2}$ 完全一致。
- 图 2：$F_{\rm opt}=\{2+2N/(N-2+2e^{2r_1})\}^{-1/2}$。

## 解析结论与最优增益核对

| 项目 | 原文结论 | 本次复算 | 结果 |
|---|---|---|---|
| 零压缩基线 | 任意 $N$，$r=0$ 时 $F_{\rm opt}=1/2$ | 两式均精确等于 0.5 | 通过 |
| 无限压缩极限（$N$ 个等压缩态） | $r\to\infty$ 时 $F_{\rm opt}\to1$ | $F(50)=1-4.2\times10^{-44}$ | 通过 |
| 无限压缩极限（单压缩态） | $r_1\to\infty$ 时 $F_{\rm opt}\to1/\sqrt2$ | $0.7071067811865476$ | 通过 |
| $N=26$ 极值 | 无极值（$N<27$ 单调） | 无极值点 | 通过 |
| $N=27$ 极值 | 出现局部极大与极小，均高于 $1/2$ | 极大 $0.502857$（$r=0.1879$），极小 $0.502704$（$r=0.2933$） | 通过 |
| $N=29$ 极小值 | 仍高于 $1/2$ | $0.500874$（$r=0.3627$） | 通过 |
| $N=30$ 极小值 | 首次低于 $1/2$ | $0.499850$（$r=0.3871$） | 通过 |
| 最优辅助增益 $g^{(N)}$ | $(e^{4r}-1)/(e^{4r}+(N-2)/2)$ 使式 (corr3) 方差最小 | 与驻点数值求根差 $<10^{-10}$ | 通过 |

注：$N=2$ 时无第三方参与，式 (corr3) 不含 $g^{(2)}$，与原文讨论一致。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15（NumPy 1.26.4、SciPy 1.12.0、Matplotlib 3.7.2）：

```sh
# 离线复跑（读取已归档的 353 个矢量顶点 reference.csv）
.venv/bin/python -B scripts/multipartite_cv.py --output results/multipartite-cv-20261219/metrics.json --plot

# 从 arXiv 源包重新提取矢量图
.venv/bin/python -B scripts/multipartite_cv.py --source 9906021.tar.gz --output replay/multipartite-cv/metrics.json

# 回归测试
.venv/bin/python -B -m unittest discover -s tests -p "test_multipartite_cv.py"
```
