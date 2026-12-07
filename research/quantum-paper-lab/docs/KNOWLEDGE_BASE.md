# 量子计算研究知识库

现有 Dashboard 的「研究知识库」（完整看板链接末尾加 `#knowledge`）提供主题路线、全文搜索、文档与源码阅读、原始结果入口。文件位置保持不变；看板使用与维护（公开版未附）说明导出方式，数字仍从下列原目录与运行文件读取。

[文档导航](README.md) · [Agent 指南](AGENT_GUIDE.md) · [机器可读索引](../catalog/knowledge.json) · [研究体系](RESEARCH_MAP.md) · [逐篇清单](../PAPERS.md)

从学习问题出发，连接概念、原文、可复用代码和已有结果。当前沿用仓库文档、`catalog/` 与五个方向的报告，不另建一套论文状态。

第一次读可以先看[知识库的三条研究路线](README.md)、[五个算法方向的关系图](RESEARCH_MAP.md)或 [Kimble 物理机制图](KIMBLE_VISUAL_GUIDE.md)。

![从一个研究问题怎样走到方法和结果？ 先选物理问题，例如判断原子占据或从稳定子测量推断错误 → 分为「读机制和论文，沿专题笔记找到模型、原方法和基线」和「找实现和数据，沿主题 ID 找方向源码与对应实验」两路 → 回到具体比较，在同一模型、输入和指标下解读结果。](assets/guide-knowledge-base.svg)

想了解这个库怎样收论文、连代码、让 AI 找到可引用的位置，可读[五个公开知识库的构建方法与取舍](KNOWLEDGE_BASE_DESIGN.md)。

## 从这里开始

