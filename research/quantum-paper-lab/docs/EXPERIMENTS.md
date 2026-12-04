# 实验使用说明

[文档导航](README.md) · [方向安装入口](../README.md) · [运行清单](../catalog/runs.json)

![从一个实验入口怎样找到它的实际运行？ 取实验 ID，定位研究方向和对应脚本 → 读调用条件，确认运行环境、输入和命令 → 找到对应运行，区分不同设置与重复运行 → 回到指标文件，结合报告判断和论文原条件是否可比。](assets/guide-experiments.svg)

## 运行一个实验

先按方向 README 安装锁定依赖，再从总仓库运行。`--list` 只列入口，不启动计算；输出目录应是新路径。

```sh
python3 scripts/run_experiment.py --list
python3 scripts/run_experiment.py qec-mwpm --output directions/qec/results/local-mwpm
```

有 `upstream` 的实验从 `catalog/experiments.json` 取得上游仓库和提交，按该版本 checkout，再传 `--upstream`；Tetris 使用第三方实现，其余作者关系见逐篇说明。CAPS 需要额外构建 C++；HiPARS 使用[独立构建入口](../directions/rearrangement/README.md)。不要把 HiPARS 的 x86_64 环境与 PPO 的 ARM `.venv-rl` 混装。

统一入口默认超时 600 秒，`--timeout` 单位为秒。结果目录包含 `run.json`（环境、命令、状态、源码哈希）、`run.log`（原始输出）、`metrics.json`（任务指标），某些实验还保存模型、轨迹或相位数组。`passed` 表示接入运行完成，`paper_reproduced` 才表示论文对照状态；两者不能互换。

## 原子重排方法对照

正式四组结果已归档，无需为阅读文档重训。完整预算入口：

```sh
python3 scripts/run_experiment.py rearrangement-ppo-method-comparison \
  --output directions/rearrangement/results/local-ppo-method --timeout 1200
```

该入口默认读取已归档的 73,728 步 checkpoint，各分支追加 16,384 步。如只检查适配是否能运行，可直接使用小样本命令；这不会生成统一入口的 `run.json`，也不计入正式运行索引：

```sh
MPLCONFIGDIR=/tmp/quantum-paper-lab-mpl \
  directions/rearrangement/.venv-rl/bin/python \
  directions/rearrangement/scripts/run_ppo_method_comparison.py \
  --additional-timesteps 32 --episodes 2 --stochastic-episodes 0 \
  --output directions/rearrangement/results/local-method-smoke/metrics.json
```

默认学习率、回合上限与动作规则不因小样本而改变；这里只减训练和评估数量。原文算法差异、共同条件和四组结果见[方法对照](../directions/rearrangement/PPO_METHOD_COMPARISON.md)。

## 二维 MMH 分配对照

复用同一 `assignment.py` 运行欧氏距离和、平方和及 MMH 两阶段目标。每种论文尺度默认 20 个自建初态，另含原文两点反例和已有 smoke。

```sh
python3 scripts/run_experiment.py rearrangement-minimax \
  --output directions/rearrangement/results/local-minimax
```

完整输入和指标在 `metrics.json`，逐对坐标在 `assignments.npz`。原文与本地装载条件、矩形匹配扩展、几何步数含义见 [MMH 对照](../directions/rearrangement/MINIMAX_COMPARISON.md)。

已有分配可直接补算同步直线最近间距和论文损耗预测，无需重新匹配。默认复用归档的三尺度 × 20 输入 × 3 方法共 180 条记录：

```sh
python3 scripts/run_experiment.py rearrangement-minimax-transport \
  --output directions/rearrangement/results/local-minimax-transport
```

新 `metrics.json` 保存输入结果的路径与哈希、计算假设、逐次汇总；`per_atom.npz` 保存每个选中原子的距离、最小间距、移动存活、交叉存活和综合存活预测。每条数组的行顺序与原分配对应。只处理单位为 μm 的记录，不把任意单位 smoke 混入论文尺度统计；不会改写旧分配结果。使用其他分配目录的命令见 [MMH 对照](../directions/rearrangement/MINIMAX_COMPARISON.md)。

## Tetris 行列并行规划

固定上游 `tim4431/aod_vs_ripa` 提交 `659a4de322a66cb072fe46df3c7ac2c5fb3f8e9a` 后，从总仓库运行：

```sh
python3 scripts/run_experiment.py rearrangement-tetris \
  --upstream /path/to/aod_vs_ripa \
  --output directions/rearrangement/results/local-tetris
```

复用 `.venv-rl`，只加载上游纯 Python 核心。默认两种图案、L=4/8/16/24/32、每点 100 个初态，所有失败保留。`metrics.json` 记录逐输入摘要，`cases.jsonl.gz` 保存完整坐标、选中/忽略原子、移动批次和 SciPy 分配；通过 `case` 或从 1 开始的 `archive_line` 对应。已归档的一次运行和原文差异见 [Tetris 对照](../directions/rearrangement/TETRIS_COMPARISON.md)，无需为阅读文档复跑。

