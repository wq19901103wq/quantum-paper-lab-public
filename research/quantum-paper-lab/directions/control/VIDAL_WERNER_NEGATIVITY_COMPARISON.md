# Vidal 与 Werner 可计算纠缠度量：负性、同向态与传态容量上界对照

**完整复现。** 2026 年 12 月 20 日计为第 33 篇完整复现。复算式 (1)–(2) 负性 $\mathcal N=(\|\rho^{T_A}\|_1-1)/2$ 与对数负性 $E_{\mathcal N}=\log_2\|\rho^{T_A}\|_1$：纯态 Schmidt 公式 (48) 最大差 $10^{-15}$；$d=2,3,4$ 同向/Werner 态式 (52) 与直接部分转置谱最大差 $1.2\times10^{-16}$，且可分集与 PPT 集一致；噪声单态传态保真度上界式 (39)–(40) 全部成立。

G. Vidal 与 R. F. Werner，[A computable measure of entanglement](https://doi.org/10.1103/PhysRevA.65.032314)，Phys. Rev. A 65, 032314 (2002)。依据 [arXiv:quant-ph/0102117v1 全文](https://arxiv.org/abs/quant-ph/0102117) 中的式 (1)–(4)、(39)–(40)、(48)、(51)–(53)、(57) 复算。

![Vidal-Werner 传态保真度上界与同向噪声单态负性](results/vidal-werner-negativity-20261220/comparison.png)

## 公式与上界对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 纯态负性（式 48） | $\mathcal N=\frac12[(\sum_\alpha c_\alpha)^2-1]$，$E_{\mathcal N}\ge S(\rho_A)$ | $d=2,3,4$ 各 10 组随机纯态，最大差 $9.99\times10^{-16}$，对数负性均不小于冯·诺依曼熵 | 通过 |
| 同向/Werner 态（式 52） | $U\otimes U$ 实正交对称态在参数正方形内 PPT 与可分等价 | $d=2,3,4$ 网格点最大差 $1.18\times10^{-16}$；可分边界与 PPT 判定一致 | 通过 |
| 单态保真度上界（式 39） | $F_{\rm opt}\le(1+2\mathcal N)/m$ | $m=2,3,4$，$p=0.2,0.5,0.8,1.0$ 噪声单态全部满足 | 通过 |
| 传态信道保真度上界（式 40） | $f_{\rm opt}\le2(\mathcal N+1)/(m+1)$ | 退极化信道平均保真度 $(pm+1)/(m+1)$ 全部满足上界 | 通过 |
| 高斯态（式 57） | $E_{\mathcal N}=\sum_\alpha\max(0,-\log_2(2\tilde c_\alpha))$ | 热损耗 TMSV 部分转置辛谱与损耗阈值判定一致 | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/vidal_werner_negativity.py --output results/vidal-werner-negativity-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_vidal_werner_negativity.py"
```
