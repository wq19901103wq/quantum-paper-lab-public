# 研究体系

[文档导航](README.md) · [中性原子学习路线](NEUTRAL_ATOM_LEARNING.md) · [AI × 量子计算书目](AI_QUANTUM_PAPERS.md) · [逐篇实现登记](../PAPERS.md) · [源码目录](CODE_INDEX.md)

## 按实验链条理解五个方向

相机先告诉我们原子在哪里，重排算法才能决定怎样填好目标阵列。另一条线上，编译器把逻辑电路变成操作序列。两条线在实验控制处相遇。一次操作结束后，测量记录可以决定下一步驱动，多轮记录也可以交给解码器判断逻辑错误。

![成像提供占据图，重排准备阵列，编译给出操作，控制产生可测量的输出。测量记录可用于解码或下一步反馈。](assets/experiment-directions.svg)

图中箭头表示一种实验设计中可以传递的信息。仓库中的实现分别使用各论文的模型与平台，包含中性原子、超导电路和离子阱等案例。

### 按问题看算法图

| 如果你手上有…… | 要做的决定 | 图解与源码 |
| --- | --- | --- |
| 一张荧光图像 | 哪些位点有原子？ | [从像素到占据判定](../directions/imaging-readout/README.md) |
| 一张占据图和一组目标位点 | 每个原子应该搬到哪里？ | [两种分配的几何对比](../directions/rearrangement/README.md) |
| 测量设置和连续读数 | 下一步施加什么驱动？ | [四比特 GHZ 反馈回路](../directions/control/README.md) |
| 多轮稳定子测量 | 逻辑信息发生翻转了吗？ | [AlphaQubit 跨轮解码](../directions/qec/README.md) |
| 一个待执行的逻辑电路 | 下一步做哪种保持功能的改写？ | [自适应编译与停止条件](../directions/compilation/README.md) |

**跟读一个例子。** 读 AlphaQubit 时，先看论文如何用多轮测量推断逻辑翻转，再对着代码找循环更新的 `step` 和终止读出的 `finish`。对照报告说明作者的预训练流程和本地短训练之间的差别。最后打开同一批测试的指标，区分每条记录的错误率和换算后的每轮逻辑错误率。

[论文解读](NEURAL_DECODING_ALPHAQUBIT.md) → [模型源码](../directions/qec/scripts/alphaqubit_model.py) → [训练与基线对照](../directions/qec/ALPHAQUBIT_COMPARISON.md) → [该次测试的指标](../directions/qec/results/alphaqubit-diagnostic-20261102/metrics.json)

### 各方向还研究什么

| 方向 | 清单覆盖 | 已有方法或可复用工程 | 当前比较边界 |
| --- | --- | --- | --- |
| [原子重排](../directions/rearrangement/PAPERS.md) | MMH 与 CNN 分配、GNN/auction、PPO、路径与全息、HiPARS、PPM、Tetris/FPGA、AtomFlow | HiPARS 顺序/并行规划；SciPy 分配与相邻调度；MMH 两阶段匹配及同步搬运损耗预测；第三方 Tetris 行列规划；SB3 PPO | 1D/2D、相邻一步/长距离搬运、顺序次数/并行批次/各批最大位移之和分别计量；模型预计存活数与硬件实测分开 |
| [成像与读出](../directions/imaging-readout/PAPERS.md) | 传统检测、CAPS 重建、生成光镊、综述、单光子读出、连续测量不确定性、模糊聚类 | SciPy/skimage 检测；CAPS 投影与 C++ 重建；slmsuite GS/WGS | 占据检测、量子态读出、光场生成是不同任务；合成光子图像不等于 EMCCD 或实测数据 |
| [实验控制](../directions/control/PAPERS.md) | MOT RL、里德堡门、腔冷却、磁场回归、黑箱优化、QEC 反馈、超导门、资源控制、测量反馈、边缘硬件 | 六种现成优化器；作者冻结腔冷却策略；Pulser/QuTiP | 合成目标、装置仿真、作者随仓数据和新真实实验分开；控制反馈与离线解码分开 |
| [纠错](../directions/qec/PAPERS.md) | AlphaQubit、神经解码角色、GraphQEC、逻辑原子处理器背景、中性原子容错架构与解码、持续/meta RL 候选、QCOP 候选 | Stim/PyMatching 表面码；GraphQEC 作者 BB72 与 BP+OSD；中性原子作者归档权重推理与混合解码分析 | 码族、轮数、物理噪声与逻辑位数固定后才比较；归档权重推理与训练重建分别说明 |
| [编译](../directions/compilation/PAPERS.md) | RLIonS 离子搬运；PPO/GNN 优化 pass 选择 | RLIonS 作者测试；tket 固定 pass；复用作者 pass/奖励/搜索的 SB3 PPO/GINE 参考实现 | 离子阱搬运与电路改写分别计量；本地四族小电路、短训练与原文数据和预算不同 |

