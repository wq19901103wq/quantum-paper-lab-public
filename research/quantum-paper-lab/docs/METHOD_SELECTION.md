# 跨专题研究方法选择

[知识库](KNOWLEDGE_BASE.md) · [研究体系](RESEARCH_MAP.md) · [复现差距诊断](REPRODUCTION_DIAGNOSIS.md) · [代码目录](CODE_INDEX.md)

选方法先确定四件事：**要输出什么、决策时能知道什么、动作是否影响后续状态、主要成本在哪里**。匹配、黑箱优化、监督学习、强化学习和解码器解决的不是同一个问题；即使都使用神经网络，也不能共用一套成功标准。

本页依据截至 2026-11-05 的项目报告整理选择建议，属于跨专题归纳，不是论文算法排名。原文方法、原文基线、本地参照和本地扩展的身份仍由各报告说明；具体分数、预算与完成状态回到原报告和运行文件。本次只整理已有知识，没有启动训练或新采样。看板主题 ID 为 `method-selection`。

![怎样从要做的决定选算法和基线？ 写出输入和输出，先问当前动作会不会改变以后的观测 → 分为「固定输入做推断，从标签、似然或模型选择回归与解码方法」和「反复与系统交互，按采样成本、状态变化与时限选优化或控制」两路 → 选同任务参照，在同一信息、预算和原指标下比较。](assets/guide-method-selection.svg)

## 从问题找到方法

先沿下面的判断路线定位，再读下一表中的条件与限制。

| 先回答的问题 | 对应入口 |
| --- | --- |
| 输出是一组固定参数，目标只能通过带噪测量取得吗？ | 黑箱优化；参数可以描述整段脉冲，不因有时间轴就自动需要强化学习 |
| 输出是分配表，坐标、代价和约束已知吗？ | 匹配或组合优化；若还要决定搬运顺序与避碰，再进入规划 |
| 输出是占据、概率或逻辑错误，而不是改变系统的动作吗？ | 统计推断或监督学习；先确认标签、似然和测试分布 |
| 后续动作需要随新观测改变，并影响未来可选动作或结果吗？ | 反馈控制、规划或强化学习；多步决策本身不证明学习优于搜索 |
| 答案必须在全部测量到齐前交付吗？ | 逐轮解码与提交策略；另外比较等待信息的收益和存储代价 |

## 七类任务的对照

这里的“先比较”是方法选择建议。它不宣称每个候选都已在本地完成同条件比较。

