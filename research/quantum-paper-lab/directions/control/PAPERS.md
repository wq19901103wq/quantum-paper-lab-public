# 实验控制与自动优化：逐篇实现状态

190 项运行记录；完整复现 1 篇。共享基线运行不代表论文方法已实现。

![实验控制与自动优化的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`071c4b2b924043521d138051e4b66dec6228183380aa2213efbd2eaedc229065`

## Reinforcement learning in cold atom experiments

[论文](https://www.nature.com/articles/s41467-024-52775-8) · `https://www.nature.com/articles/s41467-024-52775-8`

平台：中性原子 MOT。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。用作者的磁光阱查表模型和荧光图像生成器，按发布版预算完成 DDPG 训练。图 4b 两种偏移各评估 200 回合，重现了突变后下一步的补偿和末步设定。第 24 步本地提前接近最大红失谐，两组分别比原图高 3.841Γ 和 5.324Γ。第 16 步论文补偿约 93.98%，本地为 82.90%，低 11.08 个百分点。按设定值 6Γ 判断，两组均值曲线本地第 24 步转冷，原图第 25 步转冷。第 16 步补偿 82.90%，原图 93.98%，相差 −11.08 个百分点。等权通过 3/50 点。突变组第 24 步原图为 2.921Γ，已有轨迹最低为 8.24145Γ。

运行记录：

- [MOT 仿真兼容移植短运行](results/mot-smoke-20261102/metrics.json)：作者查表环境、生成器和 DDPG 移植，20 预热与20训练回合。 限制：完整预算训练仍在运行，短运行只确认方法可执行。
- [MOT 原预算 DDPG 完整训练](results/mot-full-20261102/metrics.json)：作者release预算：25,000步预热+1,500,000步/60,000更新；最终10次评估均值6.206，本地固定参照3.079。 限制：PyTorch移植非作者TF1轨迹；单一seed和10次评估；本地参照不随隐藏偏移调整；Fig.5漂移与三输入未做。
- [冷原子磁光阱图 4b 仿真与原图逐步对照](results/mot-fig4b-20261211/metrics.json)：两种偏移各评估 200 回合。第 16 步突变组相对恒定组的补偿为 0.684Γ，论文约 0.775Γ。末步均与原图相差约 0.01Γ，但第 24 步两组分别高 3.841Γ 和 5.324Γ。 限制：沿用单一训练种子的最终模型。论文曲线取自期刊图 4b 左图，作者原始数表和策略权重未公开。
- [磁光阱图 4b 的转冷时刻](results/mot-trajectories-20261215/metrics.json)：第 16 步论文补偿约 93.98%，本地为 82.90%，低 11.08 个百分点。按设定值 6Γ 判断，两组均值曲线本地第 24 步转冷，原图第 25 步转冷。 限制：原图只有均值曲线，无法由此确定各回合转冷步，也无法估计提早转冷对末端奖励的影响。
- [磁光阱图 4b 的阶跃补偿](results/mot-response-20261215/metrics.json)：第 16 步补偿 82.90%，原图 93.98%，相差 −11.08 个百分点。 限制：统一平移一步不能解释两组第 24 步的偏差。
- [磁光阱图 4b 的配对种子](results/mot-mixture-20261216/metrics.json)：等权通过 3/50 点。突变组第 24 步原图为 2.921Γ，已有轨迹最低为 8.24145Γ。 限制：共同重加权也无法补齐。结论只涵盖这批轨迹和固定策略。

可复用源码：

- [RL coach for MOT](https://github.com/MPI-IS/RL-coach-for-MOT/releases/tag/1.0)（作者源码；许可：Apache-2.0）：论文 Code availability 指向这个 1.0 发布版本，包含模拟 MOT 的强化学习训练与评估代码；不提供真实实验装置的在线访问。

可实现部分：从作者 1.0 发布版本的模拟 MOT 环境与已有训练/评估入口开始。

缺少的条件：正文与发布版的预热、噪声和插值设定有差异。图 4b 只有一个独立训练种子，第 24 步进入最大红失谐过早。图 5a 七档漂移输入已与原图对照，部署时如何叠加随机偏移、奖励取样及归一化方式仍未确认。图 5b 的三输入生成器未在 1.0 版中找到。原图只有均值曲线，无法由此确定各回合转冷步，也无法估计提早转冷对末端奖励的影响。统一平移一步不能解释两组第 24 步的偏差。共同重加权也无法补齐。结论只涵盖这批轨迹和固定策略。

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

当前状态：**参考实现已运行**。在已查看的两条起点、学习种子 2–5 上，新增八组“λ10 + 保真度保护”训练，并只读复用原 λ0/λ10 基线。此前退步最明显的 origin0／seed5，完整门 F_Haar 从 97.1196% 提高到 98.0397%，但泄漏从 1.2871% 增至 1.5753%。按原标准，相对 λ0 同时降低泄漏并保住门效果的组数从无保护的 7/8 降到 4/8；八组泄漏全部高于无保护 λ10。每步 F 不下降没有带来更好的最终联合表现，不建议直接替换原训练。 本轮八组最终 F 均高于各自起点，但保护规则只约束固定仿真中的确定性快速传播 F，不保证优于另一条训练轨迹；相对 λ0 仍有两组超过 0.2 个百分点的下降容差。已见种子上的诊断后改进不能作为未见种子稳定性测试。两条起点同源、每组仅 128 回合；未覆盖独立起点、物理扰动或硬件。此规则不是 CPO，实现与原文仍有差异，论文复现状态不变。 历史结果：固定原设置新增学习种子 2–5，两条起点 × λ=0/10，共完成 16 次训练、204,800 步。八个新配对的泄漏均下降，相对降幅 14.44%–38.74%；其中 7/8 同时保住门效果，6/8 的 F_Haar 严格不下降。origin0／seed5 的 F_Haar 从 97.6455% 降至 97.1196%，下降 0.526 个百分点，超过预设 0.2 个百分点容差。因此不能认定泄漏与门效果的联合改善在新种子中一致重复。 只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。 发现阶段 seed 0/1 的四配对均改善，但均未减半；此前好起点小探索训练改善完整门，其余冷启动或大探索组失败。从零 IU/TU、Haar 目标及四档占据权重短训练均未得到有效完整门，历史失败持续保留。原文 0.336 μs 达 99.910%。本地八组此时为 62.7873%–65.8578%，最高分都在 0.400 μs，最好一组为 98.5131%。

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
- [里德堡 CNOT 表 1 的关断时刻](results/rydberg-cutoff-20261215/metrics.json)：原文 0.336 μs 达 99.910%。本地八组此时为 62.7873%–65.8578%，最高分都在 0.400 μs，最好一组为 98.5131%。 限制：沿用本地扩展脉冲和既有搜索。未对齐原文 IU 的训练预算、奖励和初始化。

可复用源码：

- [Pulser](https://github.com/pasqal-io/Pulser)（可借用工具；许可：Apache-2.0）：可参考里德堡原子排列、脉冲序列与局部动力学模拟，帮助搭建门控制的学习实验；不含本文增量更新的强化学习算法，能级与控制模型须另行核对。
- [ARC](https://github.com/nikolasibalic/ARC-Alkali-Rydberg-Calculator)（可借用工具；许可：BSD-3-Clause）：可计算里德堡能级、寿命与原子间相互作用，为理解门模型提供物理参数参考；不包含本文的门优化或强化学习训练实现。
- [QuTiP](https://github.com/qutip/qutip)（可借用工具；许可：BSD-3-Clause）：已直接构造双原子四能级哈密顿量、衰减算符与 Lindblad 生成元；物理任务定义按正文编写。 新增完整逻辑通道、to_choi与unitary-target process_fidelity，泄漏通道Haar公式另按存活率计算。
- [SciPy](https://github.com/scipy/scipy)（可借用工具；许可：BSD-3-Clause）：已复用 eigh 与 expm_multiply：训练分步传播，最终固定脉冲用完整增广生成元重算。
- [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3)（可借用工具；许可：MIT）：复用 Gaussian 策略、回调、日志与存取；读取 rollout buffer 拆首批回报/梯度，通过 log_std_init 调初始探索尺度，标准差仍可学习。
- [SB3-Contrib](https://github.com/Stable-Baselines-Team/stable-baselines3-contrib)（可借用工具；许可：MIT）：直接复用 TRPO 完成 IU/TU 及初值、去惩罚、探索尺度和新旧终点目标对照；普通梯度分解另记，不改共轭梯度或线搜索。尚无作者策略或完整预算结果。 本轮通过子类调用原 TRPO.train()，新增确定性 F 不降的接受条件；失败仅恢复 actor，未重写原优化器。
- [pycma](https://github.com/CMA-ES/pycma)（可借用工具；许可：BSD-3-Clause）：复用 pycma 4.4.0 与共用优化器接口完成同模型两目标脉冲搜索及固定旧脉冲后的受限控制尾段；追加段优化保留泄漏的完整门 F_Haar，非本文 IU/TRPO 方法。

可实现部分：直接复用 QuTiP 5.3.1 算符及通道函数、SciPy 传播、SB3-Contrib 2.7.1 TRPO、SB3 策略日志和 pycma 4.4.0；共同模块承担动力学、评分和真实调用预算。参考 Pedersen 的投影通道 Haar 公式、Krotov 1.3.0 的 d² 矩阵单位传播、Sola v1 的双光子光移机制及 Pulser 1.6.1 相位参考文档。缩时对照阅读 RydOpt 固定源码中的占据积分、误差筛选及最短时长选择，SchusterLab QOC 中的占据正则；只参考思路，未安装、运行或复制这两个项目，模型和权重差异已注明。 训练取舍时阅读 RL4qcWpc v2 §4.2、式(2)及固定奖励/配置源码，仅参考保真度收益与占据代价分项加权；未复制、安装或运行，上游许可未确认。上游为不同目标态、CZ/PPO/JAX、自然对数与部分归一化，本地保留 Haar/TRPO、log10 和原占据定义。 本轮阅读 RPL 固定源码，采用固定基准动作加零初始化残差的结构，未复制或运行上游 DDPG/HER。也阅读 RlfdQcontrol 示范负对数似然预训练代码和 imitation BC 文档，本轮未采用行为克隆；两个上游仓库级许可未确认。 降低泄漏时阅读 qopt 固定源码的末端子空间泄漏定义与 Q-CTRL CZ 教程的占据积分代码，区分末端损失与中途占据；只参考定义与思路，沿用本地完整开放系统、TRPO 和残差环境，未复制、安装或调用上游服务。 稳定性研究参考 SB3 v2.7.1 多种子建议和 rliable 固定源码的分布展示方式；未调用 rliable。直接复用 SciPy 1.12.0 exact 二项区间，分起点报告；旧种子只读复用，新增种子 2–5，未重写训练器。 保真度保护直接复用 SB3-Contrib 2.7.1 TRPO.train()，本地子类只补确定性完整脉冲的 F 接受条件；拒绝时恢复 actor（含 log_std），独立 critic 更新保留。参考 CPO 摘要与固定优化器源码的约束检查、失败恢复，未复制、安装或运行 CPO，也未实现其约束梯度或理论保证。

缺少的条件：作者训练代码未确认；本地各组 128 回合未对齐原文 25,000 epochs，初始化、动作边界、占据计数、分段方案、25 维含时间观测与残差结构存在差异。从零短训练的失败原因与完整预算表现尚未完全区分。独立 CMA-ES 只覆盖有限脉冲族，并非 IU/TRPO；缩时研究只覆盖两条固定输入与一个优化器种子，旧 seed 1 仍约 6.12% 泄漏、seed 2 无同时达标的更短尾段。好起点训练仅来自一个旧 CMA 脉冲，历史搜索和训练成本另计；两档探索和单个泄漏权重不说明最优设置。只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。 新种子已检验训练随机性并出现门效果退步；热运动、硬件带宽、全局场关闭和漂移噪声仍未研究，不能据本地结果判断作者未公开脉冲的质量。 本轮八组最终 F 均高于各自起点，但保护规则只约束固定仿真中的确定性快速传播 F，不保证优于另一条训练轨迹；相对 λ0 仍有两组超过 0.2 个百分点的下降容差。已见种子上的诊断后改进不能作为未见种子稳定性测试。两条起点同源、每组仅 128 回合；未覆盖独立起点、物理扰动或硬件。此规则不是 CPO，实现与原文仍有差异，论文复现状态不变。 逐步 F 不下降的保护让联合改善从7/8降至4/8，泄漏减半且保F从2/8降至0/8，尚未解决最终门效果与泄漏共同改善。沿用本地扩展脉冲和既有搜索。未对齐原文 IU 的训练预算、奖励和初始化。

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

当前状态：**作者工程部分已运行**。修订图 3a、b 的 86 组条件各跑 1,000 回合，图 3c、d 在 522 个实测回合的重叠窗口上另作离线重算。图 4 的 45 组冻结控制器评估已重放，微分控制器另跑 2,048 个验证回合，两个工况的最终选参与归档一致。初版图 6 的两条标定曲线已从模型重新生成，初态能量和末态温度按原图精度均一致。修订图 4 的微分控制器已从 Sobol 初值跑完八次搜索，24 项参数、八个验证均值与作图记录一致。重新测试所得能量、存活率和高温冷却曲线也与作者作图数据一致。同图的 Kalman 控制器也从头跑完八次搜索，48 个参数和八个验证奖励与作者归档一致。两工况共 2,000 个测试回合的能量、存活率及高温冷却曲线均与原图一致。修订图 4 粒子滤波控制器也已从头运行。两种工况共新跑 180,224 个调参回合。八次搜索的参数、入选编号及验证奖励达到预定标准，能量、存活率和高温冷却曲线与原图一致。 修订图 4 的 SAC 共从头训练并测试 30 个策略。两种工况的 12 项柱值均达标，高温 546 μs 的能量最低者均为大网络。小、大网络的高温曲线各通过 100/100 个时点，仿射策略通过 97/100 个时点，整项为部分复现。高温曲线的起点能量，作者权重复跑为 506.51 μK，重训为 494.48 μK，差 −12.02 μK。枚举全部配对抽法后仍为 97/100 个时点在容限内。散粒噪声和四倍更新预算的 25,000 回合与作者归档一致。新版图 4c 的 12 条摩擦曲线全部达标，764 个点和 48 项汇总值的最大绝对差均为 0。106 点全部达标。按最后一箱计算，达到最终奖励九成需要 2,650 回合，比正文多 400 回合。高温下大网络比普通小网络低 29.030 μK，作者差距为 31.976 μK。三种统计下大网络都排在原六种反馈控制器首位。

运行记录：

- [作者腔冷却控制器](results/cavity-20261027/metrics.json)：13 组冻结控制器各运行 2 回合，并重算作者数据摘要。 限制：小样本仿真，未重训；作者数据摘要不是新真实实验。
- [作者腔冷却 Fig.4 完整冻结策略仿真](results/cavity-full-20261102/metrics.json)：45组各1000回合，同测试种子重新执行；六类中间数组及原统计与作者归档完全一致。 限制：已重现修订仓库Fig.4；未重新训练或搜索参数，同种子结果不是独立泛化测试。
- [Peters 等修订图 3 的冻结策略仿真与实测窗口重算](results/peters-fig3-20261211/metrics.json)：22 个失谐点和 21 个光子计数点分别跑理想、受扰两种条件，每点 1,000 回合。86 个条件的存活率、标准误及幸存回合的 546 μs 能量与作者作图数据逐项相同。 限制：仿真重放沿用作者冻结权重及测试种子。图 3c、d 的 522 个回合来自实测，已单列离线重算。原训练与控制器调参仍待复现。
- [Peters 等初版图 6 的轴向能量与温度标定](results/peters-calibration-20261211/metrics.json)：从模型重算 51 个固定能量点和 50 个温度点，透射率与作者归档的最大绝对差为 1.31 × 10⁻⁶。按实测透射率反推，初态能量 429(48) μK、末态有效温度 45(10) μK，均与原图一致。 限制：沿用作者的计数和热采样种子。完成范围是两条标定曲线及其反演，整篇的独立重训、选模和传统控制器调参仍待完成。
- [Peters 修订图 4 的微分反馈控制器最终选参](results/peters-differentiator-selection-20261211/metrics.json)：在标准和高温工况中分别复评四组候选参数，共新跑 2,048 个验证回合。八个平均奖励与作者归档的差值均为 0，两个赢家与原图使用的控制器参数一致。 限制：从四次搜索的获胜参数开始，完整搜索和 SAC 重训仍待完成。能量与存活率取自此前各 1,000 个测试回合。
- [Peters 修订图 4 的微分控制器从头调参与测试](results/peters-differentiator-search-20261212/metrics.json)：从 Sobol 初值运行 180,224 个搜索回合，八次搜索的 24 个参数和八个验证平均奖励均与作者一致。两种工况各新跑 1,000 个测试回合，能量与存活率和原作图数据的差均为 0，高温冷却曲线 100 点一致。 限制：沿用作者的测试种子。作者公开的调参原值限于各次获胜参数及验证均值。Kalman 控制器的后续复现单列。
- [Peters 修订图 4 的 Kalman 控制器从头调参与测试](results/peters-kalman-search-20261212/metrics.json)：从 Sobol 初值新跑 180,224 个搜索回合，八组共 48 个参数与八个验证奖励均与作者相同。两个工况各新跑 1,000 个测试回合，平均轴向能量和存活率与原图一致，高温曲线 100 点的均值和标准误差值均为零。 限制：测试沿用作者作图种子。粒子滤波控制器的从头调参与 SAC 五种子按原预算重训及选模仍待完成。
- [Peters 修订图 4 的粒子滤波控制器从头调参与测试](results/peters-particle-search-20261212/metrics.json)：两种工况共新跑 180,224 个调参回合。八次搜索的参数、入选编号及验证奖励达到预定标准，能量、存活率和高温冷却曲线与原图一致。 限制：沿用作者作图种子。复用此前同条件仿真的 10,000 个测试回合。原预算五种子 SAC 重训和选模仍待完成。
- [Peters 修订图 4 的 SAC 从头训练与测试](results/peters-sac-20261212/metrics.json)：三种策略、两种工况和五个训练种子共完成 30,658,560 个环境步与 30,000 个测试回合。12 项柱值均达标，六种控制器中大网络在高温 546 μs 的能量最低，与论文一致。图 4c 的小网络、大网络、仿射曲线分别通过 100/100、100/100、97/100 个时点。 限制：高温仿射曲线在 0、0.0273、1.2285 ms 三点超出原定同时容限。技能在 SAC 整项上的验收未通过，整篇保留为部分复现。
- [Peters 等修订图 4c 的仿射策略](results/peters-affine-20261215/metrics.json)：高温曲线的起点能量，作者权重复跑为 506.51 μK，重训为 494.48 μK，差 −12.02 μK。枚举全部配对抽法后仍为 97/100 个时点在容限内。 限制：三个超差时点未变，五个种子的重采样无法补足作者训练过程记录。
- [Peters 等新版冷却反馈仿真](results/peters-update-20261215/metrics.json)：散粒噪声和四倍更新预算的 25,000 回合与作者归档一致。新版图 4c 的 12 条摩擦曲线有 10 条逐点吻合。 限制：大网络的两条摩擦曲线仍有偏差，旧版从头训练的三处超差未消除。
- [Peters 等新版图 4c](results/peters-kernels-20261215/metrics.json)：新版图 4c 的 12 条摩擦曲线全部达标，764 个点和 48 项汇总值的最大绝对差均为 0。 限制：仅覆盖指定种子和冻结权重。仿射策略从头训练仍有 3 个时点超差。
- [Peters 图 7 的学习曲线](results/peters-training-20261215/metrics.json)：106 点全部达标。按最后一箱计算，达到最终奖励九成需要 2,650 回合，比正文多 400 回合。 限制：取末十箱平均得到正文的 2,250 回合，作者未明示窗口。
- [Peters 冷却图 4 的三种能量比较](results/peters-energy-20261216/metrics.json)：高温下大网络比普通小网络低 29.030 μK，作者差距为 31.976 μK。三种统计下大网络都排在原六种反馈控制器首位。 限制：冻结策略与重训策略分开报告，高温仿射曲线的三个超差点仍保留。

可复用源码：

- [单原子腔冷却作者实现](https://github.com/math2peters/deep_RL_cavity_feedback_cooling)（作者源码；许可：MIT）：Code availability 归档段 103 指向作者仓库。

可实现部分：优先使用作者 deep_RL_cavity_feedback_cooling 的模拟反馈、源码与 source data。

缺少的条件：图 4 的三种传统控制器已从头调参与测试，SAC 三种策略已完成两工况、全预算的独立训练。高温仿射曲线有三个时点超出预定同时容限。作者公开了图 4 的入选权重和测试归档，定位两次训练首次分开的步骤仍缺作者相应的中间权重和训练记录。三个超差时点未变，五个种子的重采样无法补足作者训练过程记录。仅覆盖指定种子和冻结权重。仿射策略从头训练仍有 3 个时点超差。取末十箱平均得到正文的 2,250 回合，作者未明示窗口。冻结策略与重训策略分开报告，高温仿射曲线的三个超差点仍保留。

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
- [arXiv:2606.30765v1 PDF](https://arxiv.org/pdf/2606.30765v1#page=10)：第 8–9 页 Temperature and Energy Measurements，第 10 页图 6a、b 的透射率曲线、实验点及图例。

## Magnetic field regression using artificial neural networks for cold atom experiments

[论文](https://arxiv.org/abs/2305.18822) · `arxiv:2305.18822`

平台：中性原子 Er 磁场标定。材料：全文。收录：参考库。角色：method。

当前状态：**尚缺实现条件**。已读全文：任务为普通 UHV 腔体的静态磁场回归；模型输入尚不完整，未运行论文方法。

运行记录：

- 本条目尚无可报告的算法运行。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：用现有回归库接入外部磁场到中心磁场的数据拟合，优先查作者训练脚本。

缺少的条件：优先取得三对线圈单位电流及地磁在各传感器和中心的场响应，或作者标注数组。独立生成另需采样分布，原预算重训还需两层网络宽度、优化与早停设置。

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

当前状态：**参考实现已运行**。部分复现。图 S8 三档只有中档的累计收益和曲线误差同时达标，最优档位不同。与图 5a 一致，漂移加快后净收益消失。图 5b 首批交叉位置比论文高 49.6%。图 5c 首批每门控制量越多，学习越慢。新一批每门 30 个控制量，按门类型分组并用独立样本估计奖励基线初值，交叉位置高 3.82%，同轮倒数斜率比原图重算值低 2.42%。训练前和理想控制仍未同时吻合。图 5c 固定每门 30 个控制量时，中段从 d=3 到 15 学习速度总体下降，近优时变化方向随选点而变。同一码距内用相同的训练种子比较两套门灵敏度，换一套灵敏度也会改变近优时的变化方向。局部结构最相近的 d=13 和 15，按式 (8) 从图 5b 重算，速度下降约 5.54%。本地每距四个种子、两套灵敏度，固定策略只换理想参照，速度变化从 −1.92% 转为 +3.93%。合并参照后为 +0.97%，与原图相差 6.51 个百分点。直接拟合图 5c 散点为 −3.99%，本地同坐标为 +2.12%。测量波动足以改变方向，仍无法确认近优学习速度与规模无关。补齐 d=11 并提高三距参照精度后，按式 (8)，d=13 到 15 原图 −5.54%，本地 −0.89%。直接拟合图 5c 原图 −3.99%，本地 +0.54%。两种方法下变化都小于本地测量波动。进一步补测理想控制和四轮策略后，13→15 的式 (8) 速度下降 1.17%，图 5c 散点斜率下降 0.66%。只去掉第一个拟合中心，式 (8) 的变化就转为 +2.67%，仍不能确定变化方向。在一个码距去掉一个完整种子组，13→15 的变化介于 −3.22% 和 +2.69% 之间。将 d=13 嵌入 15 后，整码速度下降 2.64%，删去第 4 组配对训练转为上升 1.00%。467 对直接更新条件相同的门，超额错误率的衰减速度下降 0.35%。码距 13→15 的式（8）学习速度变化，原图为 −5.54%，本次为 −2.64%，差 +2.90 个百分点。两套灵敏度场分别得到 −6.86% 和 +1.58%。式（8）的变化为 −2.64%，原图 −5.54%。当前解码测量的一阶标准误约 6.09 个百分点，固定总数重分配且每处预期至少 25 次失败时约 4.78 个百分点。图 5c 的速度变化为 −2.73%，原图为 −3.99%。两组相差 9.08 个百分点，计数标准误为 9.55 个百分点。按式（8）从码距 13 到 15，原图降幅约 5.54%，本地为 2.64%，测量区间跨零。与三条红线相差不超过 10% 时，码距从 13 增到 15，每门 30 个控制量的速度下降 1.15% 至 4.87%，每门 10 个时方向随选点改变。

运行记录：

- [Stim + PyMatching](../qec/results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [RL 控制量子纠错的 Qiskit 固定熵系数对照](../qec/results/qec-rl-steering-20261028/metrics.json)：固定熵系数 0.01，两个种子。周期 1000 的归一化收益约 +0.13，150 为 −0.28 至 −0.30，75 约 −0.89。 限制：单一熵系数无法确定图 5a 跨熵系数的临界频率。周期 150 在论文所报临界值附近。复跑 Aer 需要 OMP_NUM_THREADS=1。
- [Sivak 等图 5a 和 S8 的漂移跟踪与探索成本](../qec/results/rl-qec-stim-20261213/metrics.json)：周期 1000、E.R. 0.1、0.01、0.001 的累计收益依次为 −0.641、+0.810、+0.900。三档最高收益在周期 150 为负，在 300 为正。 限制：周期 1000 时，主设置的三个采样种子均为弱探索最优，原图中档最优。另做 12 次训练，减半熵权重可使中档最优，但强档收益与原图异号。只测一个门噪声实例，噪声和熵权重参考过原图，未还原全部优化细节。
- [Sivak 等图 5b、5c 的电路规模、交叉阈值和学习速度](../qec/results/rl-qec-scaling-20261213/metrics.json)：14 条电路的控制量和距离均相符。d=5 至 15 每个探测器最多关联 25 个门通道。图 5b 的阈值从原图复算约 1.795×10⁻³。图 5c 按全部框内点拟合，三束中两束与红线相差不超过 10%。 限制：独立仿真仅覆盖电路与依赖。图 5b、5c 缺逐门噪声、初始化和训练配置。图 5c 的坐标与图注有出入，倒数公式和拟合窗口来自事后推断。
- [Sivak 等图 5b、5c 的带噪训练和逻辑解码](../qec/results/rl-qec-static-20261213/metrics.json)：七种码距、每门三档控制量各训练 500 轮。图 5b 的训练曲线最集中于 2.677×10⁻³，高于论文阈值 49.6%。图 5c 用倒数坐标拟合的斜率为 3.928、0.928、0.516，均低于原图。 限制：未确认原电路和逐门噪声、每轮预算、优化与作图设置。每组一个实例，最优参照已偏低，d≥9 的失败数不足以估计相对收敛速度。
- [Sivak 等图 5b、5c 的奖励基线初值、阈值和同轮学习速度](../qec/results/rl-qec-threshold-20261214/pilot/metrics.json)：七个码距各训练两组 500 轮。固定组首段没有公共区间。用独立样本估计初值后，按门类型分组的交叉位置为 0.00185834，比论文高 3.82%。按倒数公式，67 对同轮次的合并斜率为 1.33695，比原图重算值低 2.42%。 限制：每个条件一条完整训练轨迹。按原图横坐标标定，门序、噪声、分组、初值与优化参数尚未确认。没有一个码距的训练前与理想控制错误率同时落在原图 ±20% 内。
- [Sivak 等图 5c 固定每门 30 个控制量时的学习速度](../qec/results/rl-qec-speed-20261214/metrics.json)：七个码距各三次 500 轮训练。按图注重算，第 130–180 轮从 d=3 到 15 的收敛系数在原图下降 26.8%，本地下降 17.8%。合并七码距后仅相差 0.38%。第 220–280 轮原图上升 11.7%，本地上升 5.7%。补测到第 340 轮后，按相近进度比较原图下降 26.0%，本地下降 5.8%，重采样中超过一半点数不足。 限制：每个码距只有一份物理噪声实例，局部奖励关联的门数不同。图注公式与图中散点对应的坐标不同。原始电路、训练配置与选点方式未完全确认。
- [Sivak 等图 5c 两组门灵敏度下的规模效应](../qec/results/rl-qec-size-20261214/metrics.json)：七个码距沿用 14 条训练，换一组门灵敏度后按相同种子新做 14 条。第 220–330 轮从 d=3 到 15，式 (8) 的原图速度上升 12.66%，旧组下降 4.51%，新组上升 21.66%，平均上升 8.54%。按相近进度比较，原图下降 26.94%，本地下降 4.58%。 限制：只有两份灵敏度和两组训练种子。近优同轮首尾变化的解码抽样区间为 −24.46% 至 +47.80%。相近进度仅 3,129/10,000 次抽样点数足够。局部结构会变，原门序、底噪、灵敏度、训练和选点细节仍不全。
- [Sivak 等图 5c 局部结构相近时的整套纠错电路学习速度](../qec/results/rl-qec-precision-20261214/metrics.json)：复用 12 条训练，补测约 9.06 亿次十周期存储。码距从 13 增至 15，控制量增加 34.13%。按式 (8) 重算图 5b 的速度下降 5.54%，本地下降 4.52%。图 5c 散点的斜率下降 3.99%，本地同坐标下降 3.11%。 限制：局部结构近似匹配。两套灵敏度下的速度变化方向相反。式 (8) 的 95% 解码抽样区间为 −21.34% 至 +18.75%，不含训练和读图误差。作者的门序、逐门噪声、批量和选点仍未确认。
- [Sivak 等图 5c 的训练种子和理想参照对照](../qec/results/rl-qec-seeds-20261214/reference/metrics.json)：每个码距四个训练种子、两套门灵敏度。固定 16 条轨迹，只换理想参照，码距 13 到 15 的式 (8) 速度变化从 −1.92% 转为 +3.93%。合并参照后为 +0.97%，图 5b 同轮重算为 −5.54%，相差 6.51 个百分点。图 5c 实际散点为 −3.99%，本地同坐标为 +2.12%。 限制：固定训练后，合并参照与策略计数联合重抽的中央 95% 范围为 −12.42% 至 +17.19%。两批共享策略，不能当作独立训练。局部性质有差异，作者门序、逐门噪声与灵敏度、批量和选点仍未确认。
- [Sivak 等图 5c 三个相近码距的学习速度](../qec/results/rl-qec-matched-20261214/metrics.json)：复用 20 条训练并补 4 条，新增 116 批测量。第 220–330 轮，码距 11、13、15 的式 (8) 速度原图约 0.7952、0.8492、0.8022，本地 0.8388、0.8413、0.8338。13→15 原图 −5.54%，本地 −0.89%，相差 +4.65 个百分点。图 5c 散点原图 −3.99%，本地 +0.54%。 限制：联合重抽理想和策略计数的中央 95% 范围为 −13.26% 至 +13.61%，重抽训练种子为 −8.08% 至 +5.63%。局部结构仍有差异，未确认作者门序、噪声、灵敏度、批量与选点。
- [Sivak 等图 5c 的理想参照与差分端点复测](../qec/results/rl-qec-endpoints-20261214/metrics.json)：复用 24 条训练，补测 96 批。第 220–330 轮，码距 11、13、15 的式 (8) 速度原图约 0.7952、0.8492、0.8022，本地 0.8388、0.8379、0.8281。13→15 原图 −5.54%，本地 −1.17%，相差 +4.37 个百分点。图 5c 散点原图 −3.99%，本地 −0.66%。 限制：联合重抽测量的中央 95% 范围缩窄 11.93%，仍为 −12.17% 至 +11.50%。按种子重抽为 −8.71% 至 +5.91%。去掉最早中心后本地变化转为 +2.67%。每距四个独立种子，局部电路和作者条件仍有差别。
- [Sivak 等图 5c 的训练种子差异与测量波动](../qec/results/rl-qec-dispersion-20261214/metrics.json)：按式 (8) 比较码距 13 和 15，原图约 −5.54%，本地 −1.17%，相差 +4.37 个百分点。固定 12 个中心，共享理想参照约占测量方差的 51.45%。逐次在一个码距去掉一个完整种子组，变化为 −3.22% 至 +2.69%。 限制：复用 24 条轨迹，每距四个独立种子。条件抽样固定已有预算，未重演补测轮次的选择。仍无法确认种子差异超出测量波动，也无法判定速度与规模无关。
- [Sivak 等图 5c 逐门对齐的规模对照](../qec/results/rl-qec-embedded-20261214/metrics.json)：码距从 13 增至 15，式 (8) 原图约 −5.54%，本地 −2.64%，相差 +2.90 个百分点。467 对直接更新条件相同的门，超额错误率衰减速度变化 −0.35%。 限制：四个配对种子，两套门灵敏度。删去第 4 组后整码变化转为 +1.00%。局部奖励还依赖更新条件不同的周边门，不能排除多轮传递的边界影响。
- [Sivak 等图 5c 的配对训练](../qec/results/sivak-pairs-20261215/metrics.json)：码距 13→15 的式（8）学习速度变化，原图为 −5.54%，本次为 −2.64%，差 +2.90 个百分点。两套灵敏度场分别得到 −6.86% 和 +1.58%。 限制：四组配对训练不足以确认变化方向。36 个重叠窗口共用训练数据。
- [Sivak 等图 5c 的解码次数](../qec/results/sivak-allocation-20261215/metrics.json)：式（8）的变化为 −2.64%，原图 −5.54%。当前解码测量的一阶标准误约 6.09 个百分点，固定总数重分配且每处预期至少 25 次失败时约 4.78 个百分点。 限制：分配仅为估算，未增加训练或解码，未确定变化方向。
- [Sivak 图 5c 的两组灵敏度场](../qec/results/sivak-fields-20261216/metrics.json)：图 5c 的速度变化为 −2.73%，原图为 −3.99%。两组相差 9.08 个百分点，计数标准误为 9.55 个百分点。 限制：共享理想参照只占两组差值方差的 0.13%。仍不能确定变化方向，未增加训练或解码次数。
- [Sivak 图 5c 的规模效应](../qec/results/sivak-nonlinear-20261216/metrics.json)：按式（8）从码距 13 到 15，原图降幅约 5.54%，本地为 2.64%，测量区间跨零。 限制：结论限于固定训练及中心，不能确定规模变化方向。
- [Sivak 图 5c 的共同筛点规则与规模效应](../qec/results/sivak-cutoff-20261216/metrics.json)：与三条红线相差不超过 10% 时，码距从 13 增到 15，每门 30 个控制量的速度下降 1.15% 至 4.87%，每门 10 个时方向随选点改变。 限制：这是既有数据的敏感性分析，不能确定作者采用的筛点规则。

可复用源码：

- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：用 Sparse Blossom 和通用 SI1000 先验解码十周期存储样本，在相同样本上另换两种先验比较。
- [Stim](https://github.com/quantumlib/Stim/tree/v1.16.0)（可借用工具；许可：Apache-2.0）：模拟距离 3 的漂移控制以及距离 3 至 15 的静态训练，计算局部依赖和探测器错误模型。
- [qec-sparse-exploration](https://github.com/InfiniData-Lab/qec-sparse-exploration/tree/0610fa04fb09ba3eb5d1031c2cd58e8b59497eb2)（独立示例；许可：Apache-2.0）：取用电路、加噪、漂移和静态误差模型。逐通道重建掩码，独立实现策略更新与评估。

可实现部分：Stim 逐个噪声通道计算策略梯度掩码。漂移时比较随机、均值、固定和理想轨迹。静态时独立测量起点和最优参照，按同一轮次和同一物理错误率分别比较。保留 qec-rl-lab 的固定熵系数对照。

缺少的条件：Google 代码专有。未确认原电路时序、逐门噪声、优化器、回放及损失相对权重。图 5b、5c 缺灵敏度、初始化区间、训练与评估预算、拟合选点。四组配对训练不足以确认变化方向。36 个重叠窗口共用训练数据。分配仅为估算，未增加训练或解码，未确定变化方向。共享理想参照只占两组差值方差的 0.13%。仍不能确定变化方向，未增加训练或解码次数。结论限于固定训练及中心，不能确定规模变化方向。这是既有数据的敏感性分析，不能确定作者采用的筛点规则。

比较方式与限制：[图 5a 与 S8](../qec/SIVAK_STIM_COMPARISON.md)分开报告跟踪收益与探索代价。图 5b、5c 分开记录[电路结构与原图复算](../qec/SIVAK_SCALING_COMPARISON.md)和[独立带噪训练](../qec/SIVAK_STATIC_COMPARISON.md)。旧 [Qiskit 对照](../qec/QEC_RL_STEERING_COMPARISON.md)只测一个熵系数，不能确定跨熵的临界值。[新一批 P=30 训练](../qec/SIVAK_THRESHOLD_COMPARISON.md)比较两种奖励基线初值、交叉位置和同轮次速度。[图 5c 分码距对照](../qec/SIVAK_SPEED_COMPARISON.md)比较同轮次和相近进度下的收敛系数。[更换门灵敏度](../qec/SIVAK_SIZE_COMPARISON.md)后，配对比较逻辑学习速度，另看局部物理门错误。[结构相近的三个码距](../qec/SIVAK_PRECISION_COMPARISON.md)保留整套电路，另取独立解码样本，区分式 (8) 和图 5c 的散点拟合。[训练种子与理想参照对照](../qec/SIVAK_SEEDS_COMPARISON.md)在 d=13 和 15 分开比较换训练种子与复测理想控制对速度估计的影响。[三距同轮比较](../qec/SIVAK_MATCHED_COMPARISON.md)补齐 d=11 的训练并增加三距理想参照，分别报告测量和训练种子的影响。[理想参照和差分端点复测](../qec/SIVAK_ENDPOINTS_COMPARISON.md)固定 24 条训练，比较两类测量与拟合轮次的影响。[训练种子与测量波动](../qec/SIVAK_DISPERSION_COMPARISON.md)区分共享参照对种子差异和均值的影响，比较换窗前后的配对变化。[逐门对齐的规模对照](../qec/SIVAK_EMBEDDED_COMPARISON.md)分别比较整码学习速度与局部更新条件相同的门和奖励。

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
- [Nature 655, 879–884 (2026)，补充材料与 arXiv:2511.08493v4](https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-026-10759-2/MediaObjects/41586_2026_10759_MOESM1_ESM.pdf)：补充表 I、VI A、VI B 式 (7)–(9)、VII A、图 S8、VIII 和算法 1。
- [arXiv:2511.08493v4](https://arxiv.org/src/2511.08493v4)：supp_figures/figS8.png 的四条策略曲线和第 25 轮起的三档策略熵。figures/fig5.pdf 的面板 b、c 散点与红线。

## Neural-network-based design and implementation of fast and robust quantum gates

[论文](https://doi.org/10.1103/4zzl-qbsf) · `doi:10.1103/4zzl-qbsf`

平台：超导 transmon。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**参考实现已运行**。轴自由和固定Rx连续门族各10000次两能级训练完成；新增3/4/5段复合脉冲九次搜索及矩形对照，并完成GRAPE五档与一条神经脉冲的50000次联合训练。复合脉冲与GRAPE均采用本地边界和预算；训练区间内神经损失更低，但单轨迹不能作方法排名。−50 至 50 MHz 内，复合脉冲 159/606 点、神经脉冲 50/202 点在原图半线宽内。零失谐时有 7/8 条曲线吻合。原图为 [−18.250, 26.500] MHz，本地为 [−13.292, 18.663] MHz。两端分别向内缩了 4.959 和 7.837 MHz，均超过灰线半宽 0.193 MHz。三、四、五段脉冲在原图笔画内的点数分别为 2/41、13/42、27/50。原图上半图推得的区间与下半图 133 个读数都相交。原图上下两部分在 133 个频点均相容，按训练损失选择的波形同时符合三项指标的有 26 点。图 5 训练区的四个平方系数全部吻合，共 748/748 点。平均不保真度为 1.335×10⁻⁵，正文约为 10⁻⁵。两图在训练区的 179 个可读点均可相容。按读出的脉冲传播仍只通过 59 点。图 5 的四个系数各命中 187/187 点，图 6 不保真度仍为 59/179。等权平均为 1.33493×10⁻⁵，原文约 10⁻⁵。

运行记录：

- [鲁棒门两能级原损失训练](results/robust-qubit-20261102/metrics.json)：原两能级模型、10000次Adam与矩形基线。 限制：正文重建；积分器、学习率和种子本地确定，未三能级/DRAG。
- [固定Rx连续门族原损失训练](results/robust-gateset-full-20261102/metrics.json)：连续角度、10000次更新及61×81网格，与矩形脉冲同条件比较。 限制：均值误差仍高于论文所述约1e−5；原平均分布未知，三能级与其他基线未完成。
- [鲁棒门的两能级复合脉冲对照](results/robust-composite-20261102/metrics.json)：3/4/5段、各三种子搜索完成；按训练损失选取，独立网格比较原损失及补充过程指标。 限制：等长脉冲、幅相边界及DE/L-BFGS-B预算为本地设置；不是Fig.16原配置复现，未包含三能级或DRAG。
- [正式版 GRAPE 与神经脉冲五档对照](results/robust-grape-full-20261102/metrics.json)：两能级60段GRAPE五档λ与一条神经脉冲联合训练50000次；训练区间内神经原损失更低、保真度更高，λ增大更平滑但控制变差。 限制：每档仅一条轨迹，原文按档多次重复；联合更新与本地预算不能作方法排名；全网格外推误差大。
- [鲁棒量子门图 16 的脉冲响应](results/robust-response-20261215/metrics.json)：−50 至 50 MHz 内，复合脉冲 159/606 点、神经脉冲 50/202 点在原图半线宽内。零失谐时有 7/8 条曲线吻合。 限制：三种复合脉冲的搜索边界与作者配置未对齐，图 16 下半图仍待对照。
- [鲁棒量子门图 16 的 Ramsey 频带](results/robust-ramsey-20261215/metrics.json)：原图为 [−18.250, 26.500] MHz，本地为 [−13.292, 18.663] MHz。两端分别向内缩了 4.959 和 7.837 MHz，均超过灰线半宽 0.193 MHz。 限制：三能级和 DRAG 比较仍缺。上半图分量反推的 404 个概率只作补充。
- [鲁棒门图 16 下半图的转移概率](results/robust-lower-20261215/metrics.json)：三、四、五段脉冲在原图笔画内的点数分别为 2/41、13/42、27/50。原图上半图推得的区间与下半图 133 个读数都相交。 限制：作者的最终脉冲与完整搜索参数未公开。未覆盖 DRAG、三能级续训。
- [图 16 复合脉冲的三项指标](results/robust-joint-20261215/metrics.json)：原图上下两部分在 133 个频点均相容，按训练损失选择的波形同时符合三项指标的有 26 点。 限制：仍缺作者的最终脉冲参数、完整搜索预算和三能级续训。
- [Kuzmanović 等附录 A 的失谐鲁棒门族](results/robust-waveforms-20261215/metrics.json)：图 5 训练区的四个平方系数全部吻合，共 748/748 点。平均不保真度为 1.335×10⁻⁵，正文约为 10⁻⁵。 限制：图 6 训练区的不保真度仅 59/179 个可读点吻合，另缺 8 点。只复现给定脉冲的演化，未还原训练。
- [鲁棒门图 5 与图 6 的相容性](results/robust-compatibility-20261216/metrics.json)：两图在训练区的 179 个可读点均可相容。按读出的脉冲传播仍只通过 59 点。 限制：逐点相容不能确定共用脉冲，图 6 还缺 8 个读数。
- [鲁棒量子门图 5、6 的自适应积分](results/robust-dopri-20261216/metrics.json)：图 5 的四个系数各命中 187/187 点，图 6 不保真度仍为 59/179。等权平均为 1.33493×10⁻⁵，原文约 10⁻⁵。 限制：更换积分方法没有改变任何逐点判定，原始控制值及训练条件仍不全。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：本地SU(2)传播、原损失网络、解析矩形基线及复合脉冲搜索。

缺少的条件：尚未确认作者代码和最终脉冲。三种复合脉冲的搜索边界与预算未对齐。两能级 GRAPE 和神经网络各完成一条轨迹，未按原文分档多次重复，平均误差分布不明。上半图分量反推的 404 个概率只作补充。未覆盖 DRAG 和三能级续训。仍缺作者的最终脉冲参数、完整搜索预算和三能级续训。图 6 训练区的不保真度仅 59/179 个可读点吻合，另缺 8 点。只复现给定脉冲的演化，未还原训练。逐点相容不能确定共用脉冲，图 6 还缺 8 个读数。更换积分方法没有改变任何逐点判定，原始控制值及训练条件仍不全。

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

缺少的条件：目前可用摘要，OpenAlex 仅列出版位置。缺 Hamiltonian、噪声及资源约束、确定性协议、主指标和 DRL 训练与选模预算。

比较方式与限制：摘要比较资源限制下的确定性协议与 DRL；完整 Hamiltonian、噪声、资源预算和指标定义未取得，尚不能同条件运行。详见 RESOURCE_AWARE_COMPARISON.md。

来源与版本：

- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1002/qute.70483)：Abstract（归档文本）

## Experiment-compatible measurement-feedback quantum state preparation with reinforcement learning

[论文](https://doi.org/10.1088/0256-307x/43/11/110602) · `doi:10.1088/0256-307x/43/11/110602`

平台：Bose–Hubbard / GHZ 数值反馈。材料：全文与补充材料。收录：候选，未升级。角色：method。

当前状态：**参考实现已运行**。BHM U0/GHZ4旧批、时长修正批、GHZ精确Born重训和探索研究均已归档，仍未达到论文指标。GHZ从早期保持β标准差下限0.3完成512环境×20,000更新，自身规则主测试F=46.8228±0.2841%，正常组49.6288±0.1248%；本地零反馈50%，论文99.79%但条件尚未完全对齐。12组最终交叉测试均未超过50%；说明仅维持该尺度探索不足以解除停滞。论文反馈训练的保真度为 99.79%。本地固定等权和正负相消两种测量分别为 48.0363% 和 48.0460%，后者低 51.7440 个百分点。论文反馈控制的保真度为 99.79%。本地无反馈、无后选择的预定局域控制最多达到 50%，相差 49.79 个百分点。零旋转可达上界。本地反馈保真度 56.11%，超过开环上限 6.11 个百分点，低于原文 99.79% 共 43.68 个百分点。平均保真度 54.2581%，比本地固定反馈低 1.8519 个百分点。

运行记录：

- [测量反馈 GHZ4 五次更新](results/measurement-ghz4-benchmark512-20261102/metrics.json)：原测量模型和 recurrent PPO 的512环境短运行。 限制：5次更新，未达到20000更新；结果不及零反馈本地参照。
- [BHM 解析固定反馈与尺度扫描](results/measurement-fixed-feedback-20261102/metrics.json)：Wu 等固定反馈解析方向，N3/4、U0/5和三种尺度。 限制：本地初态和归一化；未实现原贝叶斯优化，不能与不同条件PPO直接排名。
- [GHZ4 测量反馈 20,000 次更新](results/measurement-ghz4-full-20261102/metrics.json)：512环境、20,000更新；最终能量-2.9902/保真度0.4982，零反馈-3.0/0.5，反馈收益未实现。 限制：CPL GHZ4在γT=.6为99.79%；本地按1.2训练，终点49.8160%，未超零反馈。dt=.2、初始权重、动作和沿用BHM训练配置为本地选择，作者策略/基线缺失。
- [BHM U=0 测量反馈 20,000 次更新](results/measurement-bhm-u0-full-20261102/metrics.json)：512环境、20,000更新，γT=1.2；1000条最终测试E−6.238104/F90.4934%。CPL论文γT=.6的E约−6.46/F99.26%，本地时长两倍仍未达到；同时间中点F0.7413%。 限制：本批沿用旧v1时长，未按CPL短时限重训；单种子，ensemble=32不明；边界、初态和动作含本地约定。paper-comparison保留CPL读图曲线，仍缺作者原始数据、固定尺度；其他相互作用未完成。
- [BHM U=0 PPO 与解析固定反馈同条件比较](results/measurement-bhm-u0-fixed-comparison-20261103/metrics.json)：复用最终PPO的1000条测试，三预设尺度各1000条，执行裁剪与不裁剪分别报告；PPO能量−6.238104，三种同边界固定反馈为−0.143086/−1.800974/−1.062239。 限制：本批γT=1.2的本地解析重建及预设尺度、首步alpha=0；不裁剪项不共享PPO动作边界。CPL U0终点为.6，不能将本表当原图复现。未选最好尺度、未执行Wu BO；作者尺度和原始数据缺失，不能确认论文速度比。
- [GHZ4 从训练早期保持反馈探索](results/measurement-ghz4-early-exploration-20261104/final-comparison/comparison.json)：单种子、β标准差下限0.3，从随机初始化完成20,000次更新；最终模型交叉测试仍未解除保初态停滞。完整比较与原始结果见测量反馈报告。 限制：本地探索机制研究；20,000更新预算借用BHM表S2，精确Born为本地有限步修正。作者GHZ步长/超参数、ensemble32、首步输入、动作边界与选模仍不齐备。
- [Nie 等图 3a 的四比特 GHZ 态](results/ghz-conditional-20261215/metrics.json)：论文反馈训练的保真度为 99.79%。本地固定等权和正负相消两种测量分别为 48.0363% 和 48.0460%，后者低 51.7440 个百分点。 限制：固定动作仅用于诊断相干项，未复现原文的反馈训练结果。
- [Nie 等四比特 GHZ 态的无反馈上界](results/ghz-open-loop-20261215/metrics.json)：论文反馈控制的保真度为 99.79%。本地无反馈、无后选择的预定局域控制最多达到 50%，相差 49.79 个百分点。零旋转可达上界。 限制：此界不约束依赖测量记录的反馈策略，论文 PPO 的完整训练与权重选择仍未对齐。
- [Nie 等图 3a 的 GHZ4 测量反馈](results/ghz-feedback-20261215/metrics.json)：本地反馈保真度 56.11%，超过开环上限 6.11 个百分点，低于原文 99.79% 共 43.68 个百分点。 限制：仅为本地反馈对照，论文 PPO 训练仍未达标。
- [GHZ 四比特反馈的中途重试](results/ghz-retry-20261216/metrics.json)：平均保真度 54.2581%，比本地固定反馈低 1.8519 个百分点。 限制：这条重试策略没有复现原文 PPO 的 99.79%。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：复用 PureJaxRL 31756b197773a52db763fdbe6d635e4b46522a73 的 recurrent PPO 序列更新、GAE 和裁剪损失，按补充材料实现连续动作、GRU128 及 BHM/GHZ 测量环境；未取得作者控制策略。

缺少的条件：已按CPL γT=.6修正并重训，原始失败批保留；GHZ进一步修正为精确Born有限步模拟并完成重训和探索研究。剩余：作者GHZ独立步长/超参数、ensemble=32、首步输入、动作边界和选模规则仍未齐备，固定反馈尺度/BO未取得；20,000预算沿用BHM表S2。单训练种子和单探索尺度，不能概括为所有探索无效；其他相互作用、GHZ2及噪声/延迟任务未全部完成。固定动作仅用于诊断相干项，未复现原文的反馈训练结果。此界不约束依赖测量记录的反馈策略，论文 PPO 的完整训练与权重选择仍未对齐。仅为本地反馈对照，论文 PPO 训练仍未达标。这条重试策略没有复现原文 PPO 的 99.79%。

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

当前状态：**参考实现已运行**。原15维模型的10,000标签、MLP/MoE/MR监督训练和物理微调、两种宽度蒸馏与12配置搜索已完成。追加开发集选出的三个配置各10轮微调，在预先固定的1000个新角度上平均平方trace误差为0.003459/0.003179/0.002512，较微调前降低41.1%–65.9%；全部报告，旧测试选模结果另列。原文100配置搜索、区域选步与软件量化等仍缺，整篇未完成。论文称超过千参数的蒸馏学生平均失真度更低。本地蒸馏为 0.003971，微调为 0.001698，蒸馏高 0.002273，排序相反。4308 参数模型的平均失真度为 0.004271，原文为 0.005083。最大失真度为 0.053455，原文为 0.010809。两档模型共六项均超差。

运行记录：

- [微波 qudit 三点数值优化](results/qudit-snap-20261102/metrics.json)：原15维闭系统的三角度SNAP标签优化与传播步长对照。 限制：未训练MLP/MoE/MR；spline、单位、初猜和投影指标的本地约定单列。
- [SNAP标签到MLP训练小规模运行](results/qudit-snap-learning-profile-20261102/metrics.json)：24个原模型数值标签，19/2/3划分；50epochs和一批物理微调，测试网络误差仍高。 限制：仅MLP848；未达原10000标签、架构搜索及微调预算；单位、网络宽度、划分等本地约定单列。
- [SNAP 10,000 标签与三种网络](results/qudit-snap-learning-10000-20261102/metrics.json)：10,000标签、50点平滑、三网络50 epochs与10轮物理微调；微调后MoE平均平方误差0.00311最低，MLP最大0.0704最低。 限制：每架构一条轨迹，无100架构搜索或量化；蒸馏另列；原文投影保真度公式与选中层宽未取得，不能与Table 1直接排名。
- [SNAP MoE→MLP 知识蒸馏](results/qudit-snap-distill-20261102/metrics.json)：10,000线性角度教师标签；848与6,368参数学生同预算对照，KD平均平方误差0.01774/0.00397，同宽基线0.02343/0.00697。 限制：两臂均无物理微调；无同宽已微调对照、100架构搜索与Table 1层宽；教师为本地MoE。
- [SNAP 缩减版 MLP 架构搜索](results/qudit-snap-search-20261102/metrics.json)：12个生成配置、50 epochs监督；3,304参数（64/8/64）平均平方误差0.00572最低，但最大0.231；单层网络明显更差。 限制：仅12配置，搜索阶段无微调；测试物理误差Pareto仅作事后探索，后续微调与新角度评估另列。非原文100配置/11 Pareto，不能与Table 1直接排名。
- [SNAP 三配置微调：历史测试选模](results/qudit-snap-search-finetune-20261102/metrics.json)：按旧测试物理误差选出三配置，各50 epochs监督和10轮物理微调；旧测试平均平方误差0.003088/0.002997/0.003337。 限制：架构选择与报分共用旧1000测试角度，不是独立泛化评估。历史文件保留；物理微调直接最小化门误差，原文件称其使用平滑标签的说明有误。
- [SNAP 开发集选模与新角度评估](results/qudit-snap-dev-selected-final-20261103/metrics.json)：按开发MSE选三配置，固定10轮物理微调；1000个新角度的平均平方trace误差0.003459/0.003179/0.002512，较各自微调前降低41.1%/55.8%/65.9%。 限制：全部三配置均报告，不据新结果再选模型；新旧角度上的排名不同。仅12候选配置中的局部训练，非原100配置/11 Pareto；单位、投影公式等差异保留，量化未完成。
- [SNAP 脉冲蒸馏与同宽微调](results/snap-matched-20261215/metrics.json)：论文称超过千参数的蒸馏学生平均失真度更低。本地蒸馏为 0.003971，微调为 0.001698，蒸馏高 0.002273，排序相反。 限制：原教师和表 1 架构未对齐，不能把本地排序推广到作者配置。
- [SNAP 表 1 两档参数量的微调](results/snap-table-20261215/metrics.json)：4308 参数模型的平均失真度为 0.004271，原文为 0.005083。最大失真度为 0.053455，原文为 0.010809。两档模型共六项均超差。 限制：相同参数量不能确定原网络，脉冲标签、单位与作者的划分仍未对齐。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：复用现成小型网络、量化和 HLS 工具，先确认作者训练/综合工程。

缺少的条件：原文100配置/11 Pareto架构搜索及QKeras 1–8 bit软件量化未完成；本地12配置搜索中已按开发MSE选三配置完成10轮微调和新角度评估。64×64 蒸馏已补同宽微调对照，另一宽度与表 1 选中层宽仍待对齐。原标签、spline结点、精确单位与投影保真度公式未取得。MR固定取最后微调轮，未按区域手工拼选。原教师和表 1 架构未对齐，不能把本地排序推广到作者配置。相同参数量不能确定原网络，脉冲标签、单位与作者的划分仍未对齐。

比较方式与限制：控制误差、模型大小、量化误差与综合资源；综合结果不能当板上闭环。

来源与版本：

- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：任务与离线数据
- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：模型与训练
- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：精度与蒸馏
- [2506.03323v1](https://arxiv.org/html/2506.03323v1)：量化综合及展望

## Machine learning enables completely automatic tuning of a quantum device faster than human experts

[论文](https://www.nature.com/articles/s41467-020-17835-9) · `https://www.nature.com/articles/s41467-020-17835-9`

平台：GaAs/AlGaAs 双量子点器件栅压粗调。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。五个种子各完成 500 次迭代，依次有 45、42、58、50、54 次进入末阶段。五份存档共保留 249 对末阶段栅压坐标，二维电流图 0 张，本地双量子点成功次数无法判定。每种方法各 2,500 次。随机搜索有 163 次进入末阶段，完整策略有 249 次，相差 3.44 个百分点。

运行记录：

- [Moon AutoDot Playground 模拟器件 500 迭代（seed 424242）](results/moon-autodot-sim-20261209/run-1-500-424242/metrics.json)：作者 Playground 完成 500 次迭代。阶段 0/1/2/3 计数 20/232/203/45，检出夹断边界 480 次，候选耗尽后回退 16 次。本机用时 171.3 秒。 限制：演示配置末阶段只返回两个栅极坐标，存档含 0 张二维电流图，无法按论文判定成功次数。模拟测量延时已清零。
- [Moon AutoDot Playground 模拟器件 500 迭代（seed 424243）](results/moon-autodot-sim-20261209/run-2-500-424243/metrics.json)：作者 Playground 完成 500 次迭代。阶段 0/1/2/3 计数 11/250/197/42，检出夹断边界 489 次，候选耗尽后回退 3 次。本机用时 175.2 秒。 限制：演示配置末阶段只返回两个栅极坐标，存档含 0 张二维电流图，无法按论文判定成功次数。模拟测量延时已清零。
- [Moon AutoDot Playground 模拟器件 500 迭代（seed 424244）](results/moon-autodot-sim-20261209/run-3-500-424244/metrics.json)：作者 Playground 完成 500 次迭代。阶段 0/1/2/3 计数 12/212/218/58，检出夹断边界 488 次，候选耗尽后回退 7 次。本机用时 177.0 秒。 限制：演示配置末阶段只返回两个栅极坐标，存档含 0 张二维电流图，无法按论文判定成功次数。模拟测量延时已清零。
- [Moon AutoDot Playground 模拟器件 500 迭代（seed 424245）](results/moon-autodot-sim-20261209/run-4-500-424245/metrics.json)：作者 Playground 完成 500 次迭代。阶段 0/1/2/3 计数 10/196/244/50，检出夹断边界 490 次，候选耗尽后回退 9 次。本机用时 174.3 秒。 限制：演示配置末阶段只返回两个栅极坐标，存档含 0 张二维电流图，无法按论文判定成功次数。模拟测量延时已清零。
- [Moon AutoDot Playground 模拟器件 500 迭代（seed 424246）](results/moon-autodot-sim-20261209/run-5-500-424246/metrics.json)：作者 Playground 完成 500 次迭代。阶段 0/1/2/3 计数 4/230/212/54，检出夹断边界 496 次，候选耗尽后回退 5 次。本机用时 180.7 秒。 限制：演示配置末阶段只返回两个栅极坐标，存档含 0 张二维电流图，无法按论文判定成功次数。模拟测量延时已清零。
- [Moon 等图 5 的随机搜索基线](results/moon-random-20261215/metrics.json)：每种方法各 2,500 次。随机搜索有 163 次进入末阶段，完整策略有 249 次，相差 3.44 个百分点。 限制：两种搜索的末阶段都只有坐标，不能据此比较成功图数。

可复用源码：

- [AutoDot 作者实现（Playground）](https://github.com/oxquantum-repo/AutoDot/tree/v1.0.1)（作者源码；许可：整仓许可未注明）：论文 Fig. 5 的粗调流程与模拟器件入口来自重构版 AutoDot Playground；作者代码未修改，仅提供运行兼容垫片，见 Moon 对照文档。

可实现部分：重构版 AutoDot v1.0.1 Playground 提供布朗采样、条件 GPR/GPC、剪枝与分段调查。演示配置以栅压区间和到目标点的距离控制调查进度。

缺少的条件：演示配置只返回柱塞栅极坐标，缺少可供三人判读的二维电流图。原文两台器件的实验耗时另列。两种搜索的末阶段都只有坐标，不能据此比较成功图数。

比较方式与限制：已按补表 1 摘录两台器件各五轮的三人计数，并按正文取平均。本地进入末阶段的频数和程序运行时间可从存档读取，两者无法换算为成功图数或实验耗时。

来源与版本：

- [Nature Communications 正式 HTML，2020-08-19，DOI 10.1038/s41467-020-17835-9](https://www.nature.com/articles/s41467-020-17835-9)：Device tuning；Fig. 3/4/5；Results
- [期刊正式版 PDF，第 6 页图 5 与结果段](https://www.nature.com/articles/s41467-020-17835-9.pdf)：Fig. 5 期望耗时的后验中位数与 80% 可信区间
- [补充材料 PDF，第 4/6/8 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-020-17835-9/MediaObjects/41467_2020_17835_MOESM1_ESM.pdf)：补表 1（5 次 × 500 迭代与三位读图者计数）；贝叶斯耗时估计；分组栅极实验
- [arXiv:2001.02589 预印本 v1](https://arxiv.org/abs/2001.02589)：Abstract（归档文本；正文与图表以期刊正式版为准）

## Collaborative AI agents for autonomous experimental research with solid-state quantum spins

[论文](https://arxiv.org/abs/2610.40589) · `arxiv:2610.40589`

平台：多智能体研究编排；NV 色心系综实验（论文）。材料：仅摘要。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。作者 Auctopus 1.0.0 离线 dry-run 两场景（默认 revision-then-win、lab-redo）均 8 阶段 done、exit 0；决策日志包含批次拒绝、verify REVISE、SAFETY REJECT/APPROVE、RERUN-DECISION AMEND；64/66 离线测试通过（2 项 macOS 平台差异）；NV 实验与 L2+1 定律验证未发布，未复现。

运行记录：

- [Auctopus 离线 dry-run 默认场景（revision-then-win）](results/auctopus-dryrun-20261209/dry-run-default/metrics.json)：作者 Auctopus 1.0.0 原样运行：8 阶段全 done、exit 0；决策日志含批次 01-fresh 无选中→02-revision 选中、verify-review REVISE→fix1、lab GO 与 SAFETY APPROVE；墙钟约 2.3 秒。 限制：mock 模型与本地文件夹代替远端机器；不评估 prompts、不操作仪器；NV 实验与 L2+1 定律未发布不复现。
- [Auctopus 离线 dry-run lab-redo 场景](results/auctopus-dryrun-20261209/lab-redo/metrics.json)：作者 Auctopus 1.0.0 原样运行：8 阶段全 done、exit 0；决策日志含 LAB-DECISION NO-GO→manager 重设计后 GO、SAFETY REJECT→fix→APPROVE、run1 failed→RERUN-DECISION AMEND→run2 done；墙钟约 3.0 秒。 限制：mock 模型与本地文件夹代替远端机器；漂移的物理测量未发布；不评估 prompts、不操作仪器。

可复用源码：

- [Auctopus 作者引擎（AI 代理研究编排）](https://github.com/E-zClap/auctopus)（作者源码；许可：MIT）：发布版引擎与模板；论文 prompts 与 NV 仪器描述未发布，命令不重现论文。离线 dry-run 两场景原样运行见 Auctopus 对照文档。

可实现部分：作者 Auctopus 1.0.0 引擎：提案批次拒绝/修订、verify 先行、lab packet 先于采集、决策日志；离线 dry-run 全部 8 阶段免 API 键跑通。

缺少的条件：论文 prompts 与 NV 仪器描述未发布；真实运行需付费模型 API 与 SSH 远端代理；NV 实验、L2+1 校准定律与 75 次提案被拒历史不在仓库命令可复现范围内。

比较方式与限制：机制对照以作者 docs/paper.md 描述为准：拒绝/重定向、设计先于采集、漂移后修订协议均有决策日志证据；论文实验数值结论不纳入对照。

来源与版本：

- [arXiv 摘要页；研究直到 2026-10-30 的 Auctopus 1.0.0 发布版](https://arxiv.org/abs/2610.40589)：Abstract

## Agentic AI for Scientific Reasoning in Autonomous Quantum Sensing Experiments

[论文](https://arxiv.org/abs/2607.25145) · `arxiv:2607.25145`

平台：金刚石 NV 色心，Ramsey 与脉冲光探测磁共振。材料：全文与补充材料。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。1,200 份 Ramsey 评分的 60 个通过数与图 3 绘图数据一致，10,368 个 pODMR 判断的 36 组计数与补表 S1 一致。补表 S3 六行重现，作者修正读出轴后一种算法由 78/96 升至 95/96。

运行记录：

- [NV 量子传感智能体的 Ramsey 与 pODMR 基准离线重算](results/nv-sensing-20261210/metrics.json)：1,200 份 Ramsey 评分的 60 个通过数与图 3 绘图数据一致，10,368 个 pODMR 判断的 36 组计数与补表 S1 一致。补表 S3 六行重现，作者修正读出轴后一种算法由 78/96 升至 95/96。 限制：原文的整条自主测量流程没有对应的仿真目标。本地重算沿用作者归档的模型回答和人工标签，图 4 区间沿用作者聚类重抽结果。

可复用源码：

- [Isogawa 等的 NV 自主传感实验与离线基准](https://github.com/takuyaisogawa/nv-autonomous-experiments)（作者源码；许可：python/、matlab/、tools/ 下代码 MIT，实验记录、数据、图稿与基准材料依仓库许可 CC BY 4.0。）：发布原始测量、保存的答复和评分、绘图与信号分类脚本。

可实现部分：由人工评分重算 v1 图 3 的 Ramsey 通过数，由逐次 pODMR 判断重算图 4 及补表 S1 的混淆计数。在同一批实测谱上复算补表 S3 的原版与修正版。

缺少的条件：原文的整条自主测量流程没有对应的仿真目标。本地重算沿用作者归档的模型回答和人工标签，图 4 区间沿用作者聚类重抽结果。

比较方式与限制：v1 人工评分与十月扩展自动评分分别记录。补表 S3 的十月修正只影响一行。

来源与版本：

- [arXiv:2607.25145v1](https://arxiv.org/html/2607.25145v1)：实验案例与方法、图 3–4、补表 S1 和 S3

## Harnessing Disordered-Ensemble Quantum Dynamics for Machine Learning

[论文](https://doi.org/10.1103/PhysRevApplied.8.024030) · `arxiv:1602.08159`

平台：全连接无序自旋量子储备池，图 5 使用五个自旋。。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。独立仿真图 5 左右两栏，对照 537 个均值。左栏两条基线和一条量子曲线达到精度。右栏五档耦合中四档重现短时记忆峰位，十条总容量曲线尚有数值差距。短时记忆达标 54/66 点，奇偶校验达标 14/66 点。仅 V = 5 的短时记忆整线达标。按原定义 12 条曲线仅 1 条达标。仅算过去的延迟时有 2 条达标，仍没有能统一解释所有曲线的权重。表 I 的 25 项 NMSE 有 5 项达标，线性基线 4/5、量子读出 1/20。五个任务均重现增加虚拟节点时误差逐档下降。总容量 4/4 项在 ±1 内。逐延迟的相关系数平方有 198/404 点在 ±0.02 内，短延迟处的低估与后段高估部分抵消。图 6 的开链短时记忆有 42 个点，全部在逐点范围内，7 条曲线中 6 条达标。奇偶校验的 38 个可读点全部超差。图 8 短时记忆 265/288 点、29/48 条曲线达标。奇偶校验的 260 个可读点全部偏高，其中 24 个仍在容差内，整线 0/48。图 10 有 113 个可读点。按图注将 σ 当方差，最多配对 40 个。将 σ 当标准差并去掉 PC 零延迟项时可配对 106 个，仅供排查。正文条件下 STM 通过 606/640，PC 通过 1/640，两轴同时通过 0 点。去掉 PC 零延迟项后同时通过 604 点。原顺序下两轴同时通过 0/640 点，任意重排后最多 62/640。正文完整求和仍为 0/640。去掉 PC 的零延迟项后为 604/640，调整背景扣除次数最多达到 607/640。正文求和最多通过 63 点。去掉 PC 当步后最多通过 618 点。

运行记录：

- [Fujii 图 5 左栏的短时记忆与奇偶校验](results/fujii-fig5-20261211/spin-delay/metrics.json)：20 个实例，7 种读出，427 个图上均值。STM 的 LR、PC 的 LR 和 V=1 通过，两项任务共 3/14 条曲线达到精度。 限制：作图程序、种子和伪逆截断值未取得。V=1 的 PC 达到读图容差，正文所称恰为零仍有差别。
- [Fujii 图 5 右栏的输入间隔与总容量](results/fujii-fig5-20261211/all-couplings/metrics.json)：五档耦合、11 个输入间隔，每组 20 个实例。STM 的最佳输入间隔在四档耦合下吻合。十条总容量曲线未达预定精度。 限制：按正文从零延迟开始求和，逐实例扣去零延迟后 PC 误差缩小。作者的作图口径仍未知。
- [Fujii 与 Nakajima 图 5 中栏的记忆容量](results/fujii-middle-20261214/metrics.json)：短时记忆达标 54/66 点，奇偶校验达标 14/66 点。仅 V = 5 的短时记忆整线达标。 限制：缺少作者逐实例数据，热图数值由颜色反推。同条件下中栏和右栏的读数有差异。
- [储备池容量的零延迟项](results/fujii-delay-20261215/metrics.json)：按原定义 12 条曲线仅 1 条达标。仅算过去的延迟时有 2 条达标，仍没有能统一解释所有曲线的权重。 限制：权重变化是诊断，保留原仿真数据和判定。原图耦合与输入实例仍未确认。
- [Fujii 与 Nakajima 表 I 的六比特储备池](results/fujii-narma-20261215/metrics.json)：表 I 的 25 项 NMSE 有 5 项达标，线性基线 4/5、量子读出 1/20。五个任务均重现增加虚拟节点时误差逐档下降。 限制：表 I 实例未取得，式 (A1) 的测试区间按文字说明取最后 1000 步。
- [Fujii 与 Nakajima 图 11 的计时任务](results/fujii-timer-20261215/metrics.json)：总容量 4/4 项在 ±1 内。逐延迟的相关系数平方有 198/404 点在 ±0.02 内，短延迟处的低估与后段高估部分抵消。 限制：图 11 各实例的耦合及初态抽样方式未确定，计时曲线尚有 206 点超差。
- [Fujii 与 Nakajima 图 6 的开链储备池](results/fujii-chain-20261215/metrics.json)：短时记忆的 42 个点都在逐点范围内，7 条曲线中 6 条达标。奇偶校验的 38 个可读点全部超差。 限制：奇偶校验另有 4 点被图框裁切，去掉零延迟项只用于排查。
- [Fujii 与 Nakajima 图 8 的储备池规模效应](results/fujii-size-20261215/metrics.json)：图 8 短时记忆 265/288 点、29/48 条曲线达标。奇偶校验的 260 个可读点全部偏高，其中 24 个仍在容差内，整线 0/48。 限制：28 个奇偶校验点没有完整读数。关于当前输入项的作图约定仍未确认。
- [Fujii 与 Nakajima 图 10 的读出噪声](results/fujii-noise-20261215/metrics.json)：图 10 有 113 个可读点。按图注将 σ 当方差，最多配对 40 个。将 σ 当标准差并去掉 PC 零延迟项时可配对 106 个，仅供排查。 限制：图 10 缺少逐点参数标签，ESN 未纳入本次仿真。
- [Fujii 与 Nakajima 图 14 的经典基线](results/fujii-esn-20261215/metrics.json)：正文条件下 STM 通过 606/640，PC 通过 1/640，两轴同时通过 0 点。去掉 PC 零延迟项后同时通过 604 点。 限制：图 14 的逐点谱半径、权重和实际求和范围未确认。
- [Fujii 图 14 的谱半径顺序](results/fujii-order-20261216/metrics.json)：原顺序下两轴同时通过 0/640 点，任意重排后最多 62/640。 限制：仅靠重排不能解释差异，求和窗口和逐点权重仍待确认。
- [Fujii 与 Nakajima 图 14 的经典基线](results/fujii-background-20261216/metrics.json)：正文完整求和仍为 0/640。去掉 PC 的零延迟项后为 604/640，调整背景扣除次数最多达到 607/640。 限制：仍有至少 33 个方标不能同时符合两个坐标的要求。
- [Fujii 图 14 的背景和点序](results/fujii-joint-20261216/metrics.json)：正文求和最多通过 63 点。去掉 PC 当步后最多通过 618 点。 限制：即使同时放开背景和点序，仍有至少 22 点超差。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：按第 II、III 节构造自旋演化和线性读出，用第 IV 节的训练预算、去偏和求和公式计算短时记忆与奇偶校验容量。矢量原图可读取均值和标准差。

缺少的条件：未取得作者图 5 的作图程序、逐实例耦合和输入及伪逆截断值。其他主要任务尚未完成。权重变化是诊断，保留原仿真数据和判定。原图耦合与输入实例仍未确认。表 I 实例未取得，式 (A1) 的测试区间按文字说明取最后 1000 步。图 11 各实例的耦合及初态抽样方式未确定，计时曲线尚有 206 点超差。奇偶校验另有 4 点被图框裁切，去掉零延迟项只用于排查。28 个奇偶校验点没有完整读数。关于当前输入项的作图约定仍未确认。图 10 缺少逐点参数标签。图 14 的逐点谱半径、权重和实际求和范围未确认。仅靠重排不能解释差异，求和窗口和逐点权重仍待确认。仍有至少 33 个方标不能同时符合两个坐标的要求。即使同时放开背景和点序，仍有至少 22 点超差。

比较方式与限制：图 5 左栏 3/14 条曲线达到预定精度，其中两条为线性基线。右栏短时记忆峰位符合 4/5 档耦合，按正文求和的总容量曲线通过 0/10。缺少作者逐实例数据，热图数值由颜色反推。同条件下中栏和右栏的读数有差异。

来源与版本：

- [arXiv v2](https://arxiv.org/pdf/1602.08159v2)：第 II、III、IV 节，式 (16)，第 8 页图 5
- [Phys. Rev. Applied 8, 024030 (2017)，接收稿](https://link.aps.org/accepted/10.1103/PhysRevApplied.8.024030)：印刷页 9 图 5

## Teleportation of Continuous Quantum Variables

[论文](https://doi.org/10.1103/PhysRevLett.80.869) · `doi:10.1103/PhysRevLett.80.869`

平台：双模压缩光、联合零拍探测与条件位移。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。部分复现。按论文条件独立仿真传态通道，正文两项保真度达标，图 2 轮廓仍有偏差。两项保真度与正文一致，图 2b 中心约为 −0.270，计算为 −0.22053。连续投影下输入轮廓的最大偏差为 9.76 像素，归一化输出为 68.99 像素，超过 12 像素容差。量子输出谷底需至少达到第 880 行，模型至多到 850.93 行，仍差 29.07 像素。原图输出与输入标尺比为 0.999575，按谷底得到 1.231119。

运行记录：

- [Braunstein 与 Kimble 的奇猫态传态和经典基线](results/braunstein-kimble-1998-20261213/metrics.json)：量子与经典传态的纠缠保真度分别为 0.628458 和 0.248745，均符合正文四位小数。量子输出保留了 Wigner 负值。 限制：图 2(a) 有两处陡坡距离超差。图 2(b) 中心约 −0.270，仿真为 −0.220533，正峰也偏低。只改变显示纵幅能解释轮廓，但会破坏归一化。
- [猫态传态的噪声与图心](results/bk-noise-20261215/metrics.json)：两项保真度与正文一致，图 2b 中心约为 −0.270，计算为 −0.22053。 限制：在原模型下，中心读数的允许偏差至少要达到约 0.04938 才与保真度相容。
- [Braunstein 与 Kimble 图 2 的相空间轮廓](results/bk-projection-20261215/metrics.json)：连续投影下输入轮廓的最大偏差为 9.76 像素，归一化输出为 68.99 像素，超过 12 像素容差。 限制：原始离散输入轮廓有两处超差，纵幅差异仍待解释。
- [Braunstein 与 Kimble 图 2 的纵轴标尺](results/bk-scale-20261216/metrics.json)：量子输出谷底需至少达到第 880 行，模型至多到 850.93 行，仍差 29.07 像素。 限制：仅排除共用纵轴标尺和零点的解释，投影及作图设置仍待确认。
- [连续变量传态图 2 的纵轴刻度](results/bk-view-20261216/metrics.json)：原图输出与输入标尺比为 0.999575，按谷底得到 1.231119。 限制：按原刻度计算的输出轮廓最大差 68.74 像素，超过 12 像素。

可复用源码：

- [QuTiP](https://github.com/qutip/qutip/tree/v5.3.1)（可借用工具；许可：BSD-3-Clause）：用 5.3.1 的相干态与 Wigner 函数生成奇猫态，取 g = 2 匹配相空间坐标。

可实现部分：由压缩和探测损耗求附加协方差，作二维卷积。另算位移积分和闭式。

缺少的条件：原文给出仿真物理条件。未确认作者图 2 的数值数组和作图程序，无法确定纵幅偏差的来源。在原模型下，中心读数的允许偏差至少要达到约 0.04938 才与保真度相容。原始离散输入轮廓有两处超差，纵幅差异仍待解释。仅排除共用纵轴标尺和零点的解释，投影及作图设置仍待确认。按原刻度计算的输出轮廓最大差 68.74 像素，超过 12 像素。

比较方式与限制：在相同探测效率下用 r = 0 的测量制备通道作基线。比较式 (12) 下的两项保真度与图 2 的可见轮廓，详见[仿真对照](BRAUNSTEIN_KIMBLE_COMPARISON.md)。

来源与版本：

- [Physical Review Letters 80, 869–872；1998-01-26 正式版](https://www-users.york.ac.uk/~sb54/papers/bk98.pdf)：第 870–871 页式 (1)–(11)、图 2 与图注，第 872 页式 (12)–(13) 和保真度读数。

## Quantum State Transfer and Entanglement Distribution among Distant Nodes in a Quantum Network

[论文](https://doi.org/10.1103/PhysRevLett.78.3221) · `doi:10.1103/PhysRevLett.78.3221`

平台：两只单向级联的单原子腔与 Raman 控制脉冲。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。部分复现。理想传输末态符合式 (10)，图 2 中三条占据曲线超差。按正文损耗演化，接收概率仅 3/150 点落在原图半线宽内。等权输入吻合 50/150 点。两处读数分别要求平均激发占比至少为 0.93885、至多为 0.52366。等权输入和 Haar 平均各通过 1/150 点。相同输入分布下最大绝对误差至少约 0.04413，原容差 0.00201。即使每点可独立改变返回率，最大保真度误差也至少为 0.02845，约为半线宽的 14.14 倍。按正文取等权投影仅通过 50/150 点。两种全线吻合的改法都需要秩二自发损耗。

运行记录：

- [Cirac 等双腔传态的接收振幅与图 2 的占据曲线](results/cirac-transfer-1997-20261213/metrics.json)：接收振幅 0.9999999999999998，累计泄漏 3.28×10⁻¹⁸。图 2 三条占据曲线同刻最大绝对差依次为 0.01438、0.01505、0.01758。 限制：式 (18) 与初值约束冲突，按暗态和归一化重推。允许横向偏差 0.030 后，三条占据曲线最大纵差仍超过 0.005。插图仅与耦合模值吻合。图 3 未覆盖。
- [Cirac 等图 3 的有损腔间传输](results/cirac-loss-1997-20261214/metrics.json)：按正文损耗演化，接收概率仅 3/150 点落在原图半线宽内。 限制：原文未写明图 3 的保真度定义。改变损耗约定的对照只用于诊断。
- [腔间传输的输入态分布](results/cirac-inputs-20261215/metrics.json)：等权输入吻合 50/150 点。两处读数分别要求平均激发占比至少为 0.93885、至多为 0.52366。 限制：在原演化与投影定义下，改变共同输入分布无法同时解释三条曲线。
- [Cirac 等图 3 的接收态](results/cirac-channel-20261215/metrics.json)：等权输入和 Haar 平均各通过 1/150 点。相同输入分布下最大绝对误差至少约 0.04413，原容差 0.00201。 限制：假设全部丢失分支进入接收原子编码基态，自发辐射去向仍不明确。
- [Cirac 等图 3 的三类损耗](results/cirac-branches-20261216/metrics.json)：即使每点可独立改变返回率，最大保真度误差也至少为 0.02845，约为半线宽的 14.14 倍。 限制：结论限于当前演化和无相干的分支返回模型。
- [双腔传输图 3 的自发损耗](results/cirac-flux-20261216/metrics.json)：按正文取等权投影仅通过 50/150 点。两种全线吻合的改法都需要秩二自发损耗。 限制：原文的单虚激发态只给出秩一损耗，不能把吻合归因于相位约定。

可复用源码：

- [SciPy](https://github.com/scipy/scipy/tree/v1.12.0)（可借用工具；许可：BSD-3-Clause）：用 1.12.0 的 DOP853 积分两个原子、两只腔的振幅及输出泄漏。

可实现部分：按暗态约束构造带符号的控制脉冲，另从初态前向积分，独立累计输出泄漏。

缺少的条件：未确认作者实际使用的初值、复数脉冲、相位约定与图 2 作图程序。原文未写明图 3 的保真度定义。改变损耗约定的对照只用于诊断。在原演化与投影定义下，改变共同输入分布无法同时解释三条曲线。假设全部丢失分支进入接收原子编码基态，自发辐射去向仍不明确。结论限于当前演化和无相干的分支返回模型。原文的单虚激发态只给出秩一损耗，不能把吻合归因于相位约定。

比较方式与限制：比较式 (10) 的接收振幅与图 2 占据和脉冲。原文无独立基线。见[仿真对照](CIRAC_TRANSFER_COMPARISON.md)。

来源与版本：

- [Physical Review Letters 78, 3221–3224（1997-04-21 正式版）](https://authors.library.caltech.edu/api/records/p0cr2-d6f76/files/CIRprl97.pdf/content)：第 3222–3223 页式 (2)、(7)–(18)，第 3224 页图 2、3 和图注。
- [quant-ph/9611017v1（1996-11-12）](https://arxiv.org/src/quant-ph/9611017v1)：distsub.tex 和 distfig2.ps 的四条折线。

## Photon blockade in an optical cavity with one trapped atom

[论文](https://doi.org/10.1038/nature03804) · `doi:10.1038/nature03804`

平台：单个铯原子与双偏振光学腔。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。部分复现。表 I 能谱和简并度吻合，四个零延迟关联点通过三个，双折射和光阱修正的方向不符。补充图 1 红色透射曲线 291/291 点达标，零延迟关联曲线为 496/504。原图 8 个外翼超差点中，4 点可用共同背景解释，其余 4 点偏差方向相反。全部 8 点的共同可行区间为空。同偏振零延迟关联整线 386/386 点达标。透射通过 317/344，27 个超差点均在两处共振峰附近。补充图 2 加入光阱位移后，零延迟关联有 30/121 点达标，透射有 3/166 点达标。两条曲线的最高采样点均在原图峰位的另一侧。按式（3），红线透射 88/88、关联 0/101，黑线透射 3/166、关联 30/121。另三组频移符号都不能使四条曲线同时吻合。首次上穿 1 的时间为 79.993 ns，正文约 80 ns。501 点中 450 点落在半线宽内。首次上穿 1 仍为 79.993 ns。即使允许横向半笔宽，最小所需纵向容差约 0.007176，原定为 0.003009。

运行记录：

- [Birnbaum 等的双偏振腔能谱和零延迟强度关联](results/birnbaum-blockade-2005-20261213/metrics.json)：含负支的 36 组简并度全对，能量最大绝对差 0.000427。简并下的关联为 0.034983，加入光阱与双折射后为 0.053929，理想强耦合两点均为 0.001610。 限制：修正点高出 0.033929。附加光子上限可贴合补充图 2 红线，却使简并和理想对照超差。
- [强耦合下的交叉偏振频谱](results/birnbaum-ideal-20261215/metrics.json)：补充图 1 红色透射曲线 291/291 点达标，零延迟关联曲线为 496/504。 限制：关联曲线两侧外翼各有 4 点超差。未覆盖同偏振频谱与时延。
- [Birnbaum 等光子阻塞谱的外翼](results/birnbaum-wings-20261215/metrics.json)：原图 8 个外翼超差点中，4 点可用共同背景解释，其余 4 点偏差方向相反。全部 8 点的共同可行区间为空。 限制：泊松背景只用于排查，零背景原判定不变。未覆盖同偏振频谱与时延。
- [Birnbaum 等补充图 1 的同偏振频谱](results/birnbaum-zz-20261215/metrics.json)：同偏振零延迟关联整线 386/386 点达标。透射通过 317/344，27 个超差点均在两处共振峰附近。 限制：黑色虚线的透射峰偏差尚未解释，未覆盖非零时延。
- [Birnbaum 等补充图 2 的同偏振光谱](results/birnbaum-fort-20261215/metrics.json)：零延迟关联有 30/121 点达标，透射有 3/166 点达标。两条曲线的最高采样点均在原图峰位的另一侧。 限制：总激发截断收敛，峰位差仍未解释。附加的单模截断没有独立收敛结论。
- [Birnbaum 等补充图 2 的双偏振频谱](results/birnbaum-signs-20261215/metrics.json)：按式（3），红线透射 88/88、关联 0/101，黑线透射 3/166、关联 30/121。另三组频移符号都不能使四条曲线同时吻合。 限制：变号仅作诊断，未确定作者计算中的偏差来源。
- [光子阻塞的有限时延](results/birnbaum-delay-20261216/metrics.json)：首次上穿 1 的时间为 79.993 ns，正文约 80 ns。501 点中 450 点落在半线宽内。 限制：同组理论稿的 51 点仍超差，不能将该图截断推广到静态频谱。
- [光子阻塞图 6 的时间校准与曲线差异](results/birnbaum-timing-20261216/metrics.json)：首次上穿 1 仍为 79.993 ns。即使允许横向半笔宽，最小所需纵向容差约 0.007176，原定为 0.003009。 限制：时间校准不能解释全部差异，结论限于离散仿真的线性插值。

可复用源码：

- [QuTiP](https://github.com/qutip/qutip/tree/v5.3.1)（可借用工具；许可：BSD-3-Clause）：计算 Clebsch–Gordan 系数并核对小空间稳态。
- [SciPy](https://github.com/scipy/scipy/tree/v1.12.0)（可借用工具；许可：BSD-3-Clause）：按宇称分块求解稀疏主方程。

可实现部分：先按总激发数和简并度核对能谱，再分开检查平均光子数和二阶阶乘矩的截断收敛。

缺少的条件：未确认作者实际采用的各偏振截断和稳态求解程序。红色关联曲线两侧外翼各有 4 点超差。泊松背景只用于排查，零背景原判定不变。黑色虚线的透射峰偏差尚未解释。总激发截断收敛，峰位差仍未解释。附加的单模截断没有独立收敛结论。变号仅作诊断，未确定作者计算中的偏差来源。同组理论稿的 51 点仍超差，不能将该图截断推广到静态频谱。时间校准不能解释全部差异，结论限于离散仿真的线性插值。

比较方式与限制：[能谱和稳态对照](BIRNBAUM_BLOCKADE_COMPARISON.md)保留简并、双折射和光阱修正、理想强耦合三组，另列跨论文截断诊断。

来源与版本：

- [Nature 436, 87–90 (2005)，正式版图 2 与四页补充材料](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content)：式 (1)–(3)、表 I、补充图 1–2 及第 2–3 页正文。
- [quant-ph/0507065v1](https://arxiv.org/src/quant-ph/0507065v1)：注 [20] 和图 6，只借用截断条件排查偏差。

## Quantum teleportation of light beams

[论文](https://doi.org/10.1103/PhysRevA.67.033802) · `doi:10.1103/PhysRevA.67.033802`

平台：光学连续变量、相干输入与双模压缩。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。给定压缩和反压缩量，Bob 输出保真度 0.686184、噪声 2.82094 dB 均与第 IV D 节一致。图 2–5 首轮有 13/15 条理论曲线全线落在半线宽内。理想探测时保留正文的 99% 功率反射率，全部 7,111 个顶点通过。图 15 首轮通过 11/189 点，统一使用探测前增益后通过 189/189 点。130 mW 时，两组原文转换系数下的图 8 损耗区间均与图 10 不相交。原文的 0.021/W 和图 10 的 0.019/W 都低于必要下界 0.023951/W。即使放开转换系数，90 和 130 mW 两点的 b² 允许区间仍相隔至少 0.000563。四组单参数约束都无共同解。Victor 下方块允许的可见度上限 0.981218，三角下限 0.983994。在原光学参数与读图容差下，60 mW 的方块和三角要求的有效效率相差至少 0.005310。图 10 每支输入允许 ±0.05330 dB 后，图 19 四组基线的 48 个非零点中有 25 个与原图线宽相交。另有共同参数可同时容纳 12 个非零点。在 Victor 参考面，即使允许探测效率变化，60 mW 的两个标记仍要求互不相容的参数。图 10 中心值下，即使允许增益和输入强度共同变化，也找不到能同时覆盖 14 点的解。单位增益下四组分别通过 2、8、8、9 点。四组都不存在覆盖全部 14 点的非负增益对。

运行记录：

- [Zhang 等连续变量传态的输出保真度](results/zhang-teleport-2003-20261214/metrics.json)：给定压缩和反压缩量，Bob 输出保真度 0.686184、噪声 2.82094 dB 均与第 IV D 节一致。 限制：该项直接采用论文给出的压缩量，只计算固定输入下的预测和初步取点。
- [Zhang 等连续变量传态图 2–5 的噪声与保真度](results/zhang-curves-20261214/metrics.json)：图 2–5 首轮有 13/15 条理论曲线全线落在半线宽内。理想探测时保留正文的 99% 功率反射率，全部 7,111 个顶点通过。 限制：本项只覆盖固定光学参数及相位扫描，压缩量回推的传递函数未明列。
- [Zhang 等连续变量传态的泵浦与增益扫描](results/zhang-pump-20261214/metrics.json)：图 15 首轮通过 11/189 点，统一使用探测前增益后通过 189/189 点。 限制：图 8、10 缺逐点损耗，图 19 两组预测无法在同一条件下吻合。
- [连续变量传态的共同损耗](results/zhang-loss-20261215/metrics.json)：130 mW 时，两组原文转换系数下的图 8 损耗区间均与图 10 不相交。 限制：放开转换系数后，有限网格不能排除所有连续取值。图 19 理论三角仍未吻合。
- [Zhang 等图 8 与图 10 的共同参数](results/zhang-continuous-20261215/metrics.json)：原文的 0.021/W 和图 10 的 0.019/W 都低于必要下界 0.023951/W。即使放开转换系数，90 和 130 mW 两点的 b² 允许区间仍相隔至少 0.000563。 限制：结论限于固定的横坐标、原插值与损耗模型，图 19 尚未吻合。
- [Zhang 等图 19 的传态保真度](results/zhang-joint-20261215/metrics.json)：四组单参数约束都无共同解。Victor 下方块允许的可见度上限 0.981218，三角下限 0.983994。 限制：固定输入坐标和归一化增益，未排除多参数变化。
- [Zhang 图 19 的共同参数](results/zhang-coupled-20261215/metrics.json)：在原光学参数与读图容差下，60 mW 的方块和三角要求的有效效率相差至少 0.005310。 限制：图 10 的输入误差和非单位增益未纳入。
- [Zhang 图 10 读图误差对图 19 的影响](results/zhang-intervals-20261216/metrics.json)：图 10 每支输入允许 ±0.05330 dB 后，图 19 四组基线的 48 个非零点中有 25 个与原图线宽相交。另有共同参数可同时容纳 12 个非零点。 限制：逐点输入偏移只用于诊断。原四组固定参数均未同时复现方块与三角。
- [Zhang 图 19 的统一校准偏差](results/zhang-calibration-20261216/metrics.json)：在 Victor 参考面，即使允许探测效率变化，60 mW 的两个标记仍要求互不相容的参数。 限制：逐点调整输入能得到的解不能由共同校准偏差解释。
- [Zhang 图 19 的增益和输入强度](results/zhang-gain-20261216/metrics.json)：图 10 中心值下，即使允许增益和输入强度共同变化，也找不到能同时覆盖 14 点的解。 限制：允许逐点改变图 10 的读数后存在相容解，原增益条件仍未通过。
- [Zhang 图 19 的两轴增益](results/zhang-axes-20261216/metrics.json)：单位增益下四组分别通过 2、8、8、9 点。四组都不存在覆盖全部 14 点的非负增益对。 限制：同一对噪声用于两轴，未取得各轴独立的噪声和校准。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：从光学参数计算单位增益下的方差和保真度，分别比较 Bob 输出与 Victor 探测结果。对照图 2–5 的压缩量、光学可见度及相位涨落曲线，比较第 IV D 节两种压缩量回推方法。用图 7 的损耗估算图 8、10，按式 (4) 对照图 15，并由图 10 和图 18 回推图 19。

缺少的条件：图 8、10 缺逐点损耗，图 19 两组预测无法在同一条件下吻合。压缩量回推的传递函数未明列。频率相关通道增益和 EOM 串扰尚未完成。图 19 理论三角仍未吻合。结论限于固定的横坐标、原插值与损耗模型，图 19 尚未吻合。固定输入坐标和归一化增益，未排除多参数变化。图 10 的输入误差和非单位增益未纳入。逐点输入偏移只用于诊断。原四组固定参数均未同时复现方块与三角。逐点调整输入能得到的解不能由共同校准偏差解释。允许逐点改变图 10 的读数后存在相容解，原增益条件仍未通过。同一对噪声用于两轴，未取得各轴独立的噪声和校准。

比较方式与限制：原文经典基线为无纠缠传态。分开报告理论预测和实验汇总值的换算。

来源与版本：

- [Physical Review A 67, 033802 (2003)](https://authors.library.caltech.edu/records/bvfk2-97t92)：正式版第 3–5、7、8、12–14 页，理论曲线、泵浦、增益和保真度
- [arXiv:quant-ph/0207076v1，2002-07-11](https://arxiv.org/pdf/quant-ph/0207076v1)：第 II A、II B、III、IV 节，图 2–5、7、8、10、15、18、19
- [arXiv v1 源包](https://arxiv.org/src/quant-ph/0207076v1)：QToflightbeams.tex 及图 2–5、7、8、10、15、18、19 的 EPS 文件

## Observation of -9 dB quadrature squeezing with improvement of phase stability in homodyne measurement

[论文](https://arxiv.org/abs/quant-ph/0702139) · `arxiv:quant-ph/0702139`

平台：阈下光学参量振荡器和零拍探测。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 3 按印刷式通过 78/588 点。换算为角频率后通过 588/588 点，图 4 色带边界通过 5,367/5,367 点。3.9° 时无损极限与正文相差 −0.013703 dB，小角近似相差 −0.000280 dB。计入电噪时，允许系数约为 6.25570 至 6.29813。用 2π 时 588 点全过，用 1 时通过 78 点。允许各档有独立损耗时，印刷频率式 4/9 档、角频率 7/9 档可同时解释双支。角频率下，65 和 130 mW 两档反推的阈值范围至少相隔 12.4455 mW。100 mW 实测增益 18.7 落在允许范围内。角频率约定下，65 和 100 mW 两档仍超差。印刷约定下有 5 档超差。在同一频率约定下，七档方块可由逐档损耗解释，65 和 100 mW 两档仍超差。一组反推参数同时满足 18 支光谱和损耗直线。三种估计为 179.39、180.11、180.17 mW，论文为 180±2 mW。

运行记录：

- [Takeno 等的相位涨落与压缩光谱](results/takeno-opo-20261214/metrics.json)：图 3 按印刷式通过 78/588 点。换算为角频率后通过 588/588 点，图 4 色带边界通过 5,367/5,367 点。3.9° 时无损极限与正文相差 −0.013703 dB，小角近似相差 −0.000280 dB。 限制：频率单位和黑线寻优时的损耗条件不明确，缺八组实测损耗。标称 3.9° 的无损极限超差，尚不能区分小角近似和角度取整。
- [压缩光谱的频率单位](results/takeno-frequency-20261215/metrics.json)：计入电噪时，允许系数约为 6.25570 至 6.29813。用 2π 时 588 点全过，用 1 时通过 78 点。 限制：去掉电噪后没有共同可行值。结论限于固定相角与原损耗模型，尚不能确认作者采用的单位。
- [Takeno 等图 3 的九对光谱标记](results/takeno-squares-20261215/metrics.json)：允许各档有独立损耗时，印刷频率式 4/9 档、角频率 7/9 档可同时解释双支。 限制：65 和 100 mW 仅改损耗仍有差距，反演值不代表实测值。
- [Takeno 等图 3 的增益](results/takeno-gain-20261215/metrics.json)：角频率下，65 和 130 mW 两档反推的阈值范围至少相隔 12.4455 mW。100 mW 实测增益 18.7 落在允许范围内。 限制：没有共同阈值，反推区间不能替代各档实际增益。
- [Takeno 图 3 的相位混合](results/takeno-phase-20261216/metrics.json)：角频率约定下，65 和 100 mW 两档仍超差。印刷约定下有 5 档超差。 限制：相位混合不能解释九档方块，实测增益和损耗仍不全。
- [Takeno 等图 3 的泵浦功率](results/takeno-joint-20261216/metrics.json)：在同一频率约定下，七档方块可由逐档损耗解释，65 和 100 mW 两档仍超差。 限制：若只放开实际功率和模型内的不确定量，两档各需至少增加约 4.021 和 2.316 mW。缺少实测标定。
- [Takeno 图 3 的阈值与损耗拟合](results/takeno-threshold-20261216/metrics.json)：一组反推参数同时满足 18 支光谱和损耗直线。三种估计为 179.39、180.11、180.17 mW，论文为 180±2 mW。 限制：缺少八档实测增益与损耗，不能把拟合相容当作独立预测。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：计算两个相位涨落下的光谱，比较图 3、4 的曲线、色带和最优损耗。

缺少的条件：频率单位和黑线寻优时的损耗条件不明确，缺八组实测损耗。标称 3.9° 的无损极限超差，尚不能区分小角近似和角度取整。去掉电噪后没有共同可行值。结论限于固定相角与原损耗模型，尚不能确认作者采用的单位。65 和 100 mW 仅改损耗仍有差距，反演值不代表实测值。没有共同阈值，反推区间不能替代各档实际增益。相位混合不能解释九档方块，实测增益和损耗仍不全。若只放开实际功率和模型内的不确定量，两档各需至少增加约 4.021 和 2.316 mW。缺少实测标定。缺少八档实测增益与损耗，不能把拟合相容当作独立预测。

比较方式与限制：分别计算印刷式和角频率形式，比较有无电路噪声的结果。实验数据换算单列。

来源与版本：

- [arXiv:quant-ph/0702139v1，2007-02-14](https://arxiv.org/pdf/quant-ph/0702139v1)：第 1–4 页，式 (1)–(4)、图 2–4
- [arXiv v1 源包](https://arxiv.org/src/quant-ph/0702139v1)：OptExp_9dB_rev.tex、ppd3.eps 和 levels8.eps

## Dense coding for continuous variables

[论文](https://doi.org/10.1103/PhysRevA.61.042302) · `doi:10.1103/PhysRevA.61.042302`

平台：双模压缩真空、信号路高斯位移和联合零拍。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。密集编码和三条基线的 804 个容量值均符合公式，与压缩零拍的非零交点为 1 个光子。理想计数交点为 1.883485762，比原文 1.884 低 0.000514238，超出容差约 0.000014238。另五项通过。

运行记录：

- [Braunstein 与 Kimble 的连续变量密集编码](results/dense-coding-20261214/metrics.json)：密集编码和三条基线的 804 个容量值均符合公式，与压缩零拍的非零交点为 1 个光子。 限制：与理想计数的交点为 1.883486，较正文 1.884 低 0.000514，略超容差。原文未说明舍入顺序。
- [密集编码的容量交点](results/dense-bounds-20261215/metrics.json)：理想计数交点为 1.883485762，比原文 1.884 低 0.000514238，超出容差约 0.000014238。另五项通过。 限制：三个计数读数要由同一近似交点得到，容量残差至少为 4.49×10⁻⁶ nat/次。原求根顺序不明。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：在相同信号路光子预算下优化密集编码和压缩零拍，另算相干态外差、热分布光子计数及两处非零交点。

缺少的条件：与理想计数的交点为 1.883486，较正文 1.884 低 0.000514，略超容差。原文未说明舍入顺序。三个计数读数要由同一近似交点得到，容量残差至少为 4.49×10⁻⁶ nat/次。原求根顺序不明。

比较方式与限制：从协方差传播和独立积分计算互信息，比较最优容量、交点和大压缩极限。按未舍入的压缩参数换算光子数。

来源与版本：

- [Physical Review A 61, 042302 (2000)](https://authors.library.caltech.edu/records/ar1s5-xbt97)：第 2–3 页，图 1、2 和式 (3)–(17)
- [arXiv:quant-ph/9910010v1，1999-10-04](https://arxiv.org/pdf/quant-ph/9910010v1)：图 1、2 和式 (3)–(17)

## Broadband teleportation

[论文](https://doi.org/10.1103/PhysRevA.62.022309) · `doi:10.1103/PhysRevA.62.022309`

平台：相干态输入、宽带压缩光和单位增益传态。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 5–7 的 974 个量子曲线点、75 个经典参照点和正文 10 个峰值均吻合。纠缠交换后五组带宽都变窄。连续解仅 1/10 项与正文一致，原图能读出 7 项。式 (62) 得 0.50127，原文为 0.56。图 5 和图 7 的量子曲线 576 点及经典线 50 点全部在半线宽内。按正文频率计算保真度为 0.815239，原文为 0.815。连续模型的共同阈值即使取最优，最大误差仍为 0.11287，大于 0.05。步长 0.1、阈值 0.51 时十项全部吻合。独立四模计算中，图 6 的 398 个量子曲线点、25 个经典点和 5 个峰值均吻合。间隔 0.1 时，整数模式两端跨度与单侧截到一位小数后翻倍均通过 10/10，按模式数计宽为 0/10。频率间隔为 0.1 时，有限窗连续截止通过 0/10 项，整数模式跨度为 6/10，无限窗下分别为 1/10 和 10/10。

运行记录：

- [van Loock 等的宽带传态](results/broadband-20261214/metrics.json)：图 5–7 的 974 个量子曲线点、75 个经典参照点和正文 10 个峰值均吻合。纠缠交换后五组带宽都变窄。 限制：连续求根仅有 1/10 个带宽符合正文精度。步长 0.1 的补充扫描吻合 10/10 个，但原文未给步长。频率换算为 0.501266，比正文 0.56 低 0.058734。
- [宽带传态的采样与频率换算](results/broadband-grid-20261215/metrics.json)：连续解仅 1/10 项与正文一致，原图能读出 7 项。式 (62) 得 0.50127，原文为 0.56。 限制：能同时符合 10 项的固定步长在 0.1 附近，原图无法确认该规则。
- [宽带传态图 4 的耦合腔](results/broadband-cavity-20261215/metrics.json)：图 5 和图 7 的量子曲线 576 点及经典线 50 点全部在半线宽内。按正文频率计算保真度为 0.815239，原文为 0.815。 限制：用正文的 MHz 数值换算得到 0.501266，与采用的 0.56 仍相差 −0.058734。
- [van Loock 等图 5、6 的带宽阈值](results/broadband-threshold-20261216/metrics.json)：连续模型的共同阈值即使取最优，最大误差仍为 0.11287，大于 0.05。步长 0.1、阈值 0.51 时十项全部吻合。 限制：作者未说明带宽搜索步长，不能用离散诊断代替连续模型。
- [宽带传态图 6 的四模噪声](results/broadband-network-20261216/metrics.json)：398 个量子曲线点、25 个经典点和 5 个峰值均吻合。 限制：连续带宽仍只通过 1/5 项。
- [宽带传态图 5、6 的频率间隔与计宽方法](results/broadband-modes-20261216/metrics.json)：间隔 0.1 时，整数模式两端跨度与单侧截到一位小数后翻倍均通过 10/10，按模式数计宽为 0/10。 限制：原图顶点并非直接取自这个均匀网格，无法区分作者用的是截断还是离散采样。
- [宽带传态图 5、6 的有限时间投影](results/broadband-window-20261216/metrics.json)：频率间隔为 0.1 时，有限窗连续截止通过 0/10 项，整数模式跨度为 6/10，无限窗下分别为 1/10 和 10/10。 限制：作者没有指定矩形时间窗，不能确定带宽的取整方式。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：按独立真空模传播直接传态和纠缠交换噪声，逐频率优化交换增益，对照图 5–7 及峰值和带宽。

缺少的条件：连续求根仅有 1/10 个带宽符合正文精度。步长 0.1 的补充扫描吻合 10/10 个，但原文未给步长。频率换算为 0.501266，比正文 0.56 低 0.058734。能同时符合 10 项的固定步长在 0.1 附近，原图无法确认该规则。用正文的 MHz 数值换算得到 0.501266，与采用的 0.56 仍相差 −0.058734。作者未说明带宽搜索步长，不能用离散诊断代替连续模型。图 6 的连续带宽仍只通过 1/5 项。原图顶点并非直接取自这个均匀网格，无法区分作者用的是截断还是离散采样。作者没有指定矩形时间窗，不能确定带宽的取整方式。

比较方式与限制：以理想经典保真度 0.5 为参照，分别比较无损、带损耗及交换后的光谱。以 0.51 为阈值，连续求根和离散扫描分列。

来源与版本：

- [Physical Review A 62, 022309 (2000)](https://authors.library.caltech.edu/records/d66sd-kdr91)：图 5–7 和式 (62)–(78)
- [arXiv:quant-ph/9902030v2，2000-06-16](https://arxiv.org/pdf/quant-ph/9902030v2)：图 5–7 和式 (62)–(78)
- [arXiv v2 源包](https://arxiv.org/src/quant-ph/9902030v2)：fig5.eps 到 fig7.eps

## Quantum versus classical domains for teleportation with continuous variables

[论文](https://doi.org/10.1103/PhysRevA.64.022321) · `doi:10.1103/PhysRevA.64.022321`

平台：双模压缩真空、对称纯损耗与相干态传态。材料：正文摘录。收录：参考库。角色：method。

当前状态：**论文复现已核对**。图 1–4 的 12,184 个可见顶点和图 5 的 648 次比较均达标。η=0.90 时，最大 CHSH 关联量回落至 2 对应 F=0.656914，较原文约 0.66 低 0.003086。

运行记录：

- [Braunstein 等的连续变量传态与贝尔不等式](results/domains-20261214/metrics.json)：图 1–4 的 12,184 个可见顶点和图 5 的 648 次比较均达标。η=0.90 时，最大 CHSH 关联量回落至 2 对应 F=0.656914，较原文约 0.66 低 0.003086。 限制：仅考察原文的四个位移设置。图 5 有 126 列两支曲线共用线心。正文引用的实验读数不计入仿真。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：传播放大和损耗噪声，计算相干态传态保真度与位移宇称，分别优化 CHSH 关联量和给定先验下的平均保真度。

缺少的条件：仿真所需参数齐备。未确认有公开的作者代码。

比较方式与限制：按刻度比较曲线在图面上的距离。数值求根另与驻点公式比较。仅考察原文的四个位移设置。图 5 有 126 列两支曲线共用线心。正文引用的实验读数不计入仿真。

来源与版本：

- [Physical Review A 64, 022321 (2001)](https://authors.library.caltech.edu/api/records/84sjw-9bt70/files/BRApra01.pdf/content)：第 IV、V 节和附录，图 1–5、式 (45)、(47)–(49)、(A1)–(A7) 及注 [49]
- [arXiv:quant-ph/0012001v3，2000-12-12](https://arxiv.org/pdf/quant-ph/0012001v3)：图 1–4，缺正式版图 5
- [arXiv v3 源包](https://arxiv.org/src/quant-ph/0012001v3)：figure1.eps 到 figure4b.eps，共九幅

## Efficient Engineering of Multiatom Entanglement through Single-Photon Detections

[论文](https://doi.org/10.1103/PhysRevLett.90.253601) · `doi:10.1103/PhysRevLett.90.253601`

平台：光学腔内原子、偏振分束与单光子探测。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。两腔 9 组共 36 种读出和单腔总成功率吻合。10 个原子按路径计数得到纠缠概率 0.01772281，平均 56.424 次，均符合正文精度。五原子纠缠概率上界为 0.00018，比正文低 0.00001。十原子例按正文精度吻合。十原子时固定全水平记录的概率为 1/5632，合计 32 条无需修正的成功记录为 1/176。五原子与十原子所需先验之和分别为 1.041419、1.005478，均不归一。

运行记录：

- [Duan 与 Kimble 的单光子探测制备多原子纠缠](results/duan-20261214/metrics.json)：两腔 9 组共 36 种读出和单腔总成功率吻合。10 个原子按路径计数得到纠缠概率 0.01772281，平均 56.424 次，均符合正文精度。 限制：5 个原子的纠缠概率为 0.00018，平均 5555.56 次，超出正文 0.00019 和 5400 次的容差。筛选 N 次点击后，17 个联合概率均与二项式有差异。光子旋转和印刷激发算符的相位约定不同。
- [多原子纠缠的概率上界](results/duan-paths-20261215/metrics.json)：五原子纠缠概率上界为 0.00018，比正文低 0.00001。十原子例按正文精度吻合。 限制：任意独立同分布路径偏置都无法使两例的联合概率达到 10⁻¹⁰ 容差。
- [单腔制备 GHZ 态的条件点击概率](results/duan-clicks-20261216/metrics.json)：十原子时固定全水平记录的概率为 1/5632，合计 32 条无需修正的成功记录为 1/176。 限制：计算以发射记录为条件，未解决正文绝对成功率的差异。
- [Duan–Kimble 图 2 的分路、损耗和联合点击](results/duan-split-20261216/metrics.json)：五原子与十原子所需先验之和分别为 1.041419、1.005478，均不归一。 限制：在等分光路和独立损耗下，改变发射偏振数分布仍不能同时满足两条公式。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：从联合态计算两腔偏振读出，按单腔的等概率路径模型计数，逐次激发制备 Dicke 态和叠加态。

缺少的条件：5 个原子的纠缠概率为 0.00018，平均 5555.56 次，超出正文 0.00019 和 5400 次的容差。筛选 N 次点击后，17 个联合概率均与二项式有差异。光子旋转和印刷激发算符的相位约定不同。任意独立同分布路径偏置都无法使两例的联合概率达到 10⁻¹⁰ 容差。计算以发射记录为条件，未解决正文绝对成功率的差异。在等分光路和独立损耗下，改变发射偏振数分布仍不能同时满足两条公式。

比较方式与限制：按绝热同波包极限计算。分列正文算例、印刷公式和无碰撞路径计数。对相同相位与反号相位分别比较复系数目标态。无训练或同条件数值基线。

来源与版本：

- [Physical Review Letters 90, 253601 (2003)](https://authors.library.caltech.edu/api/records/pvnjv-fzc80/files/DUAprl03.pdf/content)：第 1–4 页，图 1、2 和式 (1)–(6)，第 3 页两组算例
- [arXiv:quant-ph/0301164v1，2003-01-29](https://arxiv.org/pdf/quant-ph/0301164v1)：预印本只列出 10 个原子的算例，正式版另有 5 个原子的算例。

## Robust quantum gates on neutral atoms with cavity-assisted photon scattering

[论文](https://doi.org/10.1103/PhysRevA.72.032333) · `doi:10.1103/PhysRevA.72.032333`

平台：中性原子、单边光学腔与单光子散射。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 3A 五条波形按峰值归一后 4,790 个顶点吻合，图 3C 经验式 10 点吻合。同步改变耦合时，八组保真度极差均小于 0.0001。图 3B 在两种衰减下均为 0/8 点达标。T=100、N=2 时原图为 0.993573，正文衰减下条件存活得到 0.990540。正文模型在归档的 32 组相位上，任意非负混合都无法同时解释四点。半衰减模型的等权均值达标 1/4，另选共同权重可达 4/4。两类相位网格的时变损失均值均为 0/4 点达标。N=5 时等间隔相位、半衰减得到 0.052584，原图 0.052969，差 −0.000385。两个原子取等概率时，原文损失为 0.075154，正文衰减得到 0.141452，半衰减得到 0.075682。相位从 4 节点加密到 6 节点，最大变化 2.80×10⁻⁷。正文和半衰减各通过 0/4 点。两种衰减下各 252 个顶点的任意混合均不能同时吻合四点。正文衰减下，N=2 原图为 0.075154，计算均值为 0.141338，最低也有 0.138667。四种原子数均超差。

运行记录：

- [Duan、Wang 和 Kimble 的中性原子门图 3](results/neutral-gates-20261214/metrics.json)：图 3A 五条波形按峰值归一后 4,790 个顶点吻合，图 3C 经验式 10 点吻合。同步改变耦合时，八组保真度极差均小于 0.0001。 限制：按分支归一后图 3B 的八个值全部偏低。按正文计算，图 3C、D 的损失偏高。按文献 [24] 的衰减项计算，图 3C 损失 48 点吻合，图 3D 时变均值仅 1/4 达标，原文未给相位分布和样本。
- [中性原子门的共同波包](results/neutral-modes-20261215/metrics.json)：图 3B 在两种衰减下均为 0/8 点达标。T=100、N=2 时原图为 0.993573，正文衰减下条件存活得到 0.990540。 限制：共同目标波包的最优上界仍低于原图。
- [Duan、Wang 与 Kimble 图 3D 的四组相位](results/neutral-phases-20261215/metrics.json)：正文模型在归档的 32 组相位上，任意非负混合都无法同时解释四点。半衰减模型的等权均值达标 1/4，另选共同权重可达 4/4。 限制：共同权重是事后构造，作者的相位分布、样本数与衰减约定仍未知。
- [Duan、Wang 与 Kimble 图 3D](results/neutral-motion-grid-20261215/metrics.json)：两类相位网格的时变损失均值均为 0/4 点达标。N=5 时等间隔相位、半衰减得到 0.052584，原图 0.052969，差 −0.000385。 限制：半衰减只在静态对照中通过 4/4 点，原文实际相位分布未知。
- [Duan、Wang 与 Kimble 图 3D 的相关运动](results/neutral-binary-20261216/metrics.json)：两个原子取等概率时，原文损失为 0.075154，正文衰减得到 0.141452，半衰减得到 0.075682。 限制：两种衰减下都无法用这一类相关相位解释原图，实际运动分布未知。
- [中性原子门图 3D 的随机相位](results/neutral-quadrature-20261216/metrics.json)：相位从 4 节点加密到 6 节点，最大变化 2.80×10⁻⁷。正文和半衰减各通过 0/4 点。 限制：独立均匀相位为本地假设，原图分布和样本数仍缺。
- [中性原子门图 3D 的相位分布](results/neutral-exchangeable-20261216/metrics.json)：两种衰减下各 252 个顶点的任意混合均不能同时吻合四点。 限制：结论限于共同五元分布的六节点网格。
- [Duan 等中性原子门图 3D 的抽样次数](results/neutral-sampling-20261216/metrics.json)：正文衰减下，N=2 原图为 0.075154，计算均值为 0.141338，最低也有 0.138667。四种原子数均超差。 限制：限于六节点均匀相位模型。作者未说明运动相位分布和重复次数。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：对单光子散射求解腔和原子的振幅方程，逐点比较反射波形、门保真度与静态和时变耦合下的光子损失。

缺少的条件：按分支归一后图 3B 的八个值全部偏低。按正文计算，图 3C、D 的损失偏高。按文献 [24] 的衰减项计算，图 3C 损失 48 点吻合，图 3D 时变均值仅 1/4 达标，原文未给相位分布和样本。共同目标波包的最优上界仍低于原图。共同权重是事后构造，作者的相位分布、样本数与衰减约定仍未知。半衰减只在静态对照中通过 4/4 点，原文实际相位分布未知。两种衰减下都无法用这一类相关相位解释原图，实际运动分布未知。独立均匀相位为本地假设，原图分布和样本数仍缺。结论限于共同五元分布的六节点网格。限于六节点均匀相位模型。作者未说明运动相位分布和重复次数。

比较方式与限制：按时间积分输入输出方程。经验式与两种振幅衰减约定分别报告。以空腔分支推算保真度上界，另从图 3A 波形独立估计。无训练或择优。

来源与版本：

- [Physical Review A 72, 032333 (2005)](https://authors.library.caltech.edu/api/records/xcpmd-42277/files/DUApra05.pdf/content)：式 (1)、(2)，第 3–4 页图 3 和正文
- [arXiv:quant-ph/0505054v1，2005-05-09](https://arxiv.org/src/quant-ph/0505054v1)：图 3 矢量路径 d77p3n.eps 和图注

## Verifying multipartite mode entanglement of W states

[论文](https://doi.org/10.1088/1367-2630/11/6/063029) · `doi:10.1088/1367-2630/11/6/063029`

平台：四个光学模式与单激发投影测量。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 2 三个极值吻合，图 3–12 的 311 个边界读数有 288 个达标，图 3–10 全部取点在容差内。888 项中有 176 项的可行值低于原图容差下限，涉及 20 组测量设置。2+2 分割的 12 个最小值均可构造，其中 10 个超出原图 ±0.02。图 11 的 R=0.3 处，原图 0.227855，理论最小值 0.275，差 +0.047145。25 个原图点中，8 个超出纯态下界允许范围。图 11 在 R=0.2 的 1+3 纯态下界比原图高 0.021408，混态仍不能排除。对输出端损耗下的完全可分混态，图 11 有 7 个点低于下界且超出读图容差，图 12 的 9 个点均无法排除。1,152 组定点混态未违反下界。图 11 的四个 1+3 混态最小值已确定。R=0.2 时原图约 0.08186，最小值 0.10349，差 +0.02162，超过 0.02。图 12 的三个 1+3 点均有可达态，与原图相差 +0.00703 至 +0.01421，在 ±0.02 内。图 12 九点下界都提高。R=0.9 时下界比原图中心高 0.003686。九点都有可行上界。前三点下界提高了 0.007821、0.005973 和 0.001621。9 点的可行上界全部收紧，R=0.1 时降低 0.002218。九个点中三点的下界提高。R=0.9 时下界为 0.03970，比原图中心高 0.00716。在输出端损耗模型中，R=0.2 的范围完全落入原图容差，R=0.6 至 0.9 的四点在范围外。四个未决点的下界提高约 0.00017 至 0.00046。32 组均有反例。图 11 一例 Δ 为 0.14436，原图为 0.17027，低了 0.02591。

运行记录：

- [Lougovski 等的 W 态纠缠判据图 2–12](results/w-state-20261214/metrics.json)：图 2 三个极值吻合，图 3–12 的 311 个边界读数有 288 个达标，图 3–10 全部取点在容差内。 限制：图 11、12 有损虚线有 23 个点超差。原文未指明单路衰减位置，24 组设定均无法同时对齐两图。有限实振幅搜索不保证全局最小，原文未提供散点分布和种子。
- [W 态损耗边界的可行态](results/w-loss-bounds-20261215/metrics.json)：888 项中有 176 项的可行值低于原图容差下限，涉及 20 组测量设置。 限制：另外 4 组没有发现这类反例，仍缺全局下界。
- [W 态图 11、12 的输出端损耗与方差下界](results/w-output-20261215/metrics.json)：2+2 分割的 12 个最小值均可构造，其中 10 个超出原图 ±0.02。图 11 的 R=0.3 处，原图 0.227855，理论最小值 0.275，差 +0.047145。 限制：输出端四种接法均不能解释全图。原文损耗位置不明，1+3 与完全可分态的最小值尚未全部确定。
- [Lougovski 等图 11、12 的纯态下界](results/w-separable-20261215/metrics.json)：25 个原图点中，8 个超出纯态下界允许范围。图 11 在 R=0.2 的 1+3 纯态下界比原图高 0.021408，混态仍不能排除。 限制：1+3 的纯态界不能推广到混态，分支搜索仍有未展开区域。
- [Lougovski 等图 11、12 的完全可分混态](results/w-mixture-20261215/metrics.json)：图 11 有 7 个点低于当前模型允许的范围，图 12 的 9 个点均无法排除。1,152 组定点混态未违反下界。 限制：界限只适用于所选损耗位置，未确定真实最小值和其他分割的混态界。
- [Lougovski 等图 11 的 1+3 混态](results/w-singleton-20261215/metrics.json)：图 11 的四个 1+3 混态最小值已确定。R=0.2 时原图约 0.08186，最小值 0.10349，差 +0.02162，超过 0.02。 限制：图 12 的非等幅网络和完全可分混态尚未全部解决。
- [Lougovski 等图 12 的非等幅网络](results/w-asymmetric-20261215/metrics.json)：图 12 的三个 1+3 点均有可达态，与原图相差 +0.00703 至 +0.01421，在 ±0.02 内。 限制：结论限于输出端损耗，完全可分混态和损耗位置待查。
- [Lougovski 等图 12 的混态下界](results/w-orthogonal-20261215/metrics.json)：图 12 九点下界都提高。R=0.9 时下界比原图中心高 0.003686。 限制：仍不能排除原图 ±0.02 容差带，未求得精确最小值。
- [Lougovski 等图 12 的混态](results/w-direction-20261215/metrics.json)：九点都有可行上界。前三点下界提高了 0.007821、0.005973 和 0.001621。 限制：输出端损耗假设下，九个最小值的范围仍无法确定是否符合原图容差。
- [Lougovski 等图 12 的可分态](results/w-dual-20261215/metrics.json)：9 点的可行上界全部收紧，R=0.1 时降低 0.002218。 限制：九个最小值的上下界仍未全部落入各自的 ±0.02 容差带。
- [Lougovski 图 12 的混态下界](results/w-envelope-20261215/metrics.json)：九个点中三点的下界提高。R=0.9 时下界为 0.03970，比原图中心高 0.00716。 限制：输出损耗假设下的九个最小值都未确定到原图容差。
- [Lougovski 图 12 的完全可分混态](results/w-tangent-20261215/metrics.json)：在输出端损耗模型中，R=0.2 的范围完全落入原图容差，R=0.6 至 0.9 的四点在范围外。 限制：另四点未决，损耗位置仍待确认。
- [W 态图 12 的混态下界](results/w-hull-20261216/metrics.json)：四个未决点的下界提高约 0.00017 至 0.00046。 限制：九点仍有一项相容、四项排除、四项未决。原图损耗位置未确认。
- [W 态图 11 和 12 的损耗路径](results/w-paths-20261216/metrics.json)：32 组均有反例。图 11 一例 Δ 为 0.14436，原图为 0.17027，低了 0.02591。 限制：单元素衰减不能直接用作被动网络，原图的实际损耗位置仍未确认。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：计算四模单激发投影方差，比较完全可分、二分和有损测量边界，另以两组随机态和显式分块态检查适用区间。

缺少的条件：图 11、12 的损耗位置未说明。图 11 等幅网络的 1+3 混态界已确定，仅限输出端衰减及逐投影归一。图 12 的非等幅网络和完全可分混态尚未全部解决。结论限于输出端损耗，完全可分混态和损耗位置待查。仍不能排除原图 ±0.02 容差带，未求得精确最小值。输出端损耗假设下，九个最小值的范围仍无法确定是否符合原图容差。九个最小值的上下界仍未全部落入各自的 ±0.02 容差带。输出损耗假设下的九个最小值都未确定到原图容差。另四点未决，损耗位置仍待确认。九点仍有一项相容、四项排除、四项未决。原图损耗位置未确认。单元素衰减不能直接用作被动网络，原图的实际损耗位置仍未确认。

比较方式与限制：同横坐标逐点比较，保留第一级之后首臂衰减、按总点击归一的主结果。另列位置和归一约定的影响。无训练或择优。

来源与版本：

- [arXiv:0903.0851v1，2009-03-04](https://arxiv.org/pdf/0903.0851v1)：式 (1)–(45) 和图 2–12
- [New Journal of Physics 11, 063029 (2009)](https://doi.org/10.1088/1367-2630/11/6/063029)：第 4 节图 11、12 的测量条件

## Scalable Photonic Quantum Computation through Cavity-Assisted Interactions

[论文](https://doi.org/10.1103/PhysRevLett.92.127902) · `doi:10.1103/PhysRevLett.92.127902`

平台：单原子光腔与顺序反射的偏振光子。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。式 (1) 四组输入和图 2a 三项时间读数达标，图 2b 保真度为 1/5，图 2c 损失概率为 0/5。图 2b 按条件存活归一有 2/5 点达标，逐支归一有 1/5 点达标。损耗要求衰减系数在 0.24089 至 0.25899 之间。该区间内 T=100 的保真度至少为 0.988867，原图含容差的上限为 0.987697。等权输入时投影与偏迹各通过 1/5。三种衰减约定下都没有能解释全部五点的共同权重。主条件下 T=240 的最大投影保真度为 0.996921，原图为 0.998696，差 −0.001775。三种衰减约定均没有一组权重通过图 2b 五点。正文衰减下，等权输入在投影和时间偏迹下分别通过 1/5 和 2/5 点。三个衰减约定均无共同分布能补齐五点。三种衰减与两种指标共六种组合，均无法用同一输入分布解释五个点。两种保真度在 T=100 时均比允许上限至少高 0.00272。正文线宽下，满足损失约束时 T=100 的形状保真度下界为 0.988254，原图上限为 0.987697。

运行记录：

- [Duan 与 Kimble 的腔辅助光子受控相位门](results/photonic-cpf-20261214/metrics.json)：式 (1) 四组输入和图 2a 三项时间读数达标，图 2b 保真度为 1/5，图 2c 损失概率为 0/5。 限制：原文未列出实现中的衰减和归一细节。实验参数下的平均损失为 3.11808%，原文约 0.8%。事后改用四分之一衰减率可对齐图 2c，图 2b 仍有四点超差。
- [腔辅助光子门的时间模式](results/cpf-modes-20261215/metrics.json)：图 2b 按条件存活归一有 2/5 点达标，逐支归一有 1/5 点达标。 限制：对时间模式取偏迹后，原衰减约定下图 2c 仍为 0/5。
- [Duan 与 Kimble 光子门图 2 的共同衰减率](results/cpf-joint-20261215/metrics.json)：损耗要求衰减系数在 0.24089 至 0.25899 之间。该区间内 T=100 的保真度至少为 0.988867，原图含容差的上限为 0.987697。 限制：这一矛盾限于给定的脉冲、频域离散和保真度定义，尚未确定作者实际采用的约定。
- [Duan 与 Kimble 图 2 的输入权重](results/cpf-inputs-20261215/metrics.json)：等权输入时投影与偏迹各通过 1/5。三种衰减约定下都没有能解释全部五点的共同权重。 限制：结论限于逐支归一模型，原图保真度计算仍待确认。
- [Duan 与 Kimble 图 2 的光子门](results/cpf-survival-20261215/metrics.json)：主条件下 T=240 的最大投影保真度为 0.996921，原图为 0.998696，差 −0.001775。三种衰减约定均没有一组权重通过图 2b 五点。 限制：作者的保真度和衰减约定仍待确认。
- [Duan–Kimble 图 2b 的原子输入分布](results/cpf-ensemble-20261216/metrics.json)：正文衰减下，等权输入在投影和时间偏迹下分别通过 1/5 和 2/5 点。三个衰减约定均无共同分布能补齐五点。 限制：原作者的保真度定义仍待确定。
- [Duan 与 Kimble 图 2b 的条件保真度](results/cpf-conditional-20261216/metrics.json)：三种衰减与两种指标共六种组合，均无法用同一输入分布解释五个点。 限制：原文的波形重叠算法仍待确认。
- [光子门图 2 的旁路延迟](results/cpf-delay-20261216/metrics.json)：两种保真度在 T=100 时均比允许上限至少高 0.00272。 限制：只覆盖既有频域模型和旁路延迟范围。
- [Duan–Kimble 受控相位门图 2 的线宽约定](results/cpf-linewidth-20261216/metrics.json)：正文线宽下，满足损失约束时 T=100 的形状保真度下界为 0.988254，原图上限为 0.987697。 限制：在当前频谱求积与保真度定义下，三种线宽均无法同时还原图 2 各项。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：核对三次反射的理想相位与原子复位，分别用时域方程、时间分箱和频域传递函数计算一次反射的时延、波包失配与损失。

缺少的条件：原文未列出实现中的衰减和归一细节。实验参数下的平均损失为 3.11808%，原文约 0.8%。事后改用四分之一衰减率可对齐图 2c，图 2b 仍有四点超差。对时间模式取偏迹后，原衰减约定下图 2c 仍为 0/5。这一矛盾限于给定的脉冲、频域离散和保真度定义，尚未确定作者实际采用的约定。结论限于逐支归一模型，原图保真度计算仍待确认。作者的保真度和衰减约定仍待确认。原作者的保真度定义仍待确定。原文的波形重叠算法仍待确认。只覆盖既有频域模型和旁路延迟范围。在当前频谱求积与保真度定义下，三种线宽均无法同时还原图 2 各项。

比较方式与限制：按预印本哈密顿量中相对衰减率计算，另列激发态振幅半衰减率。对照图 2c 的圆点，经验拟合单列。无训练和择优。

来源与版本：

- [arXiv:quant-ph/0309187v1，2003-09-25](https://arxiv.org/pdf/quant-ph/0309187v1)：式 (1)–(5)、图 2 与第 4 页实验参数

## Conversion of conventional gravitational-wave interferometers into quantum nondemolition interferometers by modifying their input and/or output optics

[论文](https://doi.org/10.1103/PhysRevD.65.022002) · `doi:10.1103/PhysRevD.65.022002`

平台：引力波干涉仪与双滤波腔。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。表 II 四行达标，五幅图共 1,173/1,260 点达标。图 10 和图 12–14 所比曲线全部达标。固定功率与归一化时，任意固定物理协方差的最大振幅相对偏差至少为 13.1834%。原文公式最大偏差 27.477%。放开压缩量、固定角和混合度后，最小仍有 13.496%，高于 3% 容差 10.496 个百分点。三种写法都只通过 14/101 点，最大相对偏差 27.477%。原式通过 14/101 点。角度跟踪的一个探索值通过 99 点，另两点要求的比例区间互不相交。表 II 要求有效损失为 0.009901 至 0.010078，三种解释中只有 0.01 满足全部八项。图 13、14 的 808 点均吻合。中心振幅比 0.31623 符合正文约 0.32。五条参照线通过 197/197 点，固定角虚线通过 16/117 点。正文参数通过 16/117 点。取 R=1 并用五点标定虚线纵坐标，其余 112 点全部吻合。五组投影谱均与原式吻合。图 7 和图 8 在同一频率的噪声椭圆不同，读出谱相同。虚线要求至少 15.163° 的角度跨度。式 (52) 固定角通过 16/117 点，逐频最优曲线通过 49/49 点。

运行记录：

- [Kimble 等的量子无损干涉仪](results/qnd-optics-20261215/metrics.json)：表 II 四行达标，五幅图共 1,173/1,260 点达标。图 10 和图 12–14 所比曲线全部达标。 限制：图 4 固定角虚线只有 14/101 点达标。按式 (52) 和主轴投影计算得出一致的结果，未确定原图与公式差距的原因。
- [固定角压缩的物理约束](results/qnd-fixed-20261215/metrics.json)：固定功率与归一化时，任意固定物理协方差的最大振幅相对偏差至少为 13.1834%。 限制：图 4 只有 14/101 个虚线顶点满足 3% 的要求，尚未确定原图的作图条件。
- [Kimble 等图 4 的固定角压缩](results/qnd-minimax-20261215/metrics.json)：原文公式最大偏差 27.477%。放开压缩量、固定角和混合度后，最小仍有 13.496%，高于 3% 容差 10.496 个百分点。 限制：结论限于归档的 101 个顶点和固定协方差，尚未确定原图作图条件。
- [Kimble 等图 4 的固定压缩角](results/qnd-phase-20261215/metrics.json)：三种写法都只通过 14/101 点，最大相对偏差 27.477%。 限制：改用臂腔相位可通过 26 点，最大偏差增至 45.329%。15 项比较均未覆盖整条虚线。
- [Kimble 等图 4 的固定角噪声谱](results/qnd-spectrum-20261215/metrics.json)：原式通过 14/101 点。角度跟踪的一个探索值通过 99 点，另两点要求的比例区间互不相交。 限制：固定比例跟踪无法解释虚线，作者作图条件待查。
- [Kimble 等表 II 的有效损失](results/qnd-loss-20261216/metrics.json)：表 II 要求有效损失为 0.009901 至 0.010078，三种解释中只有 0.01 满足全部八项。图 13、14 的 808 点均吻合。 限制：图 14 的标称振幅无法单独区分 0.0096 与 0.01。图 4 的偏差仍未解决。
- [Kimble 等图 4 的标准量子极限与降噪频带](results/qnd-source-20261216/metrics.json)：中心振幅比 0.31623 符合正文约 0.32。五条参照线通过 197/197 点，固定角虚线通过 16/117 点。 限制：固定角带宽从图上读为 0.50583，计算为 0.39317。任意常系数二次式的最大振幅误差至少为 3.228%。
- [Kimble 干涉仪图 4 的固定角虚线](results/qnd-layer-20261216/metrics.json)：正文参数通过 16/117 点。取 R=1 并用五点标定虚线纵坐标，其余 112 点全部吻合。 限制：该解释改变了原文功率因子，作者的绘图参数未确认。
- [Kimble 干涉仪图 5–9 的投影谱](results/qnd-ellipses-20261216/metrics.json)：五组投影谱均与原式吻合。图 7 和图 8 在同一频率的噪声椭圆不同，读出谱相同。 限制：图 5–9 是示意图，比较对象为原文方程。图 4 固定角虚线仍只通过 16/117 点。
- [Kimble 图 4 的输入压缩角与单腔旋转](results/qnd-rotation-20261216/metrics.json)：虚线要求至少 15.163° 的角度跨度。式 (52) 固定角通过 16/117 点，逐频最优曲线通过 49/49 点。 限制：可排除正文固定角加单个无损滤波腔对虚线的解释，仍缺实际作图参数。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：比较四种方案的功率与最低幅度，对照原图量子噪声谱、两腔失谐和半宽，用上下边带相位还原滤波角。

缺少的条件：图 4 只有 14/101 个虚线顶点满足 3% 的要求，尚未确定原图的作图条件。结论限于归档的 101 个顶点和固定协方差，尚未确定原图作图条件。改用臂腔相位可通过 26 点，最大偏差增至 45.329%。15 项比较均未覆盖整条虚线。固定比例跟踪无法解释虚线，作者作图条件待查。图 14 的标称振幅无法单独区分 0.0096 与 0.01。图 4 的偏差仍未解决。固定角带宽从图上读为 0.50583，计算为 0.39317。任意常系数二次式的最大振幅误差至少为 3.228%。该解释改变了原文功率因子，作者的绘图参数未确认。图 5–9 是示意图，比较对象为原文方程。图 4 固定角虚线仍只通过 16/117 点。可排除正文固定角加单个无损滤波腔对虚线的解释，仍缺实际作图参数。

比较方式与限制：按表 II 取有效损失 0.01，图 4 用无损条件。区分当地 SQL 和固定频率的 SQL。无训练和择优。

来源与版本：

- [arXiv:gr-qc/0008026v2，2001-09-03](https://arxiv.org/pdf/gr-qc/0008026v2)：表 II、图 4、10、12–14

## Comparison of theory and experiment for a one-atom laser in a regime of strong coupling

[论文](https://doi.org/10.1103/PhysRevA.70.023814) · `doi:10.1103/PhysRevA.70.023814`

平台：单原子四能级光腔。材料：全文。收录：参考库。角色：method。

当前状态：**参考实现已运行**。正文参数下图 7、8 有 192/244 点达标，四能级布居全部吻合。图 10 直接按式 (1) 有 12/57 点达标。正文 4.2 MHz 下新增 1,145/1,351 点达标，图 11 发射谱为 205/213。正文参数下，90 个理论曲线顶点仅两个零泵浦点吻合。最大绝对差为 0.003752，改用图注通道后升至 0.103178。24 组参数各有 2/90 个顶点吻合，仅限零泵浦。θ=0 时亮态耦合低于 10⁻¹⁰。θ=π/2 时两组峰值均为 0.353553。图 12c、d 仅两个原点吻合。图 13、14 的零延迟关联为 0.162 和 0.241，分别比正文约值低 0.138 和 0.359。

运行记录：

- [Boozer 等的单原子激光](results/boozer-laser-20261215/metrics.json)：正文参数下图 7、8 有 192/244 点达标，四能级布居全部吻合。图 10 直接按式 (1) 有 12/57 点达标。 限制：改用 4.0 MHz 后图 7、8 的 244 点全部达标，图 10 还需让腔与原子同向平移才达标。原文未确认这组条件。其他腔长、发射频谱和多能级仿真尚未覆盖。
- [单原子激光的腔长效应与发射谱](results/boozer-scaling-20261215/metrics.json)：正文 4.2 MHz 下新增 1,145/1,351 点达标，图 11 发射谱为 205/213。 限制：图 5 的有限截断能减小差距，收敛结果仍超差。图 12–14 的多能级模型尚未完成。
- [Boozer 等图 12 的四能级激光模型](results/boozer-recycling-20261215/metrics.json)：正文参数下，90 个理论曲线顶点仅两个零泵浦点吻合。最大绝对差为 0.003752，改用图注通道后升至 0.103178。 限制：图 12a、12b 的非零泵浦点均超差，正文与图注的衰减下标不一致。
- [Boozer 等图 12 的衰减分支](results/boozer-branching-20261215/metrics.json)：24 组参数各有 2/90 个顶点吻合，仅限零泵浦。 限制：仅比较图 12a、12b，未解决多能级仿真。
- [单原子激光的多能级暗态](results/boozer-dark-20261216/metrics.json)：θ=0 时亮态耦合低于 10⁻¹⁰。θ=π/2 时两组峰值均为 0.353553。 限制：局部自旋结果未覆盖图 12c、d 的双模跳跃动力学。
- [Boozer 图 12c、d 及图 13、14 的零延迟关联](results/boozer-modes-20261216/metrics.json)：图 12c、d 仅两个原点吻合。图 13、14 的零延迟关联为 0.162 和 0.241，分别比正文约值低 0.138 和 0.359。 限制：实际赝场、失谐、偶极归一化及轨迹预算未确认。尚缺运动模型和完整时延曲线。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：比较两种腔长的四能级稳态和半经典基线，扫描泵浦失谐，检验真空拉比分裂。

缺少的条件：改用 4.0 MHz 后图 7、8 的 244 点全部达标，图 10 还需让腔与原子同向平移才达标。原文未确认这组条件。图 5 的有限截断能减小差距，收敛结果仍超差。图 12–14 的多能级模型尚未完成。图 12a、12b 的非零泵浦点均超差，正文与图注的衰减下标不一致。仅比较图 12a、12b，未解决多能级仿真。局部自旋结果未覆盖图 12c、d 的双模跳跃动力学。实际赝场、失谐、偶极归一化及轨迹预算未确认。尚缺运动模型和完整时延曲线。

比较方式与限制：以正文 4.2 MHz 为主，图 1 确定回泵跃迁。半经典曲线结束后停止对比。无训练和择优。

来源与版本：

- [arXiv:quant-ph/0309133v2，2004-05-26](https://arxiv.org/pdf/quant-ph/0309133v2)：式 (1)–(10)、图 1、7、8、10