| 想了解什么 | 入口 | 内容 |
| --- | --- | --- |
| AI 与量子计算有哪些论文，某种方法用在哪里 | [逐篇书目](AI_QUANTUM_PAPERS.md)、[实现登记](../PAPERS.md) | 按任务、方法、英文题名、DOI 或 arXiv 编号定位原文，再查已有笔记、代码与运行 |
| Kimble 实验室做出了哪些结果，相关代码和资料在哪里 | [专题导读](KIMBLE_LAB.md)、[逐篇阅读](KIMBLE_READING_INDEX.md)、[机制图解](KIMBLE_VISUAL_GUIDE.md)、[完整书目](KIMBLE_BIBLIOGRAPHY.md)、[作者资源](KIMBLE_RESOURCES.md) | 逐篇笔记连接单光子与腔 QED、量子网络、连续变量、纳米光子和原子输运；保留出版记录、补充、代码、公开电影与教学资料 |
| 当前问题适合用匹配、搜索、学习还是解码 | [跨专题方法选择](METHOD_SELECTION.md) | 按输出、可用信息、时序与成本选择；七类任务对照、六个案例及可复用代码 |
| 新论文能给已有研究补充什么 | [本批新论文导读](NEW_PAPERS_2026.md) | Transformer 反馈的历史与训练路线、SAQ 的逻辑类别与约束、atommovr 的损耗下重排选择；正文和源码分别说明 |
| AI 怎样决定做哪个实验、调哪些参数、测哪里 | [自动实验总览](AUTONOMOUS_EXPERIMENTS.md) | k-agents 流程编排、自旋多阶段调参、DRL 主动测量；任务指标、专家知识与公开代码范围 |
| 这三篇自动实验论文先复现哪部分 | [仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md) | 合成判断评估暂缓，自旋拟合与归档计时已重算，缺配套模型的原图回放暂缓；明确预算和完成范围 |
| GHZ 为什么停在初态，保真度差距说明什么 | [测量反馈与 GHZ](MEASUREMENT_FEEDBACK_GHZ.md) | 观测与反馈时序、保真度分解、有限步测量、探索研究及仍未知的作者设置 |
| 论文与源码之间哪些细节会影响复现 | [复现差距诊断](REPRODUCTION_DIAGNOSIS.md) | 版本、数值近似、信息约束、统计与选模；本项目做得不够好的地方及已有纠正 |
| 中性原子从哪里学起 | [学习路线与资料](NEUTRAL_ATOM_LEARNING.md) | 光镊、冷却、重排、里德堡门、噪声及逻辑架构；综述、实验、教程和工具 |
| 怎样困住原子、冷到基态并填好阵列 | [光镊冷却与重排笔记](NEUTRAL_ATOM_TWEEZERS.md) | 高斯阱、边带冷却与测温、随机装载、平均填充和整阵列成功；配套算例与原文比较条件 |
| 怎样从公式理解驱动、阻塞和完整门 | [基础精读笔记](NEUTRAL_ATOM_FOUNDATIONS.md) | π 脉冲、Blackman 面积、√2 集体振荡、CZ 相位表；配合已有 Pulser 结果和代数算例 |
| 噪声怎样影响逻辑信息，纠错利用什么 | [噪声与纠错笔记](NEUTRAL_ATOM_NOISE_QEC.md) | 相位噪声、泄漏/丢失/擦除、重复码、后选择指标；论文模型与本地 Stim 基线的区别 |
| 逻辑实验怎样证明改善，和谁比较 | [逻辑处理器实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) | Bluvstein 正式版 Fig. 2–5：联合解码、筛选和反馈；Bell/XEB 的含义、保留率与物理上界 |
| AI 解码在什么条件下有帮助 | [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md) | 超导存储实验与 Pauli+ 模拟分别比较；强基线、软信息、训练成本、每轮 LER 和中性原子迁移条件 |
| 中性原子已有怎样的神经解码结果 | [适用条件研究](NEUTRAL_ATOM_DECODING.md)、[作者解码重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md) | 四轮存储的丢失感知 MLE、神经集成与混合；正式版、作者归档与本地重算逐项比较 |
| 减少解码模型能节省什么、损失什么 | [解码收益与成本](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md) | 固定前缀的 LEPR、两遍 CPU 时间、模型与文件存储；完整 MLE/Hybrid 在线成本尚未测到 |
| 当前解码能否用于实时处理与反馈 | [实时解码条件](NEUTRAL_ATOM_REALTIME_DECODING.md) | 末端测量依赖、持续容量、反馈截止时间与算例；公开流式和硬件反馈实验分别说明 |
| 怎样边接收测量边解码 | [逐轮解码方案](NEUTRAL_ATOM_STREAMING_DECODING.md)、[Snowflake 实际运行](../directions/qec/SNOWFLAKE_COMPARISON.md) | 持续状态、滑窗边界、并行连接与底层输出；已有小网格效果和成本，中性原子延迟丢失仍需适配 |
| 逐轮解码接入中性原子还缺什么 | [中性原子适配条件](NEUTRAL_ATOM_STREAMING_ADAPTATION.md) | 区分离线回放与真实逐轮测量；按可用信息处理延迟丢失，明确暂定 frame、最终输出和已执行反馈的边界 |
| 丢失标记晚到会损失什么 | [有限长度模拟](../directions/qec/DELAYED_LOSS_COMPARISON.md) | 同批输入比较等待、固定提交和事后修订；模型期望小收益，旧 60,000 shots 差值区间跨零 |
| 等待丢失信息是否值得 | [等待代价与实验时序](../directions/qec/WAITING_COST_COMPARISON.md) | 单独额外存储与共同截止分别比较；保留原错误率，补充下游失败和有效通道的适用范围 |
| 真实实验要等多久，等待损耗怎样测 | [实际等待条件与损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) | 擦除检测后反馈、电子响应分布、衰变估计和等时空闲对照；区分曝光时长、运行预留与完整动作时间 |
| 等待的小收益是否稳定 | [固定模型的稳定性结果](../directions/qec/WAITING_STABILITY_COMPARISON.md) | 新样本支持平均小收益，但小批可退步；额外存储可能抵消收益，解析重复概率不代表硬件表现 |
| Agent 怎样找到并读懂资料与数据 | [阅读与数据指南](AGENT_GUIDE.md) | 按主题别名找文档，再沿原目录 ID 找实现与运行；数据卡说明字段、分母、版本与缺项 |
| 门保真度、泄漏和基线怎样比较 | [门指标与比较方法](QUANTUM_GATE_METRICS.md) | 定义、公式、实验测量案例，以及本次复现的经验；另含两篇指标基础论文 |
| 五个方向怎样连接 | [研究体系](RESEARCH_MAP.md) | 从成像和重排到控制、编译与纠错，公共算法及平台差异 |
| 某篇论文的方法和代码在哪里 | [逐篇清单](../PAPERS.md) → 方向文档 | 原文、源码、已运行范围及缺少条件 |
| 当前实现有哪些问题 | [实现问题记录](IMPLEMENTATION_ISSUES.md) | 失败结果、方法差异、未取得的材料和运行条件 |
| 里德堡控制目前与论文差在哪里 | [原文与本地对照](../directions/control/RYDBERG_CONTROL_COMPARISON.md) | 原指标、原文 IU/TU 与分段基线、本地短训练和扩展结果 |