| 问题与候选方法 | 输入、输出与必要条件 | 成本及应先比较的参照 | 本项目能支持的判断 |
| --- | --- | --- | --- |
| **固定参数、带噪黑箱搜索**：随机、Nelder–Mead、DE、CMA-ES、PSO、BO | 输入参数边界与历史测量，输出推荐参数。BO 用代理模型和不确定性决定下一点；局部或种群搜索各有适用条件 | 预算包含初始化、种群和重复测量；另列优化器计算时间。先有随机与简单局部/种群参照，再考察代理模型能否节省昂贵测量 | [优化器对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)运行的是独立合成景观，不能作为冷原子实验复现或普适排名。普通 EI 不能冒充带噪 NEI |
| **连续测量反馈**：固定反馈、基于模型的控制、循环策略/PPO | 输入当时可用的测量设置、带噪结果和历史，输出下一控制动作。策略不能偷读波函数、未来结果或模拟器辅助采样变量 | 模拟轨迹、训练更新和选模成本单列。先与同信息、同测量模型的固定反馈比较；不同任务不能强行共用一条固定策略 | [GHZ 专题](MEASUREMENT_FEEDBACK_GHZ.md)表明修正模拟与一种早期探索干预均未解除停滞；奖励能量与最终保真度需要分别看，唯一根因未定 |
| **静态原子分配**：线性分配、瓶颈匹配/MMH、监督 CNN | 输入原子与目标坐标，输出一对一分配。先选最小总距离、平方距离和，还是最长距离；网络还需标签与合法输出约束 | 匹配求解是直接参照；学习方法另计标签生成和训练，推理仍要检查重复分配与缺位。路径避碰和并行调度另算 | [MMH](../directions/rearrangement/MINIMAX_COMPARISON.md)先压低最长距离，再在阈值内最小化平方和；本地 [CNN](../directions/rearrangement/CNN_COMPARISON.md)小数据训练未达到整阵列成功，前向快不足以支持替代匹配 |
| **序列搬运或编译决策**：启发式、贪心、beam/SAT、PPO/GNN | 输入当前占据/运输状态或电路图，输出下一搬运/pass/停止。动作改变后续状态；合法搬运或电路功能等价是约束 | 先有同一任务的固定流程和搜索；小实例能精确求解时可作质量参照。训练成本与每任务求解成本分开，并考虑将来复用量 | [重排 PPO](../directions/rearrangement/PPO_METHOD_COMPARISON.md)有无效动作循环，[自适应编译](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)短训练重复单一 pass。[RLIonS](../directions/compilation/RLIONS_COMPARISON.md)是离子运输，不能和电路 pass 按同一数字比较 |
| **测量推断**：图像重建/分类、似然估计、Bayes/EM、神经近似 | 图像占据任务输出逐位点占据；单光子系综任务输出占据概率。需要相应 PSF、相机噪声、校准数据或似然，不能把两类输出互换 | 图像方法比较同帧 FP/FN、校准和完整重建成本；概率估计比较原概率误差/保真度及迭代成本。标签与校准的取得也有成本 | [原子检测](../directions/imaging-readout/ATOM_DETECTION_COMPARISON.md)显示相位信息会改变条件；[Bayesian 读出](../directions/imaging-readout/BAYESIAN_READOUT_COMPARISON.md)的 NN 只替代 E 步，仍有迭代，当前缺完整可复跑实现 |
| **离线逻辑解码**：MWPM、MLE、神经解码、混合 | 输入完整测量/检测事件及允许的软信息或丢失标记，输出逻辑错误或修正估计。物理模型、标签和 train/selection/final 划分先固定 | 同一批原始 shots 比较传统基线；另列生成数据、训练、集成与完整推理成本。传统基线也应获得相同可用信息 | [作者神经基准](../directions/qec/NEURAL_DECODERS_COMPARISON.md)与[中性原子作者数据重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)是不同任务；离线错误率较低本身不能证明可实时反馈 |
| **逐轮解码与等待决策**：持续状态解码、滑窗、延迟提交 | 输入按实际到达顺序接收的检测事件与标记，输出明确范围的暂定/最终修正。需要跨窗状态、边界处理和提交截止时间 | 比较处理容量、延迟分布、积压与最终错误；等待额外信息还要付存储代价。整段离线解码可作参照，但不能使用未来信息当在线基线 | [逐轮方案](NEUTRAL_ATOM_STREAMING_DECODING.md)区分输入与输出时序；[等待稳定性](../directions/qec/WAITING_STABILITY_COMPARISON.md)只针对有限重复码模型，不能据此给装置毫秒阈值 |

## 六个会改变选择的具体例子

### 1. “优化控制”不一定意味着强化学习

如果每次提交一组固定参数、等到实验结束才取得标量结果，首先是黑箱搜索问题。BO 的价值在于用已有测量决定下一次试哪里；CMA-ES 等方法则通过搜索分布探索参数空间。若目标评估很贵，节省目标调用可能比每步计算更快重要；若评估便宜且次数很多，代理模型的额外开销也需要计入。这是选择依据，不是本地结果给出的统一优劣顺序。

若控制必须随本轮新测量改变，才需要保留观测历史的反馈策略。[GHZ 案例](MEASUREMENT_FEEDBACK_GHZ.md)还提醒：训练要优化的代理量和最终态指标并不相同。初态的 GHZ 保真度已经是 0.5，停在那里不能理解成学会了一半制备过程。固定反馈比较也必须遵守同一信息限制；让参照读取真实态会改变问题。

来源：[优化器报告的方法、预算与结果选取](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)；[测量反馈原文与本地对照](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md)。原优化器论文的装置测量成本与本地合成函数 CPU 时间分别说明。

### 2. “总路程更短”可能不是需要的重排方案

若所有原子同时匀速搬运、批次时长由最长路径决定，最小化总距离未必缩短完成时间。[MMH 报告](../directions/rearrangement/MINIMAX_COMPARISON.md)中的两点反例里，最小平方和方案为 182、最长距离为 √101；MMH 方案的平方和为 200、最长距离为 10。两者各自优化不同目标，不能只看一个数字宣布另一算法更差。

