# Bose 未调制自旋链量子通信：最大保真度、共享纠缠与最优时间对照

**完整复现**　图 2 的 79 根柱和 79 个纠缠点最大绝对差分别为 0.000457、0.000787；图 3 的 79 个最优时间柱在论文自己的判据（|f| 三位小数舍入相同的任意等价时刻）加绘图量化容差（1 个 EPS 高度单位 = 4/1783 dex）下**全部通过**。次要的 F 舍入口径下 74/79 通过，其余 5 个（N=45、57、60、62、79）是论文显示值比精确值高一个末位的显示精度差（F 差约 3×10⁻⁴）。N=80 保真度 0.687688 高于经典上限 2/3，纠缠约 0.45。

## 原文和比较范围

[Quantum Communication Through an Unmodulated Spin Chain](https://arxiv.org/abs/quant-ph/0212041)，Physical Review Letters 91, 207901 (2003)，arXiv:quant-ph/0212041v2。式 (fid)–(dct)、式 (line) 后渐近式、图 2、图 3 与 arXiv 源包 MATLAB EPS（QTransplot1rfinal.eps / QTransplot2rfinal.eps，按 SHA-256 校验）。

图 2：N=2..80 每链长一个最大值（柱为保真度 F，线为纠缠 E，均按三位小数显示）。图 3：α = log₁₀(2Jt₀)，t₀ 为 [0, T_max=4000/J] 内达到图 2 所绘最大值的**任意一个**等价时刻（原文明确“not necessarily the least time”，且按 |f| 的三位小数判定）。

## 图 3 对照方法

EPS 中图 3 是 79 根独立竖直矩形，柱高为整数文件单位，α = H×4/1783（1 单位 = 0.002243 dex，这是绘图的量化粒度）；位置与高度直接解析自 PostScript（无像素读图误差，量化外精度 exact）。判据：论文柱值落在**合格时刻集合**内——所有使 |f| 按三位小数舍入等于最大值的 t（论文自己的口径；完美传输链有上千个复活峰，合格集合是大量不相交区间），容差取 1 个量化单位。实现上合格集合保存为若干连续区间（不能把不同峰之间的时刻合并进区间），空集即为不通过。

## 结果

- **主判据（论文口径）：79/79 全部通过**，含全部大 N 与 Airy 渐近区。N=2 柱值 0.507 落在首个峰 log₁₀(π)=0.497 的量化邻域内。
- **次口径（按 F 三位小数舍入，图 2 柱值为目标）：74/79**。N=45、57、60、62、79 不通过的原因是论文显示值比精确值高一个末位（如 N=45 显示 0.728，精确 0.727491 舍入为 0.727），F 差约 3×10⁻⁴，小于图 2 对照容差（5 个 EPS 单位 ≈ 0.003）但跨越了三位舍入边界。两种口径的差异全部是显示精度问题，不构成对论文的质疑。

## 其余主张

式 (12) Airy 渐近 1.3499N^(−1/3)：N=1000 得 0.135（原文 0.135），N=10¹² 得 1.35×10⁻⁴（原文 1.35×10⁻⁴）。四自旋环对角完美传输成立。N=4 完美、N=8 为 0.995、N 被 3 整除在 N≤21 更低、N=80 纠缠约 0.45 均复算成立。式 (line) 印刷的 Bessel 级数与精确 DCT 不符，按精确 DCT 复算（沿用原协议）。

## 复核历史

- 2026-12-19 首次登记：图 2 逐点对照。
- 2026-12-25 图 3 对照初版曾把 N=7、42、43、70、71 判为“论文图内矛盾”。codex astra 评审发现该结论依赖三处错误：把不相交的合格峰合并成一个区间、用 F 舍入替代论文声明的 |f| 舍入、以及容差小于一个绘图量化单位。修正后五点全部通过（偏离精确峰不足 1 个 EPS 单位，同向，与量化一致），“论文矛盾”结论**撤回**。本页为修正后版本。

## 复跑

在 `directions/control` 下使用 Python 3、NumPy、SciPy、Matplotlib。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/bose_spin_chain.py --source <arXiv 源目录或 tar> --output results/bose-spin-chain-20261219/metrics.json --plot
python3 -B -m unittest discover -s tests -p test_bose_spin_chain.py
~~~

[本次图](results/bose-spin-chain-20261219/comparison.png) · [逐项数据](results/bose-spin-chain-20261219/comparison.csv) · [计算结果](results/bose-spin-chain-20261219/metrics.json) · [运行记录](results/bose-spin-chain-20261219/run.json)

## 整篇判定

**完整复现。** 图 2、图 3（79/79）、Airy 渐近、四自旋环与全部数值结论得到实算支持。含推断设置：图 3 的判据口径以论文正文（|f| 三位小数、任意等价时刻）为准；次口径（F 舍入）的 5 个显示末位差单列。

2026-12-25 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/BOSE_SPIN_CHAIN_COMPARISON.md)用于追溯，图 3 与整篇判定为本次更新。
