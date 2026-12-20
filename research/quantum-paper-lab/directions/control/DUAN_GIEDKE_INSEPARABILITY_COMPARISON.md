# Duan、Giedke、Cirac 与 Zoller 不可分判据：EPR 总方差下界、热损耗临界时间与 PPT 等价性对照

**完整复现。** 2026 年 12 月 20 日计为第 28 篇完整复现。在 $[\hat x,\hat p]=i$（真空方差 $1/2$）单位制下复算式 (3) 可分态总方差下界 $a^2+a^{-2}$（$a=1$ 时为 $2$），核对热损耗双模压缩真空的总方差 $\langle(\Delta\hat u)^2\rangle+\langle(\Delta\hat v)^2\rangle=2n-2|c|$ 与式 (20) 临界时间 $t_{\rm crit}=\frac{1}{2\eta}\ln(1+\frac{1-e^{-2r}}{2\bar n})$，并与 Simon/PPT 部分转置辛本征值判据在 123 组参数点上逐点对照，判定完全一致。

L.-M. Duan、G. Giedke、J. I. Cirac 与 P. Zoller，[Inseparability criterion for continuous variable systems](https://doi.org/10.1103/PhysRevLett.84.2722)，Phys. Rev. Lett. 84, 2722 (2000)。依据 [arXiv:quant-ph/9908056v2 全文](https://arxiv.org/abs/quant-ph/9908056) 中的式 (2)–(3)、(8)、(15)–(20) 复算。

![DGCZ 判据在热损耗 TMSV 上的总方差曲线与临界时间随热光子数的变化](results/duan-giedke-inseparability-20261220/comparison.png)

## 热损耗 TMSV：DGCZ 判据与式 (20) 临界时间（$r=1$，$\eta=0.05$）

| $\bar n$ | 式 (20) $t_{\rm crit}$（物理时间） | 无量纲 $\eta t_{\rm crit}$ | $t=0$ 总方差 | $t=1$ 总方差 / DGCZ 纠缠 | $t=4$ 总方差 / DGCZ 纠缠 | 与 PPT 判定一致 |
|---:|---:|---:|---:|---|---|---|
| 0.0 | $\infty$ | $\infty$ | 0.270671 | 0.435238 / 是 | 0.840796 / 是 | 全部一致 |
| 0.1 | 16.720978 | 0.836049 | 0.270671 | 0.473303 / 是 | 0.972668 / 是 | 全部一致 |
| 1.0 | 3.593041 | 0.179652 | 0.270671 | 0.815888 / 是 | 2.159516 / 否 | 全部一致 |
| 5.0 | 0.829307 | 0.041465 | 0.270671 | 2.338490 / 否 | 7.434395 / 否 | 全部一致 |

- **极限自洽**：$r=1,\bar n=0$ 时总方差 $2e^{-2r}=0.270670566<2$，且随 $r$ 增大趋零，符合 EPR 关联物理图像；$t_{\rm crit}$ 边界两侧（$0.999\,t_{\rm crit}$ 与 $1.001\,t_{\rm crit}$）纠缠判定严格翻转。
- **大 $\bar n$ 渐近**：$\bar n=100$ 时精确 $t_{\rm crit}$ 与原文近似式 $\frac{1-e^{-2r}}{4\eta\bar n}$ 之比为 $0.997845$。
- **标准形 II 与 $P$ 表示**：对称标准形 I（$n=m$，$c=-c'$）对应式 (15) 的 $a_0=1$，此时满足式 (3) 当且仅当 $M_s-I\succeq0$（存在正 $P$ 表示），与 PPT 辛本征值 $\tilde\nu_-<1/2$ 在 123 组参数点上完全一致；300 组随机可分乘积热压缩态全部满足式 (3) 下界。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/duan_giedke_inseparability.py --output results/duan-giedke-inseparability-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_duan_giedke_inseparability.py"
```
