# 论文深读的脉络：九条线怎样连成一张图？

[文档分类](README.md) · [研究体系](RESEARCH_MAP.md) · [内容盘点](CORE_TOPIC_COVERAGE.md) · [实践笔记](RESEARCH_PRACTICE.md) · [逐篇书目](AI_QUANTUM_PAPERS.md)

库里已经积累了一百多篇 AI × 量子计算论文和一批 Kimble 组原文的深读。这份文档把它们按**问题线**重新组织：每条线从一个具体问题上路，沿途的论文互相引用或互相对照，最后落在“已能回答什么、还缺什么”。想看单篇怎么读，沿链接进原文档；想看整体怎么组织，先看下面两张图。

## 总体架构：深读材料分三层

```mermaid
flowchart TD
    subgraph L1["第 1 层 · 单篇精读：把一篇读透"]
        A1["AlphaQubit 神经解码<br/>Bluvstein 逻辑处理器<br/>Schuff 自旋调参 · Nautrup 噪声适应码<br/>atommovr 重排 · Transformer 反馈 …"]
    end
    subgraph L2["第 2 层 · 问题线：多篇回答同一个问题"]
        B1["解码换芯片 / 换新数据<br/>误差率能否直接比 · 噪声变了比特加在哪<br/>反馈能制备也能存储吗<br/>读出该分时还是分组 · 暗图能判占据吗"]
    end
    subgraph L3["第 3 层 · 联网答卷对照：知识库帮在哪一步"]
        C1["七组对照实验<br/>找齐论文 → 直达原图 → 读准原图上的点"]
    end
    K["支撑：find_papers 检索 · knowledge.json 稳定 ID<br/>AGENT_GUIDE 读图指引 · 运行记录"]
    L1 -->|"精读提供可引用的图、分母和条件"| L2
    L2 -->|"问题线变成对照题面与预选论文"| L3
    L3 -->|"漏篇、错页、读图教训回流"| K
    K -->|"检索与指引改进后服务下一题"| L2
```

第 1 层的产出是“这篇论文在哪个图、用哪个分母、什么条件下得到这个数”。第 2 层把几篇放到同一个问题上，强迫对齐码距、噪声、训练预算和计分方式。第 3 层用同一款联网 GPT 做带库与不带库的对照，量出知识库究竟帮在找论文、找图还是读图。三层的教训都会写回[实践笔记](RESEARCH_PRACTICE.md)和 [Agent 指南](AGENT_GUIDE.md)。

## 九条脉络总览

```mermaid
flowchart LR
    subgraph 实验物理线
        T1["① 中性原子实验链<br/>成像→重排→编译→控制→解码"]
        T4["④ 自动实验<br/>调参·校准·主动测量"]
        T5["⑤ 测量反馈与振子<br/>制备·存储·Transformer"]
        T7["⑦ 低光成像读出"]
    end
    subgraph 纠错与解码线
        T2["② 神经解码<br/>有没有用→来不来得及"]
        T3["③ 码结构<br/>噪声变了比特加在哪"]
    end
    subgraph 交叉方法线
        T6["⑥ 量子储备池读出"]
        T8["⑧ Kimble 光子路线"]
        T9["⑨ 联网对照方法论"]
    end
    T1 -->|"Bluvstein 实验需要解码"| T2
    T3 -->|"码与噪声决定解码难度"| T2
    T5 -->|"反馈时序要求解码实时"| T2
    T4 -->|"调参终点靠成像判定"| T7
    T9 -.->|"对照题取自各线"| T2
    T9 -.-> T6
    T9 -.-> T7
    T8 -->|"节点与光子的接口视角"| T1
```

①—⑧ 按研究对象分线，⑨ 是横切的方法论线：它不复读论文，而是拿各线的问题去测量“知识库 + 联网 GPT”这套组合到底帮在哪一步。

## ① 中性原子实验链：五个方向在 Bluvstein 实验汇合

