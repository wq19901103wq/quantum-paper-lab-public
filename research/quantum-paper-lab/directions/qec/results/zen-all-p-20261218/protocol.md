# 图 9b 稳定子基线连续区间拟合上界协议

## 来源与复跑范围

原文：Zen 等，*Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning*, PRX 15, 041012 (2025)，正式版第 13–14 页图 8(e)、9(a,b)、式 (1) 与表 III。版本和图点标定记录在 `references/zen-fig9.json`。原图拟合分别为 flag `2.98p²`、稳定子测量 `15.1p²`；按图中末位确定的舍入窗分别为 `[2.975,2.985)` 与本任务指定的 `[15.05,15.15)`。

沿用本地既有离线检索与固定作者仓库版本 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`。此前已检索作者代码，没有作者拟合权重或图 9 可机器读取的逐点数据。输入为 `results/zen-curve-classes-20261218/metrics.json`、`results/zen-joint-recovery-20261218/metrics.json`，电路与稳定子定义来自 `references/zen-fig9.json`、`references/zen-table1.json`。该脚本调用 `scripts/zen_coefficients.py` 重建归档的 73 个有理曲线类，并沿用 `scripts/zen_curve_classes.py` 的代表曲线生成及整系数故障路径传播。数据路径均相对 QEC 目录，脚本可接受任意输出路径。

## 条件、指标与选取规则

模型为每个 H/CX 后独立施加总概率 p 的均匀非恒等 Pauli 错误；末测理想。稳定子测量线路全部接受，逻辑错误率为 `Q_msmt(p)=F(p)/A(p)`，分母 `A(p)` 为接受路径概率。稳定子基线取图 9a；图 8e 印刷 flag 电路取原文对照；作者文件 `9_0.stim`、`9_5.stim` 是既有单独来源，不与 73 类候选混同。候选为既有筛选出的 384 组合所形成的 73 个精确曲线对类别。

主指标是图 9b 的条件逻辑错误率二次拟合系数。原图最大噪声率 `10^-0.5`，故连续域为 `p∈[0,10^-0.5]`。检验是否有任何 p 的 `Q_msmt(p)/p²` 达到论文 15.1 的舍入窗；以窗下沿 15.05 作较宽松门槛。p=0 采用解析极限。预算为一次离线确定性多项式运算，不含训练；结果不挑选有利噪声点。

## 证明和界

对每条整数故障路径曲线构造 `F(p)/p² − 15.05 A(p)`。在接受率为正的区间，将其转为精确有理数 Bernstein 系数；如整段系数未给出严格负界，则用精确二分细分，直到每个叶区间的系数全为负。因为 Bernstein 基函数在区间内非负，这给出整个区间的上界，而非网格推断。报告保留每类各叶区间的最大 Bernstein 系数作为可审阅界；严格有理系数由 JSON 字符串给出。零故障路径质量为正，其余路径非负，故全段 A(p)>0。检查到非负点时输出反例，细分未决时停止。

## 误差与局限

多项式与细分计算使用 Python 标准库 `Fraction`，没有舍入误差。原文读图与舍入窗仍是原文标注精度；本证明只适用于既有 73 个候选类和已归档稳定子电路，不代表作者采用了这些权重，也不替代论文训练复现。印刷基线使用归档恢复表 0x115e 单列。未推广到其他恢复表或作者未公布的拟合规则。既有 20 点值、曲线来源和 384 组合选取规则没有更改。

复跑命令（QEC 目录）：

```sh
python3 -B scripts/zen_all_p.py --output results/zen-all-p-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_all_p.py
```
