# Zen 图 21 的九比特逻辑零态制备

**全连接电路的接受率和条件逻辑错误率共 40 个点全部达标。** 二维网格按论文图 8e 的门序，接受率通过 13/13，条件逻辑错误率通过 11/15。另有 12 个标记遮挡严重，未打分。此前[图 9b](ZEN_GRID_COMPARISON.md)定位的两条作者电路在这里都通过了 28/28 个可辨点。图 21 的读数本身不足以断定作者画图时的门序。

![上排对照接受率和条件错误率。左下圈出图 8e 计算值偏离图 21b 的四点。右下显示高噪声下网格与全连接的条件错误率之差。](results/zen-surface-layouts-20261216/comparison.png)

## 原文与仿真

[Zen 等，Phys. Rev. X 15, 041012，第 31 页图 21 和附录 O](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=31)考察 5、7、9 比特三种码。本次补齐九比特 Surface-17 的两种布局。[五比特](ZEN_FIVE_CONNECTIVITY_COMPARISON.md)和[七比特](ZEN_STEANE_CONNECTIVITY_COMPARISON.md)结果分别保留。横轴 p 是每道门的错误概率。图 21a 给出所有报警位为零的比例，图 21b 给出这些样本经一次理想纠错后的逻辑错误率。

在 p=0.0379269 处，两幅图的两种标记均可读。差值用未舍入的仿真概率减原图读数。

| 指标 | 电路 | 论文约值 | 本次精算 | 差值 |
|---|---|---:|---:|---:|
| 接受率 | 全连接 | 0.872549 | 0.874478 | +0.001929 |
| 接受率 | 图 8e 网格 | 0.729902 | 0.729135 | −0.000767 |
| 条件逻辑错误率 | 全连接 | 0.005412 | 0.005585 | +0.000174 |
| 条件逻辑错误率 | 图 8e 网格 | 0.003923 | 0.004643 | +0.000719 |
| 条件逻辑错误率 | 作者网格 9_0、9_5 | 0.003923 | 0.003895 | −0.000028 |

正文称网格接受率降低、逻辑错误率升高。图上两种布局可同时读出的 13 个接受率和 15 个条件错误率，网格中心值都更低。按图 8e 模拟，20 个 p 中仅最大 p 的网格条件错误率更高，该点的网格标记未能独立读出。高低关系只比较中心值，未作显著性判定。

| 电路 | CX 门、报警位 | 21a 达标 | 21b 达标 | 低噪声斜率，原文 2 | 图中二次系数 | 本次 q/p² |
|---|---|---:|---:|---:|---:|---:|
| 附录 M 全连接 | 11、1 | 20/20 | 20/20 | 2.000004 | 3.97 | 3.76889 |
| 图 8e 网格 | 16、4 | 13/13 | 11/15 | 2.000006 | 2.98 | 3.05778 |
| 作者网格 9_0、9_5 各自 | 16、4 | 13/13 | 15/15 | 2.000010 | 2.98 | 2.48890 |

q/p² 取 p=10⁻⁶，论文曲线的拟合区间和权重未知。图 21a 拟合指数系数为全连接 3.42、网格 8.22，按相同小 p 计算 (1−A)/p 分别为 3.73332、8.53329。低噪声极限与有限范围拟合分列。表中两条补充网格电路不替换印刷电路。

## 在什么条件下网格出错更多

**按图 8e 的门序和本次固定的恢复表，门错误率 p 超过约 28.49% 后，网格在通过筛选的样本中才更容易出错。** 在图示范围内，这只覆盖最右侧的一个采样点。p 约为 0.23357 时，网格比全连接低 0.599 个百分点。p 约为 0.31623 时，反过来高 0.455 个百分点。两处网格标记均被遮挡，差值来自仿真。换用 9_0 或 9_5，网格的条件错误率在整段范围内都更低。三种网格的接受率都始终低于全连接。

