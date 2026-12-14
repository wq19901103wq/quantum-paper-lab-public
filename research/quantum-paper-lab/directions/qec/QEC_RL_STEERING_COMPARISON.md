# RL 控制量子纠错：Qiskit 固定熵系数的漂移对照

[方向入口](README.md) · [逐篇状态](PAPERS.md) · [代码目录](CODE_INDEX.md) · [运行记录](RESULTS.md) · [实现审查](RL_QEC_LAB_REVIEW.md)

本地旧项目已移除，依赖它的 [Qiskit 脚本](scripts/run_qec_rl_steering.py)无法在当前目录直接复跑。下文保留历史结果和当时的命令。[新项目的 Stim 仿真](SIVAK_STATIC_COMPARISON.md)不依赖这份代码。

历史运行采用独立实现 qec-rl-lab（`third_party/qec-rl-lab`，版本 `1be3efa`），按图 S8 的采样预算比较三个漂移周期。复查发现一组历史轨迹和五组本地训练使用了两版策略损失。下表保留原结果，不能把组间差值全部归因于漂移周期。

## 实验设计

![漂移变快会怎样影响策略跟踪？ 正弦漂移，固定周期组及每组采样预算 → 分为「强化学习控制，根据探测事件调整策略」和「固定策略与理想参照，给同类漂移下的比较尺度」两路 → 归一化改进，按漂移周期比较独立模拟的跟踪能力。](figures/qec-rl-steering-comparison.svg)

- **预算**：每运行 1000 epoch × 50 候选 × 36,000 QEC 周期 = 1.8×10⁹ 周期（论文 Fig S8 披露的仿真预算）。
- **网格**：正弦漂移周期 {1000, 150, 75} epoch（覆盖论文 ~1/150 临界频率两侧）、熵正则 0.01、seed {17, 29}；周期-1000/seed-17 复用随仓冻结运行（`examples/recordings`）。
- **指标**：归一化改进 =（采样观测事件 − 固定基线）/（oracle − 固定基线）；> 0 表示 RL 引导优于固定策略（论文 Fig 5a 的 0 级线），1 表示达到 oracle。
- **汇总口径**：`cumulative.summarize_run` 读取实际随机动作的观测计数，精算固定、理想和均值策略的期望。

## 结果

| 漂移周期 | 收益 seed 17 | 收益 seed 29 | 探测事件率 seed 17 | 探测事件率 seed 29 |
| ---: | ---: | ---: | ---: | ---: |
| 1000（慢） | **+0.132** | **+0.131** | 0.0398 | 0.0398 |
| 150（论文临界附近） | −0.281 | −0.304 | 0.0517 | 0.0523 |
| 75（快） | −0.893 | −0.894 | 0.0705 | 0.0706 |

## 与论文对照

两个种子在周期 1000 都有正收益，在 150、75 都为负。本次只取一个熵系数，能判断该设置在相应周期的表现。要找各周期是否存在正收益策略，还须扫描熵系数。

更正日期为 2026-12-13。[论文](https://www.nature.com/articles/s41586-026-10759-2)图 5a 和补充 VI A 明确说明约 1/150 epoch 的临界频率来自 Stim 漂移仿真。正文另与图 4b 的实验响应时间比较。旧文误将该频率归给 Willow，又根据单个熵系数认定本地临界值更低。撤回这两个判断，上表六组结果未改。[新对照](SIVAK_STIM_COMPARISON.md)另用 Stim 扫描三个熵系数，追踪图 S8 的四种策略。

旧 [metrics.json](results/qec-rl-steering-20261028/metrics.json) 的 `interpretation` 也误把周期 150 对应的频率写成低于临界值，并预判应为正收益。该解释撤回。保留历史文件，复跑脚本的说明已改正。

## 归档与复跑

[原六组摘要](results/qec-rl-steering-20261028/metrics.json)中仅周期 1000、seed 17 的完整轨迹随上游样例保留。其余五组在本地历史目录（公开版未附）中只保留配置、完成记录和终点评估，无法直接从这些文件重算全程收益。[首批重放和损失差异](RL_QEC_LAB_REVIEW.md#本地旧对照的另一处问题)解释了为什么新版驱动统一指定 `FrequencyPolicy`。上述五组没有用新版重训。

从 `directions/qec` 进入已有的独立环境。新环境可先执行 `(cd third_party/qec-rl-lab && uv sync --frozen)`。本机原生库曾在多线程下崩溃，使用单线程。下列命令只重算完整样例，在终端输出收益和事件率，不修改历史目录。

```sh
export OMP_NUM_THREADS=1
py=third_party/qec-rl-lab/.venv/bin/python
out=$(mktemp -d)
"$py" scripts/run_qec_rl_steering.py --cell 1000 17 --output "$out/metrics.json"
```

完整复跑需要在同一个新目录依次运行其余五组 `--cell 周期 种子`，这会启动新训练，每组 18 亿纠错周期。最后以 `--collect --output "$out/metrics.json"` 汇总六组。汇总不会补跑缺失的训练。若输出文件已存在、指向旧归档或混入旧版默认策略，驱动会停止。

只在重建的 Qiskit 三周期 d=3 电路上比较事件数。原文用 Stim，作者的门噪声分配和优化参数未完全确认。图 5b、5c 的十周期存储与逻辑错误率另见[静态对照](SIVAK_STATIC_COMPARISON.md)。
