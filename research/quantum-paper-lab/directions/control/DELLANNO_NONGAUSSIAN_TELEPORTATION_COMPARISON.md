# Dell'Anno 等连续变量非高斯资源传态：特征函数保真度与最优 Bell 参数对照

**完整复现。** 2026 年 12 月 20 日计为第 21 篇完整复现。用 64×64 Gauss–Hermite 积分精确求值式 (8)–(23) 的特征函数传态保真度，复现压缩数态、光子增/减压缩态与压缩 Bell 型资源对五类输入态的保真度排序；相干态解析积分与原文式 (25)、单光子 Fock 态数值最大化与式 (26) 的最优角度均吻合至 $2\times10^{-6}$；小压缩区最优非高斯资源相对双模压缩真空的保真度提升超过 $50\%$。

F. Dell'Anno、S. De Siena、L. Albano Farias 与 F. Illuminati，[Continuous variable quantum teleportation with non-Gaussian resources](https://doi.org/10.1103/PhysRevA.76.022301)，Phys. Rev. A 76, 022301 (2007)。依据 [arXiv:0706.3701v1 全文](https://arxiv.org/abs/0706.3701)中的式 (1)–(27) 与图 3–8 复算。

![Dell'Anno 等图 3 与图 4 的四类资源保真度曲线及最优 Bell 资源对照](results/dellanno-nongaussian-teleportation-20261220/comparison.png)

## 保真度数值与排序对照（$r=1$）

| 输入态 | 双模压缩真空（高斯） | 压缩 $|1,1\rangle$ | 光子增压缩态 | 光子减压缩态 | 原文排序结论 | 结果 |
|---|---:|---:|---:|---:|---|---|
| 相干态 $|\beta\rangle$ | 0.88080 | 0.69584 | 0.86500 | **0.91407** | 光子减态最优，压缩数态最差 | 通过 |
| 压缩真空 $s=0.8$ | 0.76336 | 0.53343 | 0.77530 | **0.83637** | 光子减态最优；光子增态仅在 $r\approx1$ 附近略优于高斯 | 通过 |
| Fock 态 $|1\rangle$ | 0.69584 | 0.37401 | 0.70792 | **0.79348** | 光子减态最优，光子增态次之 | 通过 |

零压缩极限：相干态输入下高斯与光子减态均为 $0.5$，压缩数态与光子增态均为 $0.25$，与图 3 I 起点一致；Fock 态输入下四类资源在 $r=0$ 均为 $0.25$，与图 4 I 一致。

## 最优压缩 Bell 型资源核对

| 项目 | 原文 | 本次复算 | 最大差值 | 结果 |
|---|---|---|---:|---|
| 相干态输入最优角（式 (25)） | $\delta_{\max}^{(c)}=\frac12\arctan(1+e^{-2r})$ | $r=0.1,0.4,0.8,1.3$ 数值最大化 | $\le1.15\times10^{-6}$ | 通过 |
| Fock 态输入最优角（式 (26)） | $\frac12\arctan\!\big[\frac{e^{-2r}(1-e^{2r}+e^{4r}+3e^{6r})}{3(e^{2r}-1)^2}\big]$ | 同上四点数值最大化 | $\le1.66\times10^{-6}$ | 通过 |
| 相干态解析积分与 Gauss–Hermite | 式 (9) 高斯积分可解析求和 | 与闭式 $\mathcal F_{\rm coh}(r,\delta)$ 对比 | $<10^{-9}$ | 通过 |
| 相对高斯双模压缩真空的提升（图 8 I） | 低压缩区提升超过 $50\%$ | Fock 态输入在 $r\le0.5$ 最大提升 **53.70%**（$r\approx0.139$；$r\to0$ 为 $50.0\%$）；相干态最大提升 $30.01\%$ | — | 通过 |

注：在 Braunstein–Kimble 映射 $\chi_{\rm out}(\alpha)=\chi_{in}(\alpha)\chi_{12}(\alpha_{\rm EPR})$ 中，双模压缩真空的 EPR 关联要求式 (14)–(15) 的交叉项取 $\phi=\pi$ 的 $e^{-i\phi}=-1$ 因子（即 $+2\tanh r\,\mathrm{Re}(\xi_1\xi_2)$），此时高斯参考曲线严格等于 $\mathcal F_{\rm coh}(r,0)=1/(1+e^{-2r})$，与图 3 一致。

## 复跑

在 `research/quantum-paper-lab/directions/control` 下使用 Python 3.11.15：

```sh
.venv/bin/python -B scripts/dellanno_nongaussian_teleportation.py --output results/dellanno-nongaussian-teleportation-20261220/metrics.json --plot
.venv/bin/python -B -m unittest discover -s tests -p "test_dellanno_nongaussian_teleportation.py"
```
