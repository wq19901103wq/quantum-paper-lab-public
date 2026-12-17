# BOOZER 图 12c、d 偏振光子数对照协议

目标仅为原文 v2 图 12c、d 常相位模型下的 99 个实际稳态顶点。原文为 A. D. Boozer 等，*Theoretical analysis of the single-atom laser*, arXiv:quant-ph/0309133v2，第 V 节及图 12（[第 15 页](https://arxiv.org/pdf/quant-ph/0309133v2#page=15)）。物理模型、速率、场、相位、稳态算法和输入来源沿用 [`BOOZER_MODES_COMPARISON.md`](../../BOOZER_MODES_COMPARISON.md) 及 `results/boozer-modes-20261216/protocol.md`。图横坐标及原图曲线标定沿用 `results/boozer-modes-20261216/reference.csv`；稳态 na、nb 来自该轮 `comparison.csv`。不重新选参。

对每个顶点分别比较原图曲线读数与双偏振平均 `(na+nb)/2`、单模 `na`、`nb` 的逐点绝对误差。原文以图形给出目标，逐点读数是既有 PDF 曲线标定值而非表格精确值。明确不含偏振相干项，不计算关联背景或其他图。

主指标是各候选曲线逐点绝对误差最大值。容差固定 `e=0.000118005`，沿用图 12 纵轴满幅 2% 规则；面板须全点通过。基线为双偏振平均，na、nb 是指定单模诊断。补充诊断在 `a>=0,b>=0` 下拟合统一的 `a*na+b*nb`，分别对 12c、12d 及合并 99 点求 minimax 误差；不替换主基线。作者未报告此加权模型或权重。

优化用标准库确定性二分：每点的绝对误差约束转成两条线性半平面，与非负象限求交；多边形裁剪判定可行性，进行 70 次二分。输出最优误差的不可行下界/可行上界、权重与最大误差点，报告界额外向外扩 `1e-12` 以覆盖浮点舍入。所有顶点参与，无抽样、删点或训练。模型参数的不确定性及原图像素标定限制见 BOOZER_MODES_COMPARISON.md。
