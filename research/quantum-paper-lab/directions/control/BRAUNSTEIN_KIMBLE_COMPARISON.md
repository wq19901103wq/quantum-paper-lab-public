# 连续变量传态能保留多少猫态干涉？

Samuel L. Braunstein 与 H. J. Kimble，[Teleportation of Continuous Quantum Variables](https://doi.org/10.1103/PhysRevLett.80.869)，Phys. Rev. Lett. 80, 869–872 (1998)。从 [Kimble 重点阅读路线](../../docs/kimble/teleportation-theory-1998.md)选取这篇论文，因为四页正式版给出了输入态、损耗、压缩量、经典基线以及可直接核对的两项保真度。2026-12-13 按[预定比较方法](results/braunstein-kimble-1998-20261213/protocol.md)独立计算。

**部分复现。** 正文两项纠缠保真度都对到最后一位。量子输出仍有负值，说明一部分干涉结构保留下来。但图 2(b) 画出的负谷更深，正峰也更高。图 2(a) 输入有两个轮廓点超差。保留两幅图的原判定。

## 与原文直接对照

保真度来自[第 872 页式 (12) 下方](https://www-users.york.ac.uk/~sb54/papers/bk98.pdf#page=4)。中心值由[第 871 页图 2](https://www-users.york.ac.uk/~sb54/papers/bk98.pdf#page=3)刻度估读。差值为本次减原文，按未舍入值计算。

| 原指标及条件 | 论文值 | 本次 | 差值 | 预定允许偏差 | 结果 |
| --- | ---: | ---: | ---: | ---: | --- |
| 量子传态 F_e，r = 1.15 | 0.6285 | 0.628458004 | −0.000041996 | ±0.00005 | 通过 |
| 经典测量制备 F_e，r = 0 | 0.2487 | 0.248745164 | +0.000045164 | ±0.00005 | 通过 |
| 图 2(a) 输入 W(0,0) | 约 −0.636 | −0.636620 | −0.000620 | ±0.01 | 通过 |
| 图 2(b) 输出 W(0,0) | 约 −0.270 | −0.220533 | +0.049467 | ±0.01 | 超差 |

![同一色标下，输入的深蓝干涉谷在量子输出中变浅，经典输出不再有可分辨的负值](results/braunstein-kimble-1998-20261213/wigner.png)

经典输出的中心值为 +0.037535，网格最小值约 −4.3×10⁻¹⁸，处于浮点舍入范围。此面板是本地补充，论文未给经典输出图。图 1 是装置示意，式 (13) 附近给出一般输入的高保真条件。本次只比较论文指定的纯猫态与同效率基线，不涉及同年相干态实验，也不推断所有经典策略的最优值。

## 从输入态到保真度

1. 按式 (10) 取 α = 1.5i、φ = π，将两个相干态相减并归一化。用 QuTiP 生成光子数基中的态及 Wigner 函数。其[坐标约定](https://qutip.readthedocs.io/en/stable/apidoc/visualization.html)是 α = g(x+ip)/2。取 g = 2，与论文的真空单轴方差 1/4 一致。奇猫态在原点应为 −2/π。
2. 按式 (1)–(8) 从真空涨落传播双模压缩、平衡分束、零拍探测和补偿位移的协方差。两组探测量子效率均为 η² = 0.99。量子资源用 r = 1.15，原文经典基线仅将 r 改为 0。补偿后信号增益为 1，每轴附加方差为 s/2，其中 s = exp(−2r) + (1−η²)/η²。两组 s 分别为 0.110359854 和 1.010101010。
3. 对所有测量结果取平均。以协方差生成归一化二维高斯核，零延拓后用 FFT 作线性卷积。纯输入使 F_e 等于 π∫W_in W_out dx dp。计算过程不读取论文目标值来调整分布，也不对网格截断后的分布再次归一化。
4. 无训练、参数搜索、抽样、选模或后选择。作者未给离散网格。先用 24 维光子数基、每轴 ±6、间隔 0.05，再用 40 维、±7、间隔 0.025。另用式 (11) 的四个相干态位移矩阵元作每轴 64 点 Gauss–Hermite 积分，并计算式 (12) 闭式。

三种算法算出的两组 F_e 相差均不超过 1.85×10⁻¹⁴，粗细网格之差最多 2.28×10⁻¹⁴。正式网格三个分布的积分与 1 相差不超过 1.14×10⁻¹⁰。把两个相干峰与干涉项分别进行高斯积分，所得曲面与仿真在全部 561×561 个网格点上最大绝对差为 7.55×10⁻¹⁵。此项比较检验数值求解，原图遮挡区域仍无作者数组可供比较。

## 图 2 的差异在哪里

![左图的两条线基本重合。中图原图的正峰更高，负谷更深。右图仅改变显示纵幅，不能用于物理比较。](results/braunstein-kimble-1998-20261213/outlines.png)

从 PDF 第 3 页直接提取 1898×1549 的灰度位图。以左上角为原点，取行 50–1339、各面板中心列 495 和 1517 左右各 360 像素。取灰度低于 230 的最大八连通区域，逐列读取网面的上、下缘。两图纵轴 0.4、0、−0.6 刻度约在第 79、549、1253 行。零平面几何中心约在第 573.5 行。用中心列谷底估读 W(0,0)，误差包括投影与线宽。

按底边刻度估计 x 和 p 的范围为 ±1.5 和 ±2.8。以 u 表示相对中心的列偏移，v 表示行号，两个面板共用下列投影。每列沿 p 取 1121 点，三次插值后只保留边界内最上和最下的点。

```text
u = (470/3)x − (276/5.6)p
v = 573.5 − (69/3)x − (117/5.6)p − 1174 W(x,p)
```

按[全部轮廓点](results/braunstein-kimble-1998-20261213/outlines.csv)双向计算到另一组离散点的最近距离。表中每格为 **95 分位 / 最大值**，单位为像素，每组分别要求 ≤6 / ≤12。每幅图 721 列 × 两条边 × 两个方向，共 2884 个有方向的距离，同一列的读数彼此相关。

| 面板 | 上缘原图→仿真 | 上缘仿真→原图 | 下缘原图→仿真 | 下缘仿真→原图 | 超过 12 像素 |
| --- | ---: | ---: | ---: | ---: | ---: |
| (a) 输入 | 4.48 / 10.05 | 4.47 / 12.90 | 5.32 / 8.08 | 5.26 / 17.08 | 2 |
| (b) 量子输出 | 67.20 / 69.00 | 50.86 / 59.44 | 33.04 / 59.40 | 12.61 / 24.48 | 989 |

图 2(a) 只有上缘 u = +39 和下缘 u = −53 两处超差。陡坡上相邻列之间的行号跳跃大，离散点之间留有空隙。补查到相邻列所连线段的最近距离，四组最大值降至 9.76 像素以内，说明这两处可由采样解释。图 2(b) 换用折线后仍有约 69 像素的偏差。补查没有改动预定的离散距离标准。

## 能否用别的压缩量或损耗解释

以下都是[单独的诊断计算](results/braunstein-kimble-1998-20261213/metrics.json)（`diagnostics_only`），不计入上面的结论。把两个相干态改成相加会使输入中心变成 +0.636620，连输入的符号都不符。保持原来的奇猫态，再分别改变噪声。

| 单项变化 | s | 输出中心 | F_e | 上缘最大距离（像素） |
| --- | ---: | ---: | ---: | ---: |
| 论文条件 | 0.110360 | −0.220533 | 0.628458 | 69.00 |
| 完全没有探测损耗 | 0.100259 | −0.240263 | 0.648893 | 63.91 |
| 把 0.99 当成振幅效率 η | 0.120563 | −0.202574 | 0.609475 | 73.97 |
| 只用原图负谷反推噪声 | 0.086827 | −0.270000 | 0.678941 | 56.87 |

在原文 r = 1.15 下，探测效率至多为 1，因此 s 至少为 0.100259。反推值低于这个下界。令 a = 1.5，b = 1+2s，按式 (8) 积分得到中心值

```text
W(0,0) = 2 [exp(−2a²/b) − exp(−4a²s/b)] / [π b (1−exp(−2a²))] .
```

在负值区间 s < 1/2，分子随 s 增大而上升，分母也增大，负谷只会变浅。即使允许改变 r 去匹配谷深，所得正峰和正文保真度也会同时偏离。因此单改通道噪声无法解释整幅图。

还有一种能同时解释两端的可能。积分后，正峰和干涉项有共同的纵幅因子 1/b。保持通道和坐标不动，只把显示高度乘 b = 1.220720，得到上图右栏。中心变为 −0.269208，四组距离的 95 分位均不超过 3.87 像素，最大值为 9.14 像素。这个倍数来自解析式，未对轮廓作拟合。**放大的曲面积分为 1.220720**，直接代入重叠得到 0.767171，不能当成归一化量子态的保真度。可见差异与统一纵幅缩放相容。缺少图 2(b) 的作图数组或绘图程序，无法断定作者怎样处理纵幅。

## 材料与复用范围

- 2026-12-13 查阅[作者说明](https://www-users.york.ac.uk/~sb54/abstracts/bk98.html)、[作者保存的正式版](https://www-users.york.ac.uk/~sb54/papers/bk98.pdf)及 [Caltech 馆藏](https://authors.library.caltech.edu/records/tc4c5-dgn21)。两处 PDF 与项目已有精读副本字节相同，SHA-256 为 `c66b79c153aa6a9531d32749cade4d145dd928b93a1924e0f107835aa31eb39a`。本次复查第 870–872 页的公式、图注和原图。
- 以 DOI 和完整题名查 APS、Crossref 的关联与勘误、DataCite 的相关数据和 GitHub README，尚未确认对应的作者代码、图数组或勘误。再以 `"Braunstein-Kimble" teleportation` 检索实现，检查默认态和探测效率。
- [quantum-teleportation-sim](https://github.com/nlprasad84/quantum-teleportation-sim/blob/e4c0aa7599a093cdd96b381d043f3421e317375e/teleportsim/cv_fock.py#L41) 默认用相干态相加，传态接口未给探测效率。[computational-quantum-optics](https://github.com/rfandan/computational-quantum-optics/blob/d324785b221c5324608ce89824e766e50b8da89c/module_5_multimode_quantum_information/05_continuous_variable_quantum_teleportation.ipynb) 只加入 exp(−2r) 的噪声。两个项目只用于核对约定。本地复用 [QuTiP 5.3.1](https://github.com/qutip/qutip/tree/v5.3.1) 的相干态与 Wigner 函数，按论文独立实现通道、重叠、积分和读图。

## 复跑

在本方向目录执行。需要 Python 3.11、uv 和 Poppler 的 pdfimages。首次准备环境和正式版 PDF 后，可从项目研究目录调用统一入口，输出目录须为新目录。

```sh
uv venv --python 3.11 .deps/bk98
uv pip install --python .deps/bk98/bin/python -c requirements.lock qutip numpy scipy matplotlib pillow
mkdir -p .upstream
curl -fsSL https://www-users.york.ac.uk/~sb54/papers/bk98.pdf -o .upstream/bk98.pdf
.deps/bk98/bin/python -m unittest discover -s tests -p 'test_braunstein_kimble.py'
cd ../..
python3 scripts/run_experiment.py control-braunstein-kimble --output directions/control/results/bk98-repeat
```

实际使用 Python 3.11.15、NumPy 1.26.4、SciPy 1.12.0、Matplotlib 3.7.2、Pillow 11.2.1、QuTiP 5.3.1 和 pdfimages 26.06。统一入口的运行状态只说明脚本执行情况。论文判定见 [metrics.json](results/braunstein-kimble-1998-20261213/metrics.json) 的 `paper_reproduced`，另有[两轴截面](results/braunstein-kimble-1998-20261213/slices.csv)、[完整轮廓](results/braunstein-kimble-1998-20261213/outlines.csv)、[实现](scripts/braunstein_kimble.py)和[测试](tests/test_braunstein_kimble.py)。