MMH 输出仍是分配，不是完整安全轨迹。同步直线的最小间距与损耗预测属于后续模型；多余原子怎样处理也影响可行性。CNN 若学习匹配标签，先要确认标签优化的就是需要的目标，再看输出是否合法和整阵列是否成功。标签一致率与前向速度都不能单独替代这两项。

### 3. “动作很少”可能来自卡住，而非策略高效

在[重排 PPO 比较](../directions/rearrangement/PPO_METHOD_COMPARISON.md)中，确定性策略会陷入无效动作循环；只看随机策略成功子集的搬运均值会丢掉失败任务。在[自适应编译](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)中，短训练重复单一 pass，也不能说明已学会按电路结构组合优化。

因此先比较所有输入上的成功率、约束满足与目标质量，再在相同成功标准下比较动作数或耗时。能用固定流程、一步贪心或浅层搜索解决的规模，先保留这些参照。考虑重复使用策略时，可以把训练成本与未来调用成本放在一起估算；当前计时样本不足以给出可靠的“用多少次回本”。RLIonS 的 SAT 参照属于其离子运输任务，不是这两个任务的通用替代。

### 4. 读出、态制备都叫“保真度”，并不表示同一个量

GHZ 态保真度取决于目标态重叠及相干；[单光子 Bayesian 读出](../directions/imaging-readout/BAYESIAN_READOUT_COMPARISON.md)评估的是两个占据概率的保真度，既不是量子态保真度，也不是每 shot 判态准确率。后者的输入是光子计数，似然为 `(1−l)g(n)+l f(n)`，要估的是系综占据概率 `l`。神经网络替代 EM 的 E 步，不等于完整任务变成一次前向。

对[图像占据检测](../directions/imaging-readout/ATOM_DETECTION_COMPARISON.md)，FP 分母是空位数，FN 分母是占据位点数；已知晶格相位与从图像估相位也不同。旧的不重叠高斯 PSF 模型不足以比较串扰处理能力。选择重建、分类还是概率估计，要从这些输入和输出差别开始。Bayesian 读出的亮态分布族、网络/训练设置、补充材料及原始计数仍缺，不能用任意分布补出论文曲线。

### 5. 神经解码要先胜过同信息的传统方法

[神经解码基准](../directions/qec/NEURAL_DECODERS_COMPARISON.md)已有直接调用作者模型的入口，且用相同原始 shots 做 MWPM 对照。已运行的两个原网格点中，小数据点的三个初始化均差于 MWPM；较大数据点的点估计较低，但配对比较经多重校正后不足以支持稳定优势。详细条件与统计以原报告为准，不能把局部网格当作整篇完成。

作者用于选模的 test 在本地记作 selection，另保留独立 final 集，这是为了不让挑选最佳权重和最终评分混在一起。三个初始化共享数据，不是三份独立数据；扩大训练集时更新和数据呈现量也变化，不能只归因于数据规模。

这与[中性原子丢失感知解码](NEUTRAL_ATOM_DECODING.md)是两条路线：后者重算作者数据与权重，额外信息包含丢失标记，还涉及 MLE 与神经集成。选择方法时先看噪声与输入是否匹配，再看成本；不能把不同装置、分母和训练条件的错误率拼成总榜。

### 6. 更准确的晚到答案，未必让下游任务更成功

[逐轮实现](NEUTRAL_ATOM_STREAMING_DECODING.md)需要追踪真实接口。localuf/Snowflake 跨轮保留状态，并在特定边界输出图边修正；其 timestep 是模拟步数。已读 CUDA-Q 滑窗实现可以逐层接收输入，却在预定整段完成后才对外返回累计结果。循环网络或“滑窗”名称都不保证及时可用。

[等待代价](../directions/qec/WAITING_COST_COMPARISON.md)和[稳定性研究](../directions/qec/WAITING_STABILITY_COMPARISON.md)进一步区分：提前释放方案不再承担额外存储，与双方都等到共同截止，是两个不同比较。额外信息带来的小解码收益可能被存储损耗抵消。本地采用有限重复码、理想标记与有效存储通道，没有把 Snowflake 接入中性原子装置；具体等待时间仍需模型与实验条件支持。

## 能复用的代码与不能直接搬用的假设

以下是已存在的入口，不是新的实验计划。先读旁边报告确认作者代码、第三方库与本地实现的边界，再决定采用哪些部分。

