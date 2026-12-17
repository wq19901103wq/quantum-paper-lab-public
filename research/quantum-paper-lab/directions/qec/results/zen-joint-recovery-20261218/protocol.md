# 图 9a、9b 恢复表与图 8e 门序联合仿真协议

运行前固定。对象为 Zen 等《Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning》PRX 15, 041012 (2025), arXiv:2402.17761，正式版图 8e、9a、9b。原文只报告印刷电路的条件逻辑错误率曲线；没有逐点数字表、任意恢复表搜索或门序类枚举。图读数沿用 `references/zen-fig9.json` 与 `ZEN_SURFACE17_COMPARISON.md`。

## 来源与复用范围

- 按知识索引稳定 ID `zen-surface17-comparison`、`zen-orders-comparison`、`zen-recovery-space-comparison` 查阅原文、作者实现检索记录、图读数和既有重算；作者仓库固定版本为 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`。已有检索没有找到作者图 9 的逐项查表规则。无联网或外部服务。
- 沿用 `scripts/zen_orders.py` 的图 8e 144 个理想等价门序类与逐阶故障计数实现；沿用 `scripts/zen_recovery_space.py`、`scripts/zen_surface17_lookup.py` 的全 65,536 张四位综合征表枚举、联合质量、接受率与容差实现。原始电路和基线逐点数值取自 `references/zen-fig9.json` 与 `results/zen-grid-20261215/comparison.csv`。
- 联合计算重新对各门序类构造故障传播和 `P(接受, 综合征=s, 残余逻辑位=b)`；不得把最低重量表或旧门序的曲线视为换表后的结果。

## 模型、指标与规则

- 物理模型沿正式版式 (1)：每个 H/CX 后以总概率 p 等概率施加 3/15 种非恒等 Pauli；末测理想。图 8e flag 线路仅在四个 flag 位全零时接受；图 9a 稳定子测量线路全部接受。以表 III 的四个 Z 生成元形成综合征，并追踪逻辑 Z 奇偶。
- 主指标是接受样本中的条件逻辑错误率 Q(p)。图示 20 点各按 `paper ∈ [Q/10^0.06 − 4σ, Q×10^0.06 + 4σ]` 判断，`σ=√(Q(1−Q)/(10^7 A))`，A 为接受率。低噪声斜率用 p=10⁻⁶、10⁻⁵，容差 2±0.05；倍率为 p=10⁻⁶ 时图 9a 稳定子基线 Q 除以 flag Q，要求 [4.5,5.5]。来源及图上二次系数比 15.1/2.98 见正式版图 9b 与 `ZEN_SURFACE17_COMPARISON.md`。
- 先从图 9a 的 20 点全通过及低噪声斜率必要条件筛选全部 65,536 张固定二元恢复表；随后对每张候选表及全部 144 个门序类逐综合征精确计算 20 点、两探针，并检查两电路斜率和倍率及联合全部判据。每一对 (类,表) 使用跨 p 不变的一张表。对所有表及类确定性穷举，不训练、不抽样、不按结果挑选。
- 另报告印刷门序与原最低重量恢复表 `0x115e` 的原判定，作为锚点；候选联合结果不替代它。论文容差不随结果调整。误差比较相对既有精确存档限 2×10⁻¹²。

## 范围与限制

这是固定电路、固定噪声模型下的联合解释性搜索，不是作者训练过程或整篇论文复现。144 类是按各线门先后分组后的理想等价类；结果不能说明作者训练选中了哪一类。若联合筛选没有通过项，保留精确搜索结论及原印刷判定，不宣称复现达标。

复跑（在 `research/quantum-paper-lab/directions/qec/`）：

```sh
python3 -B scripts/zen_joint_recovery.py --output results/zen-joint-recovery-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_joint_recovery.py
```