既有计划还可补算连续路径，无需上游 checkout 或重新规划：

```sh
python3 scripts/run_experiment.py rearrangement-tetris-transport \
  --output directions/rearrangement/results/local-tetris-transport
```

默认读取已归档的 1,000 个输入；985 个有计划输入逐批分析，15 个原子不足状态保留。`metrics.json` 保存源文件哈希、模型条件与汇总；`transport.jsonl.gz` 保存每批的原子 ID、运动段起止时间、最近间距与阻挡者。ID 对应原 `source_sites` 的零起始索引，`archive_line` 和 `case` 引用原归档。结果分别比较多余原子留在原位、搬运前已清除全部多余原子的条件；清除动作仅记录为软件假设，耗时为 `null`。

如需使用其他归档或改变本地几何条件，直接调用方向脚本并选新目录：

```sh
directions/rearrangement/.venv-rl/bin/python directions/rearrangement/scripts/run_tetris_transport.py \
  --source /path/to/tetris/metrics.json --minimum-clearance 1 --site-time-us 30 \
  --output directions/rearrangement/results/local-tetris-transport-custom/metrics.json
```

间距单位为格点；默认 1 格不是实验碰撞半径。30 μs/格来自原文 §III，仅换算运动段。直接调用不产生统一入口的 `run.json`；已有正式结果无需复算。

时间对照也只读归档，无需上游 checkout 或重新规划：

```sh
python3 scripts/run_experiment.py rearrangement-tetris-timing \
  --output directions/rearrangement/results/local-tetris-timing
```

默认读取已归档的 1,000 个输入；985 份计划按原文 §III 常数换算顺序串行与 Tetris 总时间（顺序口径同价：每移动对同样付 35 μs 转移与起始开销）。`metrics.json` 保存源哈希、模型常数、逐组时间、加速比与五点标度拟合；`timing.jsonl.gz` 保存逐输入时间。直接调用可覆盖任一常数（如 `--transfer-us`），不改变已归档结果。

PPM 参考实现从论文文字描述直接编写，调用 SciPy 匹配：

```sh
python3 scripts/run_experiment.py rearrangement-ppm \
  --output directions/rearrangement/results/local-ppm
```

默认生成论文条件的方形/矩形源输入（50% 装载、目标≈源 40%，L=4/8/16/24/32、每点 100）并复用已归档的 1,000 个 Tetris 输入做同输入对照，共约 3 分钟。`metrics.json` 保存逐输入状态（assembled/deadlock/unreachable_target/insufficient_atoms）、步数、总位移、并行位移、最长路径与规划时间；`cases.jsonl.gz` 保存完整输入与成功例的逐步批记录。直接调用可改 `--sizes`、`--trials`、`--tetris-source`；已有正式结果无需复算。

CNN 分配同样只依赖 .venv-rl 已有依赖（SciPy + PyTorch，CPU）：

```sh
python3 scripts/run_experiment.py rearrangement-cnn-assignment \
  --output directions/rearrangement/results/local-cnn-assignment
```

默认对 (10×10,49)、(13×13,81)、(21×21,169) 三组生成 4,000/3,000/2,000 个样本（80:20 划分，SciPy Hungarian 标签），训练小型 CNN 并输出论文 Table 1 口径的准确率与计时对照，全程约 10 分钟。数据集由 seed 可复现，不归档原始样本；`--dataset-size`、`--epochs` 可调。

AI 全息图生成也只依赖 numpy FFT 与 PyTorch（CPU），约 40 分钟，需放宽统一入口超时：

```sh
python3 scripts/run_experiment.py rearrangement-hologram-ai \
  --timeout 3600 --output directions/rearrangement/results/local-hologram-ai
```

默认在 128×128 SLM 网格上生成 240 个样本（48 光镸、含约 15% 关闭陷阱，WGS 100 轮迭代监督），训练全卷积 CNN 并输出相位/幅度/均匀度/相位型可行性指标与 WGS 计时对照，另检验前向耗时随光镸数的平坦性。`--image`、`--spots`、`--dataset-size`、`--epochs` 可调；已有正式结果无需复算。

## 带噪优化器对照

六类现成算法共用调用预算；默认 10/18D × 两档噪声 × 10 重复 × 400 次调用。本机正式矩阵约 7 分钟；先测单组 EI 的耗时，再为全矩阵预留超时余量。

```sh
python3 scripts/run_experiment.py control-optimizer-benchmark \
  --timeout 1800 --output directions/control/results/local-optimizer-benchmark
```

