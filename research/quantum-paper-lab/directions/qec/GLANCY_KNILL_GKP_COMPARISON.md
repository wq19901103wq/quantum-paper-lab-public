# Glancy 与 Knill 振子编码误差分析：$\sqrt{\pi}/6$ 阈值、无错概率与光子数对照

**完整复现。** 2026 年 12 月 20 日计为第 20 篇完整复现。精确计算近似 GKP 态的误码率 $P_{0\to1}$、式 (24) 的位移基无错概率 $P_{\rm no\ error}$ 与平均光子数：$P_{\rm no\ error}=0.9$ 对应 $\Delta=k=0.21438$、$\langle n\rangle=10.391$（原文 $0.214$、$10.4$）；$P_{\rm no\ error}=0.99$ 对应 $\Delta=k=0.14903$、$\langle n\rangle=22.015$（原文 $0.149$、$22.1$）。2,000 组随机位移下纠错电路的剩余位移与逻辑 $X$ 判据 100% 符合式 (14)–(19)。

S. Glancy 与 E. Knill，[Error Analysis For Encoding A Qubit In An Oscillator](https://doi.org/10.1103/PhysRevA.73.012325)，Phys. Rev. A 73, 012325 (2006)。依据 [arXiv:quant-ph/0510107 全文](https://arxiv.org/abs/quant-ph/0510107)中的式 (1)–(25) 与图 6、7 复算。

![Glancy 与 Knill 图 6 无错概率与图 7 光子数曲线](results/glancy-knill-gkp-20261220/comparison.png)

## 主指标逐项对照

| 指标 | 原文值 | 本次复算 | 差值 | 结果 |
|---|---|---|---:|---|
| $P_{0\to1}$（$\Delta=k=0.5$） | $\sim 0.01$ | $0.0121915$ | $+0.00219$ | 通过 |
| $P_{0\to1}$（$\Delta=k=0.25$） | $\sim 10^{-6}$ | $5.35165\times10^{-7}$ | $-4.65\times10^{-7}$ | 通过 |
| 反复纠错可容忍的最大位移 | $\sqrt{\pi}/6\approx0.2954$ | 由交替 $x,p$ 纠错递推，每步三位移之和 $<\sqrt\pi/2$，故单步位移 $<\sqrt\pi/6$ | — | 通过 |
| $P_{\rm no\ error}=0.9$ 时的 $\Delta=k$ | $0.214$ | $0.214376$ | $+0.000376$ | 通过 |
| $P_{\rm no\ error}=0.9$ 时的 $\langle n\rangle$ | $10.4$ | $10.3912$（粗估式 (25) 为 $10.876$） | $-0.0088$ | 通过 |
| $P_{\rm no\ error}=0.99$ 时的 $\Delta=k$ | $0.149$ | $0.149030$（$\Delta=0.149$ 处精确 $P_{\rm no\ error}=0.990018$） | $+0.000030$ | 通过 |
| $P_{\rm no\ error}=0.99$ 时的 $\langle n\rangle$ | $22.1$ | $22.0149$（$\Delta=0.149$ 处为 $22.0240$） | $-0.0851$ | 通过 |
| 纠错电路规则（式 (14)–(19)） | $|u_1+u_2|<\sqrt\pi/2$ 时无逻辑 $X$，否则加 $X$ | 2,000 组随机 $(u_1,u_2)$ 模 $2\sqrt\pi$ 检验 | $0$ | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/qec` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/glancy_knill_gkp.py --output results/glancy-knill-gkp-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_glancy_knill_gkp.py"
```