五个方向对应一次实验的信息流：相机给出占据图，重排决定每个原子搬去哪，编译把逻辑电路改写成操作，控制产生驱动，多轮测量交给解码器。这条链的汇聚点是 [Bluvstein 逻辑处理器精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md)：可重构阵列把重排、门操作、测量和**相关解码**放进同一台装置，d=5 表面码存储加原子丢失信息后每轮逻辑错误率 0.62(3)%。

| 环节 | 深读落点 | 已分清的边界 |
| --- | --- | --- |
| 成像 | [低光读出对照](comparisons/low-light-readout/kb-1.md)、[单光子 Bayesian 读出](../directions/imaging-readout/BAYESIAN_READOUT_COMPARISON.md) | 逐格单拍正确率、亮态比例、整阵成功率是三件事 |
| 重排 | [atommovr](ATOMMOVR_REARRANGEMENT.md)、[Tetris/FPGA 与 MMH](../directions/rearrangement/PAPERS.md) | 顺序次数、并行批次、各批最大位移之和分别计量 |
| 编译 | [自适应编译对照](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md) | 本地四族小电路短训练，与原文预算不同 |
| 控制 | [GHZ 反馈回路](../directions/control/README.md)、[六种优化器噪声对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md) | 合成目标、装置仿真与新真实实验分开 |
| 解码 | [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md)、[中性原子解码条件](NEUTRAL_ATOM_DECODING.md) | 见第②条线的完整脉络 |

这条链也是复现工作的主轴：[逐篇实现登记](../PAPERS.md)记录每篇做到了哪一步，[复现差距诊断](REPRODUCTION_DIAGNOSIS.md)解释模型、基线和预算的差。

## ② 神经解码线：从“有没有用”到“来不来得及”

这条线的问题层层递进，每一步都有一篇深读把条件钉死：

```mermaid
flowchart LR
    A["有用吗？<br/>AlphaQubit：Sycamore d=5<br/>比张量网络每轮错误率相对降 5.7%"] -->
    B["换芯片呢？<br/>QAdapt 免微调迁到 Willow<br/>收益主要来自码距 3"] -->
    C["换数据呢？<br/>固定解码器补 100 万条模拟记录<br/>实测改善但留出方式未写明"] -->
    D["学权重改了哪类错？<br/>训练 BP：总失败 7%→0.008%<br/>无标记逻辑错误反而增加"] -->
    E["来不来得及？<br/>Rapids 码距 19 判决<br/>末轮读出后 20.36 / 12.98 µs"]
```

