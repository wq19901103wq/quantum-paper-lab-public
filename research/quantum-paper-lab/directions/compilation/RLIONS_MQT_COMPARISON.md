# RLIonS 在 MQT 电路上省了多少步

**从初始离子位置逐步执行 422 条动作序列，正文表 I 的 30 行和补充表 I 的 393 行全部吻合。** 每类选最大规模时，RLIonS 比启发式少用 19.7540% 的搬运步数。图 3 限定 SAT 能解的电路，按相同算法算出的降幅为 13.9422%，略超图注的印刷容差。

[预先约定](results/rlions-mqt-20261215/protocol.md) · [逐列对照](results/rlions-mqt-20261215/comparison.csv) · [逐题步数与图 3 读数](results/rlions-mqt-20261215/metrics.json) · [运行记录](results/rlions-mqt-20261215/run.json) · [量子体积电路](RLIONS_QV_COMPARISON.md)

## 原文对照

[Schier 等](https://doi.org/10.1103/b7ck-8wh4)的[预印本第 9 页](https://arxiv.org/pdf/2605.22463v1#page=9)给出图 3 和均值，第 10 页为表 I，第 17–24 页为补充表 I。各族等权，先逐题除以同题基线，再求平均。差值按本次减论文，百分数的差值单位为百分点。

| 项目 | 原文 | 本次 | 差值 |
| --- | ---: | ---: | ---: |
| 表 I 相对启发式节省步数 | 19.8% | 19.754023% | −0.045977 |
| 图 3 相对 SAT 多用步数 | 2.6% | 2.566877% | −0.033123 |
| 图 3 相对启发式节省步数 | 14.0% | 13.942203% | −0.057797 |
| 图 3 编译时间，RLIonS | 1.1 s | 1.067896 s | −0.032104 s |
| 图 3 编译时间，SAT | 12 h | 11.954091 h | −0.045909 h |
| 图 3 编译时间，启发式 | < 0.1 s | 0.017119 s | 低于上限 0.082881 s |

从图 3 原 PDF 的颜色、坐标变换和网格独立读取 29 题 × 3 种方法的两组散点。87 个步数点最大偏差为 0.00294 步，87 个时间点最大偏差为 0.000175 个十进对数单位以内。将图上步数取最近整数再求平均也得到 13.942203%。相对图注的偏差超过预定容差 0.007797 个百分点。正文说各电路均优于启发式，逐题对照发现 26 题更短，bv_10、grover_3、qwalk_3 分别以 18、12、24 步打平。

## 怎样从公开数据恢复动作

从[作者的制表程序](https://github.com/m-schier/rlions/blob/61cc190395ff237ec31de9d72a8d596ee711270a/eval_table_mqt.py)追到 Data/mqt 的 CSV，再从[数据加载函数](https://github.com/m-schier/rlions/blob/61cc190395ff237ec31de9d72a8d596ee711270a/rlions/StandardDatasets.py)确认 RLIonS 使用 heuristic 的初态。程序参考同版 TestSets、Env、QVLSXChip 的规则独立实现。对于连续作用于同一对离子、两者中间均未参与其他门的双比特操作，只保留第一次。每步按动作从一个寄存器栈顶搬一枚离子到另一处。当计算区两枚离子的下一个门相同，执行这一门。以所有门首次执行完成的时刻计步。

422 个输入共移动 123,302 次，完成 39,007 个门，无非法移动、提前结束或多余尾步。作者归档的总时长仅用于事后核对。筛掉 20 个两离子例子后有 402 条。主表先按原题名分族取最大，补表再用实际离子数修正题名，重名按 SAT 最小步数优先，得到 393 行。补表 242 处 SAT 空值也逐一相同。启发式与 SAT 使用归档步数，三种编译时间均来自作者记录。

**文件存在不代表有 SAT 解。** 最初按文件数认定 223 个解，读动作字段才发现 45 个只存整数。作者程序对这些记录取长度时会进入缺值分支。现按其规则只用 178 条有动作列表的记录。首次合并时还发现补表漏筛两离子输入，已修正并增加测试。PDF 图例也使用与数据点相同的颜色，已按变换原点剔除，并按上下图边界区分数据。

可用 SAT 序列中有两题与 RLIonS 的初态不同，bmw_quark_copula_6 为 49 对 50 步，half_adder_7 为 85 对 97 步。原图保留这两题。固定其余 27 题，RLIonS 相对 SAT 多用 2.158555%。这个子集只说明比较对选样敏感，不能把均值变化完全归因于初态。

## 复跑

在本目录用 Python 3.11 运行，默认只用标准库和[随库输入](references/rlions-mqt.json.gz)。加 `--traces` 可导出每步的寄存器和完成的门。

```sh
python3 scripts/rlions_mqt.py --output replay/rlions-mqt/metrics.json
python3 -m unittest discover -s tests -p test_rlions_mqt.py
```

[仿真](scripts/rlions_mqt.py) · [测试](tests/test_rlions_mqt.py) · [构建输入](scripts/rlions_mqt_inputs.py)。从原始材料重建时，用 Poppler 26.06.0 的 pdftotext 和 pdftocairo，传入 v1 PDF 和下方固定版本的作者仓库。

```sh
python3 scripts/rlions_mqt_inputs.py --checkout /path/to/rlions --pdf 2605.22463v1.pdf --output rebuilt-mqt.json.gz
```

[原始数据](https://github.com/m-schier/rlions/tree/61cc190395ff237ec31de9d72a8d596ee711270a/Data/mqt) © 2026 Maximilian Schier、Lea Richtmann、Christian Staufenbiel、Tobias Schmale、Daniel Borcherding、Michèle Heurs、Bodo Rosenhahn，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 提取、合并初态、电路、动作、基线和耗时，另外加入原图表读数。作者代码为 AGPL，未随本报告分发。未重训 100 亿环境步的 PPO、生成新策略或重新运行两种基线。程序正常完成与所有指标达标分开记录。
