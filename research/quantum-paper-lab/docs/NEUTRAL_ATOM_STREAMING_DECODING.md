# 逐轮解码方案及中性原子适用条件

[文档分类](README.md) · [实时解码条件](NEUTRAL_ATOM_REALTIME_DECODING.md) · [中性原子解码](NEUTRAL_ATOM_DECODING.md) · [知识索引](../catalog/knowledge.json)

更新于 2026-11-01。研究问题是：有哪些已有方案能在测量数据陆续到达时开始解码，哪些代码值得复用，它们距离当前中性原子任务还有多远？

**已有方案可以逐轮处理，但“逐轮输入”不保证“逐轮输出修正”。** 作者的 Snowflake 仿真保留跨轮状态，并逐步提交较早部分的修正；CUDA-Q 的公开滑窗实现逐层计算，却在预定整段结束后才向调用者返回累计结果。并行窗口能提高吞吐，但仍需等待相邻窗口及边界信息。当前中性原子数据含延迟丢失和末端读出依赖，尚未找到可以直接接入它的现成流式实现。

在论文相关章节和公开源码阅读之后，已复用 localuf 完成 Snowflake 与原文 FM(UF) 的小网格运行，记录逐轮底层输出及 Python 仿真成本，见[实际结果](../directions/qec/SNOWFLAKE_COMPARISON.md)。范围为通用表面码模型，未接入原子丢失或硬件反馈。原中性原子作者权重推理仍是部分复现（`author_partial`、`paper_reproduced=false`）；[收益与成本结果](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)仍是本地扩展。

![持续解码如何一边接新数据，一边提交旧修正？ 接入新一轮，把新检测事件并入当前窗口 → 更新窗口状态，使跨轮的簇、边界和待决修正延续 → 提交最早的一层，记录已确定的输出并移出旧层 → 保留未决信息，带着窗口边界状态接入下一轮，回到第一步。](assets/guide-neutral-atom-streaming-decoding.svg)

## 1. 先分清接收、计算、提交与反馈

接入具体中性原子实验的条件另见[适配研究](NEUTRAL_ATOM_STREAMING_ADAPTATION.md)：结合上述运行，补充延迟丢失的条件电路、原子生命周期、晚到信息与结果提交，并区分离线回放和真实逐轮数据。本页保留方法与实现比较。

| 环节 | 具体含义 | 需要确认什么 |
| --- | --- | --- |
| 逐轮接收 | 一层测量或检测事件到达后即可送入 | 输入是原始读数、detector，还是整条记录的特征；该层何时真正可用 |
| 逐轮计算 | 更新窗口、匹配或循环状态 | 是否保留历史状态，是否仍等待未来信息 |
| 提交修正 | 将较早区域的修正确定下来，推进 Pauli frame | 提交到哪一轮，哪些结果仍可更改，跨窗口影响怎样传递 |
| 执行反馈 | 控制器在电路要求的时刻使用结果 | 读出、通信、排队、解码和控制的总响应是否满足截止时间 |

Pauli frame 是对已推断 Pauli 修正的经典记录，不必每次都立刻打一束物理修正脉冲。它允许部分计算延后，但无法消除电路中需要确定结果的反馈时限。持续吞吐与端到端延迟分别讨论，具体定义沿用[实时条件笔记](NEUTRAL_ATOM_REALTIME_DECODING.md)。

原始测量也不等于 detector。例如在适用的重复稳定子测量模型中，可以用相邻两轮结果的异或形成检测事件；初始制备和最终数据测量决定首末边界。原子丢失后的测量和门取消过程需要另外建模，不能套一个相邻异或公式就完成转换。

## 2. 已有方法怎样处理时间方向