`metrics.json` 保存配置、种子、逐组推荐点和统计，`metrics-traces/*.jsonl.gz` 保存逐次参数、带噪损失和无噪声值。`observed_score` 是最大的带噪观测，`recommendation_score` 是这一观测对应点的真值；真值只用于事后评分。高噪声会产生观测虚高，推荐点真值曲线允许下降。原文协议、算法设置、图表和未实现部分见[冷原子优化器对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)。

## 自适应编译 pass 选择

本方向使用独立的 `.venv-rl`，固定作者 pass/奖励/搜索版本，PPO/GINE 由 SB3/PyG 提供。默认三个 seed 各训练 2,048 步，再与初始化策略、三个固定流程、贪心和 beam search 在相同电路上比较：

```sh
python3 scripts/run_experiment.py compilation-adaptive \
  --upstream directions/compilation/.upstream/rl-for-adaptive-circuit-optimisation \
  --output directions/compilation/results/local-adaptive --timeout 3600
```

64 个训练输入，16 验证、32 测试、16 外推与一个零双比特门输入；验证只作诊断，不选择模型。`circuits.json` 保存输入，`metrics.json` 保存全部输出与动作，`ppo-seed*.zip` 保存最终模型。默认编译流程仅跳过 QASM 的删位/重编号步骤，保持原输入布局；整个实验使用离线后端。完整设置与差异见[论文对照](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)。

## 里德堡 IU/TU 控制

使用 control 的 `.venv`，复用 QuTiP 四能级动力学与 SB3-Contrib TRPO；默认 IU/TU 各两个种子、每组 128 回合。正式运行约 2 分钟，最终固定脉冲另用完整 Lindblad 生成元重算：

```sh
python3 scripts/run_experiment.py control-rydberg-iu \
  --timeout 3600 --output directions/control/results/local-rydberg-iu
```

`metrics.json` 保存物理/算法参数、每个种子和固定/随机基线；`artifacts/<mode>-seed<seed>/` 保存最终策略、100 段脉冲、训练曲线数据及逐段重放结果。直接调用 `run_rydberg_control.py` 可改 `--steps`、`--seeds`、`--substeps`。只报告最终策略，不选训练中最高分。原文预算、基态评分限制与本轮未学出有效门的结果见[论文对照](../directions/control/RYDBERG_CONTROL_COMPARISON.md)。

追加诊断默认读取归档的 `rydberg-iu-20261028`，分析均值动作边界、每个 IU 策略的 32 次随机执行和中途最高分，再各用两个种子运行非零初始幅度与去训练惩罚对照（各 128 回合）。最终脉冲统一按原始惩罚重算；不将事后截断当作学出的停止动作。

```sh
python3 scripts/run_experiment.py control-rydberg-diagnostics \
  --timeout 1800 --output directions/control/results/local-rydberg-diagnostics
```

同模型脉冲搜索复用已有 pycma 4.4.0，各以原始回报和四基态得分为目标，分别运行 seeds 1、2、每组 1,024 次评价。物理衰减始终保留；20 维平滑节点满足本地 IU 增量限制。默认约 9 分钟，终点固定为 0.4 μs，不挑中途峰值：

```sh
python3 scripts/run_experiment.py control-rydberg-pulse-search \
  --timeout 1800 --output directions/control/results/local-rydberg-pulse-search
```

`artifacts/{return_value,basis_fidelity}-seed{1,2}/` 保存全部候选的 `trace.json`、选中脉冲 `pulse.json` 和完整重算 `replay.json`；总 `metrics.json` 保存配置、各目标选中结果及零驱动参照。直接调用 `run_rydberg_pulse_search.py --budget` 可改变预算，必须为种群大小 8 的正整数倍。该入口不含断点续跑，组内中断时未写出的候选无法恢复；新运行需另选目录，不能覆盖旧日志。它是受限脉冲族中的诊断，不是论文 TRPO 训练或算法效率排名。

首批更新与探索尺度对照直接读取 `rydberg-iu-20261028` 的指标/历史及 `rydberg-diagnostics-20261028` 的初始随机执行，不重训完整基线。仅重建 seeds 0/1 各首批 800 步和一次更新；新增初始标准差 0.3 的两种子训练各 12,800 步，标准差仍可学习。共 27,200 环境步，含额外诊断 1,600 步；其余物理、奖励与最终评分不变，正式运行约 1 分钟。

```sh
python3 scripts/run_experiment.py control-rydberg-exploration \
  --timeout 600 --output directions/control/results/local-rydberg-exploration
```

`metrics.json` 保存旧输入哈希、训练统计及首批拆解；`artifacts/std{1,0.3}-seed{0,1}/first-batch.{json,npz}` 保存首批摘要和数组，std0.3 目录另有最终 `policy.zip`、`pulse.json`、`actions.json` 与 `replay.json`。梯度使用 buffer 原始动作，各分量共用总 advantage 的归一化；只拆普通 surrogate 梯度，不将其当成独立自然梯度步。最终仍固定 100 段、0.4 μs，完整 Lindblad 计算四基态和六实叠加态，不选训练最好回合。

