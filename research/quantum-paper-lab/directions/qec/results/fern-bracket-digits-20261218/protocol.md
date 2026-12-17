# Fern 表 III、IV 括号印数的共同读法对照

## 来源与范围

原文为 Jesse Fern, “Correctable noise of quantum error correcting codes under adaptive concatenation,” arXiv:quant-ph/0703258v3（2008-02-27），第 4 页表 III、IV。原文 PDF 的本地来源记录见 `results/fern-adaptive-20261217/protocol.md`（SHA-256 `130d10b0f7868fdf5469e84bccae78abd52acf45024139aab4b2da0d8baddda0`）；该记录对照同版 arXiv 源文件并检索作者实现，未确认可复用的作者程序。知识入口为 `catalog/knowledge.json` 中 `arxiv:quant-ph/0703258`。本次不联网。

逐格本地输入为 `results/fern-five-cells-20261217/metrics.json`（表 III 四格及表 IV 五比特码五格，抽样分组记录为同目录 `batches.json`）和 `results/fern-steane-high-20261217/metrics.json`（表 IV Steane 码第 4–7 级；12 个独立随机移位 Sobol 批次）。整理这些来源时还参照 `FERN_FIVE_CELLS_COMPARISON.md`、`FERN_STEANE_HIGH_COMPARISON.md` 及其对应的 `results/fern-five-cells-20261217/protocol.md`、`results/fern-steane-high-20261217/protocol.md`；实现入口为 `scripts/fern_five_cells.py`、`scripts/fern_steane_high.py`。原文检索记录在 `results/fern-adaptive-20261217/protocol.md`。本次脚本只读取上述两份 metrics JSON，统一计算印数对照，不重复抽样。

## 原方法、模型与比较对象

复算对象是自适应级联下的有限层临界物理噪声率。表 III 使用五比特完美码退极化信道；表 IV 分别使用五比特码和 `[[7,1,3]]` Steane 码的独立位翻转、相位翻转信道。主量为论文所报阈值百分数，原方法保留完整综合征条件分布，求总逻辑熵为 1 bit 的临界根，Steane 码等价于单轴 0.5 bit。没有训练预算；预算是既有抽样计划，五比特九格共 404,750,336 棵树，Steane 高层每格 12 批、三级节点每批 1,024 个七元组。原文基线是表 III、IV 的印刷阈值；本地固定参照是已存高精度树抽样估计。本次没有另设扩展模型。

主判据严格保持此前约定：将括号前印数作为参考值，差值绝对值和 3SE 各不超过 0.0005 个百分点，保留所有格子。结果不得据括号的另一种解释改判。原始九格的逐项主判据是表 III 3/4、表 IV 五比特码 2/5；合计 5/9。Steane 四格为 2/4，因此共同读法的 13 格主判据合计 **7/13**。

独立补充读法将括号数字视作下一位，按该位的半末位生成保留印刷舍入区间；比较本地点估计 ±3SE 是否与区间相交，并计算两区间的最小间距。另报告点估计到印刷区间的最小距离除以 1SE；点估计落在区间内时该距离为 0。区间间距的最坏格只在正间距中选择；若全体间距均为 0，则报告并列全体，不任意指定唯一最坏格。逐点估计的距离另列，不与区间间距混为一个“最坏格”。该补充只说明印数读法的相容性，不替换主判据，也不证明括号确指下一位。

## 复跑

工作目录为 `research/quantum-paper-lab/directions/qec/`：

```sh
python3 -B scripts/fern_bracket_digits.py --output results/fern-bracket-digits-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_fern_bracket_digits.py
```

脚本只用 Python 标准库，读取上述两个相对路径输入；第一条命令同时写同目录 `comparison.csv`，使用 LF 行尾。结果记录所有输入文件名和逐格数据。
