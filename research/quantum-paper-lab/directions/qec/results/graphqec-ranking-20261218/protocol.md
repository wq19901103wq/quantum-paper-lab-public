# GraphQEC 颜色码基线排序与配对检验协议

## 来源和冻结范围

目标是 Hu 等论文 [arXiv:2502.19971v2 表 1](https://arxiv.org/pdf/2502.19971v2#page=15) 的颜色码仿真行，码距 d=3,5,7,9,11，物理错误率 p=0.005。稳定书目 ID 为 `arxiv:2502.19971`，索引关系 `graphqec-comparison`；项目协作入口为 `docs/AGENT_GUIDE.md` 和 `catalog/knowledge.json`。表格原始抽取位于 `references/graphqec-table1.csv`，行号沿该 CSV 的 `line` 字段。

模型沿原文颜色码电路级 Pauli 噪声与作者 GraphQEC/基线定义；本工作只重算表 1 的 S11 主指标和两种经典基线排序，不重训、不重新采样、不运行 BB。论文印数按其 S11 的每逻辑位每周期错误率读表；首发错误计数取 `references/graphqec-table1.csv` 对应行；本地固定计数沿既有 `results/graphqec-table-joint-20261218/metrics.json`，来源细节见 `GRAPHQEC_TABLE_JOINT_COMPARISON.md`、`GRAPHQEC_COLOR_COMPARISON.md` 和相关结果运行记录。作者代码复用范围、版本与方法差异沿 `GRAPHQEC_COMPARISON.md` 与上述报告：固定检查点/既有译码计数，不等同作者训练过程或原动态停机程序。

## 指标、计数与选取规则

颜色码 k=1，r=d。每行用错误数 E、shots N 计算

`q=E/N`, `S11=[1-(1-2q)^(1/d)]/2`。

按原表 p=0.005 与五个指定码距选两条经典基线，不按本地成绩挑选。每行分别保留印刷值、首发计数重算值、本地计数值以及本地减首发的差。原表末位容差逐行读取 CSV 的 `tolerance`；首发计数值和印数差并列，避免把舍入差当作抽样差。

## 排序推断

每个码距比较 BP-OSD 与 Concat-Matching 的边际错误数。输入没有两方法逐 shot 的联合判决记录，不能断言样本已配对。若分母相同，考察所有符合两个边际的交集，利用单调性计算双侧精确 McNemar 概率的两个端点，报告最小至最大值；这是配对未知时的可行范围，不是选定一个配对。并列报告条件于总错误数的双侧精确超几何检验（两尾较小值乘二）。如分母不相同，McNemar 与该固定同分母条件法标记不可用，保留各自率及差值单列。

对五个码距的排名检验报告 Bonferroni 调整范围（原 p 范围乘 5 并截于 1），用来说明多重比较下仍能否保证 p<0.05。未知交集的 p 上界低于 0.05 才称对所有可行配对稳健；下界超过 0.05 才称对所有可行配对均不显著；跨 0.05 则结论取决于未观测的逐次联合结果。仅仅点估计次序反转不代表统计显著。

## 容差与限制

表 1 半末位以 CSV `tolerance` 明示值逐项对照，不把统计显著性当作印数舍入容差。该分析的排序结论限于这五组固定 p=0.005 计数。未取得逐 shot 共同噪声样本或联合错数，配对检验只能给边际约束下的范围。没有新仿真、重训或 BB 运算。依赖仅 Python 3 标准库。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 下运行：

```sh
python3 -B scripts/graphqec_ranking.py --output replay/graphqec-ranking/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_ranking.py
```

脚本自动在 JSON 同目录生成 LF 行尾的 `comparison.csv`；只读取原表 CSV 与既有 TABLE_JOINT 指标，不修改任何内置函数。JSON/CSV 可由 `results/graphqec-ranking-20261218/` 下的主工作区复跑命令生成。