| 方案 | 逐轮处理方式 | 保留和提交什么 | 主要取舍 |
| --- | --- | --- | --- |
| 顺序滑窗 / forward | 窗口包含提交区和未来缓冲区；解完后向前移动 | 只提交旧区；跨界修正引起的人工检测缺陷传给下一窗 | 窗口小，等待少；缓冲不足可能损失逻辑效果，窗口间有顺序依赖 [S3] |
| Snowflake / frugal | 每次加入一层，在保留的局部聚类状态上继续工作 | 节点、边和未完成计算跨轮保留；底层修正随窗口推进提交 | 减少反复求解；边界和末端清空有专门规则，不能当成普通 forward 滑窗 [S1–S2] |
| 并行窗口 | A 层多个窗口并行，B 层连接相邻 A 的已提交区 | A 传递人工缺陷，B 解剩余连接区 | 增加处理资源可提高吞吐；B 仍等待两侧 A，不能独立切块后直接拼结果 [S3] |
| 融合接口 | 多个时间块由工作任务及依赖关系调度，融合块间结果 | 文档规定将结果累计到逻辑 Pauli frame | 可参考工程接口，但需要确认实际可用后端、模型限制和响应行为 [S4] |
| 循环神经解码 | 随新一轮输入更新隐藏状态 | 压缩过去的测量信息，再从状态预测逻辑结果 | 长序列结构不保证运行足够快；还需因果输入、训练数据及输出语义，见 [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md) |

并行窗口原文的 A 窗在提交区前后各留缓冲，两端采用允许缺陷接到时间边界的 rough 边界；相邻 A 完成后，B 消化它们产生的人工缺陷并全区提交，采用 smooth 边界。原数值设置中提交区与每侧缓冲均为码距 d，A 窗长 3d，A 窗之间隔 d，B 窗也长 3d。边界处理是方法的一部分，不能只复用“开多个线程”这一层。[S3，Fig. 3]

## 3. 公开代码实际提供了什么

### Snowflake 作者项目 localuf

