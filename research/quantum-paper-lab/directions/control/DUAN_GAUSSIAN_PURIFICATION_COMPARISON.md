# Duan、Giedke、Cirac 与 Zoller 高斯纠缠纯化：总激发数投影、损耗修正与 QND 时间窗对照

**完整复现。** 2026 年 12 月 20 日计为第 26 篇完整复现。精确求和 $m$ 对双模压缩真空经总激发数 QND 测量投影到 $d_j=j+1$ 维最大纠缠态 $|j\rangle$ 的概率分布 $p_j=(1-\lambda^2)^m\lambda^{2j}\binom{j+m-1}{j}$，复现 $m$ 增大时纠缠增加概率趋近 $1$、每对蒸馏效率趋近原 TMSV 纠缠的最优性；核对双侧符合投影下损耗概率修正 $p'_j=p_j e^{-(\eta_A+\eta_B)\tau j}$；并复算级联腔交叉 Kerr 方案式 (9) 的测量时间窗 $2.4868\ {\rm ns}<T<28.8095\ {\rm ns}$，原文所选 $T\sim8\ {\rm ns}$ 位于窗内。

L.-M. Duan、G. Giedke、J. I. Cirac 与 P. Zoller，[Entanglement purification of Gaussian continuous variable quantum states](https://doi.org/10.1103/PhysRevLett.84.4002)，Phys. Rev. Lett. 84, 4002 (2000)。依据 [arXiv:quant-ph/9912017v2 全文](https://arxiv.org/abs/quant-ph/9912017) 中的式 (1)–(9) 复算。

![Duan 等高斯纠缠纯化的输出纠缠分布、渐近效率与纠缠提升概率](results/duan-gaussian-purification-20261220/comparison.png)

## 纯态蒸馏效率（$r=1$，$\lambda=\tanh 1$，初始纠缠 $E=2.336909$ ebits）

| 对数 $m$ | 概率归一化 | 平均输出纠缠 $\langle E_{\rm out}\rangle$ (ebits) | 每对效率 $\langle E_{\rm out}\rangle/m$ (ebits) | 纠缠增加概率 $P(E_{\rm out}>E)$ |
|---:|---:|---:|---:|---:|
| 1 | 1.000000 | 0.000000 | 0.000000 | 0.000000 |
| 2 | 1.000000 | 1.588615 | 0.794308 | 0.203507 |
| 4 | 1.000000 | 5.590572 | 1.397643 | 0.896714 |
| 8 | 1.000000 | 14.357926 | 1.794741 | 0.999032 |
| 16 | 1.000000 | 32.517910 | 2.032369 | 0.999999 |

## 损耗双侧符合与 QND 测量时间窗

- **传输损耗**：取 $(\eta_A+\eta_B)\tau=0.04$，$m=2$ 时保留概率从 $1$ 降至 $0.899896$，$m=8$ 时降至 $0.655796$；条件在 $j_A=j_B=j$ 上的分布因单跳态被投影消除而不含一跳污染，二跳同侧符合项按原文要求满足 $m^2\bar n^2\eta_A\eta_B\tau^2\ll1$。
- **QND 时间窗（式 (9)）**：$\chi/2\pi=0.1$ MHz、$\kappa/2\pi=4$ MHz、$\gamma/2\pi=100$ MHz、$g=100$、$r=1$（$\langle n_i\rangle=\sinh^2 1=1.381098$）时，$T_{\min}=\gamma/(64|g|^2\chi^2)=2.486796$ ns，$T_{\max}=1/(\kappa\langle n_i\rangle)=28.809498$ ns，原文 $T\sim8$ ns 同时满足 $\delta n<1$ 与腔内光子损耗可忽略。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/duan_gaussian_purification.py --output results/duan-gaussian-purification-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_duan_gaussian_purification.py"
```
