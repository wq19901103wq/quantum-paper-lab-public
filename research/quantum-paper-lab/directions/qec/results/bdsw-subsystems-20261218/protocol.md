# BDSW 式（91）、（92）码字的子系统可分辨性

## 来源与复用范围

目标为 Bennett、DiVincenzo、Smolin、Wootters，arXiv:quant-ph/9604024v2。沿 `catalog/knowledge.json` 中稳定 ID `bdsw-five-comparison`、`bdsw-logical-comparison`、`bdsw-coherent-comparison` 和 `bdsw-recovery-comparison`，复用方向内既有的原文版本定位、检索及转录；式（91）、（92）位于原文第 67 页，图 18 在第 58 页。具体输入为 `scripts/bdsw_recovery.py`、`scripts/bdsw_five.py`、`scripts/bdsw_codewords.py`。印刷列使用 `paper_vectors()` 的原顺序，图 18 编码列使用 `circuit_vectors()` 的原顺序；不交换列。既有表格仅提供图 18 门序及原文转录，不参与偏迹数值。

## 原方法、模型与比较判据

原文式（89）、（90）给出任意单错纠正的 Knill–Laflamme 条件：对错误算子集合，两个逻辑态的错误内积矩阵相同，且逻辑交叉内积为零。本文在该条件之外直接对编码态的每个物理位子集取约化密度矩阵：比较 `Tr_rest |v0><v0|` 与 `Tr_rest |v1><v1|`，并计算 `Tr_rest |v0><v1|`。每个 1 至 5 位子集都计算，最大绝对矩阵元超过 `1e-12` 即记为可分辨。此检验覆盖任意逻辑输入所需的子系统保密条件；它不是解码器模拟，也不重新统计 Pauli 错误重量。

两种码字均为五个二能级物理位上的纯态，逻辑列先后不作重标。方法没有训练、基线搜索或随机选样；所有子集全枚举，结果选取规则固定为最小子集大小及字典序第一个见证。原文没有报告本项逐子集数值，因此论文目标不是一组数值拟合；容差仅控制浮点零判定。

## 运行

从 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/bdsw_subsystems.py --output results/bdsw-subsystems-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_bdsw_subsystems.py
```

第一条同时写出同目录 `comparison.csv`，UTF-8、LF。仅依赖 Python 标准库及本方向已有标准库模块。
