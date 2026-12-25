# 图 5c 先导训练延长至 2000 轮的对照约定

2026-12-25。看过 [Sivak 等正式图 5](https://www.nature.com/articles/s41586-026-10759-2/figures/5)、[预印本 v4 图 5](https://arxiv.org/pdf/2511.08493v4#page=6)、[补充 VI B 式 (8)](https://arxiv.org/pdf/2511.08493v4#page=21) 和[先前速度排序分析](SIVAK_SPEED_ORDER_COMPARISON.md)。本文档先于延长训练编写。

## 目的与假设

500 轮先导训练在 P=1、10 上的汇合学习速度比论文红线低约 30%（P=30 低 1.3%）。一个待检假设是训练不足：论文训练轮数未公开，若 500 轮未进入近优线性区，延长训练应使拟合斜率向红线移动。检验方法：把九组先导训练（P∈{1,10,30} × d∈{3,5,7}）从 500 轮断点延长至 2000 轮，按既有窗口约定（有效点失败数 ≥25；倒数坐标 0<x<1；式 (8) 坐标 0<x≤0.5；过原点拟合）在轮数截断 T∈{100,…,2000} 上汇总三距斜率，观察斜率随 T 的趋势。

## 延长方法

- 新目录 results/sivak-extend-20261225/，归档的 500 轮结果不动。P=1、10 从 results/sivak-sensitivity-20261219/pilot/ 取检查点，P=30 从 results/rl-qec-threshold-20261214/pilot/ 取（符号链接 P30_d{d} 供 PilotMemory 读原参照，不入分析）。
- 复制 state.npz（含 params/m/v/epoch，base 在 params 内随检查点恢复）、training.csv、evaluation.csv、reference.csv；P=30 另复制 rates_*.npy（PilotMemory 缓存校验用）。不复制 completed.csv，train() 从 epoch=500 续训到 2000。
- 环境类与两批先导一致：P=1、10 用 sivak_arity_transfer.Pilot（门类型 DEM 标记横轴）；P=30 用 sivak_threshold.PilotMemory。候选键、采样键、底噪、灵敏度、Adam/熵参数全部沿用，不改任何超参数。
- 评估：每 10 轮均值策略 Sparse Blossom 解码。P=1、10 的第 500 轮行以非末轮样本量 SAMPLES[d] 重测（原行为末轮 2²⁰；Pilot 类按 sim.EPOCHS 判定末轮）；P=30 的第 500 轮行由缓存返回原行。最终 evaluation.csv 为 0..2000 无重复。

## 分析口径

本扫描用**固定轮数截断窗 + 中心差分**（有效点失败数 ≥25，倒数坐标 0<x<1，式 (8) 0<x≤0.5，过原点拟合，三距合并等权）。旧速度排序分析（SIVAK_SPEED_ORDER_COMPARISON 的 5.63/2.13/1.34）按论文散点长度截取轨迹并用二阶端点差分，取点规则不同，数值不直接可比；两口径并报告。

## 结果选取规则

不挑轮次、不挑最好点；拟合窗与有效点规则沿用敏感性协议；截断扫描中每个 (P, T) 以三距合并点等权过原点拟合，至少 5 点。任何其他窗口或坐标仅作诊断，不修改上述标准。