## 指标怎么读

| 任务 | 指标及单位 | 避免误读 |
| --- | --- | --- |
| 1D 重排 | 成功回合/全部初态；尝试动作数；有效相邻搬运数；有效动作比例 | 超时且不动可产生很低移动数，不能据此称更优；原文 accuracy 是有效动作比例 |
| 二维分配/MMH | 最长距离、距离和（μm），距离平方和（μm²），匹配秒数 | assigned 仅是一一分配；几何步数不是已执行控制帧；原子不足保留在全部输入计数中 |
| 同步直线搬运模型 | 每原子对其他选中原子的连续最小间距（μm）；预计存活原子数及其占目标数比例 | 全体共用归一化运动时间；不包含未选原子；预计存活数不是整阵列全成功概率，也不是硬件实测 |
| HiPARS | 顺序移动对象数或并行批次数；规划墙钟秒数 | 两种计数不等价；规划耗时不含真实搬运 |
| Tetris 规划 | 每批最大位移之和（格点）；非零批次数；同一成功输入的独立顺序距离 | 位移和批次数不同；原规划归档只做选中原子的离散回放，失败以全部初态计数 |
| Tetris 连续路径 | 分批同时刻最小间距（格点）、多余原子阻挡数量、仅运动段时间（μs） | 清除全部多余原子是假设；零间距是几何相交，未模拟碰撞后的演化或损耗；不等于硬件安全和总重排时间 |
| Tetris 时间对照 | 顺序串行/Tetris 总时间（ms）、加速比、五点标度指数 | 软件换算非 FPGA 实测；起始开销为求和上限；每移动批次一次 35 μs 转移是本地约定；不直接对照原文 Fig.6 原始点 |
| PPM 装配 | 装配成功率（失败保留分母）、步数、总位移、并行位移、最长路径（格点） | 作者源码未公开，调度为本地约定；成功率随密度下降；不模拟波形、损耗与多余原子物理清除 |
| CNN 分配 | 单位置准确率、≥98%/≥99%/无缺陷样本比例（%）、求解与前向计时（ms） | 本地数据集远小于论文，准确率不逐点可比；通道数与轮数为本地默认；不覆盖碰撞调度与硬件 |
| AI 全息图 | 光镸相位误差 std（rad）、归一化幅度相对误差、强度不均匀度、相位型可行性（振幅起伏）、前向/WGS 计时（s） | 未复现论文效果（相位未学到），差距原因未确认；宽度/轮数/数据为本地默认；无 8× 上采样与裁剪、物镜/SLM 模型与真实原子 |
| 成像 | 空位误检 FP、占据漏检 FN、各类位点数、总体错误率；秒/帧 | 仅校准集选阈值；0/512 错误不能外推真实装置零错误 |
| 原子检测对比 | FP/FN 计数与两类分数方差（每曝光 12 帧 × 1600 位点）、每帧运行时间 | PSF 为高斯近似、读出常数为本地默认；CR 界仅 SN-FN 闭式；绝对率随本地噪声链平移，排序与趋势对照原文 |
| 光场生成 | 目标功率/总功率、均匀度、数值迭代次数 | 不等于相机实测光强或单原子保真度 |
| 优化 | 实际目标调用、最佳观测、该观测对应推荐点的无噪声得分（N/scale） | 初始化占预算；不能用观测虚高或最高真值访问点替代推荐点质量；合成排名不能推广到冷原子装置 |
| 控制 | 冷却末态能量（微开尔文）、存活标记或脉冲不保真度 | 作者数据重算与新仿真分开；时间步、采样时刻和是否有噪声需一致 |
| 里德堡 CNOT | 四基态理想输出重叠均值、六实叠加态重叠、泄漏、占据积分（μs）、惩罚与回报 | 基态分数遗漏相位错误；六叠加态也不是完整过程评估；零驱动得分 0.5 不代表有效门，其零活跃时长不代表快速门 |
| 纠错 | 每实验逻辑块错误/shot，Wilson 95% 区间 | 多逻辑位按 shot 计一次；不同码、轮数、噪声不能只比较单个百分数 |
| 编译 | 逐电路双比特门去除比例、门数/深度、编译秒数、去全局相位后的幺正误差 | 零分母不入比例均值；训练计时单列；门数增加的终态保留；本地短训练不表示论文复现或硬件保真度提升 |

旧结果保持原样。后续抽取公共模块、补注释会改变源码哈希，不回写历史 `run.json`；历史结果对应当时的脚本。复跑使用新目录，并保留失败输入与退出原因。
