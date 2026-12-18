# Colmenarez 两种布局逻辑错误率差异（事前协议）

## 来源与目标

论文为 Colmenarez、Zen、Olle、Marquardt 与 Müller，*Unitary fault-tolerant encoding of Pauli states in surface codes*，npj Quantum Information 12, 159 (2026)，[正式版 DOI](https://doi.org/10.1038/s41534-026-01362-4)。目标是逻辑加态的预印本图 5 与正式版补充材料 S4。预印本及图文件入口：[arXiv:2601.05113](https://arxiv.org/abs/2601.05113)、[源包](https://arxiv.org/src/2601.05113)；正式版 S4 位于补充材料第 4 页。项目已保存正式版 PDF 的 SHA-256 `ec39199d784f56c8abb2fd7908bd3f943097e815aca257e2cabc583caed286d7`，图 5 源图 SHA-256 `d55e06e788191793ee97d11ebdb72f118fb2859dc3c1e71cc495c692e193454f`，版本和读图过程见 [主报告](../../COLMENAREZ_COMPARISON.md) 与 [镜像版本对照](../../COLMENAREZ_MIRROR_COMPARISON.md)。

本次只比较同一方案、码距、物理错误率和 index 下的旋转/非旋转逻辑错误率差。指标为逻辑错误概率，局部差定义成“旋转率减非旋转率”；分别保留预印本和正式版原图值。排序仅表示哪种布局读数较低，不作统计显著性主张。

## 模型、基线与预算

物理模型和线路沿用作者 Zenodo v1（[记录](https://doi.org/10.5281/zenodo.18014961)）：表面码编码电路，CX 后双比特退极化，Pauli 态制备翻转，末端理想读出并按原定义解码逻辑错误。ME 是测量编码基线，UE、UEA 是幺正编码方案。作者源码及其用途、论文模型和数据来源见 [第三方实现记录](../../THIRD_PARTY.md#表面码编码电路) 与 [图 5 报告](../../COLMENAREZ_COMPARISON.md)。无需新增仿真；仅读取 `COLMENAREZ_EXACT` 已固定的两批计数。每批通常为 5,000,000 次，高物理错误率条件每批为 1,000,000 次；合计分母按源 CSV 原值使用，分别为 10,000,000 或 2,000,000 次。

## 原图数值、容差与选择规则

原图值分别来自 `results/colmenarez-mirror-20261215/s4.csv` 的 `preprint`、`journal` 列；本地结果只取 `results/colmenarez-exact-20261217/comparison.csv` 的 `local_grid_errors/local_grid_shots`。旧逐点允许差按原规则重算：`3*sqrt(h*h + q*(1-q)/N) + 0.002*q`，其中 `h` 是逐点原图半误差棒（`results/colmenarez-plus-20261215/comparison.csv`），`q` 是相应版本的读图值，`N` 是固定双批分母。布局差的保守允许差为旋转和非旋转两项旧逐点允许差之和，再加两项读图校准余量 `0.002*q`。只有原图排序与本地排序相反，且“本地布局差减原图布局差”的绝对值超过该合计允许差，才记为在读图校准不确定性后仍确认的反转。该相加是保守界，不将图值误差当作独立正态数据。

先按 `(scheme, d, index)` 配对，再核对两布局物理错误率相同。没有非旋转对应记录的条件记缺数，不插值、不补值、不更改分母。预先固定的两批完整网格是唯一本地样本；不读取由旧残差触发的选择性追样，不把两份论文版本拼成一份或当成独立数据。原文结果选取规则沿用原图曲线；本任务没有训练、搜索、最优种子筛选或新增结果。

## 原容差复核

原逐点允许差已经包含一次读图余量。另按旧 S4 的 original_limit 逐项核对预印本和期刊的共用原容差之和，列 original_gap_allowance 和 outside_original。上面的额外余量只用于敏感性分析。

## 复跑

从 `research/quantum-paper-lab/directions/qec/` 执行。只依赖 Python 3 标准库；结果目录可写到临时目录：

```sh
python3 -B scripts/colmenarez_layout.py --output replay/colmenarez-layout/metrics.json
python3 -B -m unittest discover -s tests -p test_colmenarez_layout.py
```

脚本同步写同目录 `comparison.csv`（UTF-8、LF）。不需要联网、第三方 Python 包或作者源码包。
