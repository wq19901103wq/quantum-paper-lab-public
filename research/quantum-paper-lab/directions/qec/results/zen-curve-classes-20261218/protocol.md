# 图 9a、9b 全噪声区间曲线恒等性协议

## 研究对象与来源

对象为 Zen 等，*Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning*, PRX 15, 041012 (2025), arXiv:2402.17761 正式版第 13–14 页图 8(e)、9(a,b)、式 (1) 与表 III。出处及正式 PDF 指纹记录在 `references/zen-fig9.json`。知识索引稳定 ID 为 `zen-joint-recovery-comparison`、`zen-surface17-comparison`、`zen-orders-comparison`、`zen-recovery-space-comparison`。作者代码检查沿用固定提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`；既有检索记录未发现作者图 9 恢复查表规则。

原文模型按式 (1)：每个 H/CX 后以总概率 p 等概率施加 3/15 种非恒等 Pauli，末测理想；flag 电路四个 flag 位全零才接受，稳定子测量电路全接受。主指标为接受条件下逻辑错误率，恢复表为固定的 16 位综合征到逻辑位映射。原文基线是图 9a 稳定子测量电路，原印刷 flag 门序来自图 8(e)；本地固定参照用原最低重量表 `0x115e`。384 个联合通过组合（各自固定一表和一门序类）来自既有 `ZEN_JOINT_RECOVERY_COMPARISON.md` 结果档案。本次只分析这 384 对，不重枚举 65,536 张表或全体门序类。

## 事先固定的对照规则

- 原图 20 个点来自 `references/zen-fig9.json` 图像标定和 `ZEN_SURFACE17_COMPARISON.md`；逐点原容差为 `paper ∈ [Q/10^0.06 − 4σ, Q×10^0.06 + 4σ]`，`σ=√(Q(1−Q)/(10^7 A))`。容差不按本结果修改。
- 低噪声斜率按 p=10⁻⁶、10⁻⁵ 两点的对数斜率，接受范围 2±0.05；p=10⁻⁶ 的稳定子测量/flag 错误率倍率范围为 [4.5,5.5]。原图拟合系数为 flag `2.98p²`、稳定子测量 `15.1p²`，比值 5.067114。
- 恒等性不使用浮点曲线值或舍入聚类。对每条电路和固定恢复表，将各阶接受、接受且逻辑错误路径计数展开为整数 p 多项式。两条条件错误率 `F₁/A₁`、`F₂/A₂` 完全相同，当且仅当整数多项式 `F₁A₂−F₂A₁` 所有系数为零。接受率另以接受概率多项式系数逐项相等判断。
- 图 9a 稳定子测量为共同基线；联合组合按既有报告的原 20 点、斜率和倍率选取标准登记。没有额外训练预算：这是确定性的有限电路噪声求和，没有采样或训练；不把它说成作者训练/策略选择的复现。

## 解释边界

全区间的系数恒等判据比 20 点吻合严格且可判定。整数路径计数的共同常数归一化在条件比值中抵消。接受率比较仍按实际概率系数（同一电路族门数及故障标签数固定）进行。曲线类别只描述归档候选集合；不推断作者采用了哪张表，也不替代原印刷组合对照，更不构成整篇论文达标声明。

## 复跑

在 `research/quantum-paper-lab/directions/qec/`：

```sh
python3 -B scripts/zen_curve_classes.py --output results/zen-curve-classes-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_curve_classes.py
```
