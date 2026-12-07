# 自旋量子比特全自动调参：从零栅压到 Rabi 振荡

[自动实验总览](AUTONOMOUS_EXPERIMENTS.md) · [仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md) · [方法选择](METHOD_SELECTION.md) · [知识库](KNOWLEDGE_BASE.md)

Jonas Schuff、Miguel J. Carballido 等，**Fully autonomous tuning of a spin qubit**，Nature Electronics **9, 304–313 (2026)**，2026-02-02 发表，DOI [10.1038/s41928-025-01562-4](https://www.nature.com/articles/s41928-025-01562-4)。arXiv [2402.03931](https://arxiv.org/abs/2402.03931) 首版为 2024-02-06；下面数字采用正式版，不混用预印本。

更新日期：2026-11-06。已读正式版的方法、性能、讨论、Table 1 与 Extended Data Fig. 5，补充 S4 的代理指标及 S5 的阶段预算和扫描设置，以及作者代码 README、许可、流水线入口、mock 和 Rabi 分析；另核对 PMC 正式全文附件、作者当前主分支和最新数据版本，未逐项复核全部分类器训练。现已完成固定 chevron 示例、重复振荡与作者指定替代拟合、全部归档运行计时的离线重算；正式表映射和计时差异仍未解决。公开材料仍不足以重建 ED5 上排的器件仿真，详见[重算报告](../directions/control/SPIN_TUNING_COMPARISON.md)，不等同整篇论文仿真复现。

![从零栅压到看到 Rabi 振荡，中间怎样选路？ 寻找器件工作区，从输运观测估计边界 → 保留多个候选，以贝叶斯优化选择下一轮测量区域 → 逐级筛选和回溯，用后续读出与共振测量判断哪个候选可用 → 驱动自旋，由振荡数据确认和拟合 Rabi 频率。](assets/guide-autonomous-spin-tuning.svg)

## 1. 问题与背景

半导体自旋量子比特需要先把多栅器件调到合适的电荷、隧穿与读出条件，之后才能找到共振并驱动自旋。某个电流图“看起来像双量子点”只是中途目标，不能保证后续能读出和驱动。

作者研究 **Ge–Si 核壳纳米线中的空穴双量子点**，在约 **1.5 K** 用输运电流读出；九个底栅中的五个参与该双量子点。任务从栅压接地起步，依次找到双量子点、合适势垒、Pauli 自旋阻塞（PSB）与可驱动的工作点，最终观测 Rabi 振荡。[S1，器件及流程说明、Fig. 1]

这里的主要成果是自动完成一条长调参链，而不是报告高保真门或自动实现量子纠错。

## 2. 方法与直觉

作者把调参拆成阶段，每个阶段产生排序后的候选；下游失败可以回到上游换候选。候选组成搜索树，使算法不用在第一个看似可行的点上一直耗下去。GP、贝叶斯优化、CNN 与传统图像处理分别负责具体子问题，**不是一个端到端 RL 控制器**。[S1，方法与流程图；S3，`pipelines/from_scratch_to_rabi.py`]

| 阶段 | 输入与输出 | 方法为何这样安排 |
| --- | --- | --- |
| 找双量子点 | 多栅电压/电流测量 → 候选电荷稳定图 | 用 GP 近似导通边界并引导采样，再用图像模型判断双量子点特征，减少盲扫 |
| 调整势垒与候选区域 | 候选区域 → 更合适的隧穿/输运特征 | 用 BO 优化可测代理量，保留多个候选而非只保留最高分 |
| 找自旋阻塞 | 正负偏压、磁场与局部图像 → PSB 候选 | 通过定位、分类与进一步测量逐步排除假阳性 |
| 找读出与相干驱动 | PSB 候选、脉冲与频率扫描 → 共振/Rabi 数据 | 先优化可读出的工作点，再识别振荡；失败可回溯到别的候选 |

GP 是用少量观测估计边界或目标的代理模型；BO 决定下一次值得测的参数。它们的作用是减少昂贵测量，不是凭空给出未测区域的真实物理答案。

补充 S4 特别有用：valley current、相关电流比值等只是代理指标，不能完美预测最终读出，更不能直接解释为保真度。阶段间的可用性才决定一个候选是否真正有价值。[S2，S4]

## 3. 实验、预算与基线

固定开发后选定的超参数，作者在同一器件上进行了 **13 次**自动运行。各阶段有自己的采样量、候选数和回退规则，不是一个可概括为“总共几十次 BO”的实验。[S1，Performance；S2，S5]

| 预算位置 | 补充材料中明确的设置 | 如何理解 |
| --- | --- | --- |
| 初始探索 | 32 条 hypersurface rays，100 次 noise-floor 测量 | 射线上的采样和噪声测量属于前置工作，不能漏出成本 |
| Stage 2 | 15 个 BO 初始化图，再取 30 个图；每个偏压方向最多 10 个候选 | 图不是单个电流点；候选又会进入后续分支 |
| Stage 3 | 最多保留 5 个候选 | 筛选与回溯影响最终耗时 |
| Stage 4 | 15 次初始化后 30 次测量，最多 3 个候选；相关扫描范围 2.6–2.9 GHz、2–16 ns | 是阶段/分支预算，不能当作完整实验只测 45 次 |

正式版没有给出与人工、其他全流程自动调参方法在同一初态、同一器件和相同预算下的随机对照。文中人工调参需要周/月的背景说明不能换算为严格加速倍数。这里也没有统一的策略训练回合数；不同模型和阶段分别训练或调参，完整开发成本不能由最终 13 次运行还原。

## 4. 结果与成立条件

| 原文结果 | 条件与位置 | 不能据此推出什么 |
| --- | --- | --- |
| **10/13 次获得 Rabi 振荡** | 固定超参、同一器件；Performance | 不是跨器件成功率，也不是 100% 全自动成功 |
| 成功运行耗时 **22.8–79.2 h**，均值 **38 h**，中位 **34 h** | 仅 10 次成功；Table 1 | 不是全部 13 次的平均时间，也不是所有任务都三天内完成 |
| 3 次失败耗时 **56.0–94.9 h** | 找到 PSB，但未在预算内找到 Rabi；Performance | PSB 检测成功不能替代最终量子比特调参成功 |
| Table 1 的 Rabi 频率从约 **31±1 到 115±3 MHz** | 对各成功工作点的振荡拟合 | 频率和拟合误差不是门保真度及其置信区间 |

作者指出几乎全部时间用于测量。算法计算更快未必显著缩短端到端任务；更关键的是测哪些点、何时放弃当前候选，以及错误分类如何增加后续测量。[S1，Performance/Discussion]

## 5. 局限与仍需明确的条件

“从零栅压开始”不等于没有先验。流程使用了 lever arms 的数量级、`g > 0.5` 与预期 Rabi 频率约 30–250 MHz 等先验，超参数也来自开发阶段。迁移到其他器件或读出方式时，这些假设是否有效需要重新判断。[S1，方法；S2，S5]

13 次重复主要说明这一器件和这一流程的可行性；尚不能量化器件间、跨天漂移及不同平台上的稳定性。代理指标与下游成功的关系不完美，也没有完整消融把每个模块的贡献单独分离出来。开发期调参/训练与最终测试的全部成本，在本轮已读材料中尚未重建。

## 6. 作者代码与复现路径

固定阅读提交为 [`ea95449327b9e1843d349753211549865055b3e9`](https://github.com/oxquantum-repo/fully-autonomous-tuning/tree/ea95449327b9e1843d349753211549865055b3e9)，仓库主许可为 **MIT**。README 要求 Python <3.12，并额外安装仓库中的 `bias_triangle_processing` 与 `qcodes-addons`。完整入口是 [`pipelines/from_scratch_to_rabi.py`](https://github.com/oxquantum-repo/fully-autonomous-tuning/blob/ea95449327b9e1843d349753211549865055b3e9/pipelines/from_scratch_to_rabi.py)，设备连接由 `experiment_control/init_basel.py` 等处理。[S3]

作者 [Zenodo 17745220](https://zenodo.org/records/17745220) 的公开元数据说明归档包含自动调参运行数据、配置、模型与训练数据；`FullyAutonomousTuningData.zip` 为 314,431,765 bytes，约 314 MB。README 所写 concept DOI `10.5281/zenodo.17745219` 与版本 DOI `10.5281/zenodo.17745220` 指向不同层级，不是冲突。归档已下载并核对大小和 MD5，提取测量数据库并读取指定运行状态；未运行分类器训练或完整调参流水线。[S3–S4]

本轮原样执行 `demonstrations/Rabi chevron analysis.ipynb` 的固定 GUID 示例：双通道电流经作者 PCA 投影，再沿脉冲时长做 FFT，在全部磁场与非零频率中选择功率最大格点。这与 `spin_physics_stages.py` 的 `determine_candidates` 相符；代码没有另加“最小频率”的筛选。本地结果与作者缓存输出一致。实际采样间隔与作者频率轴约定有小幅差异，另列补充，不改变原输出或共振磁场；精确数值、图、环境和命令集中在[重算报告](../directions/control/SPIN_TUNING_COMPARISON.md)。

追加批次按 `All qubits found.ipynb` 完成 13 组重复振荡和 2 组替代拟合；两组重复拟合无法估计协方差，作者缓存亦如此。沿 `Tuning times and locations.ipynb` 重算全部 13 次运行，成功均值 40.20 h 与缓存一致，但正式版为 38 h。频率、栅压与耗时不能逐行对应正式 Table 1，不能据频率接近认定复现。方法、失败输出、正式表和缺少的映射都集中在重算报告，原文结果仍按上节引用。

需要分别保留三个范围：

- **作者数据离线分析**：重绘或重新运行分类/拟合，有明确的公开入口。
- **演示流水线**：`mock_data.py` 提供带噪 Lorentzian 与衰减余弦等曲线，适合说明框架，不是端到端量子点物理模拟。
- **完整设备闭环**：需要仪器适配；部分 MindFoundry 优化调用需 key，README 说明 demo 不需要该 key。

本项目不要求硬件复现。Extended Data Fig. 5 上排含仿真、下排为实测。补充 S5 能提供 Stage 4d 的 40 个磁场点、0–45 ns 与标称 1 ns 分辨率，以及 Stage 4e 的 5 次重复等测量设置，**仍未找到上排器件响应的生成方程/代码、完整参数和原始数组到图的映射**。磁场到失谐、驱动设置，以及是否包含退相干、噪声和读出映射等约定均不能凭常见 Rabi 模型补入。[S1–S3]

2026-11-06 补查中，PMC 全文附件仅列补充 PDF，未列独立 Source Data；GitHub main 仍为上述固定提交，release 列表为空；Zenodo 只有一个公开版本，latest 仍指向已下载归档。ZIP 目录没有 Python/Notebook 生成脚本，已读对象未能对应 ED5；这不等于逐个排除了所有归档对象。OPX/QUA 示例是控制波形模拟，mock 和拟合函数也未被确认用于生成 ED5。[S1–S4]

因此可交付范围为指定作者数据的离线重算及差异说明，**ED5 同条件仿真仍未完成**。原文 13 次完整运行的成功率与耗时是实测目标，未找到对应的端到端仿真任务；不把继承的成功标签、mock 演示或缺设备当成仿真结论。详细已知参数、查找范围和缺项集中在重算报告，本次没有新增训练或重复计算。

## 7. 与现有研究的联系

本文的参考文献 21 给出了互补的器件比较。Moon 等人在两台同设计的 GaAs 器件上重复搜索双量子点区域，终点是电流图出现可辨认的输运特征。这里的 10/13 则回答同一台 Ge–Si 器件多次运行能否达到 Rabi 振荡。[双器件粗调的结果](CROSS_DEVICE_DOT_TUNING.md#两台器件的粗调结果) · [参考文献 21](https://www.nature.com/articles/s41928-025-01562-4#ref-CR21)

它给[优化器对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)补上“搜索之外”的一层：一个阶段推荐了好参数，下游仍可能失败；候选保留、回溯与阶段预算会决定完整任务效率。与 [k-agents](K_AGENTS_LAB_AUTOMATION.md) 相比，这篇把更多决策写成领域专用流程；是否需要 LLM，要看未知的是实验步骤还是参数。

对[本地 GHZ 研究](MEASUREMENT_FEEDBACK_GHZ.md)，可借鉴的是区分代理奖励与最终目标、保留失败分支。本文没有研究相同的连续测量反馈任务，不能用 Rabi 调参结果解释或覆盖已有训练停滞。

### 来源

- **S1 正式正文**：[出版社](https://www.nature.com/articles/s41928-025-01562-4)；[作者实验室 PDF](https://zumbuhllab.unibas.ch/fileadmin/user_upload/zumbuhllab/Publications/2024/SchuffCarballido_NatureElectronics_AutonomousTuning.pdf)；[PMC 正式全文与附件列表](https://pmc.ncbi.nlm.nih.gov/articles/PMC13035472/)。本页采用正式版 Table 1、Performance 和 ED5，不采用文件目录年份判断版本。
- **S2 补充材料**：[作者实验室 PDF](https://zumbuhllab.unibas.ch/fileadmin/user_upload/zumbuhllab/Publications/2024/SchuffCarballido_NatureElectronics_AutonomousTuning_SUPP.pdf)，重点 S4/S5；2026-11-06 补读 Stage 4d/4e 测量配置。
- **S3 作者代码**：[固定提交](https://github.com/oxquantum-repo/fully-autonomous-tuning/tree/ea95449327b9e1843d349753211549865055b3e9)，原样执行 Rabi Notebook cell 1–2；追加直接复用作者 PCA、振荡拟合及计时函数，按两个汇总 Notebook 的固定 cell 重建调用顺序；完整流水线仍只静态阅读。2026-11-06 核对 [branches](https://api.github.com/repos/oxquantum-repo/fully-autonomous-tuning/branches)、[releases](https://api.github.com/repos/oxquantum-repo/fully-autonomous-tuning/releases)，并检查 OPX 模拟与 mock 的用途。
- **S4 作者数据**：[Zenodo 固定版本](https://zenodo.org/records/17745220)及[公开元数据](https://zenodo.org/api/records/17745220)，归档已下载，数据库和指定归档状态用于共振定位、重复/替代拟合及计时；正式表行到测量 GUID 的完整映射尚未恢复。2026-11-06 核对 [versions](https://zenodo.org/api/records/17745220/versions)、[latest](https://zenodo.org/api/records/17745220/versions/latest) 与 ZIP 文件目录；[首批来源与许可](../directions/control/data/spin-tuning-zenodo-17745220/SOURCE.json)，追加读取范围见重算报告和运行记录。
