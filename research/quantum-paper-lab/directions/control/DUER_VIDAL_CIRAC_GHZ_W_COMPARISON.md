# Dür、Vidal 与 Cirac 三比特不等价纠缠：GHZ/W 分类与抗粒子丢失对照

**完整复现。** 2026 年 12 月 20 日计为第 36 篇完整复现。复算 GHZ 态与 W 态的 3-tangle（$1.0$ vs $0.0$）、约化双比特态并发度（$0$ vs $2/3$）、平均剩余并发度平方 $\overline{C^2}(\mathrm{W})=4/9$，以及 20 组随机 GHZ 类与 W 类态的可逆局域算符（SLOCC）转换；并核对式 (41)–(45) 广义 $W_N$ 态的 $C_{\kappa\mu}=2/N$ 与 $\overline{C^2}=4/N^2$（$N=3..7$）。

W. Dür、G. Vidal 与 J. I. Cirac，[Three qubits can be entangled in two inequivalent ways](https://doi.org/10.1103/PhysRevA.62.062314)，Phys. Rev. A 62, 062314 (2000)。依据 [arXiv:quant-ph/0005115v1 全文](https://arxiv.org/abs/quant-ph/0005115) 中的式 (1)–(3)、(15)、(26)、(34)–(45) 复算。

![Dür-Vidal-Cirac GHZ/W 纠缠度量与 W_N 抗粒子丢失标度](results/duer-vidal-cirac-ghz-w-20261220/comparison.png)

## 数值与分类对照

| 项目 | 原文 | 本次复算 | 结果 |
|---|---|---|---|
| 3-tangle $\tau$ | GHZ 类 $\tau\ne0$（标准 GHZ 为 1），W 类 $\tau=0$ | $\tau_{\rm GHZ}=1.000000$，$\tau_{\rm W}=0.000000$；20 组随机态全符 | 通过 |
| 约化双比特并发度 | GHZ 为 $0$，W 为 $2/3$，$\overline{C^2}(\mathrm{W})=4/9$ | GHZ 为 $0$；W 三对均为 $0.6666666667$，$\overline{C^2}=0.4444444444$ | 通过 |
| $W_N$ 抗丢失标度 | $C_{\kappa\mu}(W_N)=2/N$，$\overline{C^2}(W_N)=4/N^2$ | $N=3..7$ 最大误差 $<10^{-15}$ | 通过 |

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/duer_vidal_cirac_ghz_w.py --output results/duer-vidal-cirac-ghz-w-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_duer_vidal_cirac_ghz_w.py"
```
