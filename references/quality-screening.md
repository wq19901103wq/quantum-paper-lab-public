# 现有论文的筛选结论

下列原筛选表整理于 2026-10-23，当时复用已有原文核对与摘要材料，未开展新一轮全文研究。当批看板为 24 篇：初始清单入选 20 篇，加补充 4 篇；4 篇学位论文仅保留溯源，不进入看板。这是历史批次说明，不是现有看板总数；后续专题阅读见文末及[研究知识库](../research/quantum-paper-lab/docs/KNOWLEDGE_BASE.md)。

以下结论表示基于当前证据的阅读取舍，不是统一质量评分，也不是全文评审通过。优先阅读综合主题直接相关性、方法与实验/数据依据；方法参考保留可借鉴的算法、基线与工程设计；背景参考用于理解领域；探索性方法保留明显限制；证据待补暂不能判断效果。摘要材料不足以确认比较公平性、复现性或整体质量。重点关注也包含用户原先指定的兴趣，和筛选结论分开表示。

该历史批次分布：优先阅读 7 篇，方法参考 12 篇，背景参考 2 篇，证据待补 2 篇，探索性方法 1 篇。新自动候选标为“自动初筛 · 待人工核对”，不会继承本表的结论。

自动初筛使用 `title-abstract-v1` 规则：记录主题匹配依据，保留作者摘要中涉及方法、仿真、实验、对比、理论及综述的完整原句；实验否定、条件和未来计划单独提示。所有线索均未独立核实，规则可能漏检或误分，不能当成全文证据。按研究方向提示基线、噪声模型、码距、解码时延或实验闭环等待核对项。缺失摘要或证据线索时明确标注；不推断同行评审状态，不给论文自动质量分，也不自动升为优先阅读。重复获取保留人工结论和笔记。

看板列表展示结论，详情展示入选依据与证据局限；搜索支持结论及筛选文字。相关正文核对的位置与入口见 [原文核对记录](original-verification.md)。

