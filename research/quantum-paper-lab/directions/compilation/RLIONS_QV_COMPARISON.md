# 从 6 到 50 比特，离子搬运能省多少步

**在作者给出的编译动作下，RLIonS 相对启发式的步数降幅从 16.1973% 增至 36.2861%。** 从初态模拟 X 型和两种 Q 型芯片上的离子移动，图 4–6 的 84 个均值均在预定读图容差内，表 III 五个最大可解规模与原文相同。

[仿真条件](results/rlions-qv-20261215/protocol.md) · [逐点差值](results/rlions-qv-20261215/comparison.csv) · [逐档解题数和预算](results/rlions-qv-20261215/metrics.json) · [运行记录](results/rlions-qv-20261215/run.json) · [MQT 表 I 和图 3](RLIONS_MQT_COMPARISON.md)

![三个面板中，原图圆点和仿真实线重合。第一幅随比特数增大，相对启发式的耗时降至约 64%。第二幅 Q 型芯片扩大暂存容量后靠近 X 型。第三幅正弦编码比线性编码增长慢。](results/rlions-qv-20261215/curves.png)

## 对照论文图 4–6

[Schier 等，第 10–12 页](https://arxiv.org/pdf/2605.22463v1#page=10)。按图 4 的启发式分组平均值归一化，不能先对每题分别除再平均。图 5、6 用同档平均双比特门数归一化。每档均为同一批 100 题。原图均值从 PDF 矢量折线与刻度读出，未重建阴影所示的 95% 区间。

| 指标 | 论文 | 仿真 | 仿真减论文 |
| --- | ---: | ---: | ---: |
| 图 4，6 比特降幅 | 16.2% | 16.197303% | −0.002697 个百分点 |
| 图 4，50 比特降幅 | 36.3% | 36.286066% | −0.013934 个百分点 |
| 图 5，50 比特 X 型，每门步数 | 8.26129 | 8.26133 | +0.00004 |
| 图 5，50 比特 Q 型，每门步数 | 10.71486 | 10.71492 | +0.00006 |
| 图 5，50 比特 Q 型、暂存 3 枚，每门步数 | 8.68211 | 8.68236 | +0.00025 |
| 图 6，50 比特线性编码，每门步数 | 9.80190 | 9.80206 | +0.00016 |

图 4 的 24 个点包括归一为 1 的 12 个基线点，最大误差为 0.00115 个百分点。图 5 的 36 点和图 6 的 24 点最大误差分别为每门 0.000248 和 0.000168 步以内。

## 表 III 的成功条件

每一档必须解出全部 100 题。30 比特时，设两种折扣相同的方案只解出 2 题，去掉奖励塑形的方案解出 22 题。保留失败记录后，二者都止于 26 比特。

| 方法 | 论文最大比特数 | 本次 | 差值 |
| --- | ---: | ---: | ---: |
| 原方案 | 50 | 50 | 0 |
| 线性数值编码 | 50 | 50 | 0 |
| 两种折扣相同 | 26 | 26 | 0 |
| 无奖励塑形 | 26 | 26 | 0 |
| 朴素表示 | 0 | 0 | 0 |

[作者计算图表的脚本](https://github.com/m-schier/rlions/blob/61cc190395ff237ec31de9d72a8d596ee711270a/eval_plot_qv.py)按方法过滤失败项。读取过滤前的完整 CSV，与 heuristic 目录下的初态和电路逐题配对，保留全部 1,200 题 × 7 种配置。X 型用两条独立存储栈。Q 型的两个出入口共用 50 个槽，空槽转过交叉口耗时四分之一步。按 EnvQ、Drum 及 TestSets 的规则实现，所有 6,024 条已解序列均在最后一步完成任务，执行了 20,255,855 次动作、2,453,758 个门，完成时间与归档完全相同。2,376 条未解记录没有可执行序列。

**预算仍有差异。** 正文以启发式耗时和 1 秒中的较大值为预算。[作者程序](https://github.com/m-schier/rlions/blob/61cc190395ff237ec31de9d72a8d596ee711270a/rlions_compile.py)按规模设置固定预算，搜索循环在一批计算后才检查时间。50 比特时，按正文从归档基线推得平均预算 65.75 秒，程序设置 78 秒，归档 X 型主方法平均耗时 160.12 秒。这三个量含义不同。当前结果仅证明给定轨迹的搬运效果，未验证相同时间预算下的搜索性能。未拿到原训练权重，[v1.0 发行页](https://github.com/m-schier/rlions/releases/tag/v1.0)仅列源码包。未按表 IV 重训 100 万次 PPO 更新 × 250 个环境 × 40 步。[表 II 的短时间预算偏差](RLIONS_SHORT_COMPARISON.md)仍在。

## 复跑与数据

在本目录用 Python 3.11 和[压缩输入](references/rlions-qv.jsonl.gz)运行，两条命令仅需标准库。可选制图使用 Matplotlib 3.11.2。

```sh
python3 scripts/rlions_qv.py --output replay/rlions-qv/metrics.json
python3 -m unittest discover -s tests -p test_rlions_qv.py
python3 scripts/rlions_qv_plot.py replay/rlions-qv
```

[仿真代码](scripts/rlions_qv.py) · [共用 X 型仿真](scripts/rlions_mqt.py) · [测试](tests/test_rlions_qv.py) · [绘图](scripts/rlions_qv_plot.py) · [提取动作和读图](scripts/rlions_qv_inputs.py)。从固定提交和 v1 PDF 重建输入另需 Poppler 26.06.0。

```sh
python3 scripts/rlions_qv_inputs.py --checkout /path/to/rlions --pdf 2605.22463v1.pdf --output rebuilt-qv.jsonl.gz
```

[作者数据](https://github.com/m-schier/rlions/tree/61cc190395ff237ec31de9d72a8d596ee711270a/Data/qv) © 2026 Maximilian Schier、Lea Richtmann、Christian Staufenbiel、Tobias Schmale、Daniel Borcherding、Michèle Heurs、Bodo Rosenhahn，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 合并同题初态、电路和基线，动作以单个十六进制数字保存，另附图表读数。作者 AGPL 源码未打包。