| 用途 | 现有模块 | 复用边界与结果入口 |
| --- | --- | --- |
| 统一黑箱方法接口 | [optimization.py](../directions/control/scripts/optimization.py)、[optimizer_benchmark.py](../directions/control/scripts/optimizer_benchmark.py) | 复用边界、调用预算与观测轨迹；不把合成景观当装置模型。运行 `control-optimizer-benchmark` |
| 测量反馈模型与策略 | [measurement_feedback.py](../directions/control/scripts/measurement_feedback.py)、[measurement_ppo.py](../directions/control/scripts/measurement_ppo.py) | 保留测量规则、观测时序与奖励定义；通用 PPO 框架不等于完整作者实现。运行 `control-measurement-ghz4-early-exploration` |
| 分配与运输评分 | [assignment.py](../directions/rearrangement/scripts/assignment.py)、[transport_metrics.py](../directions/rearrangement/scripts/transport_metrics.py)、[cnn_assignment.py](../directions/rearrangement/scripts/cnn_assignment.py) | 可共用坐标、成本和评分；分配目标、轨迹与损耗假设分别保留。运行 `rearrangement-minimax`、`rearrangement-minimax-transport`、`rearrangement-cnn-assignment` |
| 顺序决策比较 | [paper_1d.py](../directions/rearrangement/scripts/paper_1d.py)、[circuit_tasks.py](../directions/compilation/scripts/circuit_tasks.py)、[adaptive_compilation.py](../directions/compilation/scripts/adaptive_compilation.py) | 各任务内部复用初态/电路、回放与统计；不跨任务搬奖励、动作和终止条件。运行 `rearrangement-ppo-method-comparison`、`compilation-adaptive` |
| 图像检测协议 | [detection_protocol.py](../directions/imaging-readout/scripts/detection_protocol.py)、[author_detection.py](../directions/imaging-readout/scripts/author_detection.py) | 共用相机/PSF、校准与测试数据、阈值及 FP/FN 定义。运行 `imaging-author-detection-full`、`imaging-author-phase-detection-full` |
| 作者模型与解码统计 | [run_author_neural.py](../directions/qec/scripts/run_author_neural.py)、[decoder_metrics.py](../directions/qec/scripts/decoder_metrics.py) | 作者模型按固定版本外部导入；复用同 shots 与统计，不跨噪声模型套成绩。运行 `qec-author-neural-d3-100k`、`qec-author-neural-d3-500k` |
| 逐轮接口与等待分析 | [逐轮方案及公开源码](NEUTRAL_ATOM_STREAMING_DECODING.md)、[waiting_cost.py](../directions/qec/scripts/waiting_cost.py) | 前者是持续状态/窗口接口，后者是有限模型的任务层分析，两者尚未合成同一解码器。运行 `qec-snowflake-stream`、`qec-waiting-cost`、`qec-waiting-stability` |

运行 ID 在 [runs.json](../catalog/runs.json) 中定位 `metrics_path`、`run_path` 与原报告；代码来自固定版本还是本地适配，继续查 [projects.json](../catalog/projects.json) 和各报告。库许可和作者模型取得方式不因导航新增而改变。

## 做同任务比较时需要固定什么

| 共同条件 | 不固定会产生的误判 |
| --- | --- |
| **输出目标与约束**：分配、合法路径、反馈动作、概率或逻辑修正分别定义 | 最短总路程被当作最快批次；门数下降被当作门保真度提高 |
| **可用信息与到达时刻**：真态、标签、晶格相位、丢失标记、末端测量分别说明 | 离线方法多看未来，或某方法得到额外校准，被误读成算法优势 |
| **数据、物理模型与基线身份**：相同噪声、规模和输入，原基线与本地参照分列 | 简化模型或较弱参照跑通被当作原论文方法已复现 |
| **预算与前置成本**：目标调用、数据生成、标签、搜索、训练更新、模型选择 | 好初值、额外调参或大数据训练的成本被漏掉 |
| **原指标与统计单位**：分母、单位、成功条件、聚合顺序、失败样本 | 每 shot 与每轮错误率、整阵列与单位置成功、概率与态保真度混排 |
| **选模与随机层级**：selection 与 final 分开，训练种子与测试轨迹分开 | 最好一次或成功子集替代最终结果；同一批数据重复使用被计成新增样本 |
| **计时起止与输出可用性**：校准、预处理、前向、迭代、后处理分别说明 | 单次前向被当作完整算法；批量摊销被当作单条在线响应 |

