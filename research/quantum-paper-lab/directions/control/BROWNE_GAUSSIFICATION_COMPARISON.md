# Browne 等线性光学驱动非高斯态高斯化：迭代成功概率、保真度与收敛性对照

**完整复现。** 2026 年 12 月 20 日计为第 40 篇完整复现。按式 (6) 递推初态 $|0,0\rangle+\lambda|1,1\rangle$ 的高斯化过程：$\lambda=0.5$ 时 $i=1,2,3$ 步总成功概率为 $0.8100/0.6510/0.5127$（原文指出 3 步后仍 $>0.5$），对目标双模压缩真空的保真度为 $0.9728/0.9893/0.9963$；比值 $\alpha_{1,1}/\alpha_{0,0}=\lambda$ 严格不变，系数收敛于 $\lambda^n$；一般二维递推（式 23）一步消去奇次项并收敛于 $\hat Q(\Gamma)|0,0\rangle$。

D. E. Browne、J. Eisert、S. Scheel 与 M. B. Plenio，[Driving non-Gaussian to Gaussian states with linear optics](https://doi.org/10.1103/PhysRevA.67.062320)，Phys. Rev. A 67, 062320 (2003)。依据 [arXiv:quant-ph/0211173v1 全文](https://arxiv.org/abs/quant-ph/0211173) 中的式 (5)–(18)、(23)、(40) 与图 2–3 复算。

![Browne 等图 2 总成功概率与图 3 高斯保真度随迭代变化](results/browne-gaussification-20261220/comparison.png)

## 迭代数值与收敛对照

| $\lambda$ | 步数 $i$ | 总成功概率（本次） | 对 TMSV 保真度（本次） | $\alpha_{1,1}/\alpha_{0,0}$ |
|---:|---:|---:|---:|---:|
| 0.2 | 1 / 2 / 3 | 0.9619 / 0.9250 / 0.8889 | 0.99955 / 0.99988 / 0.99997 | 0.200000 |
| 0.5 | 1 / 2 / 3 | 0.8100 / 0.6510 / **0.5127** | 0.97280 / 0.98925 / **0.99626** | 0.500000 |
| 0.8 | 1 / 2 / 3 | 0.6478 / 0.4073 / 0.2347 | 0.70316 / 0.80133 / 0.88152 | 0.800000 |

- **收敛性**：$\lambda=0.2,0.5,0.8$ 经 16 步迭代后，$\alpha_{n,n}/\alpha_{0,0}$ 与 $\lambda^n$（$n\le14$）的最大偏差分别为 $6.1\times10^{-7}$、$5.7\times10^{-6}$、$7.4\times10^{-5}$。
- **一般二维初态**：含 $\alpha_{1,0}=0.3,\alpha_{0,1}=-0.2,\alpha_{1,1}=0.4$ 的初态经一步迭代后奇次项为 $0$；15 步后与式 (40) 的 $\hat Q(\Gamma)|0,0\rangle$ 最大差 $1.15\times10^{-5}$（$\|\Gamma\|_\infty=0.526<1$，可归一化）。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/browne_gaussification.py --output results/browne-gaussification-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_browne_gaussification.py"
```
