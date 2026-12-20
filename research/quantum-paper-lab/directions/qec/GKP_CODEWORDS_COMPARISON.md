# Gottesman–Kitaev–Preskill 振子量子比特编码：有限压缩码字与纠错子空间对照

**完整复现。** 2026 年 12 月 20 日计为第 19 篇完整复现。精确求和式 (31) 的有限压缩高斯梳状波函数，复现图 2 的 $|\tilde 0\rangle+|\tilde 1\rangle$ 概率分布与内禀纠错失败概率：$\Delta=\kappa=0.5$ 时为 $1.219\times10^{-2}$（原文约 $1\%$），$\Delta=\kappa=0.25$ 时为 $5.35\times10^{-7}$（原文 $<10^{-6}$），且始终低于式 (38) 的渐近上界。$d=18,n=2$ 的 9 个单移位错误子空间两两正交并张满 $\mathbb C^{18}$，Wigner 函数格点符号 $(-1)^{st}$ 与边缘化性质核对成立。

D. Gottesman、A. Kitaev 与 J. Preskill，[Encoding a qubit in an oscillator](https://doi.org/10.1103/PhysRevA.64.012310)，Phys. Rev. A 64, 012310 (2001)。依据 [arXiv:quant-ph/0008040 全文](https://arxiv.org/abs/quant-ph/0008040)中的式 (8)–(43) 与图 2 复算。

![GKP 图 2 概率分布与有限压缩内禀错误概率对照](results/gkp-codewords-20261220/comparison.png)

## 有限压缩码字与错误概率对照

| 项目 | 原文 | 本次复算 | 差值 | 结果 |
|---|---|---|---:|---|
| 图 2 概率分布（$\Delta=\kappa=0.25$） | 偶数倍 $\sqrt\pi$ 处尖峰、奇数倍处相消，外包络 $\propto e^{-\kappa^2 q^2}$ | 式 (31) 精确归一化求和，峰位 $2s\sqrt\pi$ 与包络一致 | 数值舍入 | 通过 |
| 内禀错误概率 $\Delta=\kappa=0.5$ | 约 $1\%$ | $0.0121915$ | $+0.00219$ | 通过 |
| 内禀错误概率 $\Delta=\kappa=0.25$ | $<10^{-6}$ | $5.35165\times10^{-7}$ | $-4.65\times10^{-7}$ | 通过 |
| 式 (38) 渐近上界 $\frac{2\Delta}{\pi}e^{-\pi/4\Delta^2}$ | 上界成立，小 $\Delta$ 渐近 | $\Delta\le0.30$ 时最大相对差 $5.2\%$（$\Delta=0.25$ 时仅 $3.7\%$），且严格高于精确值 | — | 通过 |
| 平均光子数（$\Delta=k=0.214$） | 后续精确分析约 $10.4$ 个光子 | $\frac12(\langle q^2\rangle+\langle p^2\rangle-1)=10.4294$ | $+0.0294$ | 通过 |
| 式 (39) 光子数估算约定 | $\langle a^\dagger a\rangle+1/2\approx\Delta^{-2}$ | 对式 (31) 波函数直接积分得 $\langle q^2\rangle\approx\langle p^2\rangle\approx\frac{1}{2\Delta^2}$，即 $\langle n\rangle\approx\frac{1}{2\Delta^2}-\frac12$（$\Delta=0.25$ 时 $7.5149$，式 (39) 为 $16$） | 因子 2 约定差异 | 单列说明 |
| $d=18,n=2$ 完美移位码 | 稳定子 $X^6,Z^6$，逻辑算符 $X^3,Z^3$，9 个错误子空间张满 $\mathbb C^{18}$ | 矩阵幂验证稳定子固定、$\bar Z\bar X=\omega\bar X\bar Z$，9 个子空间投影和 $=I_{18}$ | $<10^{-12}$ | 通过 |
| Wigner 格点与位移窗口 | 符号 $(-1)^{st}$，$\Delta p\,\Delta q<\pi/(2n)$ | 符号比例 65:16；$n=2,\alpha=\sqrt\pi$ 时 $\Delta p\Delta q=\pi/2$ 边界一致 | $0$ | 通过 |

注：式 (39) 的 $\Delta^{-2}$ 与式 (31) 波函数直接积分的 $\frac{1}{2\Delta^2}$ 相差因子 2；在相同波函数约定下，Glancy 与 Knill 式 (25) 的粗估 $\frac{1}{4\Delta^2}+\frac{1}{4k^2}=\frac{1}{2\Delta^2}$ 与本次精确积分一致。本复现保留精确积分值。

## 复跑

在 `research/quantum-paper-lab/directions/qec` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/gkp_codewords.py --output results/gkp-codewords-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_gkp_codewords.py"
```
