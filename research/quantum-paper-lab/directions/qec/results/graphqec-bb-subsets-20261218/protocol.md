# GraphQEC BB 阈值共同任意删点诊断协议

- **原文、模型与目标。** Hu 等，arXiv:2502.19971v2 正文第 7 页报告 BP-OSD=0.007582、GraphQEC=0.007619；补充材料 S11 将错误计数换算为每逻辑位每轮错误率，S15 用两种码距的对数直线交点定义阈值。模型为首发 ETHBBCode 电路级噪声下 [[72,12,6]] 与 [[144,12,12]] BB 码，k=12。印数末位容差固定为 ±0.0000005。
- **基线、预算与原筛选。** 比较 BP-OSD 与发布的 GraphQEC 网络。只复用首发 `threshold-inputs.csv` 计数，不重新仿真、训练或抽样；预算为标准库离线拟合。原筛选固定为 p≤0.0075，并从 GraphQEC n=144 排除 p≤0.002。四条曲线的 p 标签并集有 14 个，按 BP-OSD 72、144 和网络 72、144 的顺序，原筛选分别保留 14、14、14、11 点。每条曲线分别对 log(error) 与 log(p) 做等权最小二乘，再取 n=72、144 拟合线交点。
- **诊断规则。** 锁定上述原筛选后，在 14 个共同 p 点中穷举所有共用保留掩码。四条曲线只保留掩码指定点，且每条至少 3 点。按删点数汇总可用掩码数、BP-OSD 单独命中数、GraphQEC 单独命中数、共同命中数及最小最坏绝对差；同时记录该最小值的掩码和两阈值。逐个删一点的 14 个结果全部保留在 JSON。CSV 仅写每个删点数的汇总和最优代表，避免倾倒全部掩码组合。不得以扫描最优替换原筛选结论。
- **来源与限制。** 数值来自 `results/graphqec-d5-20261216/threshold-inputs.csv`。原文目标出处为正文第 7 页；拟合形式按补充材料 S11、S15。关于首发版本、作者 `camera_ready` / `legacy_fit` 程序及筛选规则的既有检索记录见 `GRAPHQEC_BB_THRESHOLDS_COMPARISON.md` 与 `results/graphqec-bb-thresholds-20261218/`；本任务不联网，沿用该检索，不声称重新核验作者代码。离散删点搜索是对已发布计数的敏感性诊断，不是新仿真、置信区间或新的发布规则。

复跑（在 `research/quantum-paper-lab/directions/qec/`，输出 JSON 的同目录自动写 `comparison.csv`）：

```sh
python3 -B scripts/graphqec_bb_subsets.py --output /tmp/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_bb_subsets.py
```
