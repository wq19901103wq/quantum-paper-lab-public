# PPM：参考实现、并行调度约定与原文对照

[方向入口](README.md) · [逐篇状态](PAPERS.md) · [代码目录](CODE_INDEX.md) · [结果索引](RESULTS.md)

按 Optics Express 33, 50034 (2025) §2 实现 PPM（position matching, path planning, move in parallel）参考实现并完成一次蒙特卡洛：论文条件（方形/矩形源阵列）与已归档 Tetris 同输入对照共 2,985 条记录。作者未公开 PPM 源码（数据可用性声明：可向作者索取），本文实现完全依据论文文字描述，调度细节中论文未公开的部分采用明确写出的本地约定。

## 方法来源与复用范围

![一份分配怎样变成可执行的并行搬运？ 初始占据与目标，记录原子不足等输入条件 → 计算搬运路径，按论文描述及注明的本地规则规划 → 组成并行批次，将可同时执行的运动放到一起 → 逐批回放，统计完成情况、批次数并保留失败输入。](figures/ppm-comparison.svg)

论文：Z. Li, S. Hui, et al., *Rapid parallel atomic array assembly method via reduced path-planning algorithm*, Optics Express **33**, 50034 (2025)，[DOI](https://doi.org/10.1364/OE.578094)，[作者机构公开存档 PDF](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf)。方法与 Fig.2/4/5 条件按存档 PDF §2–§3 核对。

| 层次 | 代码 | 职责 |
| --- | --- | --- |
| 位置匹配 | [ppm.py](scripts/ppm.py) `build_cost`/`match_positions` | Manhattan 代价；对角匹配加罚 L=side；rect 模式 0.01 沿行系数；SciPy `linear_sum_assignment` 最小权和 |
| 路径规划 | [ppm.py](scripts/ppm.py) `plan_path` | 同行/同列直达或单转角，走廊避开未激活静态原子；受阻返回 None |
| 轨迹修正 | [ppm.py](scripts/ppm.py) `_activate_blocker` | 被静态封死的配对级联激活最近的阻挡原子（本地约定，见下文） |
| 并行移动 | [ppm.py](scripts/ppm.py) `schedule_parallel`/`feasible_batch` | 最远优先规划 + 同线相容同批执行（本地约定，见下文） |
| 实验与统计 | [run_ppm.py](scripts/run_ppm.py) | 论文条件生成（50% 装载、目标≈源 40%）、归档 Tetris 同输入、失败原因、五点拟合 |
| 匹配求解器 | SciPy 1.13.1 | `linear_sum_assignment`（Jonker–Volgenant），复用已有依赖 |

未复制任何上游代码（作者未公开）；未新增清单校验框架。三个必要单测（代价与匹配、随机回放无碰撞、绕障与同批规则）通过。

## 论文方法与本地的明确约定

1. **位置匹配**：reduced（α=目标区外已填原子 → β=目标区内未填位置）为默认；论文 Fig.2 同时给出 global 口径，代码保留 `matching='global'` 开关。对角匹配加罚 L（≥静态阵列最大行列数）以压制 AOD 无法并行的斜向移动；矩形源用 `C' = |Δr| + 0.01|Δc|` 偏爱同行（§3.3，系数按原文）。
2. **路径规划**：同行/同列直达；对角拆两段（先竖后横或先横后竖），要求整条走廊避开"未激活静态原子"。论文未公开走廊选择的细则，本地按上述明确规则实现。
3. **轨迹修正（Cases 1–6）**：论文只给六类情形示意。本地实现：被静态原子封死的匹配对，按 Manhattan 距离从近到远"激活"一个阻挡原子——它改去该目标、原配对原子改去它的原格（若原格是目标）或原地转为静止；逐轮迭代直到全部配对有路。这是 Cases 1/2/5/6"等待"与 Cases 3/4"交换"的本地具体化，不声称与作者实现一致。
4. **并行移动（M）**：论文称"同线原子并行移动"但未给调度算法。本地调度：每步取剩余 Manhattan 距离最大的待定原子，按当前占据重算路径（单转角优先、绕障 BFS），执行其下一段；同线、与之相容（同向目的地保序、反向区间不相交、扫掠不穿过静止或未被接受原子的位置）且目的地不在其剩余路径上的其他待定原子加入同批。全部待定暂时无路时，依次尝试把阻挡原子移到最近空格让路；仍无进展或超出步数/墙钟预算判 `deadlock`。每例预算约 0.5–8 秒，超限如实记为失败。

约定差异直接影响指标：本文"步数"是上述调度下的线移动次数，同批原子数受相容规则限制；论文的轨迹修正细节未公开，两者的步数/位移只能在同一口径内自洽比较，不能直接当作者结果复现。

## 实验条件

| 项目 | 论文 | 本次运行 |
| --- | --- | --- |
| 装载率 | 50% Bernoulli | 相同，不重抽失败输入 |
| 目标/源比 | 约 40% | 方形源边长 ceil(sqrt(N/0.4))；矩形源 L 行 × ceil(N/0.4/L) 列 |
| 目标图案 | 方形；Fig.4(d) 交错 | 方形（paper-square/rect）+ 归档 Tetris 的紧凑/交错同输入 |
| 规模 | Fig.2/4/5 至 30×30、1,024 原子 | 方形/矩形 L=4…32；归档 L=4…32 |
| 每点采样 | 1,000 次 | 生成组 100 次；归档组复用 Tetris 的 100 次 |
| 随机种子 | 作者种子未取得 | NumPy SeedSequence `[20261028, 数据集编号, L, 编号]` |
| 失败处理 | 论文未报告失败率 | `insufficient_atoms`/`unreachable_target`/`deadlock` 分别计数保留 |

指标定义：`steps` = 线移动批次数；`total_displacement` = 各原子路径长之和（格点）；`parallel_displacement` = 各批最大位移之和（与 Tetris 口径一致，可直接同输入对照）；`longest_path` = 单原子最大路径长。

## 实际结果

### 装配成功率（无缺陷率，%）

| 数据集 | L=4 | L=8 | L=16 | L=24 | L=32 |
| --- | ---: | ---: | ---: | ---: | ---: |
| paper-square | 35 | 0 | 0 | 0 | 0 |
| paper-rect | 34 | 0 | 0 | 0 | 0 |
| archived-compact（同 Tetris 输入） | 38 | 0 | 0 | 0 | 0 |
| archived-staggered（同 Tetris 输入） | 96 | 65 | 12 | 0 | 0 |

失败主体是 `deadlock`（调度未收敛，含预算超限），少量 `unreachable_target`（激活无解）与 `insufficient_atoms`（原子不足，与 Tetris 归档一致）。交错小阵列成功率高；密度升高后本地调度的成功率下降，这是与原文可对照范围内的主要差距（论文未报告装配失败率）。

### 成功子集的指标（均值 ± 样本标准差）

| 数据集 | L | N | 成功/全部 | steps | 总位移 | 并行位移 | 最长路径 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| archived-staggered | 4 | 8 | 96/100 | 3.8 ± 1.9 | 5.1 ± 3.2 | 4.5 ± 2.7 | 1.81 ± 1.60 |
| archived-staggered | 8 | 32 | 65/97 | 14.8 ± 6.6 | 25.6 ± 14.2 | 18.5 ± 10.9 | 3.65 ± 2.96 |
| archived-staggered | 16 | 128 | 12/99 | 37.5 ± 8.1 | 91.0 ± 20.4 | 48.9 ± 12.5 | 5.83 ± 4.59 |
| archived-compact | 4 | 16 | 38/100 | 9.8 ± 5.9 | 17.0 ± 8.7 | 12.8 ± 8.1 | 3.71 ± 2.67 |
| paper-square | 4 | 16 | 35/100 | 10.9 ± 7.8 | 18.0 ± 11.6 | 14.5 ± 11.0 | 4.60 ± 4.44 |
| paper-rect | 4 | 16 | 34/100 | 15.3 ± 7.3 | 26.8 ± 11.7 | 21.6 ± 10.1 | 7.12 ± 4.44 |

与原文点的同口径对照（论文拟合 `a·N^b`）：paper-square 步数拟合 1.98·N^0.50（Fig.4a），本地 L=4 成功子集均值 10.9，同量级（1.98·16^0.50 ≈ 7.9）；交错位移拟合 1.49·N^0.70（Fig.4d），本地 L=4/8/16 为 5.1/25.6/91.0，原文对应约 6.4/16.8/43.5，本地 L≥8 系统性偏高，主要来自绕障 BFS 的额外路径与激活产生的额外移动。论文 30×30 的 60(1) 步、465(26) 位移与 1,024 原子 35 步（矩形源）在本地 L≥8 的成功率下无法对照，不追调。

### 同输入与 Tetris/SciPy 的对照（口径说明）

同一批归档输入上：Tetris 的 `parallel_displacements` 与本表 `parallel_displacement` 同口径；交错 L=4 上 Tetris 为 7.80 ± 1.70，PPM 成功子集为 4.5 ± 2.7（PPM 更小）；但 PPM 只在 96% 输入上成功，Tetris 为 98%，失败口径不同，不能概括为 PPM 全面更优。PPM 的 `steps` 与 Tetris 的 `moving_batches` 都是线移动计数，但调度规则不同，仅作数量级参照。

## 归档与运行

- [汇总与逐输入指标](results/ppm-20261028/metrics.json)：2,985 条记录（paper-square/rect 各 500 + 归档 985）、失败原因、每组统计、参数与原文拟合参照。
- [完整输入与逐步记录](results/ppm-20261028/cases.jsonl.gz)：每行一个输入的初态/目标与调度步（成功例含每批原子与起止格点）。
- 复跑：

```sh
python3 scripts/run_experiment.py rearrangement-ppm \
  --output directions/rearrangement/results/local-ppm
directions/rearrangement/.venv-rl/bin/python -m unittest discover \
  -s directions/rearrangement/tests -p test_ppm.py -v
```

统一入口复用 `.venv-rl`，不重跑规划器之外的任何外部代码。

## 与原文的差距（如实记录）

1. **调度细则**：论文未公开轨迹修正与并行调度的具体算法，本地约定（最远优先、相容同批、激活与让路）在密度升高时成功率降至 0，是指标差距的主要来源。
2. **成功率口径**：论文未报告装配失败率，本地将 `deadlock`/`unreachable_target`/`insufficient_atoms` 全部保留在分母中。
3. **未覆盖**：连续波形与 AOD 频谱、原子损耗、多余原子的物理清除与移除成本、矩形源之外的静态光镊几何约束实验、真实装置。
4. 缺少作者 PPM 源码、原始输入与 Fig.2/4/5 原始数据点；补齐其中任意一项都优先于继续调整本地调度约定。
