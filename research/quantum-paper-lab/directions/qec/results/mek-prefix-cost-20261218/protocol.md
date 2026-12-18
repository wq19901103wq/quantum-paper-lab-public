# MEK 表 I 与图 7 共用输入区间协议

固定于 2026-12-18，针对 Meier、Eastin 与 Knill，arXiv:1204.4221v1，第 III–V 节、表 I、图 7；版本不混用。任务只做离线区间反演，不声称新增完整论文复现。

**主指标**为表 I 各序列条件单输出错误率 (e) 与每接受输出的输入成本 (C)。按原文独立 Y 错误、理想 Clifford/测量、大批量独立分组模型，A 为 10→2，B 为 15→1；逐轮使用精确接受率，成本分别乘 (5/a_A)、(15/a_B)。基线仍按旧协议取达到目标的最短纯 B 序列；本次只检验表中 (e,C)，不重新计算或调整改善倍数基线。预算为固定十行、固定图 7 全部可见切换点，不训练、不抽样、不扫参数挑结果。

每个表值分别按印刷精度取闭舍入区间：成本 ±0.05；错误率一位有效数字 half-up 区间，十进幂处下界为印值的 0.95 倍。保留源表的 BAA=9.0、BBA=3.0 精度（对本次 e/C 反演无影响）。逐项单调反求输出窗口对应的初始 (p)，先分别求每行 e 与 C 的区间，再求行内和十行共同交集。以区间交集是否非空为判据；区间端点差小于 (10^{-12}) 的数值误差不用于制造不相容。另列精确模型在原文 (p=0.01) 的输出值及相对印值差。

图 7 的每个可见切换坐标均从归档 `DistPlot` 相邻段端点中点读为目标输出误差，再按左侧序列反求初始 (p)。固定标定区间包含坐标量化 ±0.0005 点及段间隙半宽；另一组区间再按旧约定枚举原点 ±0.0005 点、标定跨距 ±0.001 点的角点包络。两组是坐标/定标敏感性区间，不是统计置信区间。原图半线宽 2.6705 点只表示视觉相容范围，不用它替代表格舍入或坐标精度。

资料路线依 `docs/AGENT_GUIDE.md` 和 `catalog/knowledge.json` 的稳定 ID `arxiv:1204.4221`、`mek-comparison`、`mek-rounds-comparison`、`mek-precision-comparison`、`mek-switches-comparison`。复用 `scripts/mek_rounds.py` 的精确有理数公式/表值舍入，`scripts/mek_switches.py` 的图 7 反演及 `results/mek-20261214/{table1.csv,reference.json}`；前置作者代码检索记录见 `MEK_SWITCHES_COMPARISON.md`，未发现作者作图程序，本次不重复搜索或联网。

复跑（qec 工作目录，Python 3 标准库）：

```sh
python3 -B scripts/mek_prefix_cost.py --output results/mek-prefix-cost-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_mek_prefix_cost.py
```

运行时读取：`scripts/mek_prefix_cost.py`、`scripts/mek_rounds.py`、`scripts/mek_switches.py`、`scripts/mek_leading.py`、`results/mek-20261214/table1.csv`、`results/mek-20261214/reference.json`。输出 JSON 与 LF 结尾的 `comparison.csv` 写入本协议所在目录。

B 轮低误差时有多项相消。反演的函数值按 72 位十进制精度计算，二分端点为双精度，测试将反求端点代回独立的有理数公式。