这些条件用于解释比较，不要求为每个问题新增一套运行框架。沿已有报告保留失败、缺少设置与不能外推的部分即可；具体复现差距的定位顺序见[诊断方法](REPRODUCTION_DIAGNOSIS.md)。

## 新论文补充的三种选择依据

以下来自 [2026-11-05 本批精读](NEW_PAPERS_2026.md)，只补充方法判断，没有接入新的实验或改变以上案例的结果。

| 决策问题 | 新材料给出的选择依据 | 不能省略的条件 |
| --- | --- | --- |
| 已有控制标签时监督学习，还是从轨迹继续改进 | [Transformer 反馈](TRANSFORMER_FEEDBACK.md)分别采用 PaQS 监督模仿与 IR-DT 轨迹重标微调；长历史也是输入设计的一部分 | 标签生成、采样、上下文长度和选模成本分别计算；Ising 能量结果不能代替 GHZ 保真度，公开脚本损失与配置还需对应原文 |
| 解码要学哪个输出，哪些约束交给后处理 | [SAQ](NEURAL_DECODING_SAQ.md)把逻辑类别预测、结构化注意力和 CPND 约束修正分开 | 合法输出不保证逻辑正确；比较最终计分输出与完整后处理成本，不能把稠密注意力 mask 当作已实现的稀疏计算加速 |
| 重排优先少交接还是更快完成 | [atommovr](ATOMMOVR_REARRANGEMENT.md)用同一框架比较有限寿命与交接损耗，使匹配和并行策略的取舍可解释 | 相同初态、运动限制和损耗模型；下界与合法调度不同，成功条件下时间与全样本成功率同时报告 |

## 自动实验的三层选择

[自动实验总览](AUTONOMOUS_EXPERIMENTS.md)补充了流程编排、多阶段调参与主动采集。它们可以连接，但输入、输出和成功条件不同，不能按“都用了 AI”直接比较。

具体选择下一项复现时，读[自动实验仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md)：当前优先 k-agents 合成结果判断基准，自旋 Rabi 数据重算为备选，DRL 原图回放待补齐配套输入。那里分别列出模型、基线、预算、结果选取与完成定义；这一排序不代表方法性能高低。

| 当前需要决定什么 | 可参考的方法 | 选择时应明确什么 |
| --- | --- | --- |
| 下一步调用哪个实验，如何解释结果和重试 | [k-agents](K_AGENTS_LAB_AUTOMATION.md)：实验类知识、流程说明、文本/图像判断与状态机 | 先有可调用接口和专家规则；AST 调用正确率不能替代完整实验成功率，模型费用不包含接口准备成本 |
| 一连串调参阶段如何衔接，下游失败后退到哪里 | [自旋全自动调参](AUTONOMOUS_SPIN_TUNING.md)：分阶段 GP/BO、分类、候选排序与回溯 | 阶段内代理分数是否能预测下游可用性；保留失败运行、分支预算和先验，成功耗时单列 |
| 下一块测哪里，是否值得高分辨采集 | [DRL 主动测量](ACTIVE_QUANTUM_MEASUREMENT.md)：局部统计、预分类、CNN 与移动策略 | 随机策略必须保留同样的采集与识别组件，才能比较 RL 的额外收益；块数、墙钟与前置训练数据分别计算 |

这里的方法判断是：步骤明确、主要未知是参数时，先考虑已有搜索与领域流程；需要从异构说明和报告中组织已有能力时，LLM 编排更相关；测量贵且位置选择依赖已看过的区域时，主动采集值得研究。这是按任务接口作出的归纳，不是三篇已经完成的同条件竞争实验，也不自动启动实现。

## 来源与尚未覆盖的部分

原有表格和案例沿用各对照报告，其中保留论文版本、作者项目及本地采用范围；两批新增阅读分别见上面的专题方法与自动实验部分，正文和固定提交从各精读页进入。本页没有重新核算成绩；对同任务候选的推荐顺序是基于已有材料的研究判断，尚未做所有候选的交叉实验。

仍缺完整作者设置的任务继续保留缺项；局部网格、小数据失败与归档权重推理不扩写成整篇结论。这里重点覆盖已经积累可比较材料的七类问题，不是所有量子算法的完整分类。若需要判断某篇论文是否完成，回到[逐篇清单](../PAPERS.md)和原运行；若需要确定下一项研究，再据具体问题选择，不由本页自动启动。