固定版本为 [`daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c`](https://github.com/timchan0/localuf/tree/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c)，提交日期 2026-04-15，MIT 许可。本轮读到核心实现、仿真驱动和部分作者集成测试。[S2]

- [`Snowflake.decode`](https://github.com/timchan0/localuf/blob/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c/localuf/decoders/snowflake/main.py) 接收新一层检测缺陷的节点集合；节点的时间坐标应在窗口顶部。输入不是原子原始 0/1/2 读出。节点的缺陷、聚类与指针状态以及边的生长、修正状态持续保留，不能每轮重置。
- `decode` 返回这一解码周期的 **timestep 数**，不是修正数组，也不是微秒。`time_only` 可以只计 merging 或计全部阶段，读取性能数字前必须确认选项。
- `FloorContact.drop` 将底层已确定的修正送入 `frugal.pairs`。但 [`Frugal._raise_window`](https://github.com/timchan0/localuf/blob/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c/localuf/_schemes.py) 也向这个结构加入仿真中的真实错误，用于统计残余逻辑错误；不能把 `pairs` 直接当作独立的硬件修正输出接口。
- `Frugal.advance` 会生成随机错误，再构造 syndrome 并调用解码器。它是仿真推进方法，不是接收装置读出的 API。复用时需要将真实输入与仿真采样、真值统计分开。
- `Frugal.run` 包含预热、稳态和末端处理，稳态 `step_counts` 按每 d 轮汇总；最后还推进 `2 × WINDOW_HEIGHT` 次无新增噪声的清空步骤。源码明确提醒只清空一个窗口高度可能留下未提交修正。`defects_possible=False` 只适用于已确定当前和未来都无缺陷的阶段，不能用于替代缺测。

这套代码最适合研究**持续状态、底层提交和收尾**。Snowflake 使用 frugal 方案且没有普通 forward 的 future boundary；源码没有提供本项目三值丢失输入的适配。已运行 Frugal、Forward、Snowflake 三个作者集成测试文件，22 项通过，并完成 d=3/5 的正式连续流。短流的 `floor_bits` 记录 drop 时、加载当前输入前移出的图边修正，仅用检测事件重放可得到一致输出；位序、示例和限制见[运行报告](../directions/qec/SNOWFLAKE_COMPARISON.md#4-实际逐轮输入与底层输出)。

### CUDA-Q QEC 的公开 sliding_window

固定版本为 [`9f128cbc1c2a6a19a05136dfb2b784ba995d0523`](https://github.com/NVIDIA/cudaq-qec/tree/9f128cbc1c2a6a19a05136dfb2b784ba995d0523)，提交日期 2026-10-30。所读公开滑窗源码为 Apache-2.0 许可。[S4]

[`sliding_window.cpp`](https://github.com/NVIDIA/cudaq-qec/blob/9f128cbc1c2a6a19a05136dfb2b784ba995d0523/libs/qec/lib/decoders/sliding_window.cpp) 的 `decode` / `decode_batch` 接受完整 syndrome 或**恰好一层、宽度符合配置的 detector 输入**；不接受任意长度的多轮片段，batch 大小也不能中途改变。首末边界可以有不同宽度，需由窗口和布局配置说明。

内部 `window_rounds` 保存滚动输入，`syndrome_mods` 将已提交修正的边界影响传到后续窗口，`rw_results` 累计结果。窗口推进时只提交移出区域，最后一窗处理剩余部分。然而，**完成预定整段前，对外返回空结果；最后才返回累计 error frame 或逻辑 observable 修正并重置流状态**。它依赖预先配置的整段校验矩阵和窗口数量，不能据接口名称推成无限连续运行。

基类 [`decoder.cpp`](https://github.com/NVIDIA/cudaq-qec/blob/9f128cbc1c2a6a19a05136dfb2b784ba995d0523/libs/qec/lib/decoder.cpp) 的 `enqueue_syndrome` 可以利用测量到 detector 的映射逐层调用 `decode`，但解码返回空时就退出，不更新 observable corrections。因此，加上 `enqueue_syndrome` 也不会让这个滑窗实现提前向调用者交付修正。`reset_decoder` 会丢弃未完成整段，不是提交操作。

这部分适合复用**输入布局、跨窗边界变化和结果累计**。作者测试包含单错误机制及不同边界布局与全局解码的比较；这不说明多错误下与全局解码逐条一致，本轮也未运行这些测试。

### nv_fusion 文档与循环神经方案

同一 CUDA-Q 仓库的 `nv_fusion` 文档描述了时间分块、工作任务依赖和块间融合，以及 `enqueue_syndrome` 和累计 Pauli frame。文档限定每实例处理一个 shot，不支持同实例并发；`reset` 重置会话与 frame，`clear` 仅清 frame。其 detector error model 需满足 graphlike 条件，超边只有可分解时才适用；多块近似也不保证全局 MWPM 的逐条结果。[S4]

本轮取得的是这些接口与性能说明，**未取得 nv_fusion 核心源码**。不能把仓库公开代码的 Apache 许可推广到所有后端，也不能称已复用了完整融合实现。它与 Google 实时实验的具体工程同样需要分别标明。

AlphaQubit 的循环结构可作为神经路线的概念参考，但现有材料主要提供详细伪代码，尚未取得完整作者工程和权重。已有本地简化草稿也没有对应运行，不能作为可直接替换的流式实现；原文预算、强基线、第三方复现问题沿用[既有精读](NEURAL_DECODING_ALPHAQUBIT.md)。

## 4. 原论文怎样比较及结果能说明什么

| 来源 | 模型与原主指标 | 原比较对象与结果范围 | 预算和本地状态 |
| --- | --- | --- | --- |
| Snowflake [S1，§5、Fig. 1] | 表面码 Z 存储的电路级噪声；d=3,5,…,17；噪声参数 `(p_M,p_1,p_2)=(8/15,4/5,1)p`；逻辑失败频率估计 `f̂=l·d/n`，n 为轮数、l 为逻辑翻转次数 | 对照采用 forward method 的 UF，即 FM(UF)，提交和缓冲高度均为 d；所测范围内逻辑寿命 `1/f̂` 平均提高 24.9(5)%，阈值稍低；不是错误率下降 24.9% | 无训练；Fig. 1 每点采样 10⁴–10⁷ 组、每组 d 轮测量，具体逐点数量未完整摘录。已运行 d=3/5、p=0.005 小网格，未重现全图。速度以分布式通信 timestep 模拟，原对照为 FM(Macar)；本地 Python 墙钟不能替代 |
| 并行窗口 [S3，Fig. 4] | 旋转平面表面码、电路级噪声，图示 p=0.5%；逻辑错误率随测量轮数变化，以及每秒解码轮数 | 对照 global、sliding 与 parallel，内层为 MWPM 或 UF；图示 parallel 与 global 的逻辑错误率在数值误差内无明显区别。Python 并行模拟在 d≥15 时接近线性提速 | 无训练；成本随进程数和通信变化。图中误差条为样本标准差；每点 shots 与完整噪声参数需回到 Methods/补充材料，不补写未摘录值；本地未运行 |
| CUDA-Q [S4] | 工程接口与测试，不是本项目中性原子模型 | 本轮源码阅读能确认接口行为，不能给出同任务准确率或加速比 | 未构建、未运行、未计时，不新增性能结果 |

Snowflake 的 `f̂` 采用每 d 轮归一的逻辑失败频率，不能与当前中性原子四轮数据换算的 LEPR 直接排大小。并行窗口论文中的每秒解码轮数是吞吐，也不是“从一层读出到控制器收到修正”的响应时间。

对顺序滑窗，若每次提交 c 轮，读出间隔为 `τ_rd`、一窗处理时间为 `τ_W`，则 `τ_W < c·τ_rd` 是忽略其他开销的持续处理条件。窗口仍需等待缓冲数据；并行化也不能删去 A 到 B 的依赖。原论文的吞吐比较不能直接替代装置端到端时限。[S3]

原中性原子方法与基线继续按[原任务约定](../directions/qec/NEUTRAL_ATOM_DECODING_PROTOCOL.md)比较；通用 Stim/PyMatching 保持本地固定参照身份，既有集成成本分析保持本地扩展身份。本轮没有增加可与它们同任务比较的新运行。

## 5. 一个普通滑窗的教学例子

下面自选 **提交区 c=1 轮、缓冲区 b=2 轮**，只解释 forward 滑窗的时间关系，不是论文性能参数，也不是 Snowflake 的精确执行过程。假设一层 detector 已按正确的测量与边界规则生成。

| 最新到达层 | 窗口内数据 | 本步处理与留下的信息 |
| --- | --- | --- |
| 第 1、2 层 | 尚未装满三层 | 接收并保留数据，未获得本例要求的两层未来缓冲 |
| 第 3 层 | `[1 / 2,3]` | 解窗口，提交第 1 层对应区域；第 2、3 层暂留 |
| 第 4 层 | `[2 / 3,4]` | 带上上次跨边界影响，再解窗口并提交第 2 层对应区域 |
| 实验结束 | 剩余缓冲与真实末端边界 | 用最终读出定义边界，处理剩余修正；不能把未到达数据一律填零 |

斜杠左侧是提交区，右侧是缓冲区。若一条推断修正链从第 1 层跨到第 2 层，仅提交第 1 层部分会改变下一窗的边界 syndrome；这就是需要传递的“人工缺陷”。它是已应用修正的记账结果，不是新发生的物理错误。忽略它会让相邻窗口对同一错误作出不一致处理。

在这个例子中，第 1 层至少等到第 3 层才被提交，计算再快也消不掉这段数据等待。缓冲长度越大，通常可保留更多未来信息，但等待与内存也增大；具体是否值得取决于同模型错误率与实际截止时间。

## 6. 中性原子接入仍缺哪些条件

现有作者数据是四轮辅助测量加末端数据比特测量，d=5 为 `4×24+25=121` 列，d=3 为 `4×8+9=41` 列，取值 0/1/2 包含丢失。论文这项实验把辅助原子留到末端统一读出，当前 DenseDecoder 的预处理还依赖最终数据测量。因此，把 NPZ 按列依次喂入最多能模拟重放顺序，不能证明装置已经逐轮提供输入。[既有数据说明](AGENT_GUIDE.md#中性原子作者数据的读取示例)

| 条件 | 为什么影响逐轮解码 | 当前缺项 |
| --- | --- | --- |
| 每层可用时刻 | 算法只有在测量及预处理完成后才能消费输入 | 逐轮读出设计与到达时间；4.45 ms 的量子处理轮时不是输入到达间隔 |
| 丢失何时被发现 | 迟到的标记可能改变已提交区域的错误模型 | 原子 ID、最后确认存活时刻、发现丢失时刻及相关电路；需确定等待还是允许修订 |
| 丢失后的门行为 | 门取消、邻近比特错误和测量缺失影响解码图与权重 | 与装置相符的条件噪声模型；将 2 映射成 0 只是在移除丢失信息 |
| 首末边界及逻辑目标 | 稳定子变化和最终数据读出决定如何关闭剩余链 | 因果特征、末端处理、逻辑 frame 的定义；不能直接截断整条记录网络再补零 |
| 提交结果的使用方式 | “已有结果”还需说明修正了哪个逻辑量、覆盖到哪一轮 | 与控制器约定的输出及截止时间；缓存 MLE 已按标签对齐，不能直接充当在线预测 |

这些公开实现尚未提供上述中性原子适配。一般延迟丢失场景中，若标记在提交后才到达，可能需要更长缓冲或能够修订先前决定的机制；这是从输入时序得到的适用条件判断，不是已验证的本地算法改进。

已有 CPU 数据只计完整 shot 的神经流程，尚缺在线 MLE、I/O 和控制器开销。不要将其除以四当作每轮延迟，也不要将中位数或批量摊销当作在线 p99；具体限制与原数字见[实时条件](NEUTRAL_ATOM_REALTIME_DECODING.md)和[成本报告](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)。

## 7. 复用选择与来源

目前最合适的源码学习起点是 **localuf 的 Snowflake**：它展示了持续状态、提交与收尾的完整仿真逻辑；复用范围应先限定为论文模型中的逐层机制。**CUDA-Q 的公开 sliding_window** 适合学习输入布局和跨窗口处理，但对外输出仍是整段完成后的结果。并行窗口论文解释如何提高吞吐，nv_fusion 文档提供工程接口参考，二者均不能算成本地已取得并运行的中性原子融合解码器。

已按[运行约定](../directions/qec/SNOWFLAKE_PROTOCOL.md)完成 localuf 的限定复跑，原模型、FM(UF) 基线、采样预算和全部种子均记录在[结果报告](../directions/qec/SNOWFLAKE_COMPARISON.md)。当前仍缺逐轮读出时序与丢失模型，尚不能选出“最适合本装置”的解码器，也不能给出实时速度排名；本次未启动中性原子输入适配。

| 来源 | 版本与入口 | 实际阅读范围 |
| --- | --- | --- |
| **S1 Snowflake 论文** | Tim Chan，*Snowflake: A Distributed Streaming Decoder*；[arXiv:2406.01701v3](https://arxiv.org/html/2406.01701v3)，2026-03-15；[Quantum 10, 2033](https://quantum-journal.org/papers/q-2026-03-20-2033/)，2026-03-20；DOI 10.22331/q-2026-03-20-2033 | 介绍、§2.5 forward、§3 frugal、§4、§5.1–5.2 及 Appendix A/D/E 相关段落；非逐页完整精读，已完成小网格运行 |
| **S2 作者 localuf** | [固定提交 daf81a1](https://github.com/timchan0/localuf/tree/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c)，2026-04-15，3.4.4，MIT | README、许可、配置、Snowflake 核心、Frugal/Forward 驱动和收尾、相关集成测试；三文件 22 测试通过，已完成小网格及短流输出 |
| **S3 并行窗口论文** | Luka Skoric、Dan E. Browne、Kenton M. Barnes、Neil I. Gillespie、Earl T. Campbell，*Parallel window decoding enables scalable fault tolerant quantum computation*；[Nature Communications 14, 7040](https://www.nature.com/articles/s41467-023-42482-1)，2023-11-03；DOI 10.1038/s41467-023-42482-1；[PMC 正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC10624853/)；预印本 arXiv:2209.08552 | 从 [Europe PMC XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC10624853/fullTextXML) 阅读 Sliding window decoding、Parallel window decoding、Fig. 3–4 与 Data availability；作者所列 [Stim 电路和数据归档](https://doi.org/10.5281/zenodo.8422904)本轮未取得，不称已取得完整作者解码实现 |
| **S4 CUDA-Q QEC** | [固定提交 9f128cb](https://github.com/NVIDIA/cudaq-qec/tree/9f128cbc1c2a6a19a05136dfb2b784ba995d0523)，2026-10-30；公开滑窗源码 Apache-2.0 | README、许可、滑窗 API 与 C++ 实现、基类入队/结果处理、部分滑窗测试；nv_fusion 只读 API、性能说明和 benchmark README，未取得其核心源码，未运行 |

本轮网页和公开仓库查询日期为 2026-11-01。下载材料位于完整项目的 `tmp/deep-reading/streaming-decoding/`，实际运行的作者 checkout 位于研究仓库的 `directions/qec/.upstream/localuf/`；公开链接和固定提交是持久入口，临时缓存不是单独克隆研究仓库后的依赖。AlphaQubit 与中性原子作者数据的来源版本继续由各自既有笔记维护。
