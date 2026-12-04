# 逐篇实现清单

共 36 篇，102 项运行记录（含本地模拟与分析）；完整复现 0 篇。

查跨方向的论文、方法和原文，可打开 [AI × 量子计算逐篇书目](docs/AI_QUANTUM_PAPERS.md)。本表按实现登记统计。

![从论文任务、作者方法和基线追到方向脚本与实际运行](docs/assets/guide-papers.svg)

来源：catalog/papers.json。正文摘录优先于旧筛选备注；候选论文仍为候选。

| 方向 | 篇数 | 当前状态 |
| --- | ---: | --- |
| [原子重排](directions/rearrangement/PAPERS.md) | 10 | 19 项运行记录；完整复现 0 篇 |
| [成像、光镊生成与读出](directions/imaging-readout/PAPERS.md) | 7 | 22 项运行记录；完整复现 0 篇 |
| [实验控制与自动优化](directions/control/PAPERS.md) | 10 | 40 项运行记录；完整复现 0 篇 |
| [纠错与神经解码](directions/qec/PAPERS.md) | 7 | 17 项运行记录；完整复现 0 篇 |
| [编译与调度](directions/compilation/PAPERS.md) | 2 | 4 项运行记录；完整复现 0 篇 |

状态分布：

- 配套基线已运行：5 篇。
- 作者工程部分已运行：10 篇。
- 参考实现已运行：15 篇。
- 尚缺实现条件：4 篇。
- 背景与综述：2 篇。
- 论文复现已核对：0 篇。

## 运行与分析记录