| 论文 | 筛选结论 | 入选依据 | 证据局限与待补 | 已有核对范围 |
| --- | --- | --- | --- | --- |
| [Learning high-accuracy error decoding for quantum processors](https://www.nature.com/articles/s41586-024-08148-8) | 优先阅读 | 神经解码核心参考：循环 Transformer 在 Sycamore 码距 3、5 的实验数据上评估，兼有模拟扩展，能连接模型设计与真实处理器数据。 | 目前核对到摘要与实验范围；码距 11 结果来自模拟。尚未逐项核对噪声设定、对比基线与计算开销，解码精度不能证明满足实时延迟。 | 已核对 Nature 原论文摘要与实验范围 |
| [Rethink the Role of Neural Decoders in Quantum Error Correction](https://arxiv.org/abs/2605.12046) | 方法参考 | 在精度与延迟约束下比较五类神经解码架构，并报告 FPGA 压缩、量化部署；适合补充只看精度的解码研究，保留重点关注。 | 目前仅核对 arXiv 元数据与摘要；ICML 2026 接收信息来自 arXiv 声明。尚未核对具体噪声、码距、硬件预算及基线是否公平，不能据此断言在目标设备上最优或实时达标。 | 已核对 arXiv 标题、摘要与提交日期 |
| [Efficient and Universal Neural-Network Decoder for Stabilizer-Based Quantum Error Correction](https://arxiv.org/abs/2502.19971) | 方法参考 | GraphQEC 用稳定子码图结构学习解码，覆盖 surface、color 与 QLDPC 等码族，适合作为跨码族神经解码的候选方法。 | 目前仅核对标题、摘要与日期，依据为多码族数值评估。噪声模型、训练泛化、对比基线及速度所用硬件尚待正文确认，不能把数值结果当作真实处理器实时解码。 | 已核对 arXiv 标题、摘要与提交日期 |
| [Reinforcement learning in cold atom experiments](https://www.nature.com/articles/s41467-024-52775-8) | 优先阅读 | 直接对应自动实验：真实 MOT 反馈控制，采用仿真训练迁移并考察扰动适应，可用于理解强化学习如何进入冷原子实验闭环。 | 目前核对到一手摘要；训练成本、扰动范围、基线与重复实验统计尚未逐项确认。MOT 结果不能直接外推到阵列组装或量子纠错控制。 | 已核对一手来源标题与摘要 |
| [Creation of a tweezer array for cold atoms utilizing a generative neural network](https://arxiv.org/abs/2401.06014) | 优先阅读 | 生成神经网络用于光镊图案，且摘要报告真实锶原子装载，连接生成方法与原子平台实验，是 AI 光镊方向的直接参考。 | 目前核对到一手摘要；均匀性、装载统计、泛化范围与非学习方法对比尚待正文确认。装载演示不能等同于完整自动重排或逻辑处理器验证。 | 已核对一手来源标题与摘要 |
| [Neural-Network-Assisted Bayesian Qubit Readout at the Single-Photon Level for Scalable Atomic Quantum Processors](https://journals.aps.org/prl/abstract/10.1103/y222-kfxl) | 方法参考 | 神经网络辅助贝叶斯荧光态读出，并采用单参考态校准；与原子量子处理器的读出效率和扩展性直接相关。 | 目前核对到一手摘要；信噪比、读出时间、误差和对照条件尚待正文确认。量子态读出不同于纠错 syndrome 解码，不能归为神经纠错解码结果。 | 已核对一手来源标题与摘要 |
| [Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning](https://arxiv.org/abs/2605.04628) | 方法参考 | 增量更新的深度强化学习用于 Rydberg 门控制，提供量子门优化的理论与数值方法线索。 | 摘要明确为理论门控制，目前未逐项核对噪声模型、优化预算与基线；数值保真度不能当作真实硬件闭环或鲁棒性验证。 | 已核对一手来源标题与摘要 |
| [Deep Reinforcement Learning for Individual Atomic Control and Cooling](https://arxiv.org/abs/2606.30765) | 优先阅读 | 腔内单原子反馈与冷却，采用仿真训练、实验迁移及在线微调；直接对应强化学习自动实验的落地路径。 | 目前核对到一手摘要；反馈带宽、样本代价、对照与稳定性统计尚待正文确认。单原子系统不证明大规模阵列上的可扩展性。 | 已核对一手来源标题与摘要 |
| [Magnetic field regression using artificial neural networks for cold atom experiments](https://arxiv.org/abs/2305.18822) | 方法参考 | ANN 用外围磁场预测中心磁场，应用于 Er 冷原子装置；适合作为实验环境估计与校准的具体方法，原参考误链已更正。 | 目前核对到一手摘要；数据划分、漂移泛化及传统回归对照尚待正文确认。场值回归本身不等于已完成主动稳定控制。 | 已核对一手来源标题与摘要 |
| [Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments](https://arxiv.org/abs/2312.13397) | 优先阅读 | 在真实 Rb molasses 上比较九种优化方法，覆盖 10/18 参数；多方法实验基准与自动实验选型直接相关。 | 目前核对到一手摘要；评估预算、超参数调节公平性、重复次数与统计误差尚待正文确认。单一实验平台的优胜方法不能直接泛化为通用最优。 | 已核对一手来源标题与摘要 |
| [Deep learning for optical tweezers](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013) | 背景参考 | 综述深度学习在光镊设计、校准、跟踪与控制中的应用，适合建立方法地图和追溯研究原文。 | 仅确认标题、摘要与引言，相关章节未逐项核对；对象涵盖原子到细胞。综述中的结果需回到各自原文，不能整体当作量子计算或中性原子实验依据。 | 已核对一手来源标题与摘要；相关章节尚未逐项核对 |
| [AI-Enabled Rapid Assembly of Thousands of Defect-Free Neutral Atom Arrays with Constant-time-overhead](https://arxiv.org/abs/2412.14647) | 优先阅读 | AI 辅助无缺陷阵列组装，摘要报告真实二维/三维阵列、2024 原子和约 60 ms 组装；与大规模原子重排直接相关。 | 目前核对到一手摘要；成功率、时间口径、训练成本及基线尚待正文确认。constant-time-overhead 需要结合定义与适用规模理解，不能泛化成任意规模的恒定总耗时。 | 已核对一手来源标题与摘要 |
| [Towards Real-Time Neutral Atom Array Assembly via Unsupervised Hologram Generation and Path Optimization](https://ojs.aaai.org/index.php/AAAI/article/view/39967) | 方法参考 | 把最长路径目标与自监督 Fourier U-Net 全息图生成结合，可为重排算法与光场生成协同设计提供参考。 | 目前核对到一手摘要；算法实验不自动代表真实原子组装。阵列设置、训练分布、比较预算及实验硬件证据尚待正文确认。 | 已核对一手来源标题与摘要 |
| [An Algorithm for Fast Assembling Large-Scale Defect-Free Atom Arrays](https://arxiv.org/abs/2604.08669) | 方法参考 | GNN 与 auction decoder 联合规划，并报告规划推理和势场生成耗时，适合研究大阵列规划的计算瓶颈。 | 目前核对到一手摘要；约 5 ms 是规划推理、0.5 ms 是势场生成，均非物理组装总时长。万原子真实实验、硬件可比性与成功率尚不能据此确认。 | 已核对一手来源标题与摘要 |
| [Machine learning-enhanced optical tweezers for defect-free rearrangement](https://arxiv.org/abs/2401.04893) | 证据待补 | PPO 用于无缺陷重排路径，与 AI 原子重排主题相关；暂留作待核对的方法线索，尚不足以推荐为已验证方案。 | 仅核对标题与摘要；真实实验还是仿真、基线、成功率和耗时口径均待正文确认。主题相关不能代替效果或质量证据。 | 已核对一手来源标题与摘要 |
| [Rearrangement of Single Atoms by Solving Assignment Problems via Convolutional Neural Network](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1) | 探索性方法 | 已核对 §3–5 与表1–2：监督 CNN 学习 assignment 解，展示学习式重排的思路；保留用于了解方法及其失败边界，不列重点。 | 仅计算数据集，无真实原子实验；21×21 单位置准确率 97.24%，但整阵列无缺陷预测率仅 4.45%。速度对比使用不同硬件，不能据此断言通用加速或可靠组装。 | 已核对原文相关方法与结果（§3–5，表1–2） |
| [Logical quantum processor based on reconfigurable atom arrays](https://www.nature.com/articles/s41586-023-06927-3) | 背景参考 | 已核对相关实验、图3–5及后选择：真实中性原子逻辑电路最多 48 个逻辑量子比特，提供理解纠错与原子平台需求的系统背景。 | 采用相关匹配解码，非神经解码；后选择以丢弃样本换取结果改善。不能等同于持续纠错长计算或完整容错能力。 | 已核对原文相关实验与局限（纠错解码、图3–5及后选择） |
| [AtomFlow: An End-to-End FPGA-Based Control Architecture for Neutral Atom Quantum Computers](https://arxiv.org/abs/2607.11490) | 方法参考 | 用户原参考特别关注；成像与重排在同一 FPGA 的端到端设计直接关联自动实验系统延迟，保留重点关注。摘要给出 16×16 评估与延迟指标。 | 目前仅核对标题与摘要；25.3 ms 端到端、4 ms 首指令的测量边界、对照及真实原子条件尚待正文确认。硬件测试不能自动视为真实原子演示，重点关注不代表质量已获完整验证。 | 已核对一手来源标题与摘要 |
| [Comparison of Atom Detection Algorithms for Neutral Atom Quantum Computing](https://arxiv.org/abs/2409.16856) | 方法参考 | 已核对 §IV–VI 与表I：比较原子检测算法的精度和速度，明确 Gauss–Newton 与 ROI 的取舍，可用作读出/成像研究的非 AI 基线。 | 使用经验证成像模型生成的模拟图像，非真实原子检测实验。RL 指 Richardson–Lucy 反卷积；GPU/FPGA 加速为未来工作，不能算已实现部署。 | 已核对原文相关方法与结果（§IV–VI，表I） |
| [Efficient Image Reconstruction Architecture for Neutral Atom Quantum Computing](https://arxiv.org/abs/2603.03149) | 方法参考 | 针对中性原子图像重建的 FPGA 架构，可为低延迟读出链路提供工程参考；摘要注明图像与阵列规模，便于界定性能指标。 | 目前核对到一手摘要；115 μs 对应 256×256 图像、10×10 阵列的处理时间，非完整系统延迟。不同基线的加速比不宜混用；精度、资源与实物条件尚待正文确认。 | 已核对一手来源标题与摘要 |
| [Accelerating the Assembly of Defect-Free Atomic Arrays with Maximum Parallelisms](https://doi.org/10.1103/PhysRevApplied.19.054032) | 方法参考 | 已核对 §II–IV 与表1：Tetris、FPGA 流水线和多光镊并行结合，兼有 FPGA 在环及实际 AOD 移动光镊表征，适合参考控制架构。 | 输入为随机占据，未做真实原子捕获与成像；相机延迟另测后注入，移动速度为设定值。不能把规模与耗时扩展当作真实千原子组装演示。 | 已核对原文相关方法与结果（§II–IV，表1） |
| [Design of an FPGA-Based Neutral Atom Rearrangement Accelerator for Quantum Computing](https://arxiv.org/abs/2411.12401) | 方法参考 | FPGA 中性原子重排规划加速，覆盖 50×50 初始到 30×30 目标阵列，适合参考重排计算的硬件实现。 | 目前核对到一手摘要；约 1 μs 是规划计算，非物理移动或实验总时长。资源占用、成功率、时间测量边界与对比条件尚待正文确认。 | 已核对一手来源标题与摘要 |
| [Rapid parallel atomic array assembly method via reduced path-planning algorithm](https://opg.optica.org/oe/fulltext.cfm?uri=oe-33-24-50034) | 证据待补 | 参考页指向 Optics Express 的 reduced path-planning 方法，主题相关；暂留为待核对线索，不列重点。 | 正文入口受限，尚无充分一手证据确认组装规模、步数、实验条件与基线；已撤去未独立确认的数字。当前不能据此判断性能优劣。 | 仅参考页资料；正文入口受限，仍待核对原文 |
| [Reinforcement learning control of quantum error correction](https://www.nature.com/articles/s41586-026-10759-2) | 优先阅读 | 直接覆盖强化学习与纠错闭环：Willow 的 surface/color code 量子存储实验，用检测事件优化物理控制，常规校准后逻辑错误率再降约 20%。已有相关正文支持方法、对照及漂移实验的判断。 | 实验按 shot 重置短逻辑任务；不中断长计算的控制为 d3 仿真，大码距参数扩展也为仿真。漂移稳定性改善 2.4 倍，联合依赖逻辑错误率估计的 decoder steering 才达 3.5 倍；不能全归因于单独 RL。 | 已核对相关正文：RL 微调、漂移控制及实时性与扩展仿真；Nature DOI 10.1038/s41586-026-10759-2；arXiv 首投 2025-11-11 |

![新候选怎样得到合适的阅读优先级？ 发现候选，保存题名、作者摘要及主题来源 → 分为「自动初筛，从摘要提取相关原句，保留否定与条件」和「人工核对，回到一手材料辨别方法、基线和论断范围」两路 → 记录阅读取舍，区分优先阅读、方法参考、背景或待补材料。](figures/quality-screening.svg)

## 2026-11-05：补充三篇专题阅读

本批按用户选择补充高质量新论文，采用正文、附录与作者固定提交整理，而非仅凭摘要或刊物名称判断。三篇均为论文，未收录学位论文；作为学习材料进入研究知识索引，不改历史 24 篇表的分布，也不增加算法实现计数。完整入口见[新论文导读](../research/quantum-paper-lab/docs/NEW_PAPERS_2026.md)。

| 论文与精读 | 本批取舍 | 为什么值得读 | 原文与公开资源的限制 |
| --- | --- | --- | --- |
| [Transformer 测量反馈](../research/quantum-paper-lab/docs/TRANSFORMER_FEEDBACK.md) | 优先阅读：反馈控制方法 | 分开给出 PaQS 监督模仿与多体 IR-DT，直接补充现有测量历史与训练路线问题；正文有明确模型、任务及图表 | 实际读 arXiv:2411.19253v2；作者公开脚本的损失、默认配置和选模未完全对应正文，训练数据需索取，所读提交未见 LICENSE；不能当作 GHZ 停滞已有答案 |
| [SAQ 神经解码](../research/quantum-paper-lab/docs/NEURAL_DECODING_SAQ.md) | 方法参考：逻辑类别与约束 | 双流模型、逻辑类别监督和 CPND 使简并性与输出合法约束变得可比较；含多码族与消融 | 实际读 arXiv:2512.08914v2 的已列部分；训练预算描述不一致，公开代码软分数与 LER_S 输出存在未对齐点，依赖文件缺失；不能把 code-capacity 阈值当电路级结果，静态差异也不足以否定所有结论 |
| [atommovr](../research/quantum-paper-lab/docs/ATOMMOVR_REARRANGEMENT.md) | 优先阅读：重排仿真与比较工具 | 将传统方法放到统一运动、时间与损耗模型；主项目 MIT，含代码、教程、测试和图数据，可连接已有重排研究 | 实际读 arXiv:2508.02670v2 的已列部分；未重算作者数据；时间只统计成功样本，部分 Fig. 3 数据名未对应，无噪声双物种成功不能外推到有损阵列 |

阅读日期、范围、公开 URL、固定源码提交与具体限制见各精读页和 `catalog/knowledge.json.sources`。本轮没有训练或仿真；这些取舍描述学习价值，不是算法优劣总榜，也不自动启动下一批实现。

## 2026-11-05：补充 AI 自动实验论文

按用户选择补充三篇，覆盖流程编排、多阶段调参与主动采集。选择标准是任务和比较条件清楚、公开资源可追到具体模块、能补充已有研究；2021 年的方法基础与 2025–2026 年的新工作一起收录，不以年份或期刊代替内容判断。入口为[自动实验总览](../research/quantum-paper-lab/docs/AUTONOMOUS_EXPERIMENTS.md)。本批进入知识来源索引，不改历史筛选分布或实现计数。

| 论文与精读 | 本批取舍及理由 | 阅读与公开资源范围 | 需要保留的限制 |
| --- | --- | --- | --- |
| [Fully autonomous tuning of a spin qubit](../research/quantum-paper-lab/docs/AUTONOMOUS_SPIN_TUNING.md)，Nature Electronics 2026 | 优先阅读：长调参链中的候选、回溯与失败预算，补充单优化器研究 | 正式正文相关部分、补充 S4/S5、MIT 作者代码流水线与 mock、数据归档入口 | 同器件重复，没有严格同条件人工全流程对照；Rabi 不是门保真度；mock 不构成完整器件仿真，部分优化调用依赖外部服务 |
| [Automating quantum computing laboratory experiments with an agent-based AI framework](../research/quantum-paper-lab/docs/K_AGENTS_LAB_AUTOMATION.md)，Patterns 2025 | 优先阅读：k-agents 将实验接口、专家知识、结果判断连接成流程，有模块基准及设备演示 | 正式正文、补充 Notes 1–3、k_agents/LeeQ 的 Patterns 归档及相关基准脚本 | 97% 是翻译/AST 基准；不是全流程成功率。知识准备与器件成本另计；模型版本不完全固定，k_agents 归档未见许可文件，LeeQ 为 BSD-3-Clause |
| [Deep reinforcement learning for efficient measurement of quantum devices](../research/quantum-paper-lab/docs/ACTIVE_QUANTUM_MEASUREMENT.md)，npj Quantum Information 2021 | 方法基础：通过随机决策替换分离策略收益，连接主动测量与图像识别 | 正式正文与 Fig. 1–5，MIT 作者代码的训练和部分环境；未取得补充全文 | 先有粗调、测量图和 CNN；在线与离线分别报告。代码默认 9000 回合与正文 10000 不同，配套图、分类器和策略权重未齐 |

本轮只阅读和整理，没有调用模型 API、训练或运行作者程序。非硬件基准、作者数据离线分析和设备结果分别说明；未确认原文仿真目标的部分不以简化模型代替，也不把缺少设备列为本项目仿真未完成的理由。
