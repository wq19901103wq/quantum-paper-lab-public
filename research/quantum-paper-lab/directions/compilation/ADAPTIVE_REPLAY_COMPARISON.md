# 自适应编译归档离线重算与策略选择仿真对照

日期：2026-12-15。原文：[Reinforcement learning for adaptive composition of quantum circuit optimisation passes](https://doi.org/10.1088/2632-2153/aeb2a2)（Daniel Mills 等）。本文件只针对 `results/adaptive-20261028-r2/` 的本地参考实现归档做离线重算与决策仿真，不重跑 pytket/PPO，也不替代原文 GINE/PPO 训练；`paper_reproduced=false` 维持不变。

## 1. 条件与输入

- 输入（只读，均已在库内）：
  - `results/adaptive-20261028-r2/metrics.json`：31.3 MB，715 条记录（11 种方法 × validation 16 / test 32 / ood 16 / edge 1）。
  - `results/adaptive-20261028-r2/circuits.json`：129 条输入电路（含 train 64）。
- 计算：Python 3.11 标准库脚本 `scripts/adaptive_replay.py`，只用一次 `json.load` 载入 metrics.json；无机器路径、无时间戳、不写临时未入库输入。
- 仿真口径：每电路去门比例 = `(gates_before − gates_after) / gates_before`，零分母（edge-zero）计为 `null`，不进均值/中位数。均值/中位数逐电路等权。
- 复跑命令（在 `directions/compilation/` 下）：

```sh
python3 scripts/adaptive_replay.py --output results/adaptive-replay-20261215/metrics.json
python3 -B -m unittest discover -s tests -p 'test_adaptive_replay.py'
```

[原训练条件](ADAPTIVE_COMPILATION_COMPARISON.md)中，论文使用 402,558 个电路，最多训练 300,000 步并按验证集早停。本地每个种子用 64 个电路训练 2,048 步，本次只回放归档。

## 2. 原指标复算与归档核对（§4 表）

对 715 条记录逐电路重算去门比例后，按 `(split, method)` 重算均值/中位数，与归档 `summary` 比对：

- 44 个分组全部吻合；均值最大绝对差 **1.11e-16**，中位数最大绝对差 **0.0**。差异在浮点舍入范围内。
- 关键数值：test 下 `ppo_trained_7=0.476596/0.583333`、`default_2=0.443824/0.488636`、`beam_depth2_width2=0.505242/0.583333`；ood 下 `default_2=0.383433/0.428571`、`greedy_depth1=0.392136/0.416667`，与 ADAPTIVE_COMPILATION_COMPARISON.md §4 表一致。
- 零分母单独列为 edge（11 条），全部 `fraction_removed=null`、`gates_after=0`。

## 3. 三训练种子完整报告与论文对照

论文 §4 数值取自 ADAPTIVE_COMPILATION_COMPARISON.md §4（引原文 §4）：[预印本](https://arxiv.org/html/2601.21629v1)中，9 个策略种子的同分布去门比例均值和中位数为 **0.577/0.567**，次优默认流程 **0.418/0.500**；外推 **0.557/0.520**，默认流程 **0.415/0.500**。论文未说明按哪种 seed 聚合方式得到这些数字，因此本地按 7/19/43 分开列，另列三个种子均值的等权平均和所有样本合并后的中位数。

| 方法 | 同分布(32) 均值/中位 | 差值 vs 0.577/0.567 | 外推(16) 均值/中位 | 差值 vs 0.557/0.520 |
| --- | --- | --- | --- | --- |
| ppo_trained_7 | 0.476596 / 0.583333 | −0.100 / +0.016 | 0.380727 / 0.416667 | −0.176 / −0.103 |
| ppo_trained_19 | 0.410985 / 0.476190 | −0.166 / −0.091 | 0.372790 / 0.392857 | −0.184 / −0.127 |
| ppo_trained_43 | 0.476596 / 0.583333 | −0.100 / +0.016 | 0.380727 / 0.416667 | −0.176 / −0.103 |
| 三种子汇总 | 0.454726 / 0.583333 | −0.122 / +0.016 | 0.378081 / 0.416667 | −0.179 / −0.103 |
| default_2（本地参照） | 0.443824 / 0.488636 | vs 0.418/0.500：+0.026 / −0.011 | 0.383433 / 0.428571 | vs 0.415/0.500：−0.032 / −0.071 |

回归（增门）条数：seed 7/43 为 0，seed 19 同分布 1、外推 1，default_2 为 0。论文数值来自作者的输入分布与预算，任务与本地不同，不能作同条件胜负判断；本地三个种子的均值均低于论文策略均值。

## 4. 策略选择仿真（validation-only 单层规则）

归档中训练后策略已坍缩为单一 pass：seed 7/43 全程只选 `RebaseKAKDecomposition`（两 seed 逐电路 `gates_after` 完全一致），seed 19 全程只选 `RebasePauliSimp`。本仿真把这两个归档策略作为 KAK / GreedyPauli 两条“策略”，只允许用推理前可从输入电路得到的特征（宽度 `n_qubits`、原生双比特门数 `gates_before`=ZZPhase 数、`rz_count`、`phasedx_count`、`total_gates`），禁止 family 标签、测试/终局信息。

冻结规则：在 16 个 validation 电路上穷举单特征阈值“决策桩”，按 validation 去门比例均值取最优；并列时按固定特征顺序+阈值升序+方向（le,gt）取首个，保证确定可复跑。结果为：

```
rz_count > 10（kak_when=gt）→ 选 KAK；否则选 GreedyPauli
```

| 分组 | 固定 KAK 均值/中位 | 固定 Pauli 均值/中位 | 冻结规则 均值/中位 | oracle 上界 均值/中位 |
| --- | --- | --- | --- | --- |
| validation (16) | 0.480858 / 0.583333 | 0.375271 / 0.422619 | 0.486066 / 0.583333 | 0.497227 / 0.583333 |
| test (32) | 0.476596 / 0.583333 | 0.410985 / 0.476190 | 0.481805 / 0.583333 | 0.494081 / 0.583333 |
| ood (16) | 0.380727 / 0.416667 | 0.372790 / 0.392857 | 0.380727 / 0.416667 | 0.387671 / 0.416667 |

胜平负（冻结规则 对 固定基线，逐电路比较去门比例）：

| 分组 | vs 固定 KAK | vs 固定 GreedyPauli | oracle 命中率（规则=事后最优选择） | 择优空间 gap / 已恢复 / 恢复比例 |
| --- | --- | --- | --- | --- |
| validation | 1 胜 0 负 15 平 | 7 胜 2 负 7 平 | 13/16 = 81.3% | 0.016369 / 0.005208 / 31.8% |
| test | 2 胜 0 负 30 平 | 13 胜 6 负 13 平 | 24/32 = 75.0% | 0.017485 / 0.005208 / 29.8% |
| ood | 0 胜 0 负 16 平 | 3 胜 2 负 11 平 | 14/16 = 87.5% | 0.006944 / 0.000000 / 0.0% |

择优空间定义：`oracle_mean − 最佳固定策略均值`；已恢复 = `规则均值 − 最佳固定策略均值`；恢复比例 = 已恢复/gap。最佳固定策略在三分组都是 KAK。结论：规则只从 validation 学到了“rz_count 很低的电路交给 GreedyPauli”，测试集中有 4 条电路满足 Rz 数量 ≤10，其中 2 条优于固定 KAK。外推集最少也有 16 个 Rz 门，因此 ood 上规则退化为固定 KAK，恢复比例为 0。总体上冻结单层规则只能恢复约 30% 的 per-circuit 择优空间，且外推收益为零——说明本数据上“训练后自适应”相对固定 KAK 的增量很小。

## 5. 归档动作与终态校验（独立检查）

脚本逐条校验 715 条记录，任一项不符即报错退出：

- 去门公式：`fraction_removed == (gates_before − gates_after)/gates_before`（704 条非零分母全部通过，偏差 <1e-12）。
- 终态来源：`gates_after ==` 输出电路中 `ZZPhase` 计数；输出命令全部属于原生门集 `{Rz, PhasedX, ZZPhase}`。
- 核对归档的去相位误差，未重新计算酉矩阵，`max_unitary_error` 全库最大 **4.41e-13**，小于 1e-8 阈值。
- 动作一致性：固定类动作==[方法名]、搜索类可为空（仅当输出不变）、`DoNothing` 只出现在末位并对应 `stop_action`、零输入必须 `zero_gates` 且无动作。
- 数据划分检查覆盖 validation(seed 400000–400015)、test(600000–600031)、ood(800000–800015) seed 区间互不相交；各 split 的电路 id 集合不重叠；metrics 引用的电路都存在于 circuits.json 对应 split；规则拟合仅允许 validation 电路（`fit_rule` 对非 validation 输入直接抛错）。

## 6. 限制

- 这是基于归档输出的**离线决策仿真**：两条“策略”来自已保存的训练后策略行为，未重新训练，不能替代原文 GINE/PPO，也不能解读为学会了新的自适应策略。
- 冻结规则只用 16 个 validation 电路选择，参数噪声大；特征与 family 有相关性（iqp 电路 rz 数偏少），但规则本身不使用 family/测试标签。
- 择优空间以“逐电路选 KAK 或 GreedyPauli”为上限；真实 PPO 还能在多 pass 序列、停止时机上做选择，本仿真不覆盖。
- 小样本（test 32 / ood 16）与人为可消去结构（IQP、有序 Clifford/U(4)）限制结论范围；规则在 ood 的恢复比例为 0。

## 7. 产物链接

- 重算与仿真结果：[`results/adaptive-replay-20261215/metrics.json`](results/adaptive-replay-20261215/metrics.json)（含 verification、recompute_vs_archive、paper、selection 四块）
- 对照表：[`results/adaptive-replay-20261215/comparison.csv`](results/adaptive-replay-20261215/comparison.csv)（tidy 长表：recompute/paper/selection/verification 四段）
- 运行设置与输入摘要：[`results/adaptive-replay-20261215/run.json`](results/adaptive-replay-20261215/run.json)
- 相关既有报告：[`ADAPTIVE_COMPILATION_COMPARISON.md`](ADAPTIVE_COMPILATION_COMPARISON.md)
