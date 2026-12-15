# Deutsch 十轮目标下的同保真度比较

本地比较固定每一初值的 Deutsch 整十轮输出为唯一目标，Bennett 每轮按勘误 Werner 化、首次达到或超过目标即停。两方按每输入对留存率 ∏(p/2) 比较。在 0.5 < A ≤ 0.55 的整个区间内，倍率保守下界为 **28,329 倍**，排除了这一规则下的约千倍窗口。

| 条件 | 原文 | 本次 | 相对1000的差值 |
| --- | --- | ---: | ---: |
| A→0.5⁺ | 约千倍，比较规则未知 | Bennett 19 轮，66275.118796倍 | +65275.118796 |
| A=0.55 | 未给本规则逐点数值 | Bennett 30 轮，10209088.892940倍 | +10208088.892940 |

1000仅是正文诊断参照，不是上述两点的论文精确数值。A=0.55目标为0.9998350402400206，Deutsch真实留存率0.0000303757468742190，Bennett为2.9753631487354×10⁻¹²，与既有停止规则记录一致。原图1该点读数约0.998467，差+0.001368；图2纵坐标约0.034014，本次换为原单位为0.0311047647992，差约−0.002909，仍沿用0.015与1/147的原容差。

## 连续区间

第一次用四种 Bell 态的概率逐轮传播，50,000 个区间的预算用尽，仍有三处未决。各分量的误差在归一化时反复扩大，尤其是两边保真度同时接近 1 的区域。改在同一预算内比较非目标与目标的概率比，避免两个接近 1 的数相减。

- 记 b=B/A、c=C/A、d=D/A。Deutsch 每轮把三者更新为 (2cd, c²+d², 2b)/(1+b²)。Bennett 的总比 r=(1−A)/A 更新为 (6r+4r²)/(9+r²)，在 [0,1] 单调递增，且新值不超过原值。用两端点包住整段，逐轮累积真实留存。Bennett 的 r 首次小于等于 Deutsch 末轮的 b+c+d 即停。
- 初值趋于 0.5 时，两边的保真度偏移同时趋于零。将每轮的偏移除以初始偏移，单步倍率为 (1−2B)/p，其中 p 为接受概率。用连续延拓判断右极限。恰好 0.5 的输入不在比较范围内。
- 在每个区间用向外舍入包住两方案的比值。对轮数切换附近的小段，检查前一轮尚未达到、后一轮已经达到。再要求中间一轮的差函数在两端异号，且整个区间上的导数严格同号。倍率下界按较少轮数计算，因为继续一轮只会降低 Bennett 留存量。

共访问 2,159 个区间，1,012 个普通叶区间的倍率下界不低于 28,408.85，11 个切换区间不低于 28,329.77，未决区间为零。这是保守界，未求最小倍率。Bennett 由 19 轮依次增至 30 轮，等号属于较少轮。切换初值的数值近似为

```text
0.508872706410  0.516275546438  0.521387803035  0.525648422938
0.529441734215  0.532934402532  0.536215026532  0.539336670084
0.542333765934  0.545229999140  0.548042407122
```

[完整指标](results/dejmps-matched-20261216/metrics.json)中的 enclosure_offset 是相对 0.5 的区间包络，另列的十进制二分值仅作数值定位。[逐段对照](results/dejmps-matched-20261216/comparison.csv)列代表点。论文未给停止规则。之前[按共同目标首次达到](DEJMPS_STOPPING_COMPARISON.md)时可以得到约千倍，两者比较条件不同。

用论文 DOI 和 DEJMPS、purification 搜索公开项目，找到 [Seam](https://github.com/RaYYeR220/seam) 的单轮映射测试和[自适应提纯](https://github.com/BillSkarlatos/Purification_Simulation)的阻尼模型。两者的说明均未给出 1996 年正文的初值和共同停止规则。

## 来源、运行与限制

[Deutsch 原文](https://arxiv.org/pdf/quant-ph/9604039v1#page=9)和[图2](https://arxiv.org/pdf/quant-ph/9604039v1#page=13)；[Bennett A1–A3](https://arxiv.org/pdf/quant-ph/9511027v2)及[勘误](https://doi.org/10.1103/PhysRevLett.78.2031)。沿用并回查[原图及作者、公开实现检索](DEJMPS_COMPARISON.md)、[停止条件](DEJMPS_STOPPING_COMPARISON.md)、[单位口径](DEJMPS_UNITS_COMPARISON.md)。未确认作者源码；本次复用本库标准库递推和区间算术，未采用未完成的公开 Bennett 实现。

[程序](scripts/dejmps_matched.py) · [测试](tests/test_dejmps_matched.py) · [运行记录](results/dejmps-matched-20261216/run.json) · [事前约定](results/dejmps-matched-20261216/protocol.md)

在本目录使用Python 3.11兼容标准库，无训练、随机采样或候选选择；另依赖同目录 dejmps_units.py 的 I、Dual 及 dejmps_stopping.py 的 trajectory（其导入链仍为标准库）。输出UTF-8、LF，不含耗时和机器路径。

```sh
python3 -B scripts/dejmps_matched.py --output results/dejmps-matched-20261216/metrics.json
python3 -B -m unittest discover -s tests -p test_dejmps_matched.py
```

五项测试通过。测试以独立的既有误差递推核对四个输入，包括距边界10⁻¹²的输入，核对首达轮数及留存率；另检查右极限、单点区间包络和0.55旧值。本次只讨论理想双对递推仿真，不含繁殖、变块或噪声。作者“约千倍”的原始比较规则仍未知，不提升整篇部分复现状态。