这是看到中心值排序后追加的计算。复用[图 9 的故障计数](scripts/zen_fault_orders.py)，按出错门数 k 累计接受和接受后失败的路径。对 n 道门，给各项乘上 pᵏ(1−p)ⁿ⁻ᵏ 并除以各门错误种类数的乘积。两项概率和独立的 Pauli 传播结果在 20 个画图点及 2 个低噪声点上均吻合，相对差不超过 2×10⁻¹³。

要比较两个条件概率，先乘去正的分母，再令 p = t/(1+3t)。正 t 覆盖 0 < p < 1/3，包含整个图示区间。乘去公分母后，次数 k 的路径项变为 tᵏ(1+2t)ᴺ⁻ᵏ，N 是两电路门数之和。按笛卡尔符号法则，图 8e 减全连接的整数系数只有一次变号，至多有一个正根。用整数算术在 0.284939413822 和 0.284939413823 处得到相反符号，确认了唯一交点。其他五组比较均没有变号。交点精度针对给定模型，论文没有给出该数值。

## 从源图和作者程序定位差异

1. 用预印本号在 GitHub README 检索到 [rlftqc](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a)。按全连接、九比特、逻辑零态找到九个 Stim 文件。[9_3.stim](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/circuits/integrated-ft-logical-state-preparation/fully-connected/9-1-3-surface/zero-logical/9_3.stim)逐条量子线上的门序与[附录 M 第 29 页第二条电路](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=29)完全相同。按 IFT-LSP 标题选用，跳过同页上方同样有 11 道 CX 的两阶段电路。判定允许交换作用在不相交量子位上的门。网格按[图 8e](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=13)的物理位号。
2. 从[预印本源包](https://arxiv.org/src/2402.17761)定位 figures/ler-ar-iftlsp.pdf。复核该文件和前两幅点阵的摘要与[前次刻度文件](references/zen-fig21-steane.json)相同。按青色圆和品红倒三角匹配可见轮廓，排除同色拟合线和其他颜色遮挡。只使用图像和轴刻度读取中心，不用仿真值推定位置。[电路与读图坐标](references/zen-fig21-surface.json)
3. 沿用[预定条件](results/zen-surface-layouts-20261216/protocol.md)和[原有模拟程序](scripts/zen_surface17.py)。先验证八个稳定子和逻辑 Z 的期望均为 +1，再传播每道门后 Pauli 故障的联合分布。全连接新增 20×1,000 万次独立抽样，网格复用[图 8e 抽样](results/zen-surface17-20261211/metrics.json)及[作者候选计数](results/zen-grid-20261215/comparison.csv)。印刷电路抽样与精算的最大偏差为 2.20 个标准误以内。没有重训策略。
4. 两幅图分别取数。图 21b 印刷网格有四个标记中心超差。额外让各中心独立上下移动最多一像素，按原容差，网格通过数的范围变为 8 至 15 个，全连接和两条补充电路的通过数没有变化。这个敏感性检查不改变中心判定，不能用图 21 独自认定原图或电路有误。作者未给出实际作图电路、逐点计数和恢复查表，整篇仍为部分复现。

## 复跑

在 qec 目录使用 Python 3.12、NumPy 1.26.4、Stim 1.16.0。作图另用 Matplotlib。最后一组命令用于从作者源图重新读取标记，需 Poppler 和 Pillow，仿真直接使用随库读数。

```sh
python3 -B scripts/zen_surface_layouts.py --output replay/surface/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_surface_layouts.py
python3 -B scripts/plot_zen_surface_layouts.py replay/surface

tar -xOf zen-source.tar.gz figures/ler-ar-iftlsp.pdf > replay/surface/fig.pdf
pdfimages -png replay/surface/fig.pdf replay/surface/src
python3 -B scripts/read_zen_surface_layouts.py replay/surface/src-000.png replay/surface/src-001.png
```

[精算与抽样](scripts/zen_surface_layouts.py) · [标记读取](scripts/read_zen_surface_layouts.py) · [逐点结果](results/zen-surface-layouts-20261216/comparison.csv) · [汇总](results/zen-surface-layouts-20261216/metrics.json) · [运行记录](results/zen-surface-layouts-20261216/run.json) · [测试](tests/test_zen_surface_layouts.py)
