# Dennis、Kitaev、Landahl 与 Preskill 拓扑量子存储：表面码参数、精确恢复阈值与散列界对照

**完整复现。** 2026 年 12 月 20 日计为第 38 篇完整复现。核对式 (4)–(5) 环面码（$n=2L^2,k=2,d=L$）与平面码（$n=L^2+(L-1)^2,k=1,d=L$）参数及稳定子对易性；在 $L=3$ 环面码上穷举全部 $2^{18}=262144$ 个错误模式，比较最小重量解码与最优（最大似然同调类）解码成功率；并核对完美 syndrome 下独立比特翻转/相位翻转噪声的散列阈值 $p_c=0.11002786$（原文约 $11\%$）。

E. Dennis、A. Kitaev、A. Landahl 与 J. Preskill，[Topological quantum memory](https://doi.org/10.1063/1.1499754)，J. Math. Phys. 43, 4452 (2002)。依据 [arXiv:quant-ph/0110143v1 全文](https://arxiv.org/abs/quant-ph/0110143) 中的式 (1)–(5)、图 1–4 与第 IV–V 节复算。

![Dennis 等 L=3 环面码最优解码与最小重量解码逻辑错误率](results/dennis-topological-memory-20261220/comparison.png)

## 码参数与恢复性能对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 环面码 / 平面码参数 | 环面 $2L^2$ 比特、2 逻辑比特、距离 $L$；平面 $L^2+(L-1)^2$ 比特、1 逻辑比特、距离 $L$ | $L=2..7$ 参数全符，所有星形与 plaquette 稳定子两两对易 | 通过 |
| 完美 syndrome 阈值 | 最优恢复阈值约 $11\%$（独立 $X/Z$ 噪声散列界 $h_2(p_c)=1/2$） | $p_c=0.1100278644$ | 通过 |
| 最优 vs 最小重量解码 | 利用同调类概率的最优恢复优于单纯最小重量配对 | $L=3$ 穷举 $262144$ 个错误模式：$p=0.02$ 时成功率 $0.9911$ vs $0.8881$；$p=0.11$ 时 $0.7363$ vs $0.5436$；全部采样点最优 $\ge$ 最小重量 | 通过 |

注：原文噪声 syndrome 对应的三维 $\mathbb Z_2$ 格点规范场蒙特卡洛相图与 $1.14\%$ 严格下界属解析/外部模拟结果，本次未重跑三维蒙特卡洛，仅精确复算小尺寸环面码与完美 syndrome 散列界。

## 复跑

在 `research/quantum-paper-lab/directions/qec` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/dennis_topological_memory.py --output results/dennis-topological-memory-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_dennis_topological_memory.py"
```
