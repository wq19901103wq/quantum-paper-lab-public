# Cochrane、Ralph 与 Milburn 条件测量 EPR 传态：相干态保真度、纠缠增强与数差-相位和协议对照

**完整复现。** 2026 年 12 月 20 日计为第 25 篇完整复现。用 $64\times64$ Gauss–Hermite 特征函数积分复算 Hofmann 转移算符下的相干态平均保真度：$\alpha=\gamma=1.5,\lambda=0.8,g=1$ 时标准 EPR 为 $0.900000$（原文 $0.9000$），光子减除 EPR 为 $0.924585$（原文 $0.9246$）；复现图 9 在 $\lambda=0.3720$ 处最大相对提升 $15.28\%$（原文约 $\lambda=0.37$、$15\%$）及 $\lambda_{\rm ps}(2/3)=0.18158$ 的量子窗口；并复现图 3 条件资源纠缠熵更高、图 6 相位和分布随压缩增大在 $\phi_+=0$ 处锐化，以及图 7–8 数差-相位和协议在中等压缩下条件资源优于标准资源、高压缩或大 $k$ 时标准资源反超的排序。

P. T. Cochrane、T. C. Ralph 与 G. J. Milburn，[Teleportation improvement by conditional measurements on the two-mode squeezed vacuum](https://doi.org/10.1103/PhysRevA.65.062306)，Phys. Rev. A 65, 062306 (2002)。依据 [arXiv:quant-ph/0108051v1 全文](https://arxiv.org/abs/quant-ph/0108051) 中的式 (1)–(3)、(12)–(13)、(52)–(63) 与图 3、6–9 复算。

![Cochrane 等图 9 相干态平均保真度与 2/3 窗口，以及图 7–8 数差-相位和协议保真度](results/cochrane-conditional-epr-20261220/comparison.png)

## 相干态保真度与图 9 量子窗口

| 项目 | 原文 | 本次复算 | 差值 | 结果 |
|---|---|---|---:|---|
| $\lambda=0.8$ 标准 EPR 平均保真度 | $0.9000$ | $0.900000$ | $0$ | 通过 |
| $\lambda=0.8$ 光子减除平均保真度 | $0.9246$ | $0.9245853659$ | $-0.0000146$ | 通过 |
| 图 9 最大提升位置与幅度 | $\lambda\approx0.37$，提升约 $15\%$ | $\lambda=0.372026$，$\overline F_{\rm ps}=0.790866$，$\overline F_{\rm std}=0.686013$，相对提升 $15.2845\%$ | $\lambda$ 差 $+0.0020$ | 通过 |
| $\overline F=2/3$ 边界 | 标准资源在 $\lambda=1/3$；光子减除在更低 $\lambda$ 越过 $2/3$ | $\lambda_{\rm std}=0.333333$，$\lambda_{\rm ps}=0.181580$ | — | 通过 |

## 纠缠增强与数差-相位和协议（$\alpha=3$）

条件资源在全部测试压缩 $\lambda\in[0.1,0.95]$ 上的冯·诺依曼熵均高于标准 TMSV，最小熵差为 $+0.163696$ ebits；相位和概率密度 $P(\phi_+=0)$ 从 $\lambda=0.5$ 的 $5.4$ 增至 $\lambda=0.95$ 的 $65.6068$，而 $P(\phi_+=\pi/2)$ 从 $0.2160$ 降至 $2.274\times10^{-4}$（该密度按原文未归一化相位态定义，在 $[-\pi,\pi]$ 上积分值为 $2\pi$）。

| $\lambda$ | $k=0$：$F_{\rm std}$ / $F_{\rm ps}$ / $F_{\rm pa}$ | $k=5$：$F_{\rm std}$ / $F_{\rm ps}$ / $F_{\rm pa}$ | 原文排序结论 |
|---:|---|---|---|
| 0.5 | 0.1054 / 0.2488 / **0.2919** | 0.2958 / 0.5558 / **0.5867** | 条件资源优于标准资源，$k=0$ 时光子增加略优 |
| 0.7 | 0.4449 / 0.7039 / **0.7401** | **0.5598** / **0.8485** / 0.8166 | $k=5$ 时中等压缩下光子减除反超光子增加 |
| 0.85 | 0.8167 / 0.9732 / **0.9797** | 0.8116 / **0.9102** / 0.8389 | 中等偏高压缩下条件资源仍占优 |
| 0.95 | **0.9778** / 0.9763 / 0.9646 | **0.9278** / 0.8232 / 0.7460 | 高压缩下标准资源最好，与原文讨论一致 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/cochrane_conditional_epr.py --output results/cochrane-conditional-epr-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_cochrane_conditional_epr.py"
```
