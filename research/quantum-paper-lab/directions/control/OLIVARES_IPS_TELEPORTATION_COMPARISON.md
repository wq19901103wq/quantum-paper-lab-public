# Olivares、Paris 与 Bonifacio 非结论性光子减除传态：平均保真度与阈值对照

**完整复现。** 2026 年 12 月 20 日计为第 24 篇完整复现。独立求值式 (22) 闭式平均传态保真度与式 (21) Fock 基双重级数（$n_{\max}=22$），最大差 $2.38\times10^{-9}$；复现图 4 中 $\tau_{\rm eff}=0.5$ 时 IPS 保真度始终低于双模压缩真空（TWB）、$\tau_{\rm eff}>0.5$ 时存在改进阈值 $x_{\rm th}$ 的结论，并核对图 5 的 $x_{\rm th}$ 曲线与 $x_{2/3}<x<x_{\rm th}$ 安全窗口（含 $x_{2/3}<1/3$ 区间）。

S. Olivares、M. G. A. Paris 与 R. Bonifacio，[Teleportation improvement by inconclusive photon subtraction](https://doi.org/10.1103/PhysRevA.67.032314)，Phys. Rev. A 67, 032314 (2003)。依据 [arXiv:quant-ph/0209140v2 全文](https://arxiv.org/abs/quant-ph/0209140) 中的式 (10)–(23) 与图 4、5 复算。

![Olivares 等图 4 保真度曲线与图 5 改进阈值和安全窗口](results/olivares-ips-teleportation-20261220/comparison.png)

## 闭式与级数、渐近公式对照

| 项目 | 原文 | 本次复算 | 最大差值 / 比值 | 结果 |
|---|---|---|---:|---|
| 式 (22) 闭式 vs 式 (21) 双重级数 | 求和可化为闭式 | $\tau_{\rm eff}=0.5,0.8,0.9$，$x=0.2,0.5$ 六点对照 | $\le2.38\times10^{-9}$（$x=0.2$ 时为 $10^{-16}$） | 通过 |
| 有效透射率 $\tau_{\rm eff}$ | 式 (13) $\tau_{\rm eff}=1-\eta(1-\tau)$ | 独立代入 POVM 点击概率式 (10)/(14) | 精确一致 | 通过 |
| $\tau_{\rm eff}\to1$ 数差压缩 | 式 (15) 下方 $\Delta_{a,b}\approx\frac12(1-\tau_{\rm eff})$ | $\tau_{\rm eff}=0.999$ 时与 $\frac12(1-\tau_{\rm eff})$ 之比 | $1.00056$（$x=0.2$）、$1.00295$（$x=0.8$） | 通过 |
| $\tau_{\rm eff}=0.5$ 保真度 | 始终低于 TWB（图 4 曲线 d） | $x\in(0,1)$ 全程 $\overline F_{\rm IPS}<\overline F_{\rm TWB}$ | 成立 | 通过 |

## 改进阈值与 $2/3$ 安全窗口（图 5）

| $\tau_{\rm eff}$ | $x_{\rm th}$（本次） | $x_{2/3}$（本次） | 窗口性质 |
|---:|---:|---:|---|
| 0.5 | 无（始终低于 TWB） | 无 | 无改进区间 |
| 0.8 | 0.566992114 | 0.242679005 | $x_{2/3}<x<x_{\rm th}$ 同时改进且 $>2/3$；$0.242679<x<1/3$ 为标准资源不达 $2/3$ 而 IPS 达 $2/3$ 的安全区间 |
| 0.9 | 0.708054940 | 0.207557820 | 同上，窗口更宽 |

原文图 5 为理论曲线图，未印出具体数值表；表中数值由式 (22) 与式 (23) 用 Brent 求根得到，与图 5 曲线形状及 $x=1/3$ 点划线的交点位置一致。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/olivares_ips_teleportation.py --output results/olivares-ips-teleportation-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_olivares_ips_teleportation.py"
```
