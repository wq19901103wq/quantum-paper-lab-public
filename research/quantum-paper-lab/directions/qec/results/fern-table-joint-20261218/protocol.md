# Fern 表 III、IV 两码高层共同印数协议

## 来源与问题范围

主来源为 Jesse Fern, “Correctable noise of quantum error correcting codes under adaptive concatenation,” arXiv:quant-ph/0703258v3（2008-02-27），第 4 页表 III、IV：[PDF 第 4 页](https://arxiv.org/pdf/quant-ph/0703258v3#page=4)，[arXiv 版本记录](https://arxiv.org/abs/quant-ph/0703258)。核对资料沿索引 `arxiv:quant-ph/0703258` 与现有 [括号精度对照](../../FERN_BRACKET_DIGITS_COMPARISON.md)、[Steane 表 III 记录](../../FERN_STEANE_JOINT_COMPARISON.md)、[Steane 表 IV 记录](../../FERN_STEANE_BITS_COMPARISON.md)、[低层级联记录](../../FERN_ADAPTIVE_COMPARISON.md)。项目未确认作者可复用计算代码；沿用本地独立实现及其已归档抽样，不重跑巨量采样。

表 III 是独立 Pauli 退极化信道，五比特码和 `[[7,1,3]]` Steane 码；表 IV 是独立对称的位、相位翻转噪声，Steane 可分解为单轴，含五比特和 Steane 码。与本工作直接对照的是表 III 五比特第 4–7 级、Steane 第 3–7 级，以及表 IV 五比特第 3–7 级、Steane 第 4–7 级，共 18 格。另按原有逐格容差读取两表两码零至二级 12 格和两项精确第三级（表 III 五位、表 IV Steane），合计 32 格。第零级按原表两码各占一格，两列为同一基线。

## 指标、模型、预算与选取

主指标是原文印出的物理错误率阈值 `p`（百分数）。本地模型、综合征条件逻辑熵定义、根搜索与高层抽样预算均沿用上述既有报告和原始分组文件：五比特高层取 `fern-five-cells-20261217/metrics.json` 与 `batches.json`；Steane 表 III 取 `fern-steane-joint-20261218/metrics.json` 与 `batches.json`；Steane 表 IV 取 `fern-steane-high-20261217/metrics.json`。无需训练；不筛选结果。原文主判据统一为括号前印数，点差绝对值和 3SE 各自不超过 0.0005 个百分点。报告同时计算括号数字接作下一位后的半末位舍入区间及将该位向下截断的读法；这些是敏感性分析，不代表作者规定。

逐格 SE 由原归档的独立批次/分组估计。归档没有联合重抽样索引，无法直接重建共同波动，但可在边际正态近似下用 Bonferroni 校正。18 格各取双侧分位 1−0.05/(2×18)，不需要各格独立。比较这组区间与括号前印数 ±0.0005、拼接后数值 ±0.00005、拼接后数值至再加 0.0001 的左闭右开区间，另算点到各窗的距离除以 SE。没有对三种读法择优决定达标。

## 复跑

在 `research/quantum-paper-lab/directions/qec/`：

```sh
python3 -B scripts/fern_table_joint.py --output "replay/fern-table-joint/metrics.json"
python3 -B -m unittest discover -s tests -p test_fern_table_joint.py
```

第一条同时写出 LF 行尾 `comparison.csv`。只需 Python 3 标准库；不联网、不编译、不重新抽样。JSON 与 CSV 位于用户指定临时目录；本协议、脚本、测试和中文分析见本目录及 `FERN_TABLE_JOINT_COMPARISON.md`。
