# Hofmann 等连续变量传态转移算符：相干态表示、八端口零差基与保真度-信息对照

**完整复现。** 2026 年 12 月 20 日计为第 39 篇完整复现。在 $[x,y]=i/2$（真空方差 $1/4$）单位制下复算式 (7) Fock 基转移算符 $\hat T(\beta)$、式 (13) 相干态积分表示（$64\times64$ Gauss–Hermite 积分最大差 $1.55\times10^{-5}$）与式 (18) 八端口零差有效测量基（除全局相位外最大差 $2.8\times10^{-17}$）；相干态平均保真度与 $\frac12(1+q)$ 在 $q=0,0.3,0.5,0.7,0.9$ 下误差均 $<10^{-15}$。

H. F. Hofmann、T. Ide、T. Kobayashi 与 A. Furusawa，[Fidelity and information in the quantum teleportation of continuous variables](https://doi.org/10.1103/PhysRevA.62.062304)，Phys. Rev. A 62, 062304 (2000)。依据 [arXiv:quant-ph/0003053v3 全文](https://arxiv.org/abs/quant-ph/0003053) 中的式 (5)–(13)、(18) 复算。

![Hofmann 等相干态平均保真度与测量信息消长](results/hofmann-transfer-operator-20261220/comparison.png)

## 公式与保真度-信息对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 式 (13) 相干态表示 vs 式 (7) Fock 求和 | 两种表示等价 | $q=0.7,\beta=0.4-0.2i$ 时矩阵元最大差 $1.55\times10^{-5}$（$n_{\max}=24$ 截断量级） | 通过 |
| 式 (18) 八端口零差有效基 | 投影到 $|\gamma=\beta+q(\alpha-\beta)\rangle$ | 模长完全一致，扣除位移约定全局相位后最大差 $2.78\times10^{-17}$ | 通过 |
| 相干态平均保真度（式 10） | $\bar F=(1+q)/2$ | $q=0,0.3,0.5,0.7,0.9$ 时分别为 $0.50,0.65,0.75,0.85,0.95$（差 $<10^{-15}$） | 通过 |
| 测量信息消长 | $q$ 越小，Alice 测得的 $\beta$ 信息量越大、保真度越低 | $\beta$ 的经典 Fisher 信息 $\propto(1-q^2)$ 随 $q$ 增大单调下降 | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/hofmann_transfer_operator.py --output results/hofmann-transfer-operator-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_hofmann_transfer_operator.py"
```
