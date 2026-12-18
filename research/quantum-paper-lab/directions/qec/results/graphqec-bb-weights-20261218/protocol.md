# GraphQEC BB 阈值交点的预定加权比较

- **原文指标与目标。** Hu 等，arXiv:2502.19971v2 正文第 7 页报告 BB 码交点阈值：BP-OSD 0.007582，GraphQEC 0.007619。按印数末位容差 ±0.0000005 判断。交点来自两个 BB 尺寸的曲线在 log(p)-log(每轮错误率) 平面上的直线外推交点；错误率定义见补充材料式 S11，阈值模型见式 S15（第 27 页）。
- **模型、基线和数据。** 作者 ETHBBCode 电路级噪声，[[72,12,6]] 与 [[144,12,12]] BB 码（k=12，r=rmax+1 分别为 6、12）；对照 BP-OSD 与已发布 GraphQEC 网络。唯一输入为 `results/graphqec-d5-20261216/threshold-inputs.csv` 的首发离散 p、错误逻辑位数和 shots。沿用作者 `camera_ready` 旧版 `legacy_fit` 已查明的选点：p≤0.0075，且 GraphQEC、n=144 排除 p≤0.002；仅正计数可取对数。S11 将 q=errors/(k·shots) 换算为 y=[1−(1−2q)^(1/r)]/2。每组固定使用 BP-OSD 14/14、GraphQEC 14/11 个点。不重新扫窗口、不加回首发筛选外低点、不重采样或训练。
- **预算、方法与结果选择。** Python 3 标准库离线拟合；无训练、新仿真或新采样预算。四种预定加权最小二乘分别为等权、shots、错位数（逻辑位错误数）、及独立逻辑位二项误差经 delta 法传播至 log(y) 后的逆方差。分别拟合 n=72、144 两条线并取交点；对照正文印数与固定容差，不依据本地结果选择权重。delta 方差以 errors/(k·shots) 为独立 Bernoulli 比率估计，并用 S11 导数传播。
- **适用限制。** 同一 shot 中的逻辑位可能相关，因此独立位二项方差可能低估真实不确定性；CSV 没有联合逻辑位错数或协方差，逆方差结果只能视为该近似下的敏感性比较。作者采用动态停机，两种权重分别偏向样本量大和错位数多的点；它们不等同于固定样本量的独立观测设计。四种差异是拟合敏感性，未提供连续交点的置信区间，不能解释成显著性检验。
- **来源与复用。** 先读项目 AGENTS、研究指南及 `catalog/knowledge.json` 中 `graphqec-bb-thresholds-comparison` / `arxiv:2502.19971`；复用同目录前作记录的原文、作者 `legacy_fit` 检索范围及发布筛选规则。沿用旧脚本的 S11、阈值交点定义和筛选；本程序只新增四种拟合权重，未复用旧窗口扫描或补录数据。沿用[前作的检索和计算记录](../../GRAPHQEC_BB_THRESHOLDS_COMPARISON.md)。

复跑（在 `research/quantum-paper-lab/directions/qec/`；输出 JSON 和同目录 `comparison.csv` 均写入系统临时目录）：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/graphqec_bb_weights.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_graphqec_bb_weights.py
```

归档输入：`results/graphqec-d5-20261216/threshold-inputs.csv`（D5 首发归档；上游完整首发 `full_acc_results.csv` SHA-256 `b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5`）。
