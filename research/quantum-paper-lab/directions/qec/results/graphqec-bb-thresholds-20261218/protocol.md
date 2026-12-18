# GraphQEC 正文 BB 阈值与共同 p 窗口

- **原文与目标。** Hu 等，arXiv:2502.19971v2 正文第 7 页列 BP-OSD 阈值 0.007582、GraphQEC 阈值 0.007619；补充材料式 S11 定义每逻辑位每轮错误率，第 27 页式 S15 给出跨码距阈值模型。印数半末位容差为 ±0.0000005。首发重算在 [D5 前作](../../GRAPHQEC_D5_COMPARISON.md)中的 0.007875737 和 0.007329307 作为原筛选对照。
- **模型与基线。** 两个 BB 码为 [[72,12,6]]、[[144,12,12]]，k=12；以首发 `threshold-inputs.csv` 的原始离散 p、错误逻辑位数和 shots，按 S11 用 r=rmax+1（分别 6、12）换算每逻辑位每轮错误率。方法为 BP-OSD 与发布的 GraphQEC 网络。首发样本来自作者 ETHBBCode 电路级噪声；复用发布计数，不再运行电路、解码或训练。
- **发布选择规则。** 从作者 `camera_ready` 旧版 `legacy_fit` 及其复跑说明沿用的公开规则：BB 两尺寸按每轮错误率对数直线拟合、外推交点；采用 p≤0.0075，且 GraphQEC 的 n=144 去掉 p≤0.002 的低端点。用标准库最小二乘重算两条直线的交点，核对发布筛选结果。原文没有发布权重、连续拟合残差的置信区间或共同窗口诊断指标。
- **诊断扫描。** 取 CSV 中原始离散 p 的每个连续子区间，要求 BP-OSD/GraphQEC × n=72/144 四组在区间内各至少有 3 个非缺失观测。分别列发布排除规则和移除排除规则的窗口诊断，并报告同时命中数、最小最坏绝对差窗口和各组点数。D5 提取表已删三行，补读同版首发第 233 至 235 行。排除规则取消时仍只对正值拟合。全网格按 0.001 至 0.0075 取连续上下界。文中阈值判据不随扫描改变。
- **预算与边界。** Python 3 标准库离线处理首发 CSV；无训练、无新采样、无权重或子集择优。每窗口点数反映四条曲线各自实际参与拟合的非缺失 p 数。阈值扫描是描述性比较，不是独立仿真、误差棒或统计显著性检验。

复跑（在 `research/quantum-paper-lab/directions/qec/`）：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/graphqec_bb_thresholds.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_graphqec_bb_thresholds.py
```

输入为 `results/graphqec-d5-20261216/threshold-inputs.csv` 与 [low-counts.csv](low-counts.csv)。首发 full_acc_results.csv 的 SHA-256 为 `b1cab7acaafb7eb2b128b566cd14d606c5185910c4380b2f17e97974e40028b5`。按首发行号取 code/decoder、n、k、rmax+1、p、failed qubits、sampled shots。
