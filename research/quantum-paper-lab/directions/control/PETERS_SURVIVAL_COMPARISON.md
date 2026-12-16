# Peters 修订图 4c 的固定策略测试误差

**正式判定仍为 97/100。** 冻结两组各五个入选策略，用原模拟器重放 5,000 对回合后，发现三个超差点中，头两个点的固定策略测试区间不含零，第三个点的区间跨零。三个区间均触及原训练容限内的值。三处均以最终幸存者构成差异为主，尤其初始时刻同一对轨迹的能量差为零。[正式逐点结果](results/peters-sac-20261212/metrics.json) · [训练种子重抽与逐删结果](PETERS_AFFINE_COMPARISON.md)

## 归档与配对

按实验室指南从知识索引的 `peters-affine-comparison` 和 `control-peters-affine` 找到既有运行，沿用项目已确认的作者仓库版本及公开作图数据。输入为 `results/cavity-full-20261102/evaluations/` 与 `results/peters-sac-20261212/evaluations/` 下的五对高温仿射策略评估。每份包含 `seeds`、最终幸存标志 `retained`、546 μs 的逐回合 `energy20`，以及最终幸存数 `curve_n`、100 点 `curve_mean` 和离差平方和 `curve_m2`。其中没有逐回合的 100 点能量矩阵。已有三点回放仅保存分组均值和人数，无法由此补出误差。[原模型、选模及归档来源](CAVITY_COMPARISON.md#peters-sac-training) · [作者作图数据](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/blob/ad938ca8c7643891f7e21e0e93caba17471b89c9/outputs/Fig4.json) · [原回放摘要](results/peters-sac-20261212/diagnostics/affine-hot-paired.json)

十份文件均含相同的 1,000 个测试种子（3000000–3000999），对应同一套初态及噪声随机输入。按种子 ID 对齐，每簇纳入五对策略的回合。五对共 5,000 对，其中共同幸存 3,656 对、仅作者幸存 434 对、仅重训幸存 359 对、两边均失去 551 对。两侧曲线各自池化 4,090 和 4,015 条最终幸存轨迹。本次重放 10,000 个回合，无新增训练和重抽。逐元素核对全部十份 compact_record，与归档一致。[协议](results/peters-survival-20261216/protocol.md) · [既有回放实现](results/peters-sac-20261212/diagnostics/replay_affine_curve.py)

## 估计方法

一侧在时点 \(t\) 的池化均值 \(\mu_t\) 为各策略均值按最终幸存数加权。对每个测试种子 \(i\)，比率估计的线性化分数是五个策略的 \(S_{pi}(E_{pit}-\mu_t)/N\) 之和，其中 \(S\) 是最终幸存标志，\(N\) 是该侧总幸存数。每簇取重训分数减作者分数。中心化簇分数的欧氏范数乘以 \(\sqrt{1000/999}\) 得标准误。100 点均用逐回合数据直接计算，五对策略及两侧的协方差均计入。

另用归档给出不依赖逐回合重放的上界。将每个策略的分数拆成两项。第一项以最终幸存标志乘该策略均值相对池化均值的偏移，可同时使用十份文件的配对标志。第二项为策略内能量残差，其范数由 \(\sqrt{\text{curve_m2}}/N\) 给出。用三角不等式将残差范数相加，加入第一项的已知范数，并与逐策略完整分数范数相加的上界取较小值。此上界允许任意未观测的策略间能量协方差。全曲线采用 100 点双侧 Bonferroni 正态临界值 3.480756，允许任意时点相关性。覆盖率依据簇独立与线性化的渐近近似。仅 0.546 ms 可用归档单独核对标准误，得到 3.16082498 μK。三个超差点的共同组均值与早先独立回放之差也都小于 10⁻⁸ μK。

共同组差等于共同幸存者的重训均值减作者均值。构成贡献等于重训独有组使重训均值的移动减去作者独有组使作者均值的移动。对于缺少分组能量的点，设某策略最终幸存 \(n\) 条，其中共同幸存 \(k\) 条。共同组的能量总和相对 \(k\) 倍该策略均值的偏差至多为 \(\sqrt{\text{curve_m2}\,k(n-k)/n}\)，由中心化残差与共同组指示向量的内积得到。各策略区间按共同幸存数池化后给出共同差和构成贡献的保守范围，表示归档可约束的经验分解。

## 数值对照

能量、差值、容限和误差均为 μK。原值来自作者权重冻结复跑，与原作图数组一致。测试半宽以固定策略差值为中心，采用重放所得配对标准误。图 4a 在 0.546 ms 使用各策略等权，本表始终使用图 4c 的幸存数池化。

| 时间 ms | 原值 | 重训实算 | 重训减原值 | 正式容限 | 测试 SE | 测试同时半宽 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 506.507 | 494.485 | −12.022 | 9.775 | 3.321 | 11.559 |
| 0.0273 | 492.564 | 481.079 | −11.485 | 10.198 | 3.279 | 11.414 |
| 0.546 | 229.785 | 228.132 | −1.652 | 10.878 | 3.161 | 11.002 |
| 1.2285 | 135.001 | 129.240 | −5.761 | 5.623 | 2.529 | 8.801 |
| 2.7027 | 91.612 | 93.343 | +1.731 | 6.095 | 2.590 | 9.015 |

三个原超差点的测试同时区间分别为 [−23.581, −0.463]、[−22.900, −0.072]、[−14.562, 3.041] μK。前两处离零很近，结论受正态近似影响。其余 98 点均覆盖零。只用归档求上界会得到三个半宽 95.512、94.104、42.254 μK，掩盖前两处的差异。测试种子误差只描述固定入选策略换测试回合时的波动，正式容限仍采用原训练种子重抽。

| 时间 ms | 共同组差 | 作者独有组对作者均值的移动 | 重训独有组对重训均值的移动 | 构成贡献 | 另行核对 |
| ---: | ---: | ---: | ---: | ---: | --- |
| 0 | 0.000 | +18.117 | +6.095 | −12.022 | 已有回放 |
| 0.0273 | +0.683 | +18.159 | +5.990 | −12.169 | 已有回放 |
| 0.546 | +7.322 | +12.693 | +3.718 | −8.974 | 归档 energy20 |
| 1.2285 | −0.334 | +7.519 | +2.093 | −5.426 | 已有回放 |

100 点中有 92 点的构成贡献绝对值大于共同组差的绝对值。在三个超差点，幸存者构成贡献都比共同组差大。0.546 ms 有明显抵消，共同组中重训能量较高，加入各自独有幸存者后，池化重训均值低 1.652 μK。分解描述最终幸存后的统计构成，各组由策略运行结果决定，不能作因果解释。

## 复跑

在 `directions/control` 下用 Python 3 标准库，可直接读取[本次配对摘要](results/peters-survival-20261216/paired.csv)和十份归档，复算[全部时点](results/peters-survival-20261216/comparison.csv)。

```sh
python3 -B scripts/peters_survival.py --output replay/peters-survival/metrics.json
python3 -B -m unittest discover -s tests -p test_peters_survival.py
```

如需从头重放，使用单独的 Python 3.10 环境（实测 macOS arm64、3.10.20）和[已入选的重训权重](references/peters/retrained.npz)。[回放脚本](scripts/replay_peters_survival.py)逐项检查原作与重训的归档统计量。不同平台的浮点差异可能使严格逐项比较失败。

```sh
git clone https://github.com/math2peters/deep_RL_cavity_feedback_cooling.git inputs/peters
git -C inputs/peters checkout --detach ad938ca8c7643891f7e21e0e93caba17471b89c9
python3.10 -m pip install -r inputs/peters/requirements.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3.10 -B scripts/replay_peters_survival.py --source inputs/peters --output replay/paired.csv
python3.10 -B scripts/peters_survival.py --paired replay/paired.csv --output replay/peters-survival/metrics.json
```

[脚本](scripts/peters_survival.py) · [测试](tests/test_peters_survival.py) · [原 SAC 运行记录](results/peters-sac-20261212/run.json) · [原全枚举对照](results/peters-affine-20261215/comparison.csv)