## 按算法整理复用关系

先用[跨专题方法选择](METHOD_SELECTION.md)确认任务能看到什么信息、何时作决定、如何衡量成本，再从下表找可复用的代码。

| 算法类别 | 共用内容 | 保留独立的内容 | 代码入口 |
| --- | --- | --- | --- |
| 匹配与搬运规划 | 二维分配与 Tetris 共用占据/目标和 SciPy 对照；分配与 Tetris 共用连续间距公式 | MMH 最长距离优先及损耗模型、SciPy 匹配成本、HiPARS 并行规则、Tetris 分批移动与多余原子条件、PPO 动作语义 | [重排目录](../directions/rearrangement/CODE_INDEX.md) |
| 强化学习 | 尽量复用 SB3/作者训练器；本方向共用回合评估和训练记录 | 各论文状态、动作、奖励、网络和终止条件；控制方向不直接导入重排环境 | [PPO 环境](../directions/rearrangement/scripts/ppo_environment.py)、[方法差异](../directions/rearrangement/scripts/ppo_method.py) |
| 图像重建与分类 | 同一校准集、测试集、阈值定义和误检/漏检统计 | ROI、Wiener、RL 去卷积、PSF 拟合、CAPS 的重建算子 | [成像公共协议](../directions/imaging-readout/scripts/detection_protocol.py) |
| 黑箱优化 | 目标函数、参数边界、调用预算、观测最优轨迹及推荐点真值得分 | random、simplex、DE、CMA-ES、PSO、Bayesian 的搜索实现，直接调用现成库；合成噪声目标与真实装置条件分开 | [优化适配](../directions/control/scripts/optimization.py)、[噪声对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md) |
| 纠错解码 | 相同形状的逻辑量、按 shot 统计错误 | 码构造、噪声模型、MWPM/BP+OSD/神经模型 | [错误统计](../directions/qec/scripts/decoder_metrics.py) |
| 电路变换 | 新旧编译任务共用去全局相位误差；自适应编译中的固定流程、搜索与策略共用原生门计数和同一批输入 | 图表示、奖励和停止条件留在编译环境；离子移动环境与电路 pass 不合并 | [公共计算](../directions/compilation/scripts/circuit_tasks.py)、[方法对照](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md) |
| 光场优化 | slmsuite 的 Hologram API、相同初相位与目标点 | GS/WGS 更新与未接入的生成网络；不混用检测错误率 | [光场实验](../directions/imaging-readout/scripts/run_hologram.py) |

这里的共用以“输入和指标相同”为依据，不以“都用了神经网络”或“都叫 PPO”为依据。论文特有的假设应留在环境或适配器内，否则共用代码容易悄悄改变研究问题。

## 阅读材料与实现状态

逐篇条目已经保留可复用源码、可实现部分、缺少条件、比较方式和来源版本。[单光子 Bayesian 读出](../directions/imaging-readout/BAYESIAN_READOUT_COMPARISON.md)已读预印本正文，但补充材料、亮态分布族、网络/训练设置和原始计数仍缺；不再按“只有摘要”描述，也不能据此称完整实现已具备。Resource-Aware 控制（`10.1002/qute.70483`）、Fuzzy Clustering（`10.1145/3847660`）的阅读范围与缺项分别查原报告，不能补写未取得的正文细节。综述与背景论文不拆成单一算法任务，候选论文继续保持候选。

[GraphQEC 的 CPU 推理对照](../directions/qec/GRAPHQEC_COMPARISON.md)用作者 BB72 权重跑了三个噪声点，原训练与统计预算仍有差距。跨论文理解仿真结果，可接着读[门保真度与泄漏](QUANTUM_GATE_METRICS.md)、[噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md)、[测量反馈与 GHZ](MEASUREMENT_FEEDBACK_GHZ.md)和[复现差距诊断](REPRODUCTION_DIAGNOSIS.md)。
