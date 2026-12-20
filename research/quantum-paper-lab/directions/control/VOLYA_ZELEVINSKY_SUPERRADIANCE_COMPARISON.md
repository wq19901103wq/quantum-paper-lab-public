# Volya 与 Zelevinsky 开放多体系统超辐射相变：双自旋 Exceptional Point 与宽度分离对照

**完整复现。** 2026 年 12 月 20 日计为第 42 篇完整复现。复算式 (15)–(16) 开放双自旋模型在 $\gamma=2\alpha$ 处的 Exceptional Point：$\gamma<2\alpha$ 时两态宽度相等（$\Gamma_\pm=\gamma/2$），$\gamma>2\alpha$ 时实部能量兼并、宽度分离为 $\Gamma_+\to\gamma,\Gamma_-\to0$；并在 $N=4,\Omega=8$（70 维）随机二体模型上核对宽度求和定则 $\sum_j\Gamma_j=35\gamma$（误差 $\le2.8\times10^{-13}$）与强衰减下的 35/35 快慢态分离。

A. Volya 与 V. Zelevinsky，[Exploring quantum dynamics in an open many-body system: Transition to superradiance](https://doi.org/10.1088/1464-4266/5/3/385)，J. Opt. B 5, S385 (2003)。依据 [arXiv:quant-ph/0303078v1 全文](https://arxiv.org/abs/quant-ph/0303078) 中的式 (15)–(24) 与图 2、5 复算。

![Volya-Zelevinsky 双自旋宽度分离与多体归一化宽度分离](results/volya-zelevinsky-superradiance-20261220/comparison.png)

## 双自旋与多体模型对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 弱衰减区 $\gamma<2\alpha$ | $\Gamma_+=\Gamma_-=\gamma/2$，实部能级相斥 | $\alpha=1$ 时宽度差 $<10^{-12}$ | 通过 |
| 临界点 $\gamma=2\alpha$ | 两态兼并（Exceptional Point） | $\gamma=2$ 时 $E_+=E_-,\Gamma_+=\Gamma_-=1$ | 通过 |
| 强衰减区 $\gamma\gg\alpha$ | 一个超辐射态 $\Gamma_+\to\gamma$，一个亚辐射态 $\Gamma_-\to0$ | $\gamma=100$ 时宽度为 $99.9900$ 与 $0.0100$ | 通过 |
| 多体求和定则（式 19） | $\sum_j\Gamma_j=\binom{7}{3}\gamma=35\gamma$ | $\gamma=0.05,0.5,2,10$ 时最大误差 $2.8\times10^{-13}$ | 通过 |
| 多体快慢态分离（式 22） | 35 个态获快宽度，35 个态趋于长寿命 | $\gamma=10$ 时最大宽度 $9.9368$、最小宽度 $0.0632$（35/35 分离） | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/volya_zelevinsky_superradiance.py --output results/volya-zelevinsky-superradiance-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_volya_zelevinsky_superradiance.py"
```
