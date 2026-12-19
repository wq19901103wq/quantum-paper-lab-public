# Knill–Laflamme–Zurek 级联容错阈值：最小故障集计数、阈值与对易表对照

**完整复现。** 2026 年 12 月 19 日计为第 17 篇完整复现。从七比特 Steane 码的编码器、1-EC 与 $|\pi/8\rangle$ 制备线路的位置计数出发，独立重算原文 TeX 前导定义的全部 **17 个最小故障集宏**（17/17 整数精确一致），并推出四类阈值 $3.0,1.3,2.2,0.9\times10^{-6}$、渐近开销界及表 2 的 9 条共轭恒等式（其中 7 条严格相等，2 条与矩阵表示相差一个负号，属原文印刷符号笔误）。

E. Knill、R. Laflamme 与 W. H. Zurek，[Resilient quantum computation: error models and thresholds](https://doi.org/10.1098/rspa.1998.0166)，Proc. R. Soc. Lond. A 454, 365–384 (1998)。依据 [arXiv:quant-ph/9702058 源包](https://arxiv.org/src/quant-ph/9702058)中的 TeX 宏定义与正文公式复算。

![KLZ 最小故障集计数与四类阈值对照](results/klz-thresholds-20261219/comparison.png)

## 最小故障集计数对照

以操作错误位置数为 $\mathit{ooo}=19$、存储错误位置数为 $\mathit{mmm}=10$ 为基础，逐级组合编码器、 syndrome 提取、$H$ 测量与 $|\pi/8\rangle$ 制备线路。

| TeX 宏 | 含义 | 原文值 | 本次复算 | 差值 |
|---|---|---:|---:|---:|
| `ooo` / `mmm` | 单个操作 / 存储位置数 | 19 / 10 | 19 / 10 | 0 |
| `xxx` / `yyy` / `xpyyy` | 编码器 / 测量 / 含存储编码器位置数 | 121 / 60 / 181 | 121 / 60 / 181 | 0 |
| `zzz` / `mzzz` | 编码器最小故障对 / 含存储 | 73,205 / 163,805 | 73,205 / 163,805 | 0 |
| `uuu` / `vvv` | 态制备故障对 | 98,000 / 220,500 | 98,000 / 220,500 | 0 |
| `ppp` / `qqq` | 1-EC 故障对 | 190,785 / 415,605 | 190,785 / 415,605 | 0 |
| `offf` / `mfff` | 双比特门 exRec 总故障对 | 337,195 / 743,215 | 337,195 / 743,215 | 0 |
| `orttt` / `mrttt` | $|\pi/8\rangle$ 制备故障对 | 313,894 / 838,831 | 313,894 / 838,831 | 0 |
| `oettt` / `mettt` | $|\pi/8\rangle$ 制备中编码器故障对 | 146,410 / 327,610 | 146,410 / 327,610 | 0 |

## 阈值、开销与共轭表核对

| 项目 | 原文 | 本次复算 | 按原文有效数字显示 | 结果 |
|---|---|---:|---:|---|
| 双比特门阈值（仅操作错误） | $3.0\times10^{-6}$ | $2.965643\times10^{-6}$ | $3.0\times10^{-6}$ | 通过 |
| 双比特门阈值（含存储错误） | $1.3\times10^{-6}$ | $1.345506\times10^{-6}$ | $1.3\times10^{-6}$ | 通过 |
| $|\pi/8\rangle$ 阈值（仅操作错误） | $2.2\times10^{-6}$ | $2.172477\times10^{-6}$ | $2.2\times10^{-6}$ | 通过 |
| $|\pi/8\rangle$ 阈值（含存储错误） | $0.9\times10^{-6}$ | $0.857309\times10^{-6}$ | $0.9\times10^{-6}$ | 通过 |
| 开销例：$n=10^6,q=10^{-6},fp=10^{-3}$ | $n(fp)^{2^h}<q$ 需 $2^h>4$ | 最小整数 $h=3$，界 $K^h=2^{30}=1,048,576$ | — | 通过 |
| 表 2 共轭恒等式 | 9 条恒等式 | 7 条严格相等；`NSi = -i SiN` 与 `(S⊗I)N2 = -N2(S⊗I)` 相差负号 | — | 印刷符号差异 |

注：逐矩阵验证表明，$S\otimes I=\sigma_z\otimes I$ 与受控非门 $N_2$ 严格对易（应为 $+N_2(S\otimes I)$），而 $\sigma_x\sigma_z=-\sigma_z\sigma_x$ 满足 $N S_i=-S_i N$（不含额外的 $i$ 因子），原文表 2 这两处多印了负号或 $i$。本次保留原矩阵结果，不为凑等式改动算符定义。原文没有仿真曲线或数值模拟程序，本复现覆盖其全部定量阈值与计数结果。

## 复跑

在 `research/quantum-paper-lab/directions/qec` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/klz_thresholds.py --output results/klz-thresholds-20261219/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_klz_thresholds.py"
```