- **起点**是 [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md)：大量模拟预训练加目标装置微调有效，但收益要连同训练规模、模型集成和强基线一起理解。
- **换芯片**：[四篇对照](QEC_CHIP_TRANSFER.md)里最近的换机研究只给了预测分数；冻结模型与目标适配模型在同一批实测上的端到端对照仍缺。
- **换新数据**：[三篇对照](QEC_ON_NEW_DATA.md)区分同芯片留出、独立采样和测试时改噪声率三种“新”。
- **学权重的机制**：[Liu 与 Poulin 精读](NEURAL_BELIEF_PROPAGATION.md)在同一校验图上比较普通 BP 与训练后 BP（L=8 环面码、X/Z 各 1%），下降主要来自纠完仍有告警的失败；测量本身出错时是否保留收益仍缺同码同基线的比较。[SAQ](NEURAL_DECODING_SAQ.md)把逻辑类别和结构化注意力接在这条线后面。
- **实时性**：码距 19 的 FPGA 设计跟得上每微秒一轮的输入，但量子机上实际施加反馈门的全程耗时仍缺实测。[吞吐与延迟拆分](GPT_NEW_QUESTIONS.md#解码器每微秒收一轮多久出判决)

## ③ 码结构线：噪声变了，比特加在哪里

[噪声适应表面码精读](NOISE_ADAPTED_SURFACE_CODES.md)是这条线的锚点：Nautrup 等让强化学习改造同一个 18 数据比特的环面码，纯 Z 擦除下把逻辑错误压到千分之一以下，随机加比特平均约 20 个，学会选位置后约 5 个，图 7 有一个只加 4 个的方案。往前接 [Zen 的容错态制备](CORE_TOPIC_COVERAGE.md#噪声有偏时表面码要加几个比特才能达到目标错误率)（按连通性选线路，图 7 同时给接受率与逻辑错误率），往后接两个对照：

- **误差率能不能直接比**：[四篇原图](QEC_ERROR_RATE_COMPARISON.md)说明每个百分数按几轮、哪种测量、什么分母得到，Google 与 AlphaQubit 共用一批 Sycamore 测量是少见的可直接对照情形。
- **手工线路的单故障盲点**：[七比特制备对照](comparisons/steane-preparation/README.md)里，Zen 的单辅助比特线路答对了核心问题，Lahiri 与 Marquardt 对未报警故障的逐一枚举却被四份联网答卷全部漏掉。

## ④ 自动实验线：换一台器件，程序还能自己调吗

三个终点不同的实验串起这条线：[Moon 的跨器件粗调](CROSS_DEVICE_DOT_TUNING.md)在两台同栅极设计器件上都找到了双量子点图样；[Schuff 的全链调参](AUTONOMOUS_SPIN_TUNING.md)在同一台器件上 13 次运行 10 次测到 Rabi 振荡，平均 38 小时只计成功次数；Guo 等的校准智能体 90 天执行 877 次，但论文没做同等任务的人工工时对照。三件并排正好说明：**跨器件跑完整条链仍缺实验**。支撑材料还有[主动测量的原图与回放](ACTIVE_QUANTUM_MEASUREMENT.md)和[六种黑箱优化器的噪声对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)。[内容盘点](CORE_TOPIC_COVERAGE.md#换一台器件自动调参还有效吗)

## ⑤ 测量反馈与振子线：读数既能制备，也能保护

这条线区分两种读数：制备福克态时读数告诉控制器腔里有几个光子；保护未知态时读数必须只给误差信息（奇偶性、网格偏移），不能碰逻辑信息。[振子反馈三份对照](comparisons/oscillator-feedback/new.md)把四篇摆在一起：Sayrin 的原子探针逐轮更新腔态估计，Sivak 用有限时长 SNAP 门做 RL 态制备，GKP 实验把平均信道保真度衰减时间做到 1.82 ms（同装置最佳裸比特的 2.27±0.07 倍），Puviani 用循环网络结合先前读数给纠错门参数（仿真）。[Transformer 反馈精读](TRANSFORMER_FEEDBACK.md)补上学习控制的另一端：PaQS 监督模仿专家、IR-DT 直接优化多体能量，v2 的训练目标不能用 v1 概括。[测量反馈与 GHZ](MEASUREMENT_FEEDBACK_GHZ.md)给出有限步修正的算例。

## ⑥ 量子储备池线：同样多的读出，分时还是分组

两个自旋储备池问题的深读叠在一起：Fujii 与 Nakajima（2017）回答“单组多读有没有上限”——五自旋模拟中读到约 10 次后收益已小，短期记忆容量约 20；Nakajima 等（2019）回答“分给谁”——等特征数下空间复用在几乎所有设置下相当或更好（平均记忆增益 2.11、NARMA5 平均误差比 0.39）。[四份联网答卷](comparisons/reservoir-readouts/README.md)之外，评阅还挖出两层原文没有直接写的东西：

- 同一组预测误差，正文一处写“降十倍”，另一处给最低比 0.15（约 6.7 倍），两处并排给读者。
- 图 7 右下有两个 NARMA2 点落在对角线下（时间复用反而更准）。用 arXiv 源包的矢量图逐点读数、再与附录图 A2 对照，把这两个点定位到 **5 自旋、τΔ=16 和 32**——正是 NARMA2 最占优的慢演化设置。[反例定位](comparisons/reservoir-readouts/counterexamples/README.md)

Mujal 等的六自旋在线测量模拟提醒硬件外推要谨慎：测量强度 10 时记忆明显下降。

## ⑦ 低光成像线：暗图里还剩多少可判的信息

[Bae 的实测](comparisons/low-light-readout/kb-1.md)给出锚点数字：每格约 4.45 个探测光子时，四特征分类器把逐格正确率从 93.68% 提到 96.25%；约 10.4 个光子时从 99.24% 提到 99.83%。Zhou 的重复测量回答另一件事——单帧难辨认时仍能估准亮态总比例；Winklmann 提供模拟的误报、漏报对照。四份答卷的共识是：跨论文的百分数不能按大小排名，先对齐光子预算、参考标签和误差定义。

## ⑧ Kimble 光子路线：信息怎样在节点与光之间转换

[Kimble 导读](KIMBLE_LAB.md)按六条主线组织：单光子量子性质、原子—光可控交换、远程量子存储、纳米光子结构、原子输运与精密测量。它补的是中性原子线不覆盖的一半：处理器内部怎么算之外，量子信息怎样在物质节点和传播光之间转换。[时间线与机制图解](KIMBLE_VISUAL_GUIDE.md)给出可缩放的三张图；[逐篇索引](KIMBLE_READING_INDEX.md)标明每篇的版本与实际阅读范围。原书目还有 42 条全文待补，出现新的全文来源再续。

## ⑨ 方法论线：七组联网对照量出了什么

这条线不复读论文，而是拿①—⑦的问题做对照实验：同一款联网 GPT，带库与不带库各答若干次，逐篇核对漏了哪篇、链接能否直达原图、图上的数读准没有。

| 对照题 | 量到什么 | 一句话结果 |
| --- | --- | --- |
| [七比特制备](comparisons/steane-preparation/README.md) | 找齐论文 | 四种答法都漏故障枚举那篇；检索记录要和最终答卷一起看 |
| [跨码块电路规模](comparisons/logical-circuit-scaling/README.md) | 引文层有没有用 | 六份都找齐两篇；一份仍把时空格点数写成逻辑比特数 |
| [振子反馈](comparisons/oscillator-feedback/new.md) | 拆问补查 | 拆成制备与存储两个目标后，两篇预选都进了候选 |
| [低光读出](comparisons/low-light-readout/kb-1.md) | 新旧库对照 | 四份都答对核心数；排名式比较被一致拒绝 |
| [答卷用到没有](comparisons/answer-coverage/README.md) | 材料修订后重答 | 修订后的带库答卷 2/2 用上预选论文并直达原图 |
| [储备池读出](comparisons/reservoir-readouts/README.md) | 读准原图 | 四份都漏图上的反例点；补看整页后 2/2 找到，矢量读数进一步定位参数 |
| [FPGA 重排计时](comparisons/fpga-rearrangement-timing/README.md) | 起点与终点 | 四份均找齐两篇并区分从占据图算计划和从图像处理启动到收齐搬运包，两组遗漏的数字不同 |

方法本身的演进也值得记住：从“找齐论文”到“链接直达原图”，再到“读准图上的点”——先让模型自己选页补看整页图像，再用矢量原图加附录对照反推散点的实验条件。这些做法已写进 [Agent 指南的读图段落](AGENT_GUIDE.md)和[实践笔记](RESEARCH_PRACTICE.md)。

## 各条线现在能回答什么、还缺什么

| 线 | 已能回答（举例） | 仍缺 |
| --- | --- | --- |
| ② 神经解码 | 训练后 BP 少错哪类错误（1/900）；换芯片后码距 3 的收益 | 端到端换机损失；测量出错时训练权重是否保留收益；反馈门全程实测 |
| ③ 码结构 | 纯 Z 擦除下学习选位比随机省约 15 个比特 | 错误位置未知时的统一比较仍按原文各自口径 |
| ④ 自动实验 | 同器件 13 次调参的成功条件与耗时口径 | 跨器件跑完整条自旋调参链 |
| ⑤ 反馈振子 | 制备与存储两种读数的区分；GKP 1.82 ms 的成立条件 | 真实装置上反馈全程的独立复测 |
| ⑥ 储备池 | 等特征数下空间复用的适用范围与反例条件 | 反例点上原文横轴数据不一致处，原文未解释 |
| ⑦ 低光读出 | 同一批暗图上换算法的收益 | 跨装置按光子预算对齐后的统一比较 |

更细的“还缺哪篇论文”见[内容盘点](CORE_TOPIC_COVERAGE.md)；每篇的实现与复现状态见[逐篇登记](../PAPERS.md)。
