# GraphQEC 表 1 的误差棒反算协议

## 目标与范围

只分析 [Hu 等，arXiv:2502.19971v2，表 1](https://arxiv.org/pdf/2502.19971v2#page=15) 中 19 个仿真格点的标准误差棒。原始计数、码参数、逻辑位数、轮数、印数及发布 CSV 标准误列均取自 [`references/graphqec-table1.csv`](../../references/graphqec-table1.csv)，该表由首发包 `full_acc_results.csv` 按 p=0.005、码型及解码器筛选；先前版本/作者代码检索及复用范围见 [统计比较记录](../../GRAPHQEC_STATISTICS_COMPARISON.md) 与 [总比较记录](../../GRAPHQEC_COMPARISON.md)。作者首发版本使用 ETHBBCode 电路级 Pauli 噪声；解码基线为 BP 最多 3000 次迭代加 OSD-CS 阶数 10，表中神经解码结果沿用作者发布结果。本任务不训练、不重新采样，不改变原表筛选规则，也不声称完成整篇论文。

论文主指标是每逻辑位每轮错误率。令 `q=L/(N*k)`，`r=rmax+1`，沿作者 S11 反变换 `f(q)=[1−(1−2q)^(1/r)]/2`。误差棒按一阶 delta 法从独立样本标准误传播：比较 N−1 样本方差、N 分母总体方差以及把 N*k 个逻辑位视为独立伯努利试验的近似；同时计算不经 S11 的原始 q 标准误。原表 `csv_std` 单列保留，不预设其等于任何一个重算口径。判读采用已有“整次样本”规则：将一次 shot 作为独立样本，以每次错误逻辑位数 X 的方差估计 q 的标准误；仅在样本分布可确定时给整次误差棒，不用结果调整误差容差。对 B、L 只能确定 X∈[0,k] 且有 B 个非零 shot 的格点，给出可行方差界，不把界限误称置信区间。

四个 k=12 的 BB72/BB144 项（GraphQEC 与 BPOSD）另将首发发布计数的错块数 B、错位数 L 与按整次估计作比较，判断 `csv_std` 和论文印数是否可能由整次估计产生。归档本地直方图只作独立交叉核查：BB72 GraphQEC/BPOSD 取既有固定样本运行，BB144 GraphQEC 取 2026-12-18 完整 400,000 次运行，BB144 BPOSD 取既有固定样本运行。它们不是首发样本，不代替首发的可行界限。

## 容差、基线与预算

印刷值容差沿用 CSV 的 `tolerance`（末位半单位）；标准误是否可能由整次估计产生按数值是否落入可行范围陈述，不另设达标阈值。没有重新训练或抽样预算；原作者的电路、解码器、固定表格预算与结果选取规则原样作为数据背景。原论文数值、首发计数、CSV 标准误、独立位近似、按整次样本估计分别报告，彼此不替代。所有计算使用 Python 3 标准库。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 运行：

```sh
python3 -B scripts/graphqec_table_errors.py --output results/graphqec-table-errors-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_graphqec_table_errors.py
```
