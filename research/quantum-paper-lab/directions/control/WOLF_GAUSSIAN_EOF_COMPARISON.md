# Wolf 等高斯形成纠缠：对称态闭式、rim 全局极小化与损耗光纤传输对照

**完整复现。** 2026 年 12 月 20 日计为第 30 篇完整复现。用一维 rim 参数化精确求解式 (26)–(30) 的 $C_p^{-1}\le X\le C_q$ 约束极小化，与对称态闭式在 60 组随机物理态上的最大差为 $3.1\times10^{-15}$；复现图 2 中零温下非对称传输始终优于对称传输、图 3 中 $\tau=1$ 时对称传输在 $\ell/\ell_A\gtrsim0.1$ 后反超，以及图 4 中纠缠随初始压缩 $r$ 增大迅速饱和。

M. M. Wolf、G. Giedke、O. Krüger、R. F. Werner 与 J. I. Cirac，[Gaussian Entanglement of Formation](https://doi.org/10.1103/PhysRevA.69.052320)，Phys. Rev. A 69, 052320 (2004)。依据 [arXiv:quant-ph/0306177v2 全文](https://arxiv.org/abs/quant-ph/0306177) 中的式 (8)、(15)、(26)–(35) 与图 2–4 复算。

![Wolf 等图 2–3 对称与非对称损耗光纤传输及图 4 压缩饱和](results/wolf-gaussian-eof-20261220/comparison.png)

## 闭式与全局优化、饱和特性对照

| 项目 | 原文 | 本次复算 | 差值 / 结果 |
|---|---|---|---|
| 对称态 $E_G=H(r_0)$ vs 一般 $X$ 极小化 | 对称态最优纯态与目标态 PT 最小辛本征值相同 | 60 组随机对称物理态对照 | 最大差 $3.11\times10^{-15}$（通过） |
| $\tau=0$ 光纤传输（$r=1$） | 非对称设置始终给出更高纠缠 | $\ell/\ell_A\in[0,3]$ 全程非对称 $\ge$ 对称 | 成立 |
| $\tau=1$ 光纤传输（$r=1$） | 较长距离下对称设置占优 | 交叉点 $\ell/\ell_A\approx0.1$，此后对称 $>$ 非对称，直至 $\ell\approx0.5$ 两者均变为可分 | 成立 |
| 图 4 压缩饱和 | 超过一定压缩后继续增大 $r$ 收益可忽略 | $r=4\to8$ 相对增益：$\ell=0.2$ 为 $0.0999\%$，$\ell=0.5$ 为 $0.0684\%$，$\ell=1.0$ 为 $0.0594\%$ | 通过（$<0.2\%$） |

注：真空协方差矩阵取 $1$（$\gamma+i\sigma\ge0$），$E_G$ 单位为 ebits。预印本式 (32) 明印的 $r_0=\frac12\ln[(n-k_q)(n+k_p)]$ 仅在纯态（$n^2-k_q^2=1$）下与 $-\ln\tilde\nu_-$ 一致；混合态按自洽的 PT 最小辛本征值公式计算，并经 rim 全局优化独立验证。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/wolf_gaussian_eof.py --output results/wolf-gaussian-eof-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_wolf_gaussian_eof.py"
```
