# 指定旋转序列的条件点击概率

补齐 [Duan 与 Kimble，PRL 90, 253601 (2003)](https://doi.org/10.1103/PhysRevLett.90.253601) 第 3–4 页式 (5)(6)（[预印本 v1](https://arxiv.org/pdf/quant-ph/0301164v1)）的指定旋转序列点击概率；[原对照](DUAN_COMPARISON.md)此前只算给定记录的条件态，未算记录发生概率。原文只定性称任意叠加的成功率通常低于制备 Dicke 态，未规定这些脉冲的发射动力学或概率归一；下面均为**条件于 N 个已知脉冲各出 1 光子**的分布，不是原文的绝对成功率，也不改变原报告的“部分复现”判定。

## 固定模型与结果

N 个原子从 $|g\rangle^{\otimes N}$ 出发，均匀耦合、无损、无暗计数和多余光子。记对称基中集体激发算符 $A_0=\sum_i|0_i\rangle\langle g_i|$、$A_1=\sum_i|1_i\rangle\langle g_i|$。对每条 h/v 记录 $s$，由 $w_s=\prod_m L_{m,s_m}|g\rangle^{\otimes N}$ 按 Born 规则取 $p_s=\|w_s\|^2/\sum_t\|w_t\|^2$，条件态为 $w_s/\|w_s\|$。GHZ 旋转由目标 $(|D_0^N\rangle+|D_N^N\rangle)/\sqrt2$ 的 $1+x^N$ 因子给出；基线为所有脉冲不旋转。成功记录指条件态对 GHZ 目标的保真度距 1 不超过 $10^{-10}$，不加任何修正。

原文没有对应数值；下表“GHZ/基线”均为本次计算，差值 = 本次 GHZ 固定全 h 记录 − 本次不旋转全 h 记录。

| N | GHZ 固定记录 | 不旋转基线 | 差值 | 无修正成功条数 | 成功汇总 |
|---:|---:|---:|---:|---:|---:|
| 2 | 1/6 | 1/3 | −1/6 | 2 | 1/3 |
| 3 | 1/16 | 1/4 | −3/16 | 1 | 1/16 |
| 4 | 1/40 | 1/5 | −7/40 | 4 | 1/10 |
| 5 | 1/96 | 1/6 | −5/32 | 1 | 1/96 |
| 6 | 1/224 | 1/7 | −31/224 | 8 | 1/28 |
| 7 | 1/512 | 1/8 | −63/512 | 1 | 1/512 |
| 8 | 1/1152 | 1/9 | −127/1152 | 16 | 1/72 |
| 9 | 1/2560 | 1/10 | −51/512 | 1 | 1/2560 |
| 10 | 1/5632 | 1/11 | −511/5632 | 32 | 1/176 |

全枚举 $2^N$ 条记录：GHZ 固定记录概率为 $2^{1-N}/(N+1)$，基线为 $1/(N+1)$。故 GHZ 低于基线，但不等于独立 $2^{-N}$ 硬乘（比值 $2/(N+1)$）。偶 N 成功记录 $2^{N/2}$ 条、奇 N 仅 1 条，每条概率同固定记录；汇总为 $c_N2^{1-N}/(N+1)$。基线最大保真度 1/2，无 GHZ 成功记录。所有 $N$ 的总概率误差 $\le2.6\times10^{-15}$，条件态归一误差 $\le6.7\times10^{-16}$，h/v 取反与倒序对称差 $\le5.6\times10^{-17}$，保真度误差 $\le4.5\times10^{-16}$。

在这个条件模型中，未旋转时每个给定水平点击数的总权重均为 (N!)²，归一后是 1/(N+1)。对比[独立路径模型](DUAN_PATHS_COMPARISON.md)，这里保留集体激发的相干叠加，并事先限定脉冲各发一个光子。两者的条件分布不能直接互换。

**旋转共轭。** 印刷激发算符 P 的两行是物理光子旋转 R 两行的复共轭；本次按物理 R 取 $\phi=-\arg r$，并另用 P 约定重算。GHZ 目标为实系数，两种约定下概率与保真度差均为 0；复系数目标仍须用已核实的相位反号。**全空间复核。** N=2–4 以 3 态逐原子全空间核对 56 条记录，最大未归一权重差 $2.3\times10^{-13}$、振幅差 $3.6\times10^{-15}$、置换对称差 $9.0\times10^{-16}$，均在 $10^{-10}$ 内。

**局限。** 结论只适用于条件于 N 次单光子发射、均匀耦合无损的对称子空间模型；未给出或验证脉冲发射率、暗计数、多光子、损耗与非均匀耦合，不能当作原始绝对成功率或抬升整篇复现结论。小规模全空间只覆盖 N=2–4；实 GHZ 目标不区分复共轭约定。

在 control 目录用 Python 3.11 标准库复算。

```sh
python3 -B scripts/duan_clicks.py --output replay/duan-clicks/metrics.json
python3 -B -m unittest discover -s tests -p test_duan_clicks.py
```

[PRL](https://doi.org/10.1103/PhysRevLett.90.253601) · [预印本](https://arxiv.org/pdf/quant-ph/0301164v1)

[duan_clicks.py](scripts/duan_clicks.py) · [test_duan_clicks.py](tests/test_duan_clicks.py)

[metrics.json](results/duan-clicks-20261216/metrics.json) · [comparison.csv](results/duan-clicks-20261216/comparison.csv) · [run.json](results/duan-clicks-20261216/run.json) · [protocol.md](results/duan-clicks-20261216/protocol.md)
