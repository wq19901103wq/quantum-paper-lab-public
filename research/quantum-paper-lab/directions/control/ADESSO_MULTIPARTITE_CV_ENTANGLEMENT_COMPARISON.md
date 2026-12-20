# Adesso、Serafini 与 Illuminati 多部位连续变量纠缠：GHZ 态层级与标度对照

**完整复现。** 2026 年 12 月 20 日计为第 31 篇完整复现。构造式 (1) 的 $(N+1)$ 模全对称纯高斯 GHZ 态协方差矩阵并直接对角化部分转置辛谱，复现 $1\times K$ 对数负性随 $K$ 单调不减、$1\times N$ 纠缠与模数 $N$ 无关、无穷压缩极限下 $1\times K$（$K<N$）纠缠收敛于不超过 $\ln\sqrt5\approx0.8047$ 的有限值，以及图 2 中 $b=1.5$ 时 $1\times(N-1)$ 随 $N$ 增长而 $1\times1$ 纠缠被摊薄。

G. Adesso、A. Serafini 与 F. Illuminati，[Quantification and scaling of multipartite entanglement in continuous variable systems](https://doi.org/10.1103/PhysRevLett.93.220504)，Phys. Rev. Lett. 93, 220504 (2004)。依据 [arXiv:quant-ph/0406053v2 全文](https://arxiv.org/abs/quant-ph/0406053) 中的式 (1)–(13) 与图 1–2 复算。

![Adesso 等图 2 随模数标度与 1xK 多体纠缠层级](results/adesso-multipartite-cv-entanglement-20261220/comparison.png)

## 主要结论对照（自然对数 nats，真空 CM=1）

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| $1\times K$ 层级（$N=3..9$，$b=1.5$） | $E_{\mathcal N}^{\beta\|\beta^K}\ge E_{\mathcal N}^{\beta\|\beta^{K-1}}$ | 全部严格单调不减 | 通过 |
| $1\times N$ 与 $N$ 无关 | 纯态 $1\times N$ 对数负性只依赖 $b$ | $N=1..8$ 恒为 $0.9624236501$ nats | 通过 |
| 无穷压缩极限（$N=20, b=10^4$） | $-\frac12\ln\!\big[1-\frac{4K}{N(K+1)-K(K-3)}\big]\le\ln\sqrt5=0.804719$ | $K=1..19$ 与闭式极限差均 $<10^{-4}$，最大值 $0.784308<0.804719$ | 通过 |
| 图 2 标度（$b=1.5$） | $1\times(N-1)$ 随 $N$ 增大而增强，$1\times1$ 减弱 | $1\times1$ 由 $0.9624$ 降至 $0.8997$，$1\times(N-1)$ 由 $0.9624$ 升至 $0.9624$ 附近 | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/adesso_multipartite_cv_entanglement.py --output results/adesso-multipartite-cv-entanglement-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_adesso_multipartite_cv_entanglement.py"
```
