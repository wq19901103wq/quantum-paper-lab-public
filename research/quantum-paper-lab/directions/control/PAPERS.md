# 实验控制与自动优化：逐篇实现状态

40 项运行记录；完整复现 0 篇。共享基线运行不代表论文方法已实现。

![实验控制与自动优化的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`0c04ab41242a3a665f7cf82e8368cfd2652442ace7d52a0830a988a951c016ca`

## Reinforcement learning in cold atom experiments

[论文](https://www.nature.com/articles/s41467-024-52775-8) · `https://www.nature.com/articles/s41467-024-52775-8`

平台：中性原子 MOT。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。作者MOT查表环境、H5生成器及DDPG已移植运行；原预算训练完成（25,000步预热+1,500,000步、60,000次更新），最终10次评估平均奖励6.206，本地固定参照3.079。

运行记录：

- [MOT 仿真兼容移植短运行](results/mot-smoke-20261102/metrics.json)：作者查表环境、生成器和 DDPG 移植，20 预热与20训练回合。 限制：完整预算训练仍在运行，短运行只确认方法可执行。
- [MOT 原预算 DDPG 完整训练](results/mot-full-20261102/metrics.json)：作者release预算：25,000步预热+1,500,000步/60,000更新；最终10次评估均值6.206，本地固定参照3.079。 限制：PyTorch移植非作者TF1轨迹；单一seed和10次评估；本地参照不随隐藏偏移调整；Fig.5漂移与三输入未做。

可复用源码：

- [RL coach for MOT](https://github.com/MPI-IS/RL-coach-for-MOT/releases/tag/1.0)（作者源码；许可：Apache-2.0）：论文 Code availability 指向这个 1.0 发布版本，包含模拟 MOT 的强化学习训练与评估代码；不提供真实实验装置的在线访问。

可实现部分：从作者 1.0 发布版本的模拟 MOT 环境与已有训练/评估入口开始。

缺少的条件：发布代码与正文预热、噪声、插值和评估安排存在差异；不是原TF1权重的数值对照，仅一个seed和10次评估；本地参照不随隐藏偏移调整；Fig.5漂移与三输入生成器未完成。

比较方式与限制：原子数、温度、扰动恢复和训练成本；仿真与真机分别报告。

来源与版本：

- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Experimental system；Implementation of the control；Fluorescence imaging；RL algorithm
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Training of the agent；RL algorithm；Scheduling
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Evaluating the agent’s performance；Standard MOT operation mode；Generalization to unfamiliar situations
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Increasing action space dimension
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Reward function engineering
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Sim-to-real transfer
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Continued learning for long-term stability
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：MOT simulation
- [Nature Communications 正式 HTML，2024-10-02，DOI 10.1038/s41467-024-52775-8](https://www.nature.com/articles/s41467-024-52775-8)：Discussion；Data availability；Code availability
- [归档摘要；未必与正文摘录版本一致](https://www.nature.com/articles/s41467-024-52775-8)：Abstract（归档文本）

## Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning

[论文](https://arxiv.org/abs/2605.04628) · `arxiv:2605.04628`

平台：中性原子里德堡门；数值控制。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。在已查看的两条起点、学习种子 2–5 上，新增八组“λ10 + 保真度保护”训练，并只读复用原 λ0/λ10 基线。此前退步最明显的 origin0／seed5，完整门 F_Haar 从 97.1196% 提高到 98.0397%，但泄漏从 1.2871% 增至 1.5753%。按原标准，相对 λ0 同时降低泄漏并保住门效果的组数从无保护的 7/8 降到 4/8；八组泄漏全部高于无保护 λ10。每步 F 不下降没有带来更好的最终联合表现，不建议直接替换原训练。 本轮八组最终 F 均高于各自起点，但保护规则只约束固定仿真中的确定性快速传播 F，不保证优于另一条训练轨迹；相对 λ0 仍有两组超过 0.2 个百分点的下降容差。已见种子上的诊断后改进不能作为未见种子稳定性测试。两条起点同源、每组仅 128 回合；未覆盖独立起点、物理扰动或硬件。此规则不是 CPO，实现与原文仍有差异，论文复现状态不变。 历史结果：固定原设置新增学习种子 2–5，两条起点 × λ=0/10，共完成 16 次训练、204,800 步。八个新配对的泄漏均下降，相对降幅 14.44%–38.74%；其中 7/8 同时保住门效果，6/8 的 F_Haar 严格不下降。origin0／seed5 的 F_Haar 从 97.6455% 降至 97.1196%，下降 0.526 个百分点，超过预设 0.2 个百分点容差。因此不能认定泄漏与门效果的联合改善在新种子中一致重复。 只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。 发现阶段 seed 0/1 的四配对均改善，但均未减半；此前好起点小探索训练改善完整门，其余冷启动或大探索组失败。从零 IU/TU、Haar 目标及四档占据权重短训练均未得到有效完整门，历史失败持续保留。

运行记录：

- [Pulser 脉冲与阻塞基线](results/rydberg-20261027-r2/metrics.json)：理想单原子 π 脉冲优化及双原子阻塞检查通过。 限制：无噪声 MockDevice；没有论文 DRL 策略或真实门标定。
- [四能级里德堡 IU/TU TRPO 参考实现](results/rydberg-iu-20261028/metrics.json)：IU/TU 各两个种子、每组 128 回合，共 51,200 步；完整 Lindblad 重算最终四基态平均得分 0.500000/0.493026。IU 最终为零驱动，TU 泄漏 0.281808/0.323922，未学出有效 CNOT。 限制：短训练与本地动作/初始化约定，作者代码未确认；未对齐原文 25,000 epochs 或分段方案，无硬件实验。四基态与六实叠加态指标不能替代完整过程保真度。
- [里德堡 IU 零驱动原因分析与单因素对照](results/rydberg-diagnostics-20261028/metrics.json)：复用归档模型与轨迹：最终 IU 两幅度动作均在 100 步触及零下界；每策略 32 回合随机执行仍无有效门。非零初值、去训练惩罚各两种子短训练均失败；原 TU 中途最高基态分数 0.562326/0.544351。 限制：定位了零脉冲的直接机制，未确定训练失败的唯一原因。仅两种子、128 回合；随机执行采用训练传播器，最终对照脉冲按完整主方程与原惩罚重算。事后截断不是学出的停止动作，基态与六实叠加态指标不是完整过程保真度。
- [里德堡同模型 CMA-ES 两目标脉冲搜索](results/rydberg-pulse-search-20261029-restart1/metrics.json)：原始回报与四基态目标各两种子、每组 1,024 次评价，共 4,096 次。原始回报搜索偏向近零驱动；只优化基态得分达到 0.952200/0.997676，六实叠加态均分仅 0.362893/0.836064。高基态分数两条脉冲的原始回报仍低于零驱动。 限制：独立 CMA-ES 诊断，非 IU/TRPO 训练或论文复现。仅 20 维平滑脉冲族、两种子、固定 0.4 μs；未确定原训练失败的唯一原因或全局最优。四基态与六实叠加态不替代完整过程指标。首次服务中断记录另存，不计为成功运行。
- [里德堡 IU 首批更新与初始探索尺度对照](results/rydberg-exploration-20261029/metrics.json)：原 IU 两种子首批惩罚项梯度范数为末端收益项的 16.36/10.63 倍。复用完整基线，仅将初始 Gaussian 标准差降至 0.3，首批越界动作分量由 32.02% 降至 0.078%；各 128 回合后仍无有效 CNOT，最终基态分数均为 0.5。 限制：仅首批普通 surrogate 梯度与两种子短训练，不代表全程自然梯度因果。探索尺度调整同时改变脉冲分布；物理幅度下界仍存在，原、新训练均无回合超过零驱动回报。seed 0 有微小驱动和泄漏，seed 1 严格零驱动。共 27,200 步含额外诊断 1,600 步；沿用原奖励、固定终点和完整 Lindblad 最终评分，仍非论文复现。
- [里德堡训练目标与完整逻辑通道分析](results/rydberg-gate-objective-20261029/metrics.json)：复用14条旧脉冲与零驱动，补齐保留泄漏的过程与Haar指标。两条CMA基态高分脉冲的Fbasis=0.952200/0.997676，F_Haar仅0.249625/0.804310，原目标存在相位盲区。原IU和零驱动F_Haar=0.4。 限制：无新训练或脉冲搜索，原指标与奖励不变。假想理想控制位相位修正可达F_Haar=0.952473/0.997657，但额外操作未实现、未计代价，不替换原分数。该次未训练，新旧目标的后续对照见 control-rydberg-objective-training；Haar不是最坏输入保证，不评价作者未公开脉冲，论文仍未复现。
- [里德堡四基态与 Haar 目标等预算训练对照](results/rydberg-objective-training-20261029-continued/metrics.json)：复用原 IU seeds 0/1，新 Haar 目标各训练 12,800 步、128 回合、16 次 TRPO 更新，其余配置不变。最终两种子仍为零驱动，Fbasis=0.5、Fe=0.25、F_Haar=0.4，各项配对差为0，完整门效果无改善。新目标随机训练回合共0/256超过零驱动新回报。 限制：只有两个种子短训练，替换目标也改变末端收益尺度，不能推断 Haar 目标无用或完整预算不能收敛。原观测、四态惩罚、初始标准差及最终策略比较标准不变，未实施相位补偿。首次 seed 0 完成后汇总序列化失败，修复后复用其模型，只新训 seed 1；两次墙钟为63.41/76.91秒，seed 0单独训练时间未保存。论文仍未复现。
- [里德堡固定旧脉冲后的实际追加控制](results/rydberg-phase-correction-20261029/metrics.json)：复用两条旧 CMA 基态目标脉冲，分别追加 0.4 μs 受限控制。完整 Lindblad 重算后，seed 2/1 的 F_Haar 从 0.804310/0.249625 提高到 0.996068/0.924169，同总时长的降幅等待对照为 0.726761/0.244179。两条各搜索 512 次，共 1,024 次；没有新增 RL 训练。 限制：总时长从 0.4 增至 0.8 μs，泄漏从 0.002002/0.044797 增至 0.003307/0.061536；原始回报从 0.147504/−1.884141 降至 −1.727881/−3.943457。完整门效果改善，但额外激发成本没有解决原奖励偏向零驱动的问题。仅两条固定输入、一个优化器种子，不代表鲁棒性、硬件实现或论文 IU/TRPO 复现。 完整/快速 F_Haar 最大差 3.480e-7，期望辐射次数不是发射概率。
- [里德堡修正尾段的缩时与代价对照](results/rydberg-correction-cost-20261029/metrics.json)：参考 RydOpt 的时长筛选和 SchusterLab 的占据正则思路，复用两条旧输入，完成三档尾段、两种目标共 12 组、3,084 次评价。seed 1 的最短达标尾段为 0.32 μs，总时长由 0.80 降至 0.72 μs；其中仅优化 Haar 的结果为 F_Haar=0.924404、泄漏=0.061171、额外占据惩罚=1.574294，旧值为 0.924169、0.061536、1.841716。seed 2 没有同时满足保真度、泄漏和占据条件的缩时结果。 限制：seed 1 只是相对旧修正的小幅改善，泄漏仍约 6.12%；seed 2 的 0.32 μs 代价目标保持 F_Haar=0.995899，但泄漏 0.003419 仍高于旧值 0.003307。0.24/0.16 μs 的全部结果均未达标，代价目标也未稳定胜过 Haar 目标。只比较两条固定输入和一个优化器种子，预设权重与容差是本地选择，不代表最优时长、鲁棒性、硬件结果或论文复现。
- [里德堡 Haar 训练收益与占据代价对照](results/rydberg-training-tradeoff-20261030/metrics.json)：参考 RL4qcWpc 的分项加权思路，比较 Haar 门目标下占据权重 0、0.1、0.3、1，各两个种子、每组 128 回合；权重 1 的两组复用旧训练，其余六组新增 76,800 步。最终 7/8 组为零驱动、F_Haar=0.4；权重 0 的 seed 1 为 0.399033、泄漏 0.004837，完整门效果没有改善。 限制：旧较好脉冲在权重 0.1 下已比零驱动奖励高，但训练未找到它。即使权重为 0，只有 3/256 个随机回合略胜零驱动，最终仍无有效门。奖励排序改善不等于探索成功；额外占据惩罚不足以单独解释此次失败。两种子短训练不能确定唯一原因或推断完整预算表现，仍非论文复现。
- [里德堡从好脉冲起步的残差训练对照](results/rydberg-warm-start-20261030/metrics.json)：参考 Residual Policy Learning 的固定基准加残差结构，完成好脉冲／零脉冲 × 初始探索标准差 0.03／1 × 两种子的 8 组对照，各训练 128 回合。好脉冲配合小幅探索，最终完整门 F_Haar 从 0.804310 提高到 0.974731/0.962333；其余六组最终约为 0.4。总时长仍为 0.4 μs，真实衰减与有限相互作用保持开启。 限制：两组改善结果的泄漏从 0.002002 增至 0.022721/0.024328，占据代价从 2.486242 变为 2.608050/2.538505。只覆盖一个旧脉冲、两个种子和短训练，未证明鲁棒性或最优探索尺度。全部配对组均使用 25 维含时间观测和零初始化均值末层，旧 24 维训练仅作历史背景。旧脉冲所在成功搜索共 4,096 次评价，选中组 1,024 次；这些成本不包含在本轮 102,400 步中。作者训练代码未确认，仍非原论文 IU/TRPO 复现。
- [里德堡末端泄漏惩罚的配对训练对照](results/rydberg-leakage-20261030/metrics.json)：复用上一轮两条好脉冲，完成原目标与新增末端泄漏惩罚（λ=0/10）、各两个学习种子的八组对照。λ=10 在四个配对中均比原目标减少泄漏 9.8%–20.8%，完整门 F_Haar 略有提高；最低泄漏为 1.2829%，对应 F_Haar=98.1963%。所有组均保住起点门效果，但没有一组达到预设的“泄漏减半”。 限制：两条起点来自同一旧 CMA 脉冲，各组仅 128 回合；λ=10 和容差均为训练前固定的本地选择。原目标与新目标各 0/4 组同时达标，占据代价 P 未一致下降；末端残留主要为里德堡态。旧搜索与上一轮训练成本单列，未研究独立起点、长预算、器件误差或硬件；仍非原论文 IU/TRPO 复现。
- [里德堡泄漏改善的新增种子稳定性对照](results/rydberg-leakage-stability-20261030/metrics.json)：固定原设置新增学习种子 2–5，两条起点 × λ=0/10，共完成 16 次训练、204,800 步。八个新配对的泄漏均下降，相对降幅 14.44%–38.74%；其中 7/8 同时保住门效果，6/8 的 F_Haar 严格不下降。origin0／seed5 的 F_Haar 从 97.6455% 降至 97.1196%，下降 0.526 个百分点，超过预设 0.2 个百分点容差。因此不能认定泄漏与门效果的联合改善在新种子中一致重复。 限制：只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。
- [里德堡每步保真度保护与泄漏取舍](results/rydberg-fidelity-guard-20261031/metrics.json)：在已查看的两条起点、学习种子 2–5 上，新增八组“λ10 + 保真度保护”训练，并只读复用原 λ0/λ10 基线。此前退步最明显的 origin0／seed5，完整门 F_Haar 从 97.1196% 提高到 98.0397%，但泄漏从 1.2871% 增至 1.5753%。按原标准，相对 λ0 同时降低泄漏并保住门效果的组数从无保护的 7/8 降到 4/8；八组泄漏全部高于无保护 λ10。每步 F 不下降没有带来更好的最终联合表现，不建议直接替换原训练。 限制：本轮八组最终 F 均高于各自起点，但保护规则只约束固定仿真中的确定性快速传播 F，不保证优于另一条训练轨迹；相对 λ0 仍有两组超过 0.2 个百分点的下降容差。已见种子上的诊断后改进不能作为未见种子稳定性测试。两条起点同源、每组仅 128 回合；未覆盖独立起点、物理扰动或硬件。此规则不是 CPO，实现与原文仍有差异，论文复现状态不变。 新增保护评估136次／13,600段，不是等总计算量比较。

可复用源码：

- [Pulser](https://github.com/pasqal-io/Pulser)（可借用工具；许可：Apache-2.0）：可参考里德堡原子排列、脉冲序列与局部动力学模拟，帮助搭建门控制的学习实验；不含本文增量更新的强化学习算法，能级与控制模型须另行核对。
- [ARC](https://github.com/nikolasibalic/ARC-Alkali-Rydberg-Calculator)（可借用工具；许可：BSD-3-Clause）：可计算里德堡能级、寿命与原子间相互作用，为理解门模型提供物理参数参考；不包含本文的门优化或强化学习训练实现。
- [QuTiP](https://github.com/qutip/qutip)（可借用工具；许可：BSD-3-Clause）：已直接构造双原子四能级哈密顿量、衰减算符与 Lindblad 生成元；物理任务定义按正文编写。 新增完整逻辑通道、to_choi与unitary-target process_fidelity，泄漏通道Haar公式另按存活率计算。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：已复用 eigh 与 expm_multiply：训练分步传播，最终固定脉冲用完整增广生成元重算。
- [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3)（可借用工具；许可：MIT）：复用 Gaussian 策略、回调、日志与存取；读取 rollout buffer 拆首批回报/梯度，通过 log_std_init 调初始探索尺度，标准差仍可学习。
- [SB3-Contrib](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib)（可借用工具；许可：MIT）：直接复用 TRPO 完成 IU/TU 及初值、去惩罚、探索尺度和新旧终点目标对照；普通梯度分解另记，不改共轭梯度或线搜索。尚无作者策略或完整预算结果。 本轮通过子类调用原 TRPO.train()，新增确定性 F 不降的接受条件；失败仅恢复 actor，未重写原优化器。
- [pycma](https://github.com/CMA-ES/pycma)（可借用工具；许可：BSD-3-Clause）：复用 pycma 4.4.0 与共用优化器接口完成同模型两目标脉冲搜索及固定旧脉冲后的受限控制尾段；追加段优化保留泄漏的完整门 F_Haar，非本文 IU/TRPO 方法。

可实现部分：直接复用 QuTiP 5.3.1 算符及通道函数、SciPy 传播、SB3-Contrib 2.7.1 TRPO、SB3 策略日志和 pycma 4.4.0；共同模块承担动力学、评分和真实调用预算。参考 Pedersen 的投影通道 Haar 公式、Krotov 1.3.0 的 d² 矩阵单位传播、Sola v1 的双光子光移机制及 Pulser 1.6.1 相位参考文档。缩时对照阅读 RydOpt 固定源码中的占据积分、误差筛选及最短时长选择，SchusterLab QOC 中的占据正则；只参考思路，未安装、运行或复制这两个项目，模型和权重差异已注明。 训练取舍时阅读 RL4qcWpc v2 §4.2、式(2)及固定奖励/配置源码，仅参考保真度收益与占据代价分项加权；未复制、安装或运行，上游许可未确认。上游为不同目标态、CZ/PPO/JAX、自然对数与部分归一化，本地保留 Haar/TRPO、log10 和原占据定义。 本轮阅读 RPL 固定源码，采用固定基准动作加零初始化残差的结构，未复制或运行上游 DDPG/HER。也阅读 RlfdQcontrol 示范负对数似然预训练代码和 imitation BC 文档，本轮未采用行为克隆；两个上游仓库级许可未确认。 降低泄漏时阅读 qopt 固定源码的末端子空间泄漏定义与 Q-CTRL CZ 教程的占据积分代码，区分末端损失与中途占据；只参考定义与思路，沿用本地完整开放系统、TRPO 和残差环境，未复制、安装或调用上游服务。 稳定性研究参考 SB3 v2.7.1 多种子建议和 rliable 固定源码的分布展示方式；未调用 rliable。直接复用 SciPy 1.12.0 exact 二项区间，分起点报告；旧种子只读复用，新增种子 2–5，未重写训练器。 保真度保护直接复用 SB3-Contrib 2.7.1 TRPO.train()，本地子类只补确定性完整脉冲的 F 接受条件；拒绝时恢复 actor（含 log_std），独立 critic 更新保留。参考 CPO 摘要与固定优化器源码的约束检查、失败恢复，未复制、安装或运行 CPO，也未实现其约束梯度或理论保证。

缺少的条件：作者训练代码未确认；本地各组 128 回合未对齐原文 25,000 epochs，初始化、动作边界、占据计数、分段方案、25 维含时间观测与残差结构存在差异。从零短训练的失败原因与完整预算表现尚未完全区分。独立 CMA-ES 只覆盖有限脉冲族，并非 IU/TRPO；缩时研究只覆盖两条固定输入与一个优化器种子，旧 seed 1 仍约 6.12% 泄漏、seed 2 无同时达标的更短尾段。好起点训练仅来自一个旧 CMA 脉冲，历史搜索和训练成本另计；两档探索和单个泄漏权重不说明最优设置。只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。 新种子已检验训练随机性并出现门效果退步；热运动、硬件带宽、全局场关闭和漂移噪声仍未研究，不能据本地结果判断作者未公开脉冲的质量。 本轮八组最终 F 均高于各自起点，但保护规则只约束固定仿真中的确定性快速传播 F，不保证优于另一条训练轨迹；相对 λ0 仍有两组超过 0.2 个百分点的下降容差。已见种子上的诊断后改进不能作为未见种子稳定性测试。两条起点同源、每组仅 128 回合；未覆盖独立起点、物理扰动或硬件。此规则不是 CPO，实现与原文仍有差异，论文复现状态不变。 逐步 F 不下降的保护让联合改善从7/8降至4/8，泄漏减半且保F从2/8降至0/8，尚未解决最终门效果与泄漏共同改善。

比较方式与限制：详见 directions/control/RYDBERG_CONTROL_COMPARISON.md。原文 Table 1 取最佳截断时刻，本地保留固定终点及中途分数；Haar 指标为 (4Fe+survival)/5，不按存活率归一化。理想相位只作诊断，实际尾段连续传播完整物理态并计时长、衰减及原占据惩罚。新目标等预算训练最终仍为零驱动；原始回报搜索也偏向近零激发。缩时对照每组独立从旧参数开始，257 次评价，目标与权重事先固定；完整重算后要求 Haar 较旧修正最多下降 0.002、泄漏不增加、额外惩罚下降，再取最短时长。seed 1 只是相对旧修正的小幅改善，泄漏仍约 6.12%；seed 2 的 0.32 μs 代价目标保持 F_Haar=0.995899，但泄漏 0.003419 仍高于旧值 0.003307。0.24/0.16 μs 的全部结果均未达标，代价目标也未稳定胜过 Haar 目标。只比较两条固定输入和一个优化器种子，预设权重与容差是本地选择，不代表最优时长、鲁棒性、硬件结果或论文复现。 此前固定 Haar 目标、四档占据权重和两种子，每组 12,800 步；w=1 复用归档，保持真实衰减与原指标，只取最终确定性策略。旧较好脉冲在权重 0.1 下已比零驱动奖励高，但训练未找到它。即使权重为 0，只有 3/256 个随机回合略胜零驱动，最终仍无有效门。奖励排序改善不等于探索成功；额外占据惩罚不足以单独解释此次失败。两种子短训练不能确定唯一原因或推断完整预算表现，仍非论文复现。 本轮从好方案起步比较同轮配对的冷/热启动，均 25 维观测、均值输出末层置零，各 128 回合；w=0.1，初始标准差 0.03/1。只取最终确定性策略并完整重放；小探索好起点为 0.974731/0.962333，其余六组约 0.4。旧脉冲所在成功搜索 4,096 次评价（选中组 1,024 次）与本轮在线 102,400 步分开报告，不宣称从零学习或原论文复现。 末端泄漏对照固定 λ=0/10、两条归档起点与两个学习种子，每组 12,800 步；只比较最终确定性策略完整重放，不选中途峰值。成功条件为 F 不低于起点减 0.002 且 L 不高于起点一半；发现阶段八组均保住 F，但 L 均未减半。配对 λ10 比 λ0 降低泄漏 9.8%–20.8%，P 并非一致下降；新旧目标的回报不能直接混作同一评分。旧搜索、上一轮和本轮训练成本分列。 新增种子稳定性对照只变学习种子 2–5，其余设置及预算固定；16 组最终完整重放，联合改善需 ΔL<−1e−6、ΔF≥−.002 且 F10≥F起点−.002。固定原设置新增学习种子 2–5，两条起点 × λ=0/10，共完成 16 次训练、204,800 步。八个新配对的泄漏均下降，相对降幅 14.44%–38.74%；其中 7/8 同时保住门效果，6/8 的 F_Haar 严格不下降。origin0／seed5 的 F_Haar 从 97.6455% 降至 97.1196%，下降 0.526 个百分点，超过预设 0.2 个百分点容差。因此不能认定泄漏与门效果的联合改善在新种子中一致重复。 每起点四种子的 exact 95% 区间以 IID 运行为前提，不跨相关起点合并。 保真度保护对照复用已查看种子2–5的16组旧基线，新增八组各12,800步。无额外步长搜索、重试或容差，最终取第16次尝试后保留策略并完整传播。原联合条件不变；额外136条确定性脉冲、13,600传播段需另计，训练456.76秒已含保护评估47.89秒，入口767.18秒。拒绝80/128次，其中57次候选降低泄漏、12次提高R10；这仅描述局部候选，不能外推接受后的训练轨迹。在已查看的两条起点、学习种子 2–5 上，新增八组“λ10 + 保真度保护”训练，并只读复用原 λ0/λ10 基线。此前退步最明显的 origin0／seed5，完整门 F_Haar 从 97.1196% 提高到 98.0397%，但泄漏从 1.2871% 增至 1.5753%。按原标准，相对 λ0 同时降低泄漏并保住门效果的组数从无保护的 7/8 降到 4/8；八组泄漏全部高于无保护 λ10。每步 F 不下降没有带来更好的最终联合表现，不建议直接替换原训练。

来源与版本：

- [arXiv:2605.04628v1；本次静态归档正文](https://arxiv.org/html/2605.04628v1)：归档段 6、归档段 7、归档段 18、归档段 19、归档段 20、归档段 21、归档段 22、归档段 88、归档段 89、归档段 90、归档段 91、归档段 92
- [arXiv:2605.04628v1；本次静态归档正文](https://arxiv.org/html/2605.04628v1)：归档段 25、归档段 26、归档段 27、归档段 28、归档段 29、归档段 30、归档段 31、归档段 32、归档段 33、归档段 36
- [arXiv:2605.04628v1；本次静态归档正文](https://arxiv.org/html/2605.04628v1)：归档段 38、归档段 39、归档段 40、归档段 41、归档段 42、归档段 43、归档段 45、归档段 46、归档段 47、归档段 48、归档段 49
- [arXiv:2605.04628v1；本次静态归档正文](https://arxiv.org/html/2605.04628v1)：归档段 51、归档段 52、归档段 54、归档段 55、归档段 56、归档段 57、归档段 61、归档段 63
- [arXiv:2605.04628v1；本次静态归档正文](https://arxiv.org/html/2605.04628v1)：归档段 70、归档段 71、归档段 76、归档段 77、归档段 81、归档段 82
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2605.04628)：Abstract（归档文本）
- [arXiv:2605.04628v1；2026-10-29网页阅读](https://arxiv.org/html/2605.04628v1)：附录B.1式(15)及四基态均值定义；B.2式(17)分段协议衰减修正；非相位修正
- [quant-ph/0701138v1；DOI:10.1016/j.physleta.2007.02.069](https://arxiv.org/html/quant-ph/0701138v1)：Fidelity of quantum operations，式(1)、(3)、(5)：纯态平均、子空间投影、Kraus推广
- [2026-10-29网页阅读及本地QuTiP 5.3.1源码](https://qutip.readthedocs.io/en/stable/_modules/qutip/core/metrics.html)：process_fidelity的unitary-target Choi重叠与average_gate_fidelity保迹形式；本地使用前者，另保留survival计算Haar
- [Krotov 1.3.0；2026-10-29阅读](https://qucontrol.github.io/krotov/v1.3.0/API/krotov.functionals.html)：F_avg：耗散门平均保真度、d²个矩阵单位；仅参考定义，未接入Krotov优化器
- [tag v1.3.0；2026-10-29阅读](https://raw.githubusercontent.com/qucontrol/krotov/v1.3.0/src/krotov/functionals.py)：F_avg与_F_avg_rho公式，相干和存活两项；上游i*d+j排序与本地QuTiP列堆叠i+4*j不同；未复制代码
- [arXiv:2601.01521v1，2026-01-04；2026-10-29阅读，v2 HTML未取得](https://arxiv.org/html/2601.01521v1)：Overcoming Stark-Shift Constraints in Phase-Controlled Rydberg Two-Qubit Gates：双光子Stark光移与门相位；仅参考机制，未采用绝热消除、强阻塞近似或三脉冲SOP
- [Pulser 1.6.1；2026-10-29阅读](https://pulser.readthedocs.io/en/v1.6.1/tutorials/phase_shifts_vz_gates.html)：相位参考与virtual Z：phase_shift更新参考和后续脉冲carry，不等于独立末端物理补偿；未调用Pulser实施本轮尾段
- [commit ca98defe313fd2e67e09009ce07a591539da0912；2026-10-29阅读；MIT](https://github.com/dflocher/rydopt/tree/ca98defe313fd2e67e09009ce07a591539da0912)：rydberg_time.py、optimize.py 与 two_photon.ipynb：占据积分、误差筛选后选择最短时长；双光子示例有有限相互作用。只读，未运行或移植模型、JAX优化器。
- [commit 7d6ce923673e0e625bdc943cd052f4e7d3934e6b；2026-10-29阅读；许可未确认](https://github.com/SchusterLab/quantum-optimal-control/blob/7d6ce923673e0e625bdc943cd052f4e7d3934e6b/quantum_optimal_control/core/regularization_functions.py)：forbidden-state、幅度及导数正则项；中途占据概率平方和的一半不同于本地线性积分，只参考思路，未运行或复制TensorFlow实现。
- [arXiv:2501.14372v2，2025-05-27；ICML 2025，PMLR 267:15463–15489](https://arxiv.org/html/2501.14372v2)：Reinforcement Learning for Quantum Control under Physical Constraints，§4.2 Reward Shaping、式(2)：分项奖励权重；仅参考思路
- [commit 0ead12b89d551eaa5c1455652c76c82685054f4e；许可未确认](https://github.com/jan-o-e/RL4qcWpc/tree/0ead12b89d551eaa5c1455652c76c82685054f4e)：README、rl_working/envs/single_rydberg_env.py:490–608、rl_working/env_configs/configs.py:86–110；只读，未运行或复制。自然对数、CZ 目标态及 PPO/JAX 不同，权重未照搬。
- [arXiv:1812.06298；2026-10-30检索](https://arxiv.org/abs/1812.06298)：Residual Policy Learning：固定控制器加学习残差；具体采用结构以固定作者源码阅读为准，不声称复现机器人实验。
- [commit ab330ee425463459f1dd7daa4b571104ae449118；仓库级许可未确认](https://github.com/k-r-allen/residual-policy-learning/tree/ab330ee425463459f1dd7daa4b571104ae449118)：tensorflow/experiment/models/actor_critic_last_zeros.py、models/utils.py 的 nn_last_zero、rpl_environments/rpl_environments/envs/residual_mpc_push_env.py:56–85；只参考相加裁剪与末层零初始化，未复制、安装或运行。上游残差系数2、DDPG/HER与critic warmup未采用。
- [commit e08c5cd2347de0d02d9dfdeda3612631c205ed16；仓库级许可未确认](https://github.com/cyrus-baker/RlfdQcontrol/tree/e08c5cd2347de0d02d9dfdeda3612631c205ed16)：README、RLfD/PPOfd.py:156–275、双量子比特与玻色编码示范脚本：示范负对数似然预训练后PPO；未安装、运行、复制或采用BC。对应DOI:10.1038/s41534-025-01065-2全文未取得，仓库阅读不算论文全文阅读。
- [stable文档；2026-10-30阅读](https://imitation.readthedocs.io/en/stable/algorithms/bc.html)：Behavioral Cloning接口：只作示范学习方法参考，未安装或调用。
- [commit 448c78863d394c775f5d4eb60d9139f163dc1411；2026-10-30阅读；GPL-3.0-or-later](https://github.com/qutech/qopt/blob/448c78863d394c775f5d4eb60d9139f163dc1411/qopt/cost_functions.py#L1629)：LeakageError 1629–1668行：末端投影传播子的1-Tr(V†V)/d。本地开放系统用1-Tr E_logical(I)/4；只参考定义，未复制、安装或运行，λ=10为本地选择。
- [Q-CTRL Boulder Opal教程；2026-10-30阅读；网页未固定软件版本](https://docs.q-ctrl.com/boulder-opal/toolkit/apply/rydberg-atom-quantum-computing/design-robust-rydberg-blockade-two-qubit-gates-in-cold-atoms)：optimize_cz_gate（尤其占据惩罚240–250行）与decay解释685–686行：r占据采样积分、rr计两原子，与末端泄漏不同。三能级CZ、占据近似衰减及自由相位参数未移入本地；未调用商业服务。
- [SB3 v2.7.1；2026-10-30阅读；MIT](https://github.com/DLR-RM/stable-baselines3/blob/v2.7.1/docs/guide/rl_tips.rst)：RL tips：仅随机种子变化也会改变训练结果，建议多次运行。本轮固定新种子2–5，复用原TRPO、目标与预算。
- [commit 3ccd9f4dea577a04d3d2b557f259aac08badbd81，2024-08-12；2026-10-30阅读；Apache-2.0](https://github.com/google-research/rliable/blob/3ccd9f4dea577a04d3d2b557f259aac08badbd81/rliable/library.py)：README、StratifiedBootstrap、StratifiedIndependentBootstrap：参考报告分布与不确定性，不把两个相关起点当独立任务；未安装、复制或运行，也未采用其跨运行改善概率。
- [SciPy 1.12.0；2026-10-30阅读接口和_binomtest.py源码；BSD-3-Clause](https://docs.scipy.org/doc/scipy-1.12.0/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html)：直接调用binomtest(...).proportion_ci(method=exact)，分别报告每起点新四种子的联合改善频率与双侧95% Clopper–Pearson区间。前提为固定起点下种子运行独立同分布；小样本不能外推其他脉冲或硬件。
- [ICML 2017，PMLR 70:22–31；2026-10-31阅读摘要](https://proceedings.mlr.press/v70/achiam17a.html)：Constrained Policy Optimization：约束强化学习动机；未取得或据摘要推断全文，不把CPO理论当本地规则保证。
- [commit 5c83925a84bc21dfc9f8bceb82f85daf2937e595；2026-10-31阅读；仓库根许可未确认](https://github.com/jachiam/cpo/blob/5c83925a84bc21dfc9f8bceb82f85daf2937e595/optimizers/conjugate_constraint_optimizer.py)：约612–748行：约束接受、回溯和失败恢复。只参考额外检查与恢复思路，未复制、安装、运行或实现CPO。
- [SB3-Contrib v2.7.1；2026-10-31阅读并直接调用；MIT](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib/blob/v2.7.1/sb3_contrib/trpo/trpo.py)：TRPO.train()的KL/代理目标回溯与独立critic更新；本地子类只增加确定性F接受规则，恢复包含均值网络和log_std。

## Deep Reinforcement Learning for Individual Atomic Control and Cooling

[论文](https://arxiv.org/abs/2606.30765) · `arxiv:2606.30765`

平台：腔内单个中性原子。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。修订仓库Fig.4的45组各1000回合已完成，六类中间数组及聚合统计与作者归档完全相同；冻结策略评估结果已重现，整篇仍部分完成。

运行记录：

- [作者腔冷却控制器](results/cavity-20261027/metrics.json)：13 组冻结控制器各运行 2 回合，并重算作者数据摘要。 限制：小样本仿真，未重训；作者数据摘要不是新真实实验。
- [作者腔冷却 Fig.4 完整冻结策略仿真](results/cavity-full-20261102/metrics.json)：45组各1000回合，同测试种子重新执行；六类中间数组及原统计与作者归档完全一致。 限制：已重现修订仓库Fig.4；未重新训练或搜索参数，同种子结果不是独立泛化测试。

可复用源码：

- [单原子腔冷却作者实现](https://github.com/math2peters/deep_RL_cavity_feedback_cooling)（作者源码；许可：MIT）：Code availability 归档段 103 指向作者仓库。

可实现部分：优先使用作者 deep_RL_cavity_feedback_cooling 的模拟反馈、源码与 source data。

缺少的条件：原训练和控制器调参未重新运行；修订仓库Fig.4冻结策略仿真已经同种子重现，与arXiv初版图表分别说明。

比较方式与限制：冷却、存活时间、光子反馈和仿真到实验偏差；不外推到大阵列。

来源与版本：

- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Experimental Apparatus；Direct Observation of Atomic Motion；Reinforcement Learning for Real-Time Feedback
- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Reinforcement Learning Environment Definitions；Observations, state stack, and action mapping
- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Experimental Training and Architecture；Neural Network Structure；Simulated Training and Evaluation Protocol；Experimental Training Procedure
- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Reinforcement Learning for Real-Time Feedback；Temperature and Energy Measurements
- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Experimental Validation and Performance
- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Agent Benchmarking Comparison
- [arXiv:2606.30765 归档 HTML（主文及 Methods）；缓存未保留具体版本号](https://arxiv.org/html/2606.30765)：Outlook；System dynamics；Data availability；Code availability
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2606.30765)：Abstract（归档文本）

## Magnetic field regression using artificial neural networks for cold atom experiments

[论文](https://arxiv.org/abs/2305.18822) · `arxiv:2305.18822`

平台：中性原子 Er 磁场标定。材料：全文。收录：参考库。角色：method。

当前状态：**尚缺实现条件**。已读全文：任务为普通 UHV 腔体的静态磁场回归；模型输入尚不完整，未运行论文方法。

运行记录：

- 本条目尚无可报告的算法运行。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：用现有回归库接入外部磁场到中心磁场的数据拟合，优先查作者训练脚本。

缺少的条件：缺 UHV 腔体的完整尺寸、314L/304 钢材料响应、网格/边界、传感器位置及三组线圈场响应数据；采样分布和网络宽度也未给全，不能用任意腔体代替。

比较方式与限制：静态 COMSOL 线性场叠加；主指标为中心场相对向量误差的 90% 分位数，按传感器数量及训练/测试场强比较，不是时间序列或漂移预测。详见 MAGNETIC_REGRESSION_COMPARISON.md。

来源与版本：

- [arXiv:2305.18822v1；本次静态归档正文](https://arxiv.org/html/2305.18822v1)：归档段 7、归档段 8、归档段 9、归档段 10、归档段 11、归档段 12、归档段 13、归档段 16
- [arXiv:2305.18822v1；本次静态归档正文](https://arxiv.org/html/2305.18822v1)：归档段 18、归档段 20、归档段 21、归档段 22、归档段 23、归档段 24
- [arXiv:2305.18822v1；本次静态归档正文](https://arxiv.org/html/2305.18822v1)：归档段 27、归档段 28、归档段 31
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2305.18822)：Abstract（归档文本）

## Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments

[论文](https://arxiv.org/abs/2312.13397) · `arxiv:2312.13397`

平台：中性原子 Rb 冷却优化。材料：正文摘录。收录：参考库。角色：benchmark。

当前状态：**配套基线已运行**。已复用六类现成方法完成无噪声函数基线及 240 组带噪合成对照（96,000 调用），保存完整轨迹并区分观测最好值与推荐点真值。

运行记录：

- [六种现成优化器](results/optimizers-20261027/metrics.json)：2 个函数 × 2 个种子 × 6 个方法，每组 64 次目标调用，共 1,536 次。 限制：合成函数对照；LILDE、AX、商业 JCM 和冷原子装置目标尚未接入。
- [六类优化器带噪合成目标对照](results/optimizer-benchmark-20261028/metrics.json)：10/18D × 两档噪声 × 10 重复 × 六类方法，每组 400 调用，共 240 组、96,000 调用；10D 低噪声 PSO 推荐点真值得分均值 0.9382，18D 全部接近背景 0.15；观测虚高单独记录。 限制：独立合成景观与本地算法配置，非真实冷原子或论文排名复现；LILDE/AX/JCM 未接入；GP 长度尺度下界警告及高维负面结果保留。

可复用源码：

- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：已用统一目标调用预算运行合成函数对照；不是论文真实冷原子实验。
- [pycma](https://github.com/CMA-ES/pycma)（可借用工具；许可：BSD-3-Clause）：已用统一目标调用预算运行合成函数对照；不是论文真实冷原子实验。
- [PySwarms](https://github.com/ljvmiranda921/pyswarms)（可借用工具；许可：MIT）：已用统一目标调用预算运行合成函数对照；不是论文真实冷原子实验。
- [BayesianOptimization](https://github.com/bayesian-optimization/BayesianOptimization)（可借用工具；许可：MIT）：已用统一目标调用预算运行合成函数对照；不是论文真实冷原子实验。

可实现部分：直接复用论文所用优化器的现有实现和 labscript 类实验接口，保留九种方法的设置差异。

缺少的条件：附录 A 已公开 10/18 维参数与边界；仍缺可运行冷原子装置目标、原始逐次实验数据及对应软件版本/完整配置。LILDE、AX、商业 JCM 未接入。合成景观和噪声不能替代装置。

比较方式与限制：v1 协议与本地结果详见 directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md；10D 低噪声 PSO 均值最高，高噪声/18D 多数停于背景。相同调用预算不等于论文配置或真实冷却实验；论文 ± 统计定义存在正文/图注差异，未混用。

来源与版本：

- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：1 Introduction；2 Optimization algorithms for tuning experimental parameters；2.1 Heuristic minimization methods
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：2.2 Bayesian optimization；2.3 Bayesian optimization of noisy functions
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：2.4 Different implementations of Bayesian optimization；3 Experimental set-up
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：4 Results
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：4.1 10-dimensional optimization
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：4.2 18-dimensional optimization
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：4.3 Influence of noise on the experiment optimization
- [arXiv:2312.13397 归档 HTML（主文及所选附录）；缓存未保留具体版本号](https://arxiv.org/html/2312.13397)：5 Outlook；Appendix D Experimental control software
- [归档摘要；未必与正文摘录版本一致](https://arxiv.org/abs/2312.13397)：Abstract（归档文本）
- [arXiv:2312.13397v1, 2023-12-20](https://arxiv.org/pdf/2312.13397v1)：PDF §2.4、§4.1–4.3、Appendix A；本地摘录 directions/control/evidence/2312.13397v1-benchmark-excerpts.txt

## Reinforcement learning control of quantum error correction

[论文](https://www.nature.com/articles/s41586-026-10759-2) · `arxiv:2511.08493`

平台：超导 Willow；纠错反馈控制。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。完成范围：独立仿真对照已完成，趋势与论文相似；论文实验仍有复现差距。qec-rl-lab 归入本方向（third_party 子模块钉版），Methods 组件逐一核对一致；全文预算漂移频率对照：周期 1000 改进 +0.13、75 为 −0.89，临界频率存在性定性复现，本地临界值低于论文 ~1/150（模型常数不可对齐）。差距：非 Willow 器件、Google 代码专有、Zenodo 数据未接入、解码器引导未覆盖。

运行记录：

- [Stim + PyMatching](../qec/results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [RL-QEC 漂移频率正式对照](../qec/results/qec-rl-steering-20261028/metrics.json)：qec-rl-lab（子模块钉版）全文预算（1.8e9 周期/运行）漂移频率对照：周期 1000 改进 +0.13（引导优于固定），150 为 −0.28~−0.30，75 为 −0.89；定性复现论文临界频率存在性，本地临界值低于论文 ~1/150（模型学习常数不可对齐）。 限制：独立 Qiskit d=3 重建模型非 Willow；临界频率绝对位置不可逐点对照；须 OMP_NUM_THREADS=1 避免 Aer/OMP 段错误；解码器引导与自然漂移未覆盖。

可复用源码：

- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：qec-rl-lab 子模块（钉 1be3efa）提供论文对齐组件（代理目标 C、因子图梯度掩码、高斯 PGPE+PPO、精确位打包采样器）与全文预算运行入口；对照与差距见 QEC_RL_STEERING_COMPARISON.md 与 RL_QEC_LAB_REVIEW.md。

缺少的条件：Google 代码专有不公开；Willow Zenodo 数据（7.8 GB）未接入；d=5/7 表面码、色码、解码器引导（AlphaQubit2/Tesseract）与自然漂移分析未覆盖；作者优化器内部超参未公开，独立实现为字面算法实现而非作者配置；论文主文性能宣称不可定量对照。

比较方式与限制：已完成：独立仿真对照与趋势核对（Review + Steering 两篇文档）。差距保留：论文实机结果（20% LER 抑制、2.4×/3.5× 稳定性、~1/150 临界频率绝对位置）不可定量对照。

来源与版本：

- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：Learning from errors
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：VIII Learning algorithm；A Problem setup
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：RL fine-tuning of control policy；A Device parameters
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：B RL control settings
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：RL steering of control policy
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：RL steering of control policy；A Real-time steering
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：B Scaling to large code distance
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：IV Performance with randomized initial policy；V Distance-7 surface code experiment
- [arXiv 2511.08493 的归档 HTML（含补充材料；缓存未保留版本号）；核心主文结果已与 2026-07-08 Nature 正式版交叉核对](https://arxiv.org/html/2511.08493)：Data availability；Code availability

## Neural-network-based design and implementation of fast and robust quantum gates

[论文](https://doi.org/10.1103/4zzl-qbsf) · `doi:10.1103/4zzl-qbsf`

平台：超导 transmon。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**参考实现已运行**。轴自由和固定Rx连续门族各10000次两能级训练完成；新增3/4/5段复合脉冲九次搜索及矩形对照，并完成GRAPE五档与一条神经脉冲的50000次联合训练。复合脉冲与GRAPE均采用本地边界和预算；训练区间内神经损失更低，但单轨迹不能作方法排名。

运行记录：

- [鲁棒门两能级原损失训练](results/robust-qubit-20261102/metrics.json)：原两能级模型、10000次Adam与矩形基线。 限制：正文重建；积分器、学习率和种子本地确定，未三能级/DRAG。
- [固定Rx连续门族原损失训练](results/robust-gateset-full-20261102/metrics.json)：连续角度、10000次更新及61×81网格，与矩形脉冲同条件比较。 限制：均值误差仍高于论文所述约1e−5；原平均分布未知，三能级与其他基线未完成。
- [鲁棒门的两能级复合脉冲对照](results/robust-composite-20261102/metrics.json)：3/4/5段、各三种子搜索完成；按训练损失选取，独立网格比较原损失及补充过程指标。 限制：等长脉冲、幅相边界及DE/L-BFGS-B预算为本地设置；不是Fig.16原配置复现，未包含三能级或DRAG。
- [正式版 GRAPE 与神经脉冲五档对照](results/robust-grape-full-20261102/metrics.json)：两能级60段GRAPE五档λ与一条神经脉冲联合训练50000次；训练区间内神经原损失更低、保真度更高，λ增大更平滑但控制变差。 限制：每档仅一条轨迹，原文按档多次重复；联合更新与本地预算不能作方法排名；全网格外推误差大。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：本地SU(2)传播、原损失网络、解析矩形基线及复合脉冲搜索。

缺少的条件：未确认作者代码；三能级续训、DRAG、原配置复合脉冲和完整重复预算仍缺。两能级GRAPE/NN各一条轨迹已完成，原文按档多次重复仍缺；原平均误差分布未知，本地学习率、初始化及积分设置另列。

比较方式与限制：量子过程层析/门误差和预测时间；与中性原子里德堡模型分开。

来源与版本：

- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：II.1 Dynamics of a qubit driven by a neural network
- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：II.2 Neural network
- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：II.3 Experimental methods；III.1 Qubit；Appendix A Experimental setup
- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：III.1 Qubit；III.2 Qutrit
- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：III.2 Qutrit
- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：Appendix C Quantum process tomography；D.1 DRAG and rectangular drive；D.2 \max(p_{1}) experiment
- [arXiv:2505.02054v1，2025-05-04 预印本；标题与 DOI 条目相同，以下数字仅归属于此 v1，未当作正式期刊版逐项核对](https://arxiv.org/html/2505.02054v1)：D.3 Composite pulses
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1103/4zzl-qbsf)：Abstract（归档文本）
- [正式发表全文；本地下载文本](https://doi.org/10.1103/4zzl-qbsf)：主文、附录A–E；固定Rx门族、Appendix E.2 GRAPE和E.3复合脉冲

## Resource‐Aware Quantum Control Under Noise: Deterministic Protocols and Deep Reinforcement Learning

[论文](https://doi.org/10.1002/qute.70483) · `doi:10.1002/qute.70483`

平台：抽象量子控制；具体器件待核。材料：仅摘要。收录：候选，未升级。角色：method。

当前状态：**尚缺实现条件**。仅摘要，不能确定论文任务配置；候选状态未变。

运行记录：

- 本条目尚无可报告的算法运行。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：先取得同一论文公开全文及作者实现，再定义资源受限控制实验。

缺少的条件：仅有出版摘要，Hamiltonian、资源预算、噪声与 DRL 配置缺失，暂不实现。

比较方式与限制：摘要比较资源限制下的确定性协议与 DRL；完整 Hamiltonian、噪声、资源预算和指标定义未取得，尚不能同条件运行。详见 RESOURCE_AWARE_COMPARISON.md。

来源与版本：

- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1002/qute.70483)：Abstract（归档文本）

## Experiment-compatible measurement-feedback quantum state preparation with reinforcement learning

[论文](https://doi.org/10.1088/0256-307x/43/11/110602) · `doi:10.1088/0256-307x/43/11/110602`

平台：Bose–Hubbard / GHZ 数值反馈。材料：全文与补充材料。收录：候选，未升级。角色：method。

当前状态：**参考实现已运行**。BHM U0/GHZ4旧批、时长修正批、GHZ精确Born重训和探索研究均已归档，仍未达到论文指标。GHZ从早期保持β标准差下限0.3完成512环境×20,000更新，自身规则主测试F=46.8228±0.2841%，正常组49.6288±0.1248%；本地零反馈50%，论文99.79%但条件尚未完全对齐。12组最终交叉测试均未超过50%；说明仅维持该尺度探索不足以解除停滞。

运行记录：

- [测量反馈 GHZ4 五次更新](results/measurement-ghz4-benchmark512-20261102/metrics.json)：原测量模型和 recurrent PPO 的512环境短运行。 限制：5次更新，未达到20000更新；结果不及零反馈本地参照。
- [BHM 解析固定反馈与尺度扫描](results/measurement-fixed-feedback-20261102/metrics.json)：Wu 等固定反馈解析方向，N3/4、U0/5和三种尺度。 限制：本地初态和归一化；未实现原贝叶斯优化，不能与不同条件PPO直接排名。
- [GHZ4 测量反馈 20,000 次更新](results/measurement-ghz4-full-20261102/metrics.json)：512环境、20,000更新；最终能量-2.9902/保真度0.4982，零反馈-3.0/0.5，反馈收益未实现。 限制：CPL GHZ4在γT=.6为99.79%；本地按1.2训练，终点49.8160%，未超零反馈。dt=.2、初始权重、动作和沿用BHM训练配置为本地选择，作者策略/基线缺失。
- [BHM U=0 测量反馈 20,000 次更新](results/measurement-bhm-u0-full-20261102/metrics.json)：512环境、20,000更新，γT=1.2；1000条最终测试E−6.238104/F90.4934%。CPL论文γT=.6的E约−6.46/F99.26%，本地时长两倍仍未达到；同时间中点F0.7413%。 限制：本批沿用旧v1时长，未按CPL短时限重训；单种子，ensemble=32不明；边界、初态和动作含本地约定。paper-comparison保留CPL读图曲线，仍缺作者原始数据、固定尺度；其他相互作用未完成。
- [BHM U=0 PPO 与解析固定反馈同条件比较](results/measurement-bhm-u0-fixed-comparison-20261103/metrics.json)：复用最终PPO的1000条测试，三预设尺度各1000条，执行裁剪与不裁剪分别报告；PPO能量−6.238104，三种同边界固定反馈为−0.143086/−1.800974/−1.062239。 限制：本批γT=1.2的本地解析重建及预设尺度、首步alpha=0；不裁剪项不共享PPO动作边界。CPL U0终点为.6，不能将本表当原图复现。未选最好尺度、未执行Wu BO；作者尺度和原始数据缺失，不能确认论文速度比。
- [GHZ4 从训练早期保持反馈探索](results/measurement-ghz4-early-exploration-20261104/final-comparison/comparison.json)：单种子、β标准差下限0.3，从随机初始化完成20,000次更新；最终模型交叉测试仍未解除保初态停滞。完整比较与原始结果见测量反馈报告。 限制：本地探索机制研究；20,000更新预算借用BHM表S2，精确Born为本地有限步修正。作者GHZ步长/超参数、ensemble32、首步输入、动作边界与选模仍不齐备。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：复用 PureJaxRL 31756b197773a52db763fdbe6d635e4b46522a73 的 recurrent PPO 序列更新、GAE 和裁剪损失，按补充材料实现连续动作、GRU128 及 BHM/GHZ 测量环境；未取得作者控制策略。

缺少的条件：已按CPL γT=.6修正并重训，原始失败批保留；GHZ进一步修正为精确Born有限步模拟并完成重训和探索研究。剩余：作者GHZ独立步长/超参数、ensemble=32、首步输入、动作边界和选模规则仍未齐备，固定反馈尺度/BO未取得；20,000预算沿用BHM表S2。单训练种子和单探索尺度，不能概括为所有探索无效；其他相互作用、GHZ2及噪声/延迟任务未全部完成。

比较方式与限制：以CPL 2026-10-16的平方重叠保真度、能量和γT=.6为对照；旧γT=1.2批分开保留。修正BHM U0最终F=86.3244%（论文99.26%）。GHZ探索研究最终update20000，主测试seed100042全1000条、补充两seed各1000条，两种权重×两种采样规则交叉比较；±仅为固定策略的轨迹标准误。撤去下限得到49.7959%是补充评估，不能替代自身规则46.8228%的主结果。统一正常采样的补充改进0.0418±0.0991个百分点，尚无稳定GHZ优势。详细条件、失败分析与原始JSON见MEASUREMENT_FEEDBACK_COMPARISON.md。

来源与版本：

- [arXiv:2606.13005v1](https://arxiv.org/html/2606.13005v1)：测量反馈与策略
- [arXiv:2606.13005v1](https://arxiv.org/html/2606.13005v1)：能量奖励与训练
- [arXiv:2606.13005v1](https://arxiv.org/html/2606.13005v1)：玻色哈伯德模型
- [arXiv:2606.13005v1](https://arxiv.org/html/2606.13005v1)：GHZ与总结
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1088/0256-307x/43/11/110602)：Abstract（归档文本）
- [CPL网站正文，稿件日期2026-10-16；区别于arXiv:2606.13005v1](https://cpl.iphy.ac.cn/en/article/pdf/preview/10.1088/0256-307X/43/11/110602.pdf)：pp.3–5：fidelity定义、Fig.2/3、最终保真度与演化时长；U0能量由Fig.2(a1)读图

## Fast machine learning for quantum control of microwave qudits on edge hardware

[论文](https://doi.org/10.1007/s42484-026-00455-9) · `doi:10.1007/s42484-026-00455-9`

平台：微波 qudit；数值与 HLS 综合。材料：预印本全文。收录：候选，未升级。角色：method。

当前状态：**参考实现已运行**。原15维模型的10,000标签、MLP/MoE/MR监督训练和物理微调、两种宽度蒸馏与12配置搜索已完成。追加开发集选出的三个配置各10轮微调，在预先固定的1000个新角度上平均平方trace误差为0.003459/0.003179/0.002512，较微调前降低41.1%–65.9%；全部报告，旧测试选模结果另列。原文100配置搜索、区域选步与软件量化等仍缺，整篇未完成。

运行记录：

- [微波 qudit 三点数值优化](results/qudit-snap-20261102/metrics.json)：原15维闭系统的三角度SNAP标签优化与传播步长对照。 限制：未训练MLP/MoE/MR；spline、单位、初猜和投影指标的本地约定单列。
- [SNAP标签到MLP训练小规模运行](results/qudit-snap-learning-profile-20261102/metrics.json)：24个原模型数值标签，19/2/3划分；50epochs和一批物理微调，测试网络误差仍高。 限制：仅MLP848；未达原10000标签、架构搜索及微调预算；单位、网络宽度、划分等本地约定单列。
- [SNAP 10,000 标签与三种网络](results/qudit-snap-learning-10000-20261102/metrics.json)：10,000标签、50点平滑、三网络50 epochs与10轮物理微调；微调后MoE平均平方误差0.00311最低，MLP最大0.0704最低。 限制：每架构一条轨迹，无100架构搜索或量化；蒸馏另列；原文投影保真度公式与选中层宽未取得，不能与Table 1直接排名。
- [SNAP MoE→MLP 知识蒸馏](results/qudit-snap-distill-20261102/metrics.json)：10,000线性角度教师标签；848与6,368参数学生同预算对照，KD平均平方误差0.01774/0.00397，同宽基线0.02343/0.00697。 限制：两臂均无物理微调；无同宽已微调对照、100架构搜索与Table 1层宽；教师为本地MoE。
- [SNAP 缩减版 MLP 架构搜索](results/qudit-snap-search-20261102/metrics.json)：12个生成配置、50 epochs监督；3,304参数（64/8/64）平均平方误差0.00572最低，但最大0.231；单层网络明显更差。 限制：仅12配置，搜索阶段无微调；测试物理误差Pareto仅作事后探索，后续微调与新角度评估另列。非原文100配置/11 Pareto，不能与Table 1直接排名。
- [SNAP 三配置微调：历史测试选模](results/qudit-snap-search-finetune-20261102/metrics.json)：按旧测试物理误差选出三配置，各50 epochs监督和10轮物理微调；旧测试平均平方误差0.003088/0.002997/0.003337。 限制：架构选择与报分共用旧1000测试角度，不是独立泛化评估。历史文件保留；物理微调直接最小化门误差，原文件称其使用平滑标签的说明有误。
- [SNAP 开发集选模与新角度评估](results/qudit-snap-dev-selected-final-20261103/metrics.json)：按开发MSE选三配置，固定10轮物理微调；1000个新角度的平均平方trace误差0.003459/0.003179/0.002512，较各自微调前降低41.1%/55.8%/65.9%。 限制：全部三配置均报告，不据新结果再选模型；新旧角度上的排名不同。仅12候选配置中的局部训练，非原100配置/11 Pareto；单位、投影公式等差异保留，量化未完成。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：复用现成小型网络、量化和 HLS 工具，先确认作者训练/综合工程。

缺少的条件：原文100配置/11 Pareto架构搜索及QKeras 1–8 bit软件量化未完成；本地12配置搜索中已按开发MSE选三配置完成10轮微调和新角度评估。两种宽度蒸馏仍缺同宽已微调对照及Table 1选中层宽。原标签、spline结点、精确单位与投影保真度公式未取得。MR固定取最后微调轮，未按区域手工拼选。

比较方式与限制：控制误差、模型大小、量化误差与综合资源；综合结果不能当板上闭环。

来源与版本：

- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：任务与离线数据
- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：模型与训练
- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：精度与蒸馏
- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：量化综合及展望
