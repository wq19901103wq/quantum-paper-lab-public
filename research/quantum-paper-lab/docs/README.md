# 文档分类与阅读导航

先选一个问题。想知道相机怎样读出原子，或控制器怎样选择下一步，看五个实验方向。想知道量子计算怎样用于分类，从量子机器学习书目选论文。想知道光子怎样在原子节点之间传送信息，沿 Kimble 时间线读。

![三条阅读路线分别追踪测量记录怎样变成控制动作、经典样本怎样经过量子电路得到预测，以及原子态怎样借光子传到远端。](assets/research-reading-map.svg)

[AI × 量子计算书目](AI_QUANTUM_PAPERS.md) · [量子机器学习论文](AI_QUANTUM_PAPERS.md#量子机器学习) · [Kimble 时间线与物理机制](KIMBLE_VISUAL_GUIDE.md)

| 阅读目的 | 从这里进入 |
| --- | --- |
| 看懂一次实验中各算法的分工 | [五个方向的关系图与算法例子](RESEARCH_MAP.md) |
| 看全部深读怎样按问题连成脉络 | [九条深读脉络与三层架构图](DEEP_READING_THREADS.md) |
| 学习光镊装载、里德堡门和测量 | [中性原子学习路线](NEUTRAL_ATOM_LEARNING.md) → [门保真度与泄漏](QUANTUM_GATE_METRICS.md) → [噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md) |
| 分派论文复现任务与验收 | [复现标准与判例](REPRODUCTION_STANDARD.md) · [每篇交付模板](REPRODUCTION_STANDARD.md#每篇交付模板) |
| 判断论文做了什么、本地跑到了哪一步 | [逐篇实现登记](../PAPERS.md)列出各篇的实现范围。对照报告解释模型、基线和预算，运行文件给出指标。 |
| 自动实验、纠错和解码还缺哪些答案？ | [对照双器件实验、三种纠错噪声和训练解码权重的收益](CORE_TOPIC_COVERAGE.md) |
| 按概念或代码名检索 | [研究知识库](KNOWLEDGE_BASE.md) · [源码目录](CODE_INDEX.md) · [Agent 指南](AGENT_GUIDE.md) · [机器可读索引](../catalog/knowledge.json) |

| 想从一个具体问题读起？ | 看正文里的图 |
| --- | --- |
| 一个光子只触发一路探测器，怎样测出两个光子到达的时间差？ | [分光、两路点击与延迟直方图](kimble/antibunching-1977.md#2-方法与直觉) |
| 里德堡门的三个脉冲中，哪一步会被控制原子阻塞？ | [沿控制原子和目标原子两条时间线读图](NEUTRAL_ATOM_FOUNDATIONS.md#逐个输入追踪三个脉冲) |
| 解码器怎样把前一轮的测量信息带到下一轮？ | [AlphaQubit 的跨轮状态与最终读出](../directions/qec/ALPHAQUBIT_COMPARISON.md#重建细节与未明确的设置) |
| 起点和终点都可用，为什么搬运途中还可能碰到原子？ | [对照 Tetris 搬运路径上的两种占据情况](../directions/rearrangement/TETRIS_COMPARISON.md#连续搬运补充结果本地后处理) |

## 1. 基础学习：先理解物理过程

推荐顺序：**学习路线 → 光镊、冷却与重排 → 驱动与里德堡门 → 门指标 → 噪声与纠错 → 逻辑处理器实验 → AlphaQubit → 中性原子解码**。

| 文档 | 内容摘要 |
| --- | --- |
| [Kimble 实验室研究导读](KIMBLE_LAB.md) | 六条主线、代表性论文与原指标，连接单光子、网络存储、纳米光子、输运和精密测量；附完整书目与资源入口 |
| [Kimble 逐篇阅读索引](KIMBLE_READING_INDEX.md) | 按问题查找已通读和选读的论文，每篇标明所用版本、实际阅读范围和已有笔记 |
| [Kimble 研究路线与机制图解](KIMBLE_VISUAL_GUIDE.md) | 三张可缩放图：阅读时间线、五种网络接口、光学响应、自旋设计、原子输运与光子统计计算流程 |
| [中性原子学习路线与资料](NEUTRAL_ATOM_LEARNING.md) | 综述、代表性论文、官方教程、预备知识与练习；每项注明实际阅读范围 |
| [光镊、冷却与原子重排](NEUTRAL_ATOM_TWEEZERS.md) | 束缚势、运动基态、边带测温、随机装载与整阵列成功率 |
| [驱动与里德堡门](NEUTRAL_ATOM_FOUNDATIONS.md) | π 脉冲、包络面积、集体阻塞与 CZ 相位；公式与已有数值相互解释 |
| [噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md) | 相位噪声、泄漏、原子丢失与擦除；重复码算例、论文比较和本地解码模型 |
| [表面码怎样适应噪声](NOISE_ADAPTED_SURFACE_CODES.md) | 从同一晶格看纯相位翻转、X/Z 对称和局部缺陷三种噪声下，比特该加多少、加在哪里 |
| [逻辑处理器实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) | Bluvstein 实验的编码、相关解码、后选择与反馈；原文比较对象、Bell/XEB 算例及本地实现差异 |
| [不同纠错论文的逻辑错误率可以直接比吗？](QEC_ERROR_RATE_COMPARISON.md) | 同批 Sycamore 测量上的两种比较，以及中性原子和颜色码的计分差异 |
| [解码器换一颗芯片还能用吗？](QEC_CHIP_TRANSFER.md) | 比较固定权重、使用目标校准和在目标芯片微调时的逻辑错误率，区分跨芯片预测 AUC |
| [换一批数据，量子纠错模型还能解准吗？](QEC_ON_NEW_DATA.md) | 同一芯片留出测量、同一电路独立采样，以及测试时改变噪声率的三篇对照 |
| [AlphaQubit 神经解码精读](NEURAL_DECODING_ALPHAQUBIT.md) | AI 解码何时有帮助；超导真实数据与模拟扩展、强基线、训练预算、每轮错误率算例及公开代码限制 |
| [中性原子神经解码](NEUTRAL_ATOM_DECODING.md) | 原子丢失输入、逐 shot 丢失模型、神经集成与 MLE 混合；正式论文与作者归档的基线、版本差异和数据格式 |
| [测量反馈与 GHZ](MEASUREMENT_FEEDBACK_GHZ.md) | 测量反作用、策略时序、目标态相干、局部能量结构；有限步修正和探索研究能说明什么 |
| [新论文导读与仿真课题筛选](NEW_PAPERS_2026.md) | 三篇的阅读版本、作者资源与仿真条件；推荐 atommovr Fig. 4，分别说明预算、统计口径和剩余缺项，未启动实验 |
| [Transformer 测量反馈](TRANSFORMER_FEEDBACK.md) | PaQS 监督模仿与 IR-DT 多体能量优化；历史长度、数据成本及论文与公开脚本的差异 |
| [训练置信传播能少解错多少](NEURAL_BELIEF_PROPAGATION.md) | 图 2 的残余综合征、隐蔽逻辑错误与等价恢复，图 5 中两种高码率码的实际改善 |
| [SAQ 神经解码](NEURAL_DECODING_SAQ.md) | 逻辑类别、结构化注意力与 CPND 约束修正；code-capacity 阈值、训练预算及计分输出 |
| [atommovr 原子重排](ATOMMOVR_REARRANGEMENT.md) | 统一时间与损耗模型中的匹配、并行搬运和双物种避堵；整阵列成功与成功条件下的时间 |
| [AI 自动实验总览](AUTONOMOUS_EXPERIMENTS.md) | 分开流程编排、多阶段调参与主动采集，连接已有控制、优化和成像研究 |
| [自动实验仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md) | k-agents 评估暂缓、自旋拟合与归档计时已重算、DRL 原图回放暂缓；列清主指标、预算、资源与完成范围 |
| [换一台器件，自动调参还有效吗？](CROSS_DEVICE_DOT_TUNING.md) | 两台同设计器件怎样重新搜索双量子点，对照图 5、三人判图与作者代码 |
| [Moon 模拟器件流程运行对照](../directions/control/MOON_SIMULATION_COMPARISON.md) | 作者 AutoDot v1.0.1 Playground 5 次 × 500 迭代原样运行；分段结构与补表 1 一致，图 5 硬件耗时未复现 |
| [Auctopus 引擎离线流程与论文机制对照](../directions/control/AUCTOPUS_COMPARISON.md) | 作者 v1.0.0 离线 dry-run 两场景原样运行：批次拒绝/重设计、设计先于采集、漂移后修订均有决策日志证据；NV 实验与 L²+1 定律未发布不复现 |
| [自旋量子比特全自动调参](AUTONOMOUS_SPIN_TUNING.md) | 从零栅压到 Rabi 的候选搜索与回溯；成功和失败耗时、代理指标及作者代码范围 |
| [自旋 Rabi 拟合与论文对照](../directions/control/SPIN_TUNING_COMPARISON.md) | 作者数据的共振定位、指定振荡拟合及归档计时；保留失败、正式表映射与计时差异，未代替全论文仿真 |
| [k-agents 实验编排](K_AGENTS_LAB_AUTOMATION.md) | 专家知识、实验调用翻译、结果判断与状态机；AST 基准、设备演示和模型费用分别解释 |
| [k-agents 合成结果判断实验](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md) | 作者输入已生成，模型评估待做；原文 accuracy、分母差异、拟合异常与本地适配 |
| [DRL 主动测量](ACTIVE_QUANTUM_MEASUREMENT.md) | 稀疏采集、分类器和移动策略的分工；随机参照、在线时间与离线图回放 |

## 2. 指标与研究方法：先确定在比较什么

| 文档 | 内容摘要 |
| --- | --- |
| [跨专题研究方法选择](METHOD_SELECTION.md) | 按输出、可用信息、状态变化与成本比较匹配、黑箱搜索、监督学习、强化学习和解码；附案例与代码入口 |
| [论文复现经验与已知错误](REPRODUCTION_DIAGNOSIS.md) | [怎样上网找复现材料](REPRODUCTION_DIAGNOSIS.md#怎样上网找复现材料)，哪些结论复现了，哪些做法可沿用，已确认的错误怎样修正，以及修正后还差多少 |
| [量子干涉分类器的两张结果表](comparisons/quantum-interference-classifier/README.md) | Schuld 等人的两条原始量子线路、Iris 与同心圆的分类错误率，以及二阶特征映射的适用范围 |
| [门指标与比较方法](QUANTUM_GATE_METRICS.md) | 四基态得分、完整门保真度、泄漏与实验测量协议；原文主指标和补充指标分别报告 |
| [中性原子解码运行约定](../directions/qec/NEUTRAL_ATOM_DECODING_PROTOCOL.md) | 作者版本、测试数据、传统基线、LEPR 聚合、预算与模型选取规则；实际结果见对应报告 |
| [解码收益与成本运行约定](../directions/qec/NEUTRAL_ATOM_DECODING_COST_PROTOCOL.md) | 固定模型前缀、原 LEPR、CPU 计时区域与存储；区分批量摊销、单条调用和未测的 MLE 成本 |
| [中性原子实时解码条件](NEUTRAL_ATOM_REALTIME_DECODING.md) | 数据可用时刻、持续处理与反馈截止时间；公开实验的计时边界、已有成本算例及缺少条件 |
| [逐轮解码方案](NEUTRAL_ATOM_STREAMING_DECODING.md) | Snowflake、顺序与并行窗口、公开代码接口及教学算例；区分逐层输入与修正输出，说明中性原子丢失适配缺项 |
| [逐轮解码的中性原子适配](NEUTRAL_ATOM_STREAMING_ADAPTATION.md) | 实际读数到达、延迟丢失条件模型、生命周期与修正提交；三类适用条件和晚到标记示例，保留原指标与比较范围 |
| [晚到丢失标记模拟设置](../directions/qec/DELAYED_LOSS_PROTOCOL.md) | 固定重复码模型、丢失历史、输入到达与提交时刻；同批样本比较无标记、有标记及 oracle |
| [等待丢失信息的代价设置](../directions/qec/WAITING_COST_PROTOCOL.md) | 复用已有数据，固定有效存储通道与网格；区分提前释放、共同截止和未标定的物理时间 |
| [实际等待条件与损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) | 公开实验的擦除反馈、电子响应、衰变估计及等时空闲对照；保留计时起止、原指标和本地标定缺项 |
| [等待收益稳定性设置](../directions/qec/WAITING_STABILITY_PROTOCOL.md) | 新旧样本分开、预先固定种子与预算；区分平均收益、小批波动和等待后的任务收益 |
| [Snowflake 逐轮运行约定](../directions/qec/SNOWFLAKE_PROTOCOL.md) | 作者模型与 FM(UF) 基线、连续流分母、固定预算、底层输出及计时范围 |
| [研究体系](RESEARCH_MAP.md) | 五个方向在实验链条中的位置，公共算法与平台差异 |
| [五个公开知识库怎样构建](KNOWLEDGE_BASE_DESIGN.md) | 对比五家的资料类型、条目结构与查找方式，用中性原子纠错找原图与代码，用光子阻塞辨认论文版本 |
| [原子阵列拍得很暗，联网 GPT 会漏掉哪些论文？](GPT_LOW_CLUE_COMPARISON.md) | 看只给实验现象时，两组各找到哪些研究，三类准确率怎样解释 |
| [两篇蒸发冷却论文的实验轮数能直接比吗？](GPT_CROSS_PAPER_COMPARISON.md) | 看两组 GPT 能否找齐原文、还原训练开销、分清首次凝聚和收敛 |
| [遇到还没整理过的问题，知识库能帮联网 GPT 多答对多少？](GPT_NEW_QUESTIONS.md) | 两个新问题、八份回答，对照选论文、读原图是否准确和耗时 |
| [给 GPT 一份知识库，读量子纠错论文能多答出什么？](GPT_QEC_COMPARISON.md) | 同一模型答四题，对照直接问、给笔记、查原文和两者并用的表现，保留四组原答 |
| [研究知识库](KNOWLEDGE_BASE.md) | 已有工作总结、概念—论文—源码—结果的关系、资料收录内容和建设优先级 |

纠错指标另见[噪声与纠错笔记](NEUTRAL_ATOM_NOISE_QEC.md)：区分每次实验与每轮错误率、单逻辑位与整个逻辑块、后选择误差与保留比例。[逻辑实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md)进一步解释 Bell 保真度估计、下界与归一化 XEB，并区分实测结果和物理电路估算。[AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md)补充每轮 LER 的拟合、相对降幅与百分点的区别。

## 3. 论文与实现：按研究方向找结果

先读方向 README，再按 **PAPERS → 对照报告 → RESULTS → CODE_INDEX** 查具体工作。总入口为 [逐篇实现登记](../PAPERS.md)；各报告保留原论文方法、原文基线、本地参照和扩展的不同身份。

| 方向 | 主要问题 | 报告入口 |
| --- | --- | --- |
| [原子重排](../directions/rearrangement/README.md) | 分配、搬运、并行调度与目标阵列生成 | [MMH](../directions/rearrangement/MINIMAX_COMPARISON.md)、[Tetris](../directions/rearrangement/TETRIS_COMPARISON.md)、[PPO 方法](../directions/rearrangement/PPO_METHOD_COMPARISON.md)、[PPM](../directions/rearrangement/PPM_COMPARISON.md)、[CNN](../directions/rearrangement/CNN_COMPARISON.md)、[AI 全息](../directions/rearrangement/HOLOGRAM_AI_COMPARISON.md) |
| [成像与读出](../directions/imaging-readout/README.md) | 从图像估计原子占据、重建光场；与量子态读出分别说明 | [原子检测对照](../directions/imaging-readout/ATOM_DETECTION_COMPARISON.md)、[集成估计](../directions/imaging-readout/ENSEMBLE_COMPARISON.md)、[FPGA 投影](../directions/imaging-readout/FPGA_PROJECTION_COMPARISON.md)、[贝叶斯读出](../directions/imaging-readout/BAYESIAN_READOUT_COMPARISON.md) |
| [实验控制](../directions/control/README.md) | 参数优化、闭环控制与里德堡门脉冲 | [优化器对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)、[里德堡控制对照](../directions/control/RYDBERG_CONTROL_COMPARISON.md)、[鲁棒门](../directions/control/ROBUST_GATE_COMPARISON.md)、[SNAP qudit](../directions/control/QUDIT_SNAP_COMPARISON.md)、[冷原子 MOT](../directions/control/COLD_ATOM_COMPARISON.md)、[测量反馈](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md) |
| [纠错与解码](../directions/qec/README.md) | 从测量记录推断逻辑错误，区分通用码模型与特定装置 | [中性原子作者解码重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)、[解码收益与成本](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)、[Snowflake 逐轮对照](../directions/qec/SNOWFLAKE_COMPARISON.md)、[晚到丢失标记模拟](../directions/qec/DELAYED_LOSS_COMPARISON.md)、[等待代价模拟](../directions/qec/WAITING_COST_COMPARISON.md)、[等待收益稳定性](../directions/qec/WAITING_STABILITY_COMPARISON.md)、[AlphaQubit](../directions/qec/ALPHAQUBIT_COMPARISON.md)、[GraphQEC 对照](../directions/qec/GRAPHQEC_COMPARISON.md)、[通用神经解码对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md)、[RL 漂移对照](../directions/qec/QEC_RL_STEERING_COMPARISON.md)、[RL-QEC 方法阅读](../directions/qec/RL_QEC_LAB_REVIEW.md) |
| [编译](../directions/compilation/README.md) | 门序列优化、pass 选择与平台调度 | [自适应编译对照](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)、[RLIonS 对照](../directions/compilation/RLIONS_COMPARISON.md) |

各方向 README 列出该方向全部对照报告；本表只放主要入口。里德堡控制报告篇幅较长，优先读开头的“论文指标主对照”“论文有哪些基线”和“最近一次扩展研究”，再查具体实验。训练前的设定另存于[降低泄漏](../directions/control/RYDBERG_LEAKAGE_PROTOCOL.md)、[稳定性](../directions/control/RYDBERG_LEAKAGE_STABILITY_PROTOCOL.md)、[门效果保护](../directions/control/RYDBERG_FIDELITY_GUARD_PROTOCOL.md)三份协议中；实际结论以完整结果报告为准。

## 4. 问题记录与经验：保留失败和未完成部分

| 文档 | 内容摘要 |
| --- | --- |
| [从查论文到做复现，我们怎么少走弯路？](RESEARCH_PRACTICE.md) | 按查找、读图、对指标或改仿真时碰到的问题，找下一次可以直接采用的做法 |
| [论文实现问题与缺少条件](IMPLEMENTATION_ISSUES.md) | 按论文记录失败结果、方法差异、未取得的数据与配置、设备和环境限制 |
| [知识库中的工作总结](KNOWLEDGE_BASE.md#已有工作的总结与经验) | 从制备、控制、训练和解码中提炼可以复用的认识，并链接回原报告 |
| [复现中做得不够好的地方](REPRODUCTION_DIAGNOSIS.md#看过公开代码后本项目做得不够好的地方) | 版本混用、数值检查偏晚、日志不足及结论边界；保留已纠正与仍未知的区别 |

目前最关键的经验是：高基态分数不保证完整门正确；局部训练改进不代替原论文预算与基线；单个种子或单项指标的改善不保证联合效果稳定。具体数字和失败组继续保留在原报告，不另建一套结果表。

## 5. 代码、运行与维护

本地看板的「研究知识库」支持全文搜索，也能查看源码和运行文件。[看板使用与维护](../../../dashboard/README.md#研究知识库)

| 文档 | 内容摘要 |
| --- | --- |
| [研究仓库说明](../README.md) | 当前覆盖范围、取得仓库、运行入口和子仓库关系 |
| [代码结构与公共接口](ARCHITECTURE.md) | 公共模块怎样复用，论文特有条件放在哪里 |
| [代码目录](CODE_INDEX.md) | 模块、函数、参数及各方向源码入口 |
| [实验使用说明](EXPERIMENTS.md) | 运行方式、输出文件及指标解释 |
| [开发约定](DEVELOPMENT.md) | 接入论文、维护目录和生成文档的方法 |
| [Agent 阅读与数据指南](AGENT_GUIDE.md) | 检索顺序、稳定 ID、路径规则、指标分母、缺项含义和新增内容范式；配套 [knowledge.json](../catalog/knowledge.json) |

论文、源码和运行状态以 `catalog/*.json` 为准；`PAPERS.md` 和 `CODE_INDEX.md` 由现有数据与源码生成。新结果更新对应报告与目录即可，无需在每个导航页重复维护数值。

## 6. 文献来源与项目服务

本专题资料保存在研究仓库；其余来源与服务文档位于外层论文项目，适合查资料从哪里来、怎样筛选，以及看板和订阅怎样运行。

| 文档 | 内容摘要 |
| --- | --- |
| [Kimble 完整来源书目](KIMBLE_BIBLIOGRAPHY.md) | 官方作者目录与旧站合并的出版记录；含 DOI、发表信息、PDF 和 BibTeX |
| [Kimble 作者代码与资料](KIMBLE_RESOURCES.md) | 固定 Julia 提交、输入与环境限制，公开电影、补充文件及讲座 |
| [Kimble 目录快照](../references/kimble/README.md) | 原始目录、合并方法、文件元数据与尚未取得的资料 |
| [参考资料入口](../../../references/README.md) | 原始论文收藏与主题入口 |
| [原文阅读与筛选记录](../../../references/original-verification.md) | 已取得的原文、阅读范围与逐篇判断 |
| [质量筛选说明](../../../references/quality-screening.md) | 收录标准、候选状态与筛选限制 |
| [论文资源与演示](../../../references/paper-resources.md) | 论文对应的资源、代码和演示入口 |
| [获取渠道研究](../../../references/acquisition-research.md) | 数据来源、获取方法及限制 |
| [论文订阅与看板说明](../../../README.md) | 数据获取、定时任务、看板和推送配置 |

这些外层链接在完整项目工作区中可用；单独克隆研究子仓库时，学习笔记中的公开原文链接仍可直接使用。