- [HiPARS 顺序/并行规划](directions/rearrangement/results/smoke-20261027-guarded.json)：14 条：10 次规划成功、2 次已满、2 次原子不足。 限制：只检查最终占据和原子守恒，未验证轨迹碰撞、损耗或硬件。
- [SciPy 最小费用匹配](directions/rearrangement/results/assignment-20261027/metrics.json)：7 个输入 × 2 种距离，保留原子不足输入；穷举小例核对最优费用。 限制：没有碰撞调度、连续波形或 CNN。
- [AAAI 2026 MMH 两阶段匹配](directions/rearrangement/results/minimax-20261027/metrics.json)：68 个输入 × 3 种方法：201 条已分配、3 条原子不足；三尺度各 20 个输入，MMH 平均最长距离 7.65/12.13/16.29 μm。 限制：本地 Bernoulli(0.75) 与矩形分配；不是作者初态。最大尺度 MMH 平均 15.32 秒、最慢 110.19 秒，未达到实时性能结论；本次仅分配，无全息网络、碰撞/损耗或硬件。后续间距与损耗预测单列于 rearrangement-minimax-transport。
- [MMH 与距离基线的同步搬运损耗预测](directions/rearrangement/results/minimax-transport-20261027/metrics.json)：复用三尺度 × 20 输入 × 3 方法的 180 条已存分配，5.364 秒完成后处理。MMH 模型存活比例为 87.98%/52.08%/26.04%，原文为 87.51%/91.12%/83.20%；保存逐原子距离、间距和存活预测。 限制：本地 Bernoulli(0.75)、矩形匹配和连续同步直线模型；不包含未选原子。中、大尺度本地 MMH 损失主要来自移动距离和步数项，预计存活数低于欧氏距离和对照。作者初态、TDH 目标与间距采样未对齐；未实现全息网络或硬件，预计存活数不是整阵列全成功概率。
- [SB3 PPO 重排参考实现](directions/rearrangement/results/ppo-20261027/metrics.json)：训练 8,192 步；留出 8 例随机策略 8/8 成功，确定性 PPO 0/8，未收敛。 限制：1D 参考环境，奖励未明确处有假设；未完成论文训练预算、2D 或硬件。
- [1D PPO 续训与原文对照](directions/rearrangement/results/ppo-comparison-20261027/metrics.json)：累计 73,728 步；旧/新确定性 PPO 均为 0/1,000；SciPy 定向匹配覆盖 8 规模 × 1,000 初态，成功 7,962/8,000。 限制：独立匹配不是作者 A*；随机选动作的 PPO 与随机策略均 31/32，仅作诊断；奖励语义、论文预算、2D 和硬件仍未补齐。
- [PPO 四组方法与原文对照](directions/rearrangement/results/ppo-method-20261027/metrics.json)：同一 73,728 步权重各追加 16,384 步；默认、一步 TD、argmax、两者结合四组确定性均 0/1,000，随机诊断分别 24/32、25/32、24/32、28/32。 限制：随机小样本只作诊断；原文奖励、软更新和训练细节未确认；各组新增仅 1–4 个完整回合，未完成原文预算、2D 或硬件。
- [五种传统图像检测方法](directions/imaging-readout/results/detection-20261027/metrics.json)：16 张校准图、32 张测试图；阈值仅在校准集选择。 限制：固定 PSF 非负线性拟合不是论文迭代 Gauss–Newton；输入不是论文 EMCCD 模拟器。
- [slmsuite GS / WGS](directions/imaging-readout/results/hologram-20261027/metrics.json)：3 种算法 × 2 种目标阵列，共 6 组相位优化。 限制：128×128 数值演示；未实现 U-Net、相机闭环或 SLM 实验。
- [CAPS 投影与 C++ 重建](directions/imaging-readout/results/projection-20261027/metrics.json)：与传统检测同一测试输入：512 位点、0 次误检/漏检。 限制：小型合成数据、已知 PSF/位置；未做自动标定、低间距算法或论文级精度比较。
- [六种现成优化器](directions/control/results/optimizers-20261027/metrics.json)：2 个函数 × 2 个种子 × 6 个方法，每组 64 次目标调用，共 1,536 次。 限制：合成函数对照；LILDE、AX、商业 JCM 和冷原子装置目标尚未接入。
- [作者腔冷却控制器](directions/control/results/cavity-20261027/metrics.json)：13 组冻结控制器各运行 2 回合，并重算作者数据摘要。 限制：小样本仿真，未重训；作者数据摘要不是新真实实验。
- [Pulser 脉冲与阻塞基线](directions/control/results/rydberg-20261027-r2/metrics.json)：理想单原子 π 脉冲优化及双原子阻塞检查通过。 限制：无噪声 MockDevice；没有论文 DRL 策略或真实门标定。
- [Stim + PyMatching](directions/qec/results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [作者 BB72 + BP/OSD](directions/qec/results/graphqec-20261027-r2/metrics.json)：3 个噪声点各 128 shots；p=0.005 时逻辑块错误 19/128。 限制：历史小样本 BP+OSD 运行；后续神经与传统解码对照见 qec-graphqec-comparison，历史数值保持原样。
- [tket 优化 pass](directions/compilation/results/tket-20261028-shared/metrics.json)：3 种 pass × 8 电路；去全局相位后 unitary 误差 < 1e-8。 限制：本条仅为固定 pass 基线；策略训练与搜索对照单列为 compilation-adaptive。
- [RLIonS 作者测试](directions/compilation/results/rlions-20261027/metrics.json)：5 个测试文件共 14 项通过，无跳过。 限制：离子阱平台；测试不等于完整策略训练或端到端编译复现。
- [Tetris 第三方行列并行规划](directions/rearrangement/results/tetris-20261027/metrics.json)：两种图案各五规模、每点 100 输入：985/1,000 计划与选中原子回放成功，15 原子不足；复用同输入 SciPy 顺序距离对照。 限制：第三方参考实现；只回放选中原子，不含多余原子清除、连续碰撞或硬件。采样量与目标选择细节未完全对齐论文。
- [Tetris 连续搬运后处理](directions/rearrangement/results/tetris-transport-20261027/metrics.json)：复用已归档的 985 份计划逐批插值：选中原子彼此最小间距均为 1 格；多余原子保留时 770 份发生零间距、215 份满足本地间距；运动段时间按原文 30 μs/格只换算移动段。 限制：后处理不重新规划；清除全部多余原子仅为软件假设；零间距是几何相交，未模拟碰撞响应或损耗；时间不含斜坡、清除与流水线。
- [Tetris 时间对照](directions/rearrangement/results/tetris-timing-20261027/metrics.json)：复用已归档 985 份计划按原文 §III 常数换算：顺序串行与 Tetris 同价总时间，紧凑 L=32 加速比 5.72、交错 L=32 为 1.89；五点总时间标度 0.622/0.473，原文 Fig.6 为 0.88(6)/0.65(1)。 限制：软件换算非 FPGA 实测；起始开销为求和上限未建模流水线重叠；每移动批次一次 35 μs 转移是本地约定；不含原子损耗与硬件成功率。
- [PPM 参考实现蒙特卡洛](directions/rearrangement/results/ppm-20261028/metrics.json)：按论文 §2 实现 PPM（reduced 匹配+对角罚、单转角规划、轨迹修正激活、最远优先同批调度）：交错 L=4 装配 96/100、L=8 65/97、L=16 12/99；紧凑与论文条件组仅 L=4 部分成功；成功子集步数/位移与原文拟合同量级。 限制：作者 PPM 源码未公开；轨迹修正与并行调度为本地明确约定，密度升高时成功率降至 0；不模拟连续波形、损耗与多余原子物理清除。
- [CNN 分配参考实现](directions/rearrangement/results/local-cnn-assignment/metrics.json)：SciPy Hungarian 标签 + 数位拆分编码 + 小型 CNN（MSE/Adam）：10×10 单位置准确率 57.62%、13×13 14.36%、21×21 7.95%；CNN 前向较 SciPy 求解快 3.2–3.7 倍，趋势与原文一致；本地数据集 2k–4k 远小于论文。 限制：数据集规模小 50–500 倍、CPU 训练轮数有限，准确率不可逐点比较；通道数与轮数论文未公布；不覆盖碰撞调度与硬件。
- [AI 全息图生成参考实现](directions/rearrangement/results/local-hologram-ai/metrics.json)：历史运行：旧教师没有自适应WGS权重、缺8×裁剪、未按相位型SLM评估；相位1.69 rad仅对应旧实现。不同光镊计时用了同一全零输入，撤回恒定开销结论。 限制：历史结果保留供排查；不能用于判断论文效果或constant-time-overhead。修正流程和新运行见 HOLOGRAM_AI_COMPARISON.md。
- [历史简化神经解码器参考运行](directions/qec/results/local-neural-decoders/metrics.json)：Stim 表面码 Z-memory 数据上四类神经解码器的数据规模扫描：本次 MLP 的测试 LER 随训练集增加而下降；最大集为 49/8000 个错误，同集 MWPM 为 61/8000。区间重叠，缺少配对统计和多种子重复，未确定稳定优势；其他架构误差仍较高，W8/W4 权重量化探针不能判断原文低比特结论。 限制：历史网络与作者结构不同，噪声仅 after-Clifford；原文最小训练集为 1e5，不能一概称为 1e6–1e7。旧 PTQ 量化轴错误且没有激活量化；采样为 OS 熵，未保存原始样本、权重或配对预测。GNN、QAT/剪枝和 Sycamore 未纳入此运行。
- [作者神经解码器 d3/10万 MLP 三种子](directions/qec/results/author-neural-d3-100k-20261102/metrics.json)：d3、10万训练样本、MLP三种子各100轮；seeds 17/29/43最终LER为1.784/1.794/1.778%，同批MWPM 1.590%，三种子均较差。 限制：仅MLP一个网格点；其余四模型、更大码距/数据量、QAT与Sycamore未做；MWPM为本地同数据参照。
- [作者神经解码器 d3/50万 MLP 三种子](directions/qec/results/author-neural-d3-500k-20261102/metrics.json)：三种子各100轮；seeds 17/29/43最终LER为1.522/1.504/1.522%，平均1.516%，同批MWPM 1.590%；三个配对比较的Holm调整p均>0.05，尚不能确认稳定优势。 限制：仅d3、MLP、ratio=.5一个原网格点；三种子共用50,000条final数据。相比10万点同时增加数据与计算量，不能单独归因于数据规模。完整网格、QAT/PTQ/剪枝与Sycamore仍缺。
- [原子检测算法对比（本地模拟）](directions/imaging-readout/results/local-atom-detection/metrics.json)：历史高斯模拟已运行：80ms总错误率GN/Wiener/RL/ROI为0.66%/0.86%/1.11%/1.56%；这是简化模型结果，不构成论文Fig.11复现。 限制：17px PSF与20px间距不重叠；本地相机常数、8校准/12测试图；缺SR和类别分母，旧CR参照公式未对齐原文；计时为均值。
- [RL-QEC 漂移频率正式对照](directions/qec/results/qec-rl-steering-20261028/metrics.json)：qec-rl-lab（子模块钉版）全文预算（1.8e9 周期/运行）漂移频率对照：周期 1000 改进 +0.13（引导优于固定），150 为 −0.28~−0.30，75 为 −0.89；定性复现论文临界频率存在性，本地临界值低于论文 ~1/150（模型学习常数不可对齐）。 限制：独立 Qiskit d=3 重建模型非 Willow；临界频率绝对位置不可逐点对照；须 OMP_NUM_THREADS=1 避免 Aer/OMP 段错误；解码器引导与自然漂移未覆盖。
- [六类优化器带噪合成目标对照](directions/control/results/optimizer-benchmark-20261028/metrics.json)：10/18D × 两档噪声 × 10 重复 × 六类方法，每组 400 调用，共 240 组、96,000 调用；10D 低噪声 PSO 推荐点真值得分均值 0.9382，18D 全部接近背景 0.15；观测虚高单独记录。 限制：独立合成景观与本地算法配置，非真实冷原子或论文排名复现；LILDE/AX/JCM 未接入；GP 长度尺度下界警告及高维负面结果保留。
- [PPO/GINE 自适应编译参考实现](directions/compilation/results/adaptive-20261028-r2/metrics.json)：3 个 seed 各训练 2,048 步，11 种方法共 715 条结果；训练后同分布/外推平均去门 45.47%/37.81%，两步搜索 50.52%/39.96%。 限制：本地小电路与短训练，策略偏向重复单一 pass；顺序单次计时不支持稳定加速结论。作者训练代码与数据未公开，未复现论文，无 QPU 实验。
- [四能级里德堡 IU/TU TRPO 参考实现](directions/control/results/rydberg-iu-20261028/metrics.json)：IU/TU 各两个种子、每组 128 回合，共 51,200 步；完整 Lindblad 重算最终四基态平均得分 0.500000/0.493026。IU 最终为零驱动，TU 泄漏 0.281808/0.323922，未学出有效 CNOT。 限制：短训练与本地动作/初始化约定，作者代码未确认；未对齐原文 25,000 epochs 或分段方案，无硬件实验。四基态与六实叠加态指标不能替代完整过程保真度。
- [里德堡 IU 零驱动原因分析与单因素对照](directions/control/results/rydberg-diagnostics-20261028/metrics.json)：复用归档模型与轨迹：最终 IU 两幅度动作均在 100 步触及零下界；每策略 32 回合随机执行仍无有效门。非零初值、去训练惩罚各两种子短训练均失败；原 TU 中途最高基态分数 0.562326/0.544351。 限制：定位了零脉冲的直接机制，未确定训练失败的唯一原因。仅两种子、128 回合；随机执行采用训练传播器，最终对照脉冲按完整主方程与原惩罚重算。事后截断不是学出的停止动作，基态与六实叠加态指标不是完整过程保真度。
- [里德堡同模型 CMA-ES 两目标脉冲搜索](directions/control/results/rydberg-pulse-search-20261029-restart1/metrics.json)：原始回报与四基态目标各两种子、每组 1,024 次评价，共 4,096 次。原始回报搜索偏向近零驱动；只优化基态得分达到 0.952200/0.997676，六实叠加态均分仅 0.362893/0.836064。高基态分数两条脉冲的原始回报仍低于零驱动。 限制：独立 CMA-ES 诊断，非 IU/TRPO 训练或论文复现。仅 20 维平滑脉冲族、两种子、固定 0.4 μs；未确定原训练失败的唯一原因或全局最优。四基态与六实叠加态不替代完整过程指标。首次服务中断记录另存，不计为成功运行。
- [里德堡 IU 首批更新与初始探索尺度对照](directions/control/results/rydberg-exploration-20261029/metrics.json)：原 IU 两种子首批惩罚项梯度范数为末端收益项的 16.36/10.63 倍。复用完整基线，仅将初始 Gaussian 标准差降至 0.3，首批越界动作分量由 32.02% 降至 0.078%；各 128 回合后仍无有效 CNOT，最终基态分数均为 0.5。 限制：仅首批普通 surrogate 梯度与两种子短训练，不代表全程自然梯度因果。探索尺度调整同时改变脉冲分布；物理幅度下界仍存在，原、新训练均无回合超过零驱动回报。seed 0 有微小驱动和泄漏，seed 1 严格零驱动。共 27,200 步含额外诊断 1,600 步；沿用原奖励、固定终点和完整 Lindblad 最终评分，仍非论文复现。
- [里德堡训练目标与完整逻辑通道分析](directions/control/results/rydberg-gate-objective-20261029/metrics.json)：复用14条旧脉冲与零驱动，补齐保留泄漏的过程与Haar指标。两条CMA基态高分脉冲的Fbasis=0.952200/0.997676，F_Haar仅0.249625/0.804310，原目标存在相位盲区。原IU和零驱动F_Haar=0.4。 限制：无新训练或脉冲搜索，原指标与奖励不变。假想理想控制位相位修正可达F_Haar=0.952473/0.997657，但额外操作未实现、未计代价，不替换原分数。该次未训练，新旧目标的后续对照见 control-rydberg-objective-training；Haar不是最坏输入保证，不评价作者未公开脉冲，论文仍未复现。
- [里德堡四基态与 Haar 目标等预算训练对照](directions/control/results/rydberg-objective-training-20261029-continued/metrics.json)：复用原 IU seeds 0/1，新 Haar 目标各训练 12,800 步、128 回合、16 次 TRPO 更新，其余配置不变。最终两种子仍为零驱动，Fbasis=0.5、Fe=0.25、F_Haar=0.4，各项配对差为0，完整门效果无改善。新目标随机训练回合共0/256超过零驱动新回报。 限制：只有两个种子短训练，替换目标也改变末端收益尺度，不能推断 Haar 目标无用或完整预算不能收敛。原观测、四态惩罚、初始标准差及最终策略比较标准不变，未实施相位补偿。首次 seed 0 完成后汇总序列化失败，修复后复用其模型，只新训 seed 1；两次墙钟为63.41/76.91秒，seed 0单独训练时间未保存。论文仍未复现。
- [里德堡固定旧脉冲后的实际追加控制](directions/control/results/rydberg-phase-correction-20261029/metrics.json)：复用两条旧 CMA 基态目标脉冲，分别追加 0.4 μs 受限控制。完整 Lindblad 重算后，seed 2/1 的 F_Haar 从 0.804310/0.249625 提高到 0.996068/0.924169，同总时长的降幅等待对照为 0.726761/0.244179。两条各搜索 512 次，共 1,024 次；没有新增 RL 训练。 限制：总时长从 0.4 增至 0.8 μs，泄漏从 0.002002/0.044797 增至 0.003307/0.061536；原始回报从 0.147504/−1.884141 降至 −1.727881/−3.943457。完整门效果改善，但额外激发成本没有解决原奖励偏向零驱动的问题。仅两条固定输入、一个优化器种子，不代表鲁棒性、硬件实现或论文 IU/TRPO 复现。 完整/快速 F_Haar 最大差 3.480e-7，期望辐射次数不是发射概率。
- [里德堡修正尾段的缩时与代价对照](directions/control/results/rydberg-correction-cost-20261029/metrics.json)：参考 RydOpt 的时长筛选和 SchusterLab 的占据正则思路，复用两条旧输入，完成三档尾段、两种目标共 12 组、3,084 次评价。seed 1 的最短达标尾段为 0.32 μs，总时长由 0.80 降至 0.72 μs；其中仅优化 Haar 的结果为 F_Haar=0.924404、泄漏=0.061171、额外占据惩罚=1.574294，旧值为 0.924169、0.061536、1.841716。seed 2 没有同时满足保真度、泄漏和占据条件的缩时结果。 限制：seed 1 只是相对旧修正的小幅改善，泄漏仍约 6.12%；seed 2 的 0.32 μs 代价目标保持 F_Haar=0.995899，但泄漏 0.003419 仍高于旧值 0.003307。0.24/0.16 μs 的全部结果均未达标，代价目标也未稳定胜过 Haar 目标。只比较两条固定输入和一个优化器种子，预设权重与容差是本地选择，不代表最优时长、鲁棒性、硬件结果或论文复现。
- [里德堡 Haar 训练收益与占据代价对照](directions/control/results/rydberg-training-tradeoff-20261030/metrics.json)：参考 RL4qcWpc 的分项加权思路，比较 Haar 门目标下占据权重 0、0.1、0.3、1，各两个种子、每组 128 回合；权重 1 的两组复用旧训练，其余六组新增 76,800 步。最终 7/8 组为零驱动、F_Haar=0.4；权重 0 的 seed 1 为 0.399033、泄漏 0.004837，完整门效果没有改善。 限制：旧较好脉冲在权重 0.1 下已比零驱动奖励高，但训练未找到它。即使权重为 0，只有 3/256 个随机回合略胜零驱动，最终仍无有效门。奖励排序改善不等于探索成功；额外占据惩罚不足以单独解释此次失败。两种子短训练不能确定唯一原因或推断完整预算表现，仍非论文复现。
- [里德堡从好脉冲起步的残差训练对照](directions/control/results/rydberg-warm-start-20261030/metrics.json)：参考 Residual Policy Learning 的固定基准加残差结构，完成好脉冲／零脉冲 × 初始探索标准差 0.03／1 × 两种子的 8 组对照，各训练 128 回合。好脉冲配合小幅探索，最终完整门 F_Haar 从 0.804310 提高到 0.974731/0.962333；其余六组最终约为 0.4。总时长仍为 0.4 μs，真实衰减与有限相互作用保持开启。 限制：两组改善结果的泄漏从 0.002002 增至 0.022721/0.024328，占据代价从 2.486242 变为 2.608050/2.538505。只覆盖一个旧脉冲、两个种子和短训练，未证明鲁棒性或最优探索尺度。全部配对组均使用 25 维含时间观测和零初始化均值末层，旧 24 维训练仅作历史背景。旧脉冲所在成功搜索共 4,096 次评价，选中组 1,024 次；这些成本不包含在本轮 102,400 步中。作者训练代码未确认，仍非原论文 IU/TRPO 复现。
- [里德堡末端泄漏惩罚的配对训练对照](directions/control/results/rydberg-leakage-20261030/metrics.json)：复用上一轮两条好脉冲，完成原目标与新增末端泄漏惩罚（λ=0/10）、各两个学习种子的八组对照。λ=10 在四个配对中均比原目标减少泄漏 9.8%–20.8%，完整门 F_Haar 略有提高；最低泄漏为 1.2829%，对应 F_Haar=98.1963%。所有组均保住起点门效果，但没有一组达到预设的“泄漏减半”。 限制：两条起点来自同一旧 CMA 脉冲，各组仅 128 回合；λ=10 和容差均为训练前固定的本地选择。原目标与新目标各 0/4 组同时达标，占据代价 P 未一致下降；末端残留主要为里德堡态。旧搜索与上一轮训练成本单列，未研究独立起点、长预算、器件误差或硬件；仍非原论文 IU/TRPO 复现。
- [里德堡泄漏改善的新增种子稳定性对照](directions/control/results/rydberg-leakage-stability-20261030/metrics.json)：固定原设置新增学习种子 2–5，两条起点 × λ=0/10，共完成 16 次训练、204,800 步。八个新配对的泄漏均下降，相对降幅 14.44%–38.74%；其中 7/8 同时保住门效果，6/8 的 F_Haar 严格不下降。origin0／seed5 的 F_Haar 从 97.6455% 降至 97.1196%，下降 0.526 个百分点，超过预设 0.2 个百分点容差。因此不能认定泄漏与门效果的联合改善在新种子中一致重复。 限制：只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。
- [里德堡每步保真度保护与泄漏取舍](directions/control/results/rydberg-fidelity-guard-20261031/metrics.json)：在已查看的两条起点、学习种子 2–5 上，新增八组“λ10 + 保真度保护”训练，并只读复用原 λ0/λ10 基线。此前退步最明显的 origin0／seed5，完整门 F_Haar 从 97.1196% 提高到 98.0397%，但泄漏从 1.2871% 增至 1.5753%。按原标准，相对 λ0 同时降低泄漏并保住门效果的组数从无保护的 7/8 降到 4/8；八组泄漏全部高于无保护 λ10。每步 F 不下降没有带来更好的最终联合表现，不建议直接替换原训练。 限制：本轮八组最终 F 均高于各自起点，但保护规则只约束固定仿真中的确定性快速传播 F，不保证优于另一条训练轨迹；相对 λ0 仍有两组超过 0.2 个百分点的下降容差。已见种子上的诊断后改进不能作为未见种子稳定性测试。两条起点同源、每组仅 128 回合；未覆盖独立起点、物理扰动或硬件。此规则不是 CPO，实现与原文仍有差异，论文复现状态不变。 新增保护评估136次／13,600段，不是等总计算量比较。
- [中性原子作者权重解码重算](directions/qec/results/neutral-atom-decoding-20261101-r2/metrics.json)：十配置共100模型，四轮d=3/5存储；12项LEPR、6项码距抑制比与作者归档输出一致。d=5 MLE/ML/Hybrid分别1.0790/0.7041/0.6228 %/轮；d=3分别1.8232/1.3317/1.3346 %/轮，混合略逊于纯神经集成。逐配置与逐记录输出完整保存。 原cells重画Fig. 2d，Bare ML/ML w loss对应Hybridbare/Hybrid，d3图值按象限先换算；派生PNG/SVG/JSON保存在同结果目录paper-figure-2d/，无新推理。 原cells 3/25/26/27重画Fig. 2e，完整曲线、原样图与仅修正d3 MLE区间引用的图保存在paper-figure-2e/；复用已有预测，无新推理或采样。 限制：仅归档权重推理，无训练或新模拟采样；MLE从作者缓存读取，未运行求解器。归档与正式版配置不同；纯ML d5为0.7041%，正式版为0.71%。未独立确认全部训练划分，d3象限记录不视作独立shots。Fig. 2e原区间名义覆盖率65.865%，原d3 MLE阴影误引用d5，修正版不改点值；作者NumPy为1.22.4、本机1.26.4；尚未在作者版本重做并列值排序，正式版逐点值未取得。ED8a新采样单列qec-neutral-atom-rounds；ED8b尚未完成。
- [中性原子解码集成收益与成本](directions/qec/results/neutral-atom-decoding-cost-20261101-r2/metrics.json)：固定checkpoint前缀K=1/2/5/10，无新训练。K5相对K10模型存储减半，两配置两遍的CPU单条热调用下降；d5 Hybrid LEPR从0.6228升至0.6633 %/轮，d3从1.3346降至1.3298 %/轮，未证明稳定优势。全部两遍耗时与IQR保留。 限制：本地固定前缀扩展，未重复随机子集；成本只测d5-X和d3-X-ll。批量计时波动，含单块测量；RSS不是模型字节。MLE只用缓存，未测完整MLE/Hybrid在线成本；归档与正式版差异和原部分复现状态不变。
- [Snowflake 逐轮解码与 FM(UF) 小网格对照](directions/qec/results/snowflake-stream-20261101/metrics.json)：直接调用作者 localuf，在 p=0.005、d=3/5 上各跑三条连续流；每 d 轮逻辑翻转频率相对 FM(UF) 低 14.53%/27.39%，本机 Python 仿真更慢。短流 42 次调用中有 7 次非零底层图边输出；正式模拟共 202.195 秒。 限制：作者代码小网格复跑，非全篇复现；连续流不能套独立 shot 区间。UF 对象集合遍历不由已记种子完全固定；timestep 与注释存在差异。未跑 FM(Macar)，未接入原子丢失或硬件反馈；墙钟含采样和真值统计，非在线响应延迟。
- [晚到丢失标记的有限逐轮模拟](directions/qec/results/delayed-loss-20261101/metrics.json)：Clifft/Stim 四轮重复码，三个固定种子共 60000 shots；无 herald 与有 herald 分别错 878/859 次，修复 137、破坏 118，配对收益区间跨零。完整历史下等待至标记到达恢复离线答案；提前提交后的修订单独保留。 限制：本地有限 Bayes 扩展，非中性原子论文或 Snowflake 适配；准确 herald、单原子丢失、仅 X 错，未包含真实探测、有限窗口或硬件。精确表指数增长；外层 time 因 sysctl 权限返回 1，独立模拟退出码未捕获，见 execution-notes.json。
- [等待丢失信息的下游存储代价](directions/qec/results/waiting-cost-20261101/metrics.json)：复用已有有限重复码数据，解析扫描有效翻转、不可恢复丢失与等待组合；分别报告提前释放和共同截止，保留样本与精确模型结果。 限制：本地任务层敏感性分析，非新增物理等待电路。样本收益区间跨零；真实 herald 到达、反馈截止与有效逻辑存储参数缺少，假设时间预算不能解释为装置上限。
- [晚到丢失标记的新种子稳定性模拟](directions/qec/results/delayed-loss-stability-20261101/metrics.json)：原固定模型，seed 104–113 各 20000 shots 全保留；有无标记同批比较，九个种子改善、一个退步。旧样本单列，未改变解码器。 限制：本地四轮重复码精确 Bayes，非中性原子硬件或论文复现。准确 herald、固定到达、全历史与单中心位丢失；新进程退出 0，旧独立退出码未知保持原样。
- [等待丢失标记的收益与采样波动](directions/qec/results/waiting-stability-20261101/metrics.json)：复用新旧样本；新 200000 shots 的错误率由 1.5585% 降至 1.4990%，配对收益 0.0595 个百分点，95% 区间 [0.031974,0.087026]。补充固定模型重复概率与原等待网格，保留等待后负收益。 限制：本地采样稳定性与解析通道研究；平均小收益不保证每批改善。区间逐条件且不含通道参数误差，额外存储可抵消收益；缺真实到达与逻辑存储标定，非设备实时或论文结果。
- [中性原子论文 ED8a 轮数仿真](directions/qec/results/neutral-atom-rounds-20261101/metrics.json)：按论文描述的p=0.006旋转CSS表面码与普通MWPM，d=3/5/7/9、1–20轮共80点、2560万shots；20轮相对4轮的相邻码距抑制比变化为−15.35%、−17.99%、−19.37%。总墙钟609.52秒，峰值RSS约111.31 MiB；保存电路、整数计数和逐点区间。 限制：ED8a未完整重现：原图d3/d5在4→20轮基本持平或略升，本地下降且绝对水平偏低；另两组较接近。原文约17%是抑制比下降，不是改善，具体数值与读图容差见paper-comparison/comparison.json。作者电路、精确原值、DEM/匹配配置、shots/seed/版本未取得；本地时间边界保留，偏差原因未定位。读图范围不是统计区间，本地区间逐点而非同时区间。无丢失、训练或神经/MLE比较，不代表ED8b。未保存原始shots；墙钟不是实时延迟。
- [GraphQEC 作者神经网络与 BP+OSD 对照](directions/qec/results/graphqec-comparison-20261102/metrics.json)：BB72、5 轮，三点各 1024 shots；按作者每逻辑位每轮错误率公式从整数计数重算，三点神经方法均优于 BP+OSD。 限制：CPU 递推移植，未与 CUDA 对照；样本未达作者停止预算，ZX/Z 非配对。不是整篇复现。
- [RLIonS 作者归档结果表重算](directions/compilation/results/rlions-author-table-20261102/metrics.json)：100 个问题、每时间预算 50 次 shuffle，复用作者 RL、启发式与 SAT 数据。 限制：时间为作者归档；本机仅聚合，非新策略编译。没有策略权重和原预算训练。
- [连续测量集成网络作者验证集推理](directions/imaging-readout/results/ensemble-author-validation-20261102/metrics.json)：作者 8000 条验证轨迹与原权重；验证集参与作者模型选择，独立测试另行运行。 限制：不能代替独立测试或全部论文任务；单网络与集成的参数误差、区间与选择条件见报告。
- [鲁棒门两能级原损失训练](directions/control/results/robust-qubit-20261102/metrics.json)：原两能级模型、10000次Adam与矩形基线。 限制：正文重建；积分器、学习率和种子本地确定，未三能级/DRAG。
- [连续测量集成估计原独立测试](directions/imaging-readout/results/ensemble-author-test-20261102/metrics.json)：作者40万测试轨迹、single/ensemble权重与Bayes基线。 限制：原权重推理；统计下界另有运行，未重训或完成其他噪声任务。
- [MOT 仿真兼容移植短运行](directions/control/results/mot-smoke-20261102/metrics.json)：作者查表环境、生成器和 DDPG 移植，20 预热与20训练回合。 限制：完整预算训练仍在运行，短运行只确认方法可执行。
- [MOT 原预算 DDPG 完整训练](directions/control/results/mot-full-20261102/metrics.json)：作者release预算：25,000步预热+1,500,000步/60,000更新；最终10次评估均值6.206，本地固定参照3.079。 限制：PyTorch移植非作者TF1轨迹；单一seed和10次评估；本地参照不随隐藏偏移调整；Fig.5漂移与三输入未做。
- [测量反馈 GHZ4 五次更新](directions/control/results/measurement-ghz4-benchmark512-20261102/metrics.json)：原测量模型和 recurrent PPO 的512环境短运行。 限制：5次更新，未达到20000更新；结果不及零反馈本地参照。
- [BHM 解析固定反馈与尺度扫描](directions/control/results/measurement-fixed-feedback-20261102/metrics.json)：Wu 等固定反馈解析方向，N3/4、U0/5和三种尺度。 限制：本地初态和归一化；未实现原贝叶斯优化，不能与不同条件PPO直接排名。
- [GHZ4 测量反馈 20,000 次更新](directions/control/results/measurement-ghz4-full-20261102/metrics.json)：512环境、20,000更新；最终能量-2.9902/保真度0.4982，零反馈-3.0/0.5，反馈收益未实现。 限制：CPL GHZ4在γT=.6为99.79%；本地按1.2训练，终点49.8160%，未超零反馈。dt=.2、初始权重、动作和沿用BHM训练配置为本地选择，作者策略/基线缺失。
- [BHM U=0 测量反馈 20,000 次更新](directions/control/results/measurement-bhm-u0-full-20261102/metrics.json)：512环境、20,000更新，γT=1.2；1000条最终测试E−6.238104/F90.4934%。CPL论文γT=.6的E约−6.46/F99.26%，本地时长两倍仍未达到；同时间中点F0.7413%。 限制：本批沿用旧v1时长，未按CPL短时限重训；单种子，ensemble=32不明；边界、初态和动作含本地约定。paper-comparison保留CPL读图曲线，仍缺作者原始数据、固定尺度；其他相互作用未完成。
- [BHM U=0 PPO 与解析固定反馈同条件比较](directions/control/results/measurement-bhm-u0-fixed-comparison-20261103/metrics.json)：复用最终PPO的1000条测试，三预设尺度各1000条，执行裁剪与不裁剪分别报告；PPO能量−6.238104，三种同边界固定反馈为−0.143086/−1.800974/−1.062239。 限制：本批γT=1.2的本地解析重建及预设尺度、首步alpha=0；不裁剪项不共享PPO动作边界。CPL U0终点为.6，不能将本表当原图复现。未选最好尺度、未执行Wu BO；作者尺度和原始数据缺失，不能确认论文速度比。
- [微波 qudit 三点数值优化](directions/control/results/qudit-snap-20261102/metrics.json)：原15维闭系统的三角度SNAP标签优化与传播步长对照。 限制：未训练MLP/MoE/MR；spline、单位、初猜和投影指标的本地约定单列。
- [连续测量估计的有偏统计下界](directions/imaging-readout/results/ensemble-author-crb-20261102/metrics.json)：复用作者40万测试轨迹及旧Notebook的Fisher和偏差梯度过程。 限制：标准差下界与RMSE下界分列；零失谐不可辨识，未重训。
- [作者成像模型全尺寸短跑](directions/imaging-readout/results/author-detection-grid40-smoke-20261102/metrics.json)：1024²像素、40²位点，5/20/80ms，每点2校准加3测试；包含条件FP/FN、振幅与成本。 限制：小样本；公开配置未确认与论文相同，GN本地重建，SR使用已知相位。
- [作者PSF与图像生成响应比较](directions/imaging-readout/results/author-psf-diagnostic-20261102/metrics.json)：无噪声比较41/81窗口、完整光学响应与GN振幅偏差。 限制：诊断本地运行条件，不构成论文算法排名或作者代码错误判定。
- [成像模拟器遍历优化比较](directions/imaging-readout/results/author-simulator-equivalence-20261102/bounded.json)：两种图像尺寸同种子图像及占据标签逐位一致；保留原始与优化耗时。 限制：仅本次两个配置；浮点下溢范围外省略循环，不更换物理模型。
- [原子检测完整Fisher矩阵重建](directions/imaging-readout/results/author-fisher-refined-20261102/metrics.json)：240剂量、NN/SN/AN与中心空/占据；公开光学配置下重建25参数Fisher矩阵。 限制：公开配置未确认原论文一致；高斯分类近似不等于普遍错误率下界。
- [标签噪声训练权重原测试](directions/imaging-readout/results/ensemble-label-noise-20261102/metrics.json)：作者标签噪声权重在40万干净测试轨迹上的误差，与作者日志及干净Bayes比较。 限制：冻结权重；未重训，Bayes未使用噪声标签；其余任务另列。
- [双参数Bayes原缓存与RMSE口径](directions/imaging-readout/results/ensemble-bayes-2d-cache-20261102/metrics.json)：重算作者1600万条双参数Bayes预测，原向量误差与每分量误差并列。 限制：未重跑UltraNest；公开代码网络/Bayes分母不同，缺少匹配网络权重，不能判断方法排名。
- [时间抖动训练权重原测试](directions/imaging-readout/results/ensemble-feature-noise-20261102/metrics.json)：原40万含噪轨迹、作者含噪训练权重；网络误差与日志吻合。 限制：冻结权重；Bayes沿用无噪声似然，100/500积分分别保留，未重训。
- [集成与Bayes后验分布对照](directions/imaging-readout/results/ensemble-posterior-20261102/metrics.json)：原示例后验重叠系数及每失谐前100条的完整曲线。 限制：前100条对应Notebook；论文随机选择未给种子，整条曲线无作者数值缓存，未重训。
- [对抗训练集成原含噪测试](directions/imaging-readout/results/ensemble-adversarial-20261102/metrics.json)：原40万条含噪轨迹上比较干净训练single、FGSM集成及同输入Bayes。 限制：作者权重推理，未重训；缺原Fig.6数值，Bayes使用无噪声似然。
- [集成不确定性分解与PIT校准](directions/imaging-readout/results/ensemble-uncertainty-20261102/metrics.json)：五档抖动各40万轨迹，分开预测方差与估计误差，并重算干净PIT分布。 限制：作者交互随机状态未知，无原分布外/校准数组；PIT不是中心区间覆盖率，未重训。
- [固定Rx连续门族原损失训练](directions/control/results/robust-gateset-full-20261102/metrics.json)：连续角度、10000次更新及61×81网格，与矩形脉冲同条件比较。 限制：均值误差仍高于论文所述约1e−5；原平均分布未知，三能级与其他基线未完成。
- [正式版 GRAPE 与神经脉冲五档对照](directions/control/results/robust-grape-full-20261102/metrics.json)：两能级60段GRAPE五档λ与一条神经脉冲联合训练50000次；训练区间内神经原损失更低、保真度更高，λ增大更平滑但控制变差。 限制：每档仅一条轨迹，原文按档多次重复；联合更新与本地预算不能作方法排名；全网格外推误差大。
- [集成网络INT8精度与存储对照](directions/imaging-readout/results/ensemble-quantization-20261102/metrics.json)：作者40万条测试上运行动态INT8，分开张量载荷、序列化体积与推理时间。 限制：作者统计遗漏打包权重；本机qnnpack更慢，不能外推论文机器性能；未重训。
- [光机械原轨迹ABC估计](directions/imaging-readout/results/ensemble-optomech-abc-20261102/metrics.json)：作者算法在原20000条测试上运行；MAE与RMSE分别统计，保留原直方图边界行为。 限制：本地显式随机种子；光机械CNN权重缺失、训练标签符号不一致，不能完成方法排名。
- [AtomFlow作者控制器功能仿真](directions/rearrangement/results/atomflow-cpu-compatible-20261102/metrics.json)：11项原C++测试通过；五组图像填满目标，保留无暂存区89/96的部分完成案例。 限制：本地FIFO/burst功能适配，无周期时序/背压/资源估计；CPU总时间不与FPGA延迟排名。
- [AlphaQubit公开Pauli+短预算训练](directions/qec/results/alphaqubit-diagnostic-20261102/metrics.json)：原d3、25轮数据前缀，完整尺寸循环Transformer训练1024步；测试507/2048错。 限制：无原SI1000预训练和完整Pauli+微调；全零预测仅本地参照，原MWPM-Corr基线尚缺。
- [SNAP标签到MLP训练小规模运行](directions/control/results/qudit-snap-learning-profile-20261102/metrics.json)：24个原模型数值标签，19/2/3划分；50epochs和一批物理微调，测试网络误差仍高。 限制：仅MLP848；未达原10000标签、架构搜索及微调预算；单位、网络宽度、划分等本地约定单列。
- [SNAP 10,000 标签与三种网络](directions/control/results/qudit-snap-learning-10000-20261102/metrics.json)：10,000标签、50点平滑、三网络50 epochs与10轮物理微调；微调后MoE平均平方误差0.00311最低，MLP最大0.0704最低。 限制：每架构一条轨迹，无100架构搜索或量化；蒸馏另列；原文投影保真度公式与选中层宽未取得，不能与Table 1直接排名。
- [SNAP MoE→MLP 知识蒸馏](directions/control/results/qudit-snap-distill-20261102/metrics.json)：10,000线性角度教师标签；848与6,368参数学生同预算对照，KD平均平方误差0.01774/0.00397，同宽基线0.02343/0.00697。 限制：两臂均无物理微调；无同宽已微调对照、100架构搜索与Table 1层宽；教师为本地MoE。
- [SNAP 缩减版 MLP 架构搜索](directions/control/results/qudit-snap-search-20261102/metrics.json)：12个生成配置、50 epochs监督；3,304参数（64/8/64）平均平方误差0.00572最低，但最大0.231；单层网络明显更差。 限制：仅12配置，搜索阶段无微调；测试物理误差Pareto仅作事后探索，后续微调与新角度评估另列。非原文100配置/11 Pareto，不能与Table 1直接排名。
- [修正AI全息物理流程训练](directions/rearrangement/results/hologram-ai-corrected-20261102/metrics.json)：8倍扩展/裁剪、WGS教师、相位型评估；相位std为0.3058 rad，仍未重现原效果。 限制：缩小网格和静态数据；作者网络配置与局部位置误差协议未知，计时不代表等质量端到端加速。
- [Fourier U-Net全息训练与WGS对照](directions/rearrangement/results/fourier-hologram-diagnostic-20261102/metrics.json)：共同静态数据上两网络200epochs完成；均匀度与原文差距大，保留训练失败。 限制：原数据规模、光斑/网络配置未对齐；动态400/900光镊和监督CNN比较尚缺。
- [作者腔冷却 Fig.4 完整冻结策略仿真](directions/control/results/cavity-full-20261102/metrics.json)：45组各1000回合，同测试种子重新执行；六类中间数组及原统计与作者归档完全一致。 限制：已重现修订仓库Fig.4；未重新训练或搜索参数，同种子结果不是独立泛化测试。
- [作者成像模型完整曝光比较](directions/imaging-readout/results/author-detection-full-20261102/metrics.json)：12档曝光、240校准帧和1200测试帧，完成八方法条件FP/FN、振幅、方差与耗时比较。 限制：公开配置未确认为原文配置；GN本地重建，NPR使用已知相位；论文完整算法排序尚未重现。
- [作者帧上的 Wei 相位估计对照](directions/imaging-readout/results/author-phase-detection-full-20261102/metrics.json)：12档曝光、同一批帧，比较图像定相SR与已知相位NPR；50ms起两者一致，低曝光少数帧偏半格。 限制：参考点、搜索范围与阈值为本地设置；公开相机配置未确认；CPU耗时不能与原文SR时间直接比较。
- [相关作者 HLS 图像重建功能仿真](directions/imaging-readout/results/hls-projection-author-20261102/metrics.json)：7 组独立归档输入、5372 位点与原 CPU-opt 一致到约百万分之几；归档投影和舍入另作诊断。 限制：源码指向后续 DAC 版本；没有占据真值，未复现 FPGA 时序/资源。40x40 两目录重复；本地误差容限不是论文标准。
- [QRM 四象限移位功能与失败诊断](directions/rearrangement/results/qrm-functional-20261102/metrics.json)：七规模共 700 个输入；大规模填充接近 99% 但无一次完全填满，保留全部移动与失败。 限制：手动启用规则为本地补定；足量失败样本增加到 64 次仍有空位。原 HLS 延迟和资源结果未重现。
- [持续/元 RL 论文的平稳 MWPM 基线](directions/qec/results/adaptive-rl-stationary-20261102/metrics.json)：d3 三轮、p=0.004，十种子 30 万评分窗，逻辑错误率 1.16%；原表 1.14%。 限制：精确作者噪声电路未取得；未实现 CMDA、漂移条件和消融。批量摊销不是独立窗口响应。
- [鲁棒门的两能级复合脉冲对照](directions/control/results/robust-composite-20261102/metrics.json)：3/4/5段、各三种子搜索完成；按训练损失选取，独立网格比较原损失及补充过程指标。 限制：等长脉冲、幅相边界及DE/L-BFGS-B预算为本地设置；不是Fig.16原配置复现，未包含三能级或DRAG。
- [SNAP 三配置微调：历史测试选模](directions/control/results/qudit-snap-search-finetune-20261102/metrics.json)：按旧测试物理误差选出三配置，各50 epochs监督和10轮物理微调；旧测试平均平方误差0.003088/0.002997/0.003337。 限制：架构选择与报分共用旧1000测试角度，不是独立泛化评估。历史文件保留；物理微调直接最小化门误差，原文件称其使用平滑标签的说明有误。
- [SNAP 开发集选模与新角度评估](directions/control/results/qudit-snap-dev-selected-final-20261103/metrics.json)：按开发MSE选三配置，固定10轮物理微调；1000个新角度的平均平方trace误差0.003459/0.003179/0.002512，较各自微调前降低41.1%/55.8%/65.9%。 限制：全部三配置均报告，不据新结果再选模型；新旧角度上的排名不同。仅12候选配置中的局部训练，非原100配置/11 Pareto；单位、投影公式等差异保留，量化未完成。
- [GHZ4 从训练早期保持反馈探索](directions/control/results/measurement-ghz4-early-exploration-20261104/final-comparison/comparison.json)：单种子、β标准差下限0.3，从随机初始化完成20,000次更新；最终模型交叉测试仍未解除保初态停滞。完整比较与原始结果见测量反馈报告。 限制：本地探索机制研究；20,000更新预算借用BHM表S2，精确Born为本地有限步修正。作者GHZ步长/超参数、ensemble32、首步输入、动作边界与选模仍不齐备。
- [k-agents 四类合成结果判断输入](directions/control/results/k-agents-synthetic-20261105/metrics.json)：复用 Patterns 作者归档生成输入、图像与待评估请求；实际完成情况、计数和模型判断状态见运行文件。 限制：仅结果判断模块；尚未取得 accuracy。历史模型退役、可用视觉接口待配置，环境为本地重建；保留共振拟合异常及原图分母缺口。
- [自旋自动调参：作者 Rabi chevron 离线重算](directions/control/results/spin-rabi-chevron-20261106/metrics.json)：固定作者示例的共振定位；结果、采样轴说明从原文件读取。 限制：单示例作者数据离线分析；不是全论文仿真、Table 1 拟合或全部调参运行统计，正式图映射未确认。
- [自旋自动调参：作者振荡拟合与归档计时](directions/control/results/spin-summary-20261106-v2/metrics.json)：沿固定作者 Notebook 重算指定拟合及全部归档计时；结果从原文件读取。 限制：作者实测数据离线分析；保留非有限协方差、补测与替代拟合，正式 Table 1 映射及计时差异未解，不是完整仿真复现。
- [atommovr 图 4：作者归档成功率重算](directions/rearrangement/results/atommovr-fig4-author-20261106/metrics.json)：从逐次填充率重算成功率并按原图定义重绘，数值和运行信息从原文件读取。 限制：作者数据离线重算，没有新采样；原始 seed、生成提交与完整参数序列化仍缺失。
- [atommovr 图 4：原预算新仿真与作者归档对照](directions/rearrangement/results/atommovr-fig4-20261106/metrics.json)：固定作者代码，完成图 4 全网格采样和最终对照；主要趋势复现，逐点差异从原结果与报告读取。 限制：只完成选定的图 4；原始 seed、生成版本与依赖未知，不能称逐点一致或统计等价。共享初态且重采导致不完全配对；sufficient_rate 不能作为纯初态数量统计。