本次整理日期为 2026-11-19。学习材料注明正式发表版或预印本版本、用途与实际阅读范围；官方文档注明访问日期或所读版本。基础资料先作为导航，不自动加入算法实现计数。完整论文复现状态仍以现有目录为准。

收录范围包括 AI 与量子计算的交叉研究、中性原子平台方法，以及本次扩展的 Kimble 量子光学与量子网络成果。学位论文不收录；会议稿、期刊论文、综述与代码资料分别说明类型和阅读范围，背景阅读不自动加入算法实现清单。能运行某段代码不会自动改变论文的质量判断。

## 已有工作的总结与经验

想知道实践中怎样发现检索漏项、误读的分母或失真的仿真条件，可以从具体案例入手。[研究实践笔记](RESEARCH_PRACTICE.md)

现有内容已从资料收集延伸到基础讲解、可运行参考实现和失败分析。查原论文时先看原指标与原文基线，再看本地是否满足相同模型、预算和结果选取规则；本地扩展有独立用途，仍须保留它与原任务的差别。

| 主题 | 已经学到什么 | 回到哪里看细节 |
| --- | --- | --- |
| Kimble 量子光学 | 单光子非经典性、光物质接口、远程存储与纳米光子结构构成一条研究路线；理论功能、实测结果、公开电影和可重算数组各有范围 | [六条研究主线及代表作](KIMBLE_LAB.md)、[代码和资料](KIMBLE_RESOURCES.md) |
| 方法选择 | 先确定输出与信息，再看是否需要反馈和训练；相同算法名不代表相同任务，速度优势须连同可行性、质量和前置成本判断 | [跨专题对照与案例](METHOD_SELECTION.md) |
| 自动实验 | 流程编排、参数搜索与测量选择分层比较；局部分类和代理得分不等于最终成功，失败分支和前置知识影响整体成本 | [三篇论文总览](AUTONOMOUS_EXPERIMENTS.md)、[方法选择](METHOD_SELECTION.md#自动实验的三层选择)及[仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md) |
| 测量反馈与 GHZ | 50% 可以只是初态；修正有限步偏移、完整重训和一种早期探索干预均未解除停滞，唯一根因仍未确定 | [概念与机制](MEASUREMENT_FEEDBACK_GHZ.md)、[完整对照](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md) |
| 复现方法 | 公式正确仍可能有离散误差；框架复用不等于作者实现，奖励与测试指标、轨迹波动与训练波动需要分别解释 | [诊断方法与项目不足](REPRODUCTION_DIAGNOSIS.md) |
| 原子制备 | 困住、冷却、装载和重排是不同步骤；平均填充高不保证整阵列成功 | [光镊笔记](NEUTRAL_ATOM_TWEEZERS.md)、[MMH](../directions/rearrangement/MINIMAX_COMPARISON.md)、[Tetris](../directions/rearrangement/TETRIS_COMPARISON.md) |
| 门操作与目标 | 四基态输出正确仍可能有错误的相对相位；完整门指标补充了信息，但不能替换论文主指标来比较 | [门指标](QUANTUM_GATE_METRICS.md)、[里德堡原文对照](../directions/control/RYDBERG_CONTROL_COMPARISON.md) |
| 控制训练 | 短训练偏向零驱动；好脉冲与小探索曾改善门效果，但引入额外泄漏。后续泄漏惩罚、稳定性与保护研究表明各项目标未稳定同时改善 | [里德堡完整报告](../directions/control/RYDBERG_CONTROL_COMPARISON.md)、[实现问题](IMPLEMENTATION_ISSUES.md) |
| 算法比较 | 好的带噪观测不等于好的推荐参数；训练策略需与同输入的固定方法或搜索比较，不能只看训练回报 | [优化器报告](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)、[编译报告](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md) |
| 噪声与纠错 | 物理错误与解码器掌握的信息需分别描述；已知位置的擦除不同于未知错误，后选择改善需连同保留比例解释 | [噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md)、[本地纠错方向](../directions/qec/README.md) |
| 逻辑实验 | 门会使错误跨码块传播；联合解码能利用这些信息。态保真度、XEB、筛选接受率与物理电路估算各自回答不同问题 | [逻辑处理器精读及算例](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) |
| 神经解码 | 与目标装置相符的数据微调能带来收益；传统方法也能用软信息。准确率改善须对照强基线、训练和集成成本，长轮数泛化不等于实时或跨平台可用 | [AlphaQubit 原文结果与代码差异](NEURAL_DECODING_ALPHAQUBIT.md) |
| 中性原子解码 | 丢失标记与可能的丢失时刻都影响模型；本地重算作者归档后，d=5 混合解码改善错误率，d=3 则略逊于纯神经集成。归档早于正式版，权重推理与训练重建分别说明 | [原文与作者代码](NEUTRAL_ATOM_DECODING.md)、[重算结果及限制](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md) |
| 解码集成规模 | 较少模型节省存储，本次单条 CPU 调用也更快，但 d=5 的错误率会退步；预处理和系统波动使总耗时不随模型数等比例变化。缓存融合成本不代表完整混合解码成本 | [固定前缀的收益与成本](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md) |
| 实时解码 | 先确认输入何时到齐；完整 shot 耗时不能当作每轮流式耗时。持续处理不积压与及时执行反馈是不同条件，Pauli frame 也有电路给定的等待边界 | [公开实验、作者输入与预算算例](NEUTRAL_ATOM_REALTIME_DECODING.md) |
| 逐轮解码 | 能逐层输入不保证逐层返回修正；作者 Snowflake 已在本机产生逐轮图边输出，小网格翻转频率较低但 Python 仿真更慢。窗口须处理跨界影响与末端，延迟丢失仍需另行建模 | [方法与滑窗例子](NEUTRAL_ATOM_STREAMING_DECODING.md)、[输出与成本](../directions/qec/SNOWFLAKE_COMPARISON.md) |
| 中性原子流式适配 | 延迟发现丢失会改变历史检查和噪声模型；缓冲长于报告延迟本身不足以保证正确提交。可修订经典结果不等于可撤销已执行反馈，原子补充还需生命周期信息 | [适配条件与时间线](NEUTRAL_ATOM_STREAMING_ADAPTATION.md) |
| 晚到标记模拟 | 保留完整历史并等到标记时，答案与离线一致；提前提交不能被事后修订覆盖。有限模型的时序等价不代表实际装置已适配，旧 60,000 shots 也未证明稳定收益 | [模拟结果与实际轨迹](../directions/qec/DELAYED_LOSS_COMPARISON.md) |
| 等待与存储 | 经典答案晚到本身不增加旧电路错误；若下游状态需存储，应分别计算额外停顿与共同截止。物理成像损耗不能直接代入逻辑通道 | [等待代价报告](../directions/qec/WAITING_COST_COMPARISON.md) |
| 实际等待条件 | 曝光结束不等于反馈就绪，运行预留不等于实测尾部延迟；等时空闲能帮助区分操作本身与时间带来的损耗。不同装置的物理指标不能拼成逻辑等待预算 | [实验时序与等待损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) |
| 平均收益与稳定性 | 同模型最优 Bayes 可忽略额外信息，平均风险不应更差；有限样本仍可退步，付出额外存储后也不保证净收益。更多样本缩小统计波动，没有提升算法 | [新旧样本、解析分布和等待对照](../directions/qec/WAITING_STABILITY_COMPARISON.md) |
| 复现与结论 | 本地尚未完成全部原条件对照；短预算失败不能推翻作者长训练结果，通用工具跑通也不代表论文方法完成 | [逐篇清单](../PAPERS.md)、[问题与缺少条件](IMPLEMENTATION_ISSUES.md) |

文档现按六类组织：基础学习、指标与研究方法、论文与实现、问题与经验、代码运行与维护、文献来源与项目服务。完整分类和各文档摘要见[文档入口](README.md)；具体结果只在原报告持续更新。

## 应收录哪些内容

| 内容 | 需要回答的问题 | 适合保留的信息 |
| --- | --- | --- |
| 论文与版本 | 读的是哪一篇、哪一版？ | DOI、arXiv 版本、作者、正式发表时间与预印本时间、正文及补充材料链接；材料范围是摘要、摘录还是全文 |
| 方法解读 | 输入什么、做什么、为什么这样做？ | 研究问题、输入输出、物理假设、状态与动作、目标或奖励、算法步骤、关键公式直觉；对应章节、图表 |
| 概念与术语 | 不同论文中的同一个词是否同义？ | 中英文别名、定义、单位、适用条件；例如 pass、路由、调度、相邻搬运和并行批次 |
| 源码与依赖 | 哪部分可以直接复用？ | 作者工程、第三方工具与本地参考实现的关系，固定版本、许可、环境、入口、已运行范围 |
| 数据与模型 | 怎样取得输入、能否重新运行？ | 作者数据或自建生成器、训练/验证/测试划分、种子、权重、配置、使用条件与缺少部分 |
| 结果与比较 | 在什么条件下得到了什么结果？ | 指标定义、规模、预算、重复次数、统计、计时范围、逐输入结果、训练成本；同时保留退步、失败和无改善结果 |
| 研究联系与待补项 | 这项工作能接到哪里，下一步缺什么？ | 相同任务的前后工作、方法迁移关系、可共用模块、缺少的公开材料或运行条件，以及补齐后能回答的问题 |

长篇正文和原始实验文件保留在各自位置，知识库主要提供摘要、定位和链接。论文中的数字与本地运行数字分开写，附近注明条件；不同装置、噪声、规模或预算的结果不直接排成总榜。

## 怎样关联已有论文与实现

沿用现有稳定 ID，让论文、项目和运行记录各维护一份事实：

| 现有位置 | 负责内容 | 关联方式 |
| --- | --- | --- |
| `catalog/knowledge.json` | 文档分类、主题别名、阅读顺序和数据语义 | 通过稳定 ID 引用下面四份目录；新背景来源单列，不复制实现状态或运行数值 |
| `catalog/papers.json` | 论文版本、实现范围、缺少条件 | 论文 `id` 连接来源；`code[].project_id` 连接源码项目；`experiments[]` 连接已有运行 |
| `catalog/projects.json` | 作者工程、工具及许可 | 项目 `id` 供多篇论文引用；同一库不为不同论文复制条目 |
| `catalog/experiments.json` | 可运行入口与上游版本 | 实验 `id` 对应脚本、环境、固定提交 |
| `catalog/runs.json` | 当前列入目录的运行结果 | `id` 对应实验；`metrics_path`、`run_path` 指向结果与运行设置，历史目录继续保留 |
| `directions/*/scripts/` 与 `results/` | 本地适配和实际产物 | 方法说明链接到具体模块、输入、模型和指标文件 |
| `directions/*/*COMPARISON.md` | 原文与本地的条件差异和结果解释 | 从逐篇条目与方向 README 进入，并链接回论文和源码 |
| 看板导出数据 | 阅读、检索与双向导航 | 由现有导出脚本生成论文—源码—运行关系，避免手写第二套实现状态 |

概念词条给出别名并链接相关论文。中性原子的资料入口保留在学习路线中；三篇基础笔记分别解释光镊到阵列制备、驱动到完整门、噪声到纠错，门指标单独成页；逻辑处理器精读将这些概念接到实际实验。其他概念继续留在研究体系和方向说明中，按实际需要拆分。论文之间的关系要写明理由，例如“使用同一种任务”“复用这个库”“可借鉴图表示”，不要仅因都用了 PPO 就标为同类实现。

现有内容通过这些关系连接：

- **AI 自动实验**：[总览](AUTONOMOUS_EXPERIMENTS.md)将 [k-agents](K_AGENTS_LAB_AUTOMATION.md)、[自旋全自动调参](AUTONOMOUS_SPIN_TUNING.md)与 [DRL 主动测量](ACTIVE_QUANTUM_MEASUREMENT.md)接到优化、控制、成像和复现方法。[课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md)按原任务、材料、预算及完成范围给出三个选择。主题 `autonomous-experiments` 可查原文、补充、数据入口与固定源码；区分模块基准、设备演示和可对齐的离线任务。后续已生成 k-agents 作者输入，模型评估暂缓；[自旋 Rabi 与计时报告](../directions/control/SPIN_TUNING_COMPARISON.md)已完成本批离线重算，区分缓存与正式表、有限拟合与失败、作者频率轴与实际采样间隔；未增加全论文复现计数。

- **跨专题方法选择**：[方法对照](METHOD_SELECTION.md)按固定参数、分配、序列决策、测量推断、离线解码与逐轮输出连接五个方向；主题 `method-selection` 提供原报告、代码与运行入口，不另维护成绩排名。
- **本批新论文**：[导读](NEW_PAPERS_2026.md)把 [Transformer 反馈](TRANSFORMER_FEEDBACK.md)接到 GHZ 的信息与训练问题，把 [SAQ](NEURAL_DECODING_SAQ.md)接到逻辑等价类和神经解码，把 [atommovr](ATOMMOVR_REARRANGEMENT.md)接到匹配、调度与损耗。六项正文/源码来源保留固定版本与阅读范围；公开实现中尚未对齐的目标、预算、输出和文件引用直接记在精读页。本轮没有新增仿真成绩。
- **测量反馈与 GHZ**：[专题](MEASUREMENT_FEEDBACK_GHZ.md)从测量反作用连接控制器输入、目标相干和局部能量结构，再沿[原报告](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md)进入模拟修正与探索研究。主题 `measurement-feedback` 连接 CPL 正文、同版补充、PureJaxRL 固定提交及已有运行；`local-ghz-early-exploration` 数据卡解释训练权重与测试规则的两层结构、主测试与补充测试、字段单位与日志缺项。
- **复现差距诊断**：[方法页](REPRODUCTION_DIAGNOSIS.md)把版本、模型、数值方法、输入信息、训练目标和统计选取连接到具体案例。主题 `reproduction-methods` 横跨控制、优化与解码，关系说明共用的判断方法，不把不同任务的指标合并排名。
- **里德堡门**：[学习路线](NEUTRAL_ATOM_LEARNING.md)提供资料与工具入口，[基础笔记](NEUTRAL_ATOM_FOUNDATIONS.md)解释公式、相位约定与已有模拟，[指标文档](QUANTUM_GATE_METRICS.md)连接四基态、完整门、泄漏与实验测量，[控制报告](../directions/control/RYDBERG_CONTROL_COMPARISON.md)保留原论文基线和本地结果。Pulser 入门例子、四能级模型和实际相位补偿各有用途，不互相替代完成状态。
- **自适应编译**：[论文与方法说明](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)连接作者的 pass、奖励和搜索，以及本地 [图环境与 GINE 适配](../directions/compilation/scripts/adaptive_compilation.py)。SB3/PyG 是借用的工具；本地训练设置与作者未公开的训练代码分别描述。它与 RLIonS 都涉及编译决策，但一个优化门序列，一个安排离子运输，指标各自保留。
- **冷原子优化器**：[带噪对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)连接 [公共算法适配](../directions/control/scripts/optimization.py)、合成目标和逐调用轨迹。知识点“最佳观测与推荐点质量”同时链接定义与高噪声结果，避免只看观测最大值。
- **原子重排**：[光镊笔记](NEUTRAL_ATOM_TWEEZERS.md)从束缚、运动冷却和随机装载解释制备条件，[MMH 对照](../directions/rearrangement/MINIMAX_COMPARISON.md)和 [Tetris 对照](../directions/rearrangement/TETRIS_COMPARISON.md)连接已有匹配、几何评分与运行文件。可以共用坐标和距离计算，但分配目标、调度规则、损耗模型与清除多余原子的假设分别记录；预计存活数与整阵列成功概率分别解释。
- **噪声与纠错**：[学习笔记](NEUTRAL_ATOM_NOISE_QEC.md)连接门相位、泄漏、丢失探测、擦除与 syndrome，[逻辑实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md)接着解释跨码块错误传播、联合解码与后选择，再对应 [Stim 基线](../directions/qec/scripts/run_mwpm.py)和[逻辑错误统计](../directions/qec/scripts/decoder_metrics.py)。Wu 的擦除转换数值模型、Bluvstein 的原子逻辑实验与本地通用电路噪声分别说明；既有通用基线没有丢失探测和补原子过程；后续[晚到标记模拟](../directions/qec/DELAYED_LOSS_COMPARISON.md)加入了理想 herald，但仍没有真实探测、补原子或该实验的跨块 Bell 电路，不能仅因都使用表面码就合并性能数字。
- **AI 解码**：[AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md)连接概率输入、时空相关性、模拟预训练与真实数据微调；与[本地神经解码对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md)并列阅读时保留论文、噪声和预算差异。原文强基线与本地通用 MWPM 各自标明；旧草稿、新重建网络的运行范围和具体指标回到[AlphaQubit 报告](../directions/qec/ALPHAQUBIT_COMPARISON.md)，差异集中记在[问题文档](IMPLEMENTATION_ISSUES.md)。
- **中性原子解码**：[适用条件研究](NEUTRAL_ATOM_DECODING.md)连接丢失探测、四轮表面码、模拟预训练和传统 MLE；[作者解码重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)分别报告正式版、早期归档与本地结果。[知识索引](../catalog/knowledge.json)的 `author-surface-code` 数据卡说明原始 0/1/丢失编码、测量时隙和缓存 MLE，`local-author-surface-code` 按运行 ID `qec-neutral-atom-decoding` 连接逐记录输出，解释数组轴、阈值与聚合规则。旧通用 Stim 结果仍由 `qec-neural-decoders` 单独定位，不能与硬件数据直接排名。

  该主题的[收益与成本研究](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)复用上述逐模型输出，通过运行 `qec-neutral-atom-decoding-cost` 和数据卡 `local-author-surface-code-cost` 连接集成规模、效果与 CPU 计时。数据卡说明原始采样块、每块调用数、存储与 RSS 的区别；实际数值保留在运行文件，不另建第二套结果。

  [实时条件](NEUTRAL_ATOM_REALTIME_DECODING.md)说明输入时序与反馈要求，[逐轮方案](NEUTRAL_ATOM_STREAMING_DECODING.md)接着比较 Snowflake、窗口与融合接口。[Snowflake 实际运行](../directions/qec/SNOWFLAKE_COMPARISON.md)沿 `sources/localuf-streaming` → `projects/localuf` → `runs/qec-snowflake-stream` 关联，数据卡 `local-snowflake-stream` 解释连续流分母、图边位序和计时范围。新增的是独立运行，中性原子论文状态与完整复现数不变。

  [中性原子适配条件](NEUTRAL_ATOM_STREAMING_ADAPTATION.md)再连接 `sources/loss-detection-algorithms` 的条件模型、`sources/clifft-delayed-loss` 的教学时间线与 `sources/neutral-atom-ancilla-reuse` 的实验先例。它是基于已有运行和公开资料的适用性分析，没有新增解码结果；`author-surface-code` 与 `local-snowflake-stream` 数据卡分别说明缺少的到达时间和固定图接口限制。

  后续[晚到丢失标记模拟](../directions/qec/DELAYED_LOSS_COMPARISON.md)复用 Clifft 与 Stim，补上有限重复码的条件 Bayes 和输入时序。沿 `sources/clifft-delayed-loss` → `projects/clifft` → `runs/qec-delayed-loss` 找运行，数据卡 `local-delayed-loss` 说明输入、标签、提交轴、配对统计与抽象等待单位。它是本地小模型扩展，不改变原论文或 Snowflake 的状态。

  [等待代价模拟](../directions/qec/WAITING_COST_COMPARISON.md)进一步复用这些样本，经运行 `qec-waiting-cost` 与数据卡 `local-waiting-cost` 连接有效存储通道。卡片区分 sample/exact、条件错误与总体任务失败、提前释放与共同截止；`sources/neutral-atom-ancilla-reuse` 和 `sources/neutral-atom-cavity-feedforward` 提供公开实验时序背景，未用于直接标定逻辑存储参数。

  [实际等待条件](NEUTRAL_ATOM_WAITING_CONDITIONS.md)补充擦除反馈、延长检测时段的衰变估计、补原子与等时空闲对照，以及控制器电子响应。通过 `sources/neutral-atom-erasure-feedback`、`sources/metastable-erasure-conversion`、`sources/neutral-atom-ancilla-reuse` 和 `sources/neutral-atom-fpga-rearrangement-latency` 找版本与阅读范围；这些资料仍缺本地同任务的时延和逻辑存储联合标定，没有新增运行。

  [等待收益稳定性](../directions/qec/WAITING_STABILITY_COMPARISON.md)复用原模拟，另设固定的新样本批次。运行 `qec-delayed-loss-stability` 与数据卡 `local-delayed-loss-stability` 连接新样本、轨迹及真实执行记录；运行 `qec-waiting-stability` 与数据卡 `local-waiting-stability` 连接新旧配对分析、模型内重复概率和等待网格。`sources/scipy-paired-statistics` 记录公开统计实现与实际版本。独立 shots、重复回放和解析结果分开说明，旧样本及其执行限制保留。

## 建设优先级

| 优先级 | 先做什么 | 完成后能解决什么问题 |
| --- | --- | --- |
| 第一批 基础与指标 | 已整理学习路线、官方工具、门指标与基线说明；完成光镊、冷却、重排及驱动、阻塞、CZ 的相关正文阅读与算例，补上噪声、擦除、重复码和后选择的基础讲解，并精读逻辑处理器实验与 AlphaQubit 的结果、训练条件和基线；其余材料保留实际阅读范围 | 能解释制备条件、平台模型、参数和评分，知道哪些结果可以放在一起比较 |
| 第二批 原论文条件 | 围绕里德堡报告列出的缺项寻找作者配置、预算映射与协议细节；同时保持已有编译、重排、优化报告的关联 | 分清原方法、原文基线、本地配对和扩展，避免把跑通工具算作论文复现 |
| 第三批 跨方向知识 | 已补门噪声到解码、后选择指标的概念连接；具体冷却/成像误差向门和逻辑电路的定量传递仍须结合协议研究 | 从物理约束找到相应算法和结果，而不是仅按论文标题查找 |

后续优先处理正在学习的概念、正在推进的论文和已经有结果的条目。只有摘要的条目，先补正文再写方法细节；依赖 CUDA、旧软件环境或未公开数据的条目，写清所缺条件，排序时同时考虑相关性与取得条件的成本。这里的优先级用于组织内容，不自动启动新训练。每推进一篇就更新对应关联和说明，不必等待全库重整。

暂不增加独立图数据库、通用插件框架或另一套状态管理；当前规模可以直接复用 JSON、Markdown 和看板搜索。推送渠道仍放在内容获取与整理之后。后续若实际遇到跨论文查找困难，再用具体查询来决定是否需要语义检索及其范围。

## 日常使用目标

知识库应能直接回答这些问题：某篇论文有没有作者代码，本地实际运行到了哪一步；某项指标怎样计算，能与哪些结果比较；一个公共模块被哪些算法使用，哪些论文条件必须单独保留；某次训练为什么没有改善，完整结果和设置在哪里。完成这些关联，比增加文档数量更有用。
