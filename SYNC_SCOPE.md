# 研究资料公开范围

![公开库里怎样找到实现和一手材料？ 查实现，从逐篇登记进入方向脚本和运行报告 → 定位公开代码，用源码和指标文件核对实现条件。另一路从查原文，从 Kimble 题录或书目进入来源清单 → 定位出版来源，按版本访问作者或出版机构的入口。](figures/sync-scope.svg)

[仓库首页](README.md#公开范围)说明已收录的研究材料。Kimble 全文取得记录描述研究时的阅读档案；可从[来源清单](research/quantum-paper-lab/references/kimble/FULLTEXT_STATUS.md)访问出版机构与作者链接。

## 2026 年 12 月 29 日的光学参数估计

[Anteneh 图 5 的八次重新选模](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_SEEDS_COMPARISON.md)收录训练和比较代码、全部搜索记录、两个异常的回放结果及七组逐档比较。原代码、权重和数据由作者仓库及 Zenodo 获取。七组中四组在多数档更准，平均误差均高于单网，整篇仍为部分复现。累计登记 133 篇，完整复现 55 篇、部分复现 52 篇，共 [925 条运行](research/quantum-paper-lab/catalog/runs.json)。[逐篇进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#本次变更)

## 2026 年 12 月 29 日的四元神经解码

[Miao 等的四元神经解码](research/quantum-paper-lab/directions/qec/MIAO_BP4_COMPARISON.md)收录图 6–10 的曲线读数、训练与评测实现、各类计数和对照。原作者代码、矩阵和权重由固定版本获取。冗余校验和利用简并性两项得到支持，18 轮模型相对优化基线的部分优势未能重现。累计登记 133 篇，完整复现 55 篇、部分复现 52 篇，共 [924 条运行](research/quantum-paper-lab/catalog/runs.json)。[逐篇进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-29-日的四元神经解码)

## 2026 年 12 月 29 日的置信度转交实验

[旋转表面码的置信度转交实验](research/quantum-paper-lab/directions/qec/CONFIDENCE_GATE_COMPARISON.md)收录 43 个模型的训练轨迹、对照代码和各项结果。训练调用固定版本作者仓库，未分发原仓库或检查点。阈值提高后五次重训都能减少错误，但未同时复现表 2 的准确率和转交量。研究目录累计 132 篇，完整复现 55 篇，部分复现 51 篇，共 [923 条运行记录](research/quantum-paper-lab/catalog/runs.json)。[逐篇进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-29-日的置信度转交解码)

## 2026 年 12 月 29 日的收录范围

[量子重复码的神经解码基准](research/quantum-paper-lab/directions/qec/REPETITION_NEURAL_COMPARISON.md)收录独立训练和评测代码、五组实验、原文参考点与全分布计算。四个码距下，匹配的平均逻辑错误率为 4.12%、1.38%、0.34%、0.02%，12 组比较都低于神经网络。按轮输入和扩充样本有益。单条调用时匹配最快。 含推断设置，作者未确认。两种训练划分都保留。p=0.01 匹配错 3/30000，原文为 0。计时用 Apple M6，d=5 额外批量对照发生反转，未确认稳定的批量优势。 研究目录累计 131 篇，完整复现 55 篇、部分复现 50 篇，共 [922 条运行记录](research/quantum-paper-lab/catalog/runs.json)。[逐篇进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-29-日的重复码)

## 2026 年 12 月 28 日的收录范围

[Arlt 等的非局域光子门](research/quantum-paper-lab/directions/control/NONLOCAL_GATES_COMPARISON.md)收录 13 张彩色图的数值转录、原图读取程序、仿真和测试。90 个基输入在每路一个光子的条件下全部符合，直接串接时如何排除错误占据仍未决。未分发原文 PDF 和第三方源码。累计登记 130 篇，完整复现 54 篇、部分复现 50 篇，[运行记录](research/quantum-paper-lab/catalog/runs.json) 921 条。[逐篇进度](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-28-日的非局域光子门)

### 晚间的五篇核对

[Anteneh 图 5a 的胜出档数](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_MAJORITY_COMPARISON.md)沿用两批各 40 万条模拟轨迹。固定作者模型在两批中均胜出 33/40 档。三组重训在留出测试中胜出 17、17、13 档。估计测试抽样误差后，第三组仍无法达到多数。整篇维持部分复现。登记共 129 篇，累计 54 篇完整、49 篇部分复现，共 [920 条运行记录](research/quantum-paper-lab/catalog/runs.json)。[本轮五篇的对照和资料缺口](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-28-日晚的五篇核对)

### 凌晨的八篇对照

[八篇新增对照](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-28-日凌晨的八篇对照)均通过 Codex Astra 逐篇评审，仍归部分复现。五个方向共登记 129 篇，103 篇已有仿真成果，其中 54 篇完整复现、49 篇部分复现。另有 24 篇缺少条件、2 篇为背景或综述。[运行记录](research/quantum-paper-lab/catalog/runs.json)增至 919 条。

本次更正了 [Liu–Poulin 图 2 的解码统计](research/quantum-paper-lab/directions/qec/NBP_SECTORS_COMPARISON.md)。旧报告的 0.32338% 是两侧失败率的平均值，按独立噪声模型推算，至少一侧有标记失败的比例约为 0.64571%。旧逻辑检查还漏掉一个方向。原始残差未留存，无法恢复准确的总失败率。此次保留旧记录，并提供修正后的代码、BP 分层复算和测试，尚未用修正版重训 NBP。

## 2026 年 12 月 27 日的收录范围

[Nakajima 等的空间复用量子储备池](research/quantum-paper-lab/directions/control/NAKAJIMA_MULTIPLEXING_COMPARISON.md)完整复现（含推断设置，作者未确认）：图 3B 三种 V 的记忆容量严格随阶数上升，V=1、V=5 各阶在 10–15% 内吻合原文，图 5 的 NARMA 5/10/15/20 全部 V 下随阶数下降，记忆函数与附录 B 的 ESN 参照吻合；保留 V=25 记忆容量偏高约 25–30% 等差异，经 codex astra 评审修正后确认。

[Wise 等的 LSTM 噪声谱提取](research/quantum-paper-lab/directions/control/WISE_SPECTROSCOPY_COMPARISON.md)与 [Liu–Poulin 的神经置信传播解码器](research/quantum-paper-lab/directions/qec/NBP_DECODERS_COMPARISON.md)首次部分达标：前者的 1/f 与 Lorentzian 两类 δ 近似误差 9.11%、27.34% 对原文 10.2%、28.4% 一致，拉伸指数类的谱生成方式未解决；后者自检 7.04% 对原文约 7%，训练后总失败率降两个数量级但终值差约 60 倍。三篇复现均随库提供判据、脚本、测试和逐点结果。

[Schuld 等的量子干涉分类器](research/quantum-paper-lab/directions/control/SCHULD_POPULATION_COMPARISON.md)追加与 Iris 数值无关的 Gram 秩下界：固定四维实单位向量做 u⊗u 复制编码后，普通随机划分的平均接受概率至少 0.621212，数学上排除原表 0.50。穷搜作者材料（arXiv 源包、EPL 附件、合著者本科论文仓库、Medium 教程、数据归档平台）均无表 II 生成程序。[重复编码频谱](research/quantum-paper-lab/directions/control/SCHULD_ENCODING_COMPARISON.md)核对作者仓库 figures 与 notebook checkpoint，无可追溯的原图训练记录。[Deutsch 等的“约千倍”](research/quantum-paper-lab/directions/qec/DEJMPS_STOPPING_COMPARISON.md)取得 1998 勘误全文（仅补协议出处引文）并核尽版本渠道：固定十轮上界 3.273340 排除紧邻读法，首达 F≈0.90 在 A=0.55 得 1049.24，是唯一接近 0.5 的自洽解释。

[五个方向的 129 篇实现登记](research/quantum-paper-lab/PAPERS.md)对应 [911 份指标](research/quantum-paper-lab/catalog/runs.json)。按论文去重，103 篇已有仿真成果，54 篇完整复现，49 篇部分复现。其余 24 篇缺少条件，2 篇是背景或综述。本轮经验（约数主张先用解析上界排除读法、Gram 秩下界、作者仓库排查边界）记入[复现经验](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md)。

## 2026 年 12 月 23 日的收录范围

[Schuld 等的量子干涉分类器](research/quantum-paper-lab/directions/control/SCHULD_POPULATION_COMPARISON.md)仍为部分复现。期刊表 2 说 Iris 第 2、3 类的错误率从 7% 降至零。固定全体标准化，等概率抽取测试集，先做二阶映射使平均错误率提高约 2.01–2.05 个百分点。

[Sanders 等的微波 SNAP 控制](research/quantum-paper-lab/directions/control/SNAP_SEEDS_COMPARISON.md)维持初版完整仿真复现。固定五个训练种子后，4–8 位的 20 次相邻比较都降低了门误差。4 位均值为 0.008267，仍有一次高于 0.01。位宽与保真度定义含推断，作者未确认。

[Lahiri 与 Marquardt 的容错电路](research/quantum-paper-lab/directions/qec/LAHIRI_TOOLS_COMPARISON.md)仍为部分复现。作者七次搜索的末代，三项容错代价都为零时，工具组电路浅 4–18 层。独立仿真确认其中一条 20 层电路通过 670 种单故障检查，未独立重跑智能体搜索。

[Schier 等的离子搬运](research/quantum-paper-lab/directions/compilation/RLIONS_DEADLINE_COMPARISON.md)仍为部分复现。表 II 的 100 道 6 比特电路中，有 60 道连最快的搜索批次也赶不上同题启发式。给每题至少 1 秒后，5,000 次重排都能按时交出更短方案。50 比特的限时降幅仍未知。

[Anteneh 的量子参数估计](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_HOLDOUT_COMPARISON.md)仍为部分复现。用 40 万条新轨迹测试，作者集成在 40 个失谐点中有 33 个更准。三组重训均能在多数点抵抗标签噪声，胜过单网的却只有 17、17、13 个点。

[Fujii 与 Nakajima 的量子储备池](research/quantum-paper-lab/directions/control/FUJII_PHASE_COMPARISON.md)仍为部分复现。图 4c 的混沌案例中，未越界的六量子位模型画出了外轮廓，但漏掉目标经过的部分区域。

[Nie 等的 GHZ4](research/quantum-paper-lab/directions/control/GHZ_POLICY_COMPARISON.md)在互换整条动作后，五批保真度差的区间都含零。[Lee 与 Chae 的光镊重排](research/quantum-paper-lab/directions/rearrangement/PPO_POLICY_COMPARISON.md)按最大概率选动作时四支都未成功，改为抽样后，均匀随机也能完成 973/1,000 例。两篇仍缺原训练设置。[Sivak 等的纠错训练](research/quantum-paper-lab/directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md)在先导组逐码距保持参数越多学习越慢，固定灵敏度组出现反向结果，仍为部分复现。 本批附上本地训练的 GHZ4 和四支光镊策略推理参数，可脱离原始训练目录复跑。

[Sanders 初版](research/quantum-paper-lab/directions/control/SNAP_STUDENT_COMPARISON.md)按核心仿真结论计入完整复现，**含推断设置，作者未确认**。4 位首轮 0.010273，五次均值 0.008267。[Reinschmidt 磁光阱控制](research/quantum-paper-lab/directions/control/MOT_PAIRED_COMPARISON.md)列为部分复现。固定噪声分别比较反馈和转冷时机，仍缺持续学习对照。

[五篇量子计算与 AI 论文的重判](research/quantum-paper-lab/docs/AI_REVIEW_20261221.md)均保留部分复现。Hu 的 BB144 网络在指定噪声下错误率约为基线的 1/19.60，但跨尺寸阈值排序反转。Anteneh 的集成模型两次重训在全部 40 档满足抗噪要求，三次均未在多数点胜过单网。

[Kuzmanović 等，抗失谐量子门](research/quantum-paper-lab/directions/control/ROBUST_QUTRIT_COMPARISON.md)仍为部分复现。旧计分把六段不连续的频点合成 45.4 MHz，现已更正。三能级续训后，论文给出的区间内仅 51/384 个采样点超过 99%。

[Schier 等，强化学习离子搬运](research/quantum-paper-lab/directions/compilation/RLIONS_QV_COMPARISON.md#50-比特的限时实测)仍为部分复现。50 比特的 100 题上，本地学习组全部按时完成，比原文启发式少走 13.226%，冻结权重后少走 11.875%。作者 RLIonS 最终方案少走 36.286%，其限时降幅未知。

[Anteneh，量子参数估计](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md)按 v4 重做 9 组模型搜索。作者权重重现图 9 的 40 个点。时间抖动下 2 组集成优于单网，1 组训练失败。标签噪声下 3 组平均误差均为单网更低。仍为部分复现。

[Peters 等，单原子冷却](research/quantum-paper-lab/directions/control/PETERS_V1_COMPARISON.md)初版按核心结论计入完整复现。沿用 76.8 万回合，图 4 仿真网络在 30 个可比点上均比微分器冷却更快。光子数扫描的平均留存率低 0.91 个百分点，原图低 1.31 个百分点。两侧峰值阻尼约为微分器的两倍。

[五个方向的 120 篇实现登记](research/quantum-paper-lab/PAPERS.md)对应 [839 份指标](research/quantum-paper-lab/catalog/runs.json)，其中 809 项另有运行说明。按论文去重，94 篇已有仿真成果，23 篇完整复现，71 篇部分复现。其余 24 篇缺少条件，2 篇是背景或综述。[累计进度和本次修订](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md)逐篇列出通过的图表、偏差、推断设置和复跑入口。

- [Anteneh 新版复跑说明](research/quantum-paper-lab/directions/imaging-readout/results/ensemble-selection-20261221/protocol.md)列出依赖、原始材料和失败条件。公开代码、选模历史和逐点比较，不随库分发原始训练数据、作者权重或论文图片。
- Peters 附上原图数值、作者统计与本次仿真汇总、脚本和逐点比较。作者代码、权重与未压缩的分块轨迹由[复跑说明](research/quantum-paper-lab/directions/control/results/peters-v1-20261220/protocol.md)指向来源或给出生成方法。
- [745 个实验入口](research/quantum-paper-lab/catalog/experiments.json)中有 743 个入口的脚本随库提供。两个 Auctopus 入口从指定上游版本运行。各方向的依赖、许可和来源见相应目录的 README 和 THIRD_PARTY。
- [热囚禁原子单光子源](research/quantum-paper-lab/directions/control/DUAN_HOT_COMPARISON.md)附 arXiv 源包的矢量坐标、式 (20)–(23) 精确积分和噪声对照。图 2–5 图注未写的驱动峰值比与显示比例 √（T/255）为推断设置，作者未确认。
- [全尺寸重算](research/quantum-paper-lab/directions/imaging-readout/DETECTION_REPLAY_COMPARISON.md)附 1,440 帧种子和哈希、逐曝光统计、六种参数的逐帧错分数。离线复核用 NumPy 和 SciPy。重新生成图像需要固定版本的上游模拟器、相机配置、FFTW3 和 scikit-image，平台变化可能导致哈希不同。
- [宽带传态](research/quantum-paper-lab/directions/control/BROADBAND_CAVITY_COMPARISON.md)、[猫码](research/quantum-paper-lab/directions/qec/CAT_NETWORK_COMPARISON.md)和 [BDSW 三方共享](research/quantum-paper-lab/directions/qec/BDSW_SHARING_COMPARISON.md)可用 Python 3.11 标准库复跑。随库提供原图坐标、已有概率算法和双向提纯产率，分别用于曲线比较、独立核算和式（48）下界对照。
- [Sivak 图 5c 的两批小 P 训练](research/quantum-paper-lab/directions/qec/SIVAK_SENSITIVITY_COMPARISON.md)附 12 组逐轮记录、解码计数和复算代码。重新训练需按说明另取三个上游模块。
- [Sivak 图 5c](research/quantum-paper-lab/directions/qec/SIVAK_TRANSFER_COMPARISON.md)、[AtomMovr 表 1](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_ORDER_COMPARISON.md)和[成像方差](research/quantum-paper-lab/directions/imaging-readout/DETECTION_EXCESS_COMPARISON.md)附原文比较、复算脚本和测试。
- [Deutsch 图 2 与提纯倍率](research/quantum-paper-lab/directions/qec/DEJMPS_POOLS_COMPARISON.md)和[Duan、Wang 与 Kimble 图 3D](research/quantum-paper-lab/directions/control/NEUTRAL_CONTINUUM_COMPARISON.md)附原图比较、解析界、程序和测试。
- [Zhou 图 3](research/quantum-paper-lab/directions/imaging-readout/ZHOU_EM_COMPARISON.md)含 CC0 的五份图表输入及公开数据重算。[Peters 图 4d](research/quantum-paper-lab/directions/control/PETERS_OPERATIONS_COMPARISON.md)附运算量估算。
- [GraphQEC 全部颜色码的网络与基线](research/quantum-paper-lab/directions/qec/GRAPHQEC_NETWORKS_COMPARISON.md)收录网络推理代码、分块摘要和对照图。权重从作者发布页取得。
- [Zhou 图 4](research/quantum-paper-lab/directions/imaging-readout/ZHOU_RAMSEY_COMPARISON.md)含 CC0 作图表和独立拟合。[猫码阈值](research/quantum-paper-lab/directions/qec/CAT_SYNDROMES_COMPARISON.md)与[光子计数](research/quantum-paper-lab/directions/control/DUAN_DETECTOR_COMPARISON.md)附分组与筛选规则的逐项比较。
- [鲁棒量子门图 6 的驱动相位与波形误差](research/quantum-paper-lab/directions/control/ROBUST_AREA_COMPARISON.md)固定波形通过 59/179 点，共同调整相位至多 62 点，逐条独立调整至多 94 点。
- [SNAP 1–8 bit QKeras 量化](research/quantum-paper-lab/directions/control/QUANT_SNAP_COMPARISON.md)在独立 QKeras 0.9.0 环境完成 PTQ 与 50 轮 QAT：1–3 位 >0.01 定性一致，4–8 位未达原文 <0.01。[鲁棒门三能级续训与 20 ns DRAG](research/quantum-paper-lab/directions/control/ROBUST_QUTRIT_COMPARISON.md)已按含零连续段修正，随库提供十组原始曲线和重算方法。[Yan d5/10万 MLP 三种子](research/quantum-paper-lab/directions/qec/NEURAL_DECODERS_COMPARISON.md)最终集平均 LER 9.790%，对同批 MWPM 1.468%，原文图 3a 约 7.1%。
- [Kimble 图 4 虚线与两只滤波腔](research/quantum-paper-lab/directions/control/QND_PAIR_COMPARISON.md)原设计的频变角对固定角虚线只通过 10/117 点。固定 −π/4 入射后，7 个框内点便能排除任意两个无损滤波腔。
- [Sivak 图 5c 的码距效应](research/quantum-paper-lab/directions/qec/SIVAK_DISTANCES_COMPARISON.md)三档的散点斜率均随码距增大而总体下降。P=10 时，从码距 13 到 15 的变化随筛点而变，在 −6.43% 至 +2.56% 之间。
- [AtomMovr 图 5c 的规模效应](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_SCALE_COMPARISON.md)从 4 到 144 个位点，NaiveParHung 成功率本地下降 90.4 个百分点，原作下降 93.7 个百分点。两种算法的首末变化分别检验，基线的 Holm 校正 p=0.016。逐档 12 项校正后均未拒绝。
- [Lougovski 图 12 的完全可分混态](research/quantum-paper-lab/directions/control/W_COHORTS_COMPARISON.md)四个未决点中，R=0.3 和 0.4 与原图相容，R=0.1 排除。按输出端单臂损耗模型，九点合计三处相容、五处排除、一处未决。
- [Peters 图 4c 的幸存者与测试误差](research/quantum-paper-lab/directions/control/PETERS_SURVIVAL_COMPARISON.md)重训曲线仍有 97/100 点通过。三个超差点都以幸存者构成差异为主，初始时刻共同幸存者的能量差为零，全部幸存者相差 −12.022 μK。
- [Zen 图 21 两个面板的拟合权重](research/quantum-paper-lab/directions/qec/ZEN_WEIGHTS_COMPARISON.md)仅两条五比特电路各自存在可行正权。每种码的全连接与网格电路均无法共用一组权重匹配两个面板。
- [Zhou 图 3a 的 Rabi 频率和振幅](research/quantum-paper-lab/directions/imaging-readout/ZHOU_RABI_COMPARISON.md)200 ms 阈值组的频率为 24.964190 kHz，作者参数表为 24.964191 kHz，预印本为约 25.1 kHz。振幅 0.870782 符合正文约 0.87。
- [GraphQEC 表 1 的 BB144 网络首批解码](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB144_COMPARISON.md)前 4,000 次有 12 次出错、51 个错位，每逻辑位每周期错误率为 0.000088628，论文为 0.0000955。
- [Colmenarez 旋转 ME d=11 一手核查](research/quantum-paper-lab/directions/qec/COLMENAREZ_PLUS_COMPARISON.md)直接读取作者压缩包，确认电路与表 1 一致、示例误差棒多除了 √N。
- [Zen 图 9b 查表规则核查](research/quantum-paper-lab/directions/qec/ZEN_SURFACE17_COMPARISON.md)证明任意 4 位 Z 查表下界均高于原图 19/20 点；[Yan d3 MLP 量化与剪枝诊断](research/quantum-paper-lab/directions/qec/NEURAL_DECODERS_COMPARISON.md)补入 W8/W4 与 80% 剪枝结果。
- [GraphQEC 图 S1 码距 7 追加采样](research/quantum-paper-lab/directions/qec/GRAPHQEC_D5_COMPARISON.md)合并 40 万次后进入首发容限；[Colmenarez 三处临界点各追加 5000 万次](research/quantum-paper-lab/directions/qec/COLMENAREZ_PLUS_COMPARISON.md)中两处进入容限，旋转 ME d=11 仍略超。
- [GraphQEC BB72 和 BB144](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB72_COMPARISON.md)附分块计数、推理与基线脚本、停止规则重放和比较图；BB72 BP-OSD 追加 32 万次后，合并 40 万次按整次统计进入容限。
- [GraphQEC 的两列颜色码基线](research/quantum-paper-lab/directions/qec/GRAPHQEC_BP_COMPARISON.md)包含 24 份新的分流计数、配置摘要、生成脚本和标准库复算入口。
- [Deutsch 图 2](research/quantum-paper-lab/directions/qec/DEJMPS_BELL_COMPARISON.md)等 2 项比较附代码、结果与测试。原图与补充的全域约束分列。
- [MEK 测量分支](research/quantum-paper-lab/directions/qec/MEK_POSTSELECTION_COMPARISON.md)、[BDSW 码字](research/quantum-paper-lab/directions/qec/BDSW_LOGICAL_COMPARISON.md)等 6 项对照含 Python 3.11 标准库入口、输入、比较表与测试，保留原条件下的偏差。论文原文和作者工程见各自来源。
- [GraphQEC 码距 5 和图 S1](research/quantum-paper-lab/directions/qec/GRAPHQEC_D5_COMPARISON.md)含分块计数、论文坐标、阈值拟合输入和对照图。重新采样另需指定提交的作者工程、首发权重和数据，离线复算与本次五篇控制方向对照可用 Python 3.11 标准库。
- [GraphQEC 表 1 的历史版本与电路对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_VERSIONS_COMPARISON.md)可由标准库从预测表重算。重新生成需另取作者仓库、Stim 和三版 ldpc。
- [原子检测图 10、11 的拟合窗口](research/quantum-paper-lab/directions/imaging-readout/DETECTION_APERTURE_COMPARISON.md)使用 NumPy 1.26.4 和已归档的统计量复算，绘图另用 Matplotlib。从头生成图像需要原生模拟器和与归档一致的随机数实现。
- [原子检测图 4、5 的背景对照](research/quantum-paper-lab/directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md)使用已归档的点扩散函数，依赖 NumPy 1.26.4、SciPy 1.12.0 和 threadpoolctl 3.6.0，绘图另用 Matplotlib。
- [原子检测图 5–11](research/quantum-paper-lab/directions/imaging-readout/DETECTION_HALF_COMPARISON.md)含作者作图表的数值摘录和仿真分数压缩档。离线重算使用 Python 3.11 和 NumPy 1.26.4，制图另用 Matplotlib。重新生成图像还需外部模拟器、公开配置及 Wei 投影库，见报告。[干涉仪](research/quantum-paper-lab/directions/control/QND_ELLIPSES_COMPARISON.md)、[中性原子门](research/quantum-paper-lab/directions/control/NEUTRAL_SAMPLING_COMPARISON.md)和[两层猫码](research/quantum-paper-lab/directions/qec/CAT_CONCATENATED_COMPARISON.md)可用 Python 3.11 标准库复跑。
- [Boozer 双偏振模型](research/quantum-paper-lab/directions/control/BOOZER_MODES_COMPARISON.md)附论文曲线坐标和 32 条轨迹计数。计算使用 NumPy 1.26.4、SciPy 1.12.0，绘图使用 Matplotlib，重新读取 PDF 需 Poppler。[MEK 图 8](research/quantum-paper-lab/directions/qec/MEK_IDENTITIES_COMPARISON.md)、[Deutsch 式（11）](research/quantum-paper-lab/directions/qec/DEJMPS_CHSH_COMPARISON.md)和 [QRM 单向匹配](research/quantum-paper-lab/directions/rearrangement/QRM_SUPPLY_COMPARISON.md)均可用 Python 3.11 标准库重算。
- [Zen 图 21](research/quantum-paper-lab/directions/qec/ZEN_SURFACE_LAYOUTS_COMPARISON.md)附门序、读图坐标和逐点计数。仿真使用 Stim 1.16.0 及 NumPy 1.26.4，绘图另需 Matplotlib。从论文源图重新读取坐标时还需 Poppler 和 Pillow。
- [Codex Astra 独立复核](research/quantum-paper-lab/directions/qec/ASTRA_ZEN_REVIEW.md)：覆盖 [Zen 图 9b](research/quantum-paper-lab/directions/qec/ASTRA_ZEN_REVIEW.md)、[Colmenarez 图 S4](research/quantum-paper-lab/directions/qec/ASTRA_COLMENAREZ_REVIEW.md)与 [AtomFlow 时序缺口](research/quantum-paper-lab/directions/rearrangement/ASTRA_ATOMFLOW_REVIEW.md)，从整组曲线相容性排除多种单点解释。
- [AtomFlow 100 MHz 重排核周期对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_COMPARISON.md)按源码显式循环估算至多 5.24 万周期，仅为表 I 22.3 ms 的 2.35%，缺口待 HLS 综合报告确认。
- [AtomFlow 图 7](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_GRID_COMPARISON.md)附二值输入、指令、终态和 C++ 调用程序。回放用 Python 3.11 标准库。重新生成指令需另取指定的作者源码、Xilinx 类型库和论文源图。
- [Peters 修订图 4 的整组重训](research/quantum-paper-lab/directions/control/PETERS_BLOCKS_COMPARISON.md)附五份验证及测试记录，复算只用 NumPy。重新训练另需作者 ad938ca 的代码和依赖。原始模型检查点不随库提供。
- [Peters 旧模型的独立训练样例](research/quantum-paper-lab/directions/control/PETERS_ONLINE_COMPARISON.md)附八个环境的回合和在线均值，复算只用标准库。重训依赖作者 3a8945c 的训练入口，自带的噪声增量未固定。
- [Peters 能量比较](research/quantum-paper-lab/directions/control/PETERS_ENERGY_COMPARISON.md)附本地重训的策略权重、作者 [MIT 许可](research/quantum-paper-lab/directions/control/references/peters/LICENSE.txt)下的仿真统计输入和分析结果。离线复算不需要作者工程。重放 30,000 个测试回合时按报告使用固定版本。
- [干涉仪图 4](research/quantum-paper-lab/directions/control/QND_LAYER_COMPARISON.md)附逐点对照、原式与图层变换的差值。[离子搬运的置信区间](research/quantum-paper-lab/directions/compilation/RLIONS_SOURCE_COMPARISON.md)附源图读数和重抽程序。两项均可离线复算，重新取图或调用原绘图库时所需的版本见各自报告。
- [光子阻塞的有限时延](research/quantum-paper-lab/directions/control/BIRNBAUM_DELAY_COMPARISON.md)包括原图端点和独立求解，需 QuTiP、NumPy 和 SciPy。[图 5c](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_ROUNDS_COMPARISON.md)附 124,560 轮数据，汇总仅用标准库，重新规划需固定作者工程。[Lahiri 表 I](research/quantum-paper-lab/directions/qec/LAHIRI_STANDARD_COMPARISON.md)另附 qLDPC 0.5.0 的逐位比较程序。
- [并行重排图 5](research/quantum-paper-lab/directions/rearrangement/PPM_MARKERS_COMPARISON.md)附 18,000 次新增记录，另复用 2,000 次旧记录。公开的取数脚本依赖 Poppler，重新模拟需要 NumPy，重算归档仅用标准库。另附 [QRM 图 4](research/quantum-paper-lab/directions/rearrangement/QRM_SCHEDULE_COMPARISON.md)的逐格对照和[磁光阱图 4b](research/quantum-paper-lab/directions/control/MOT_MIXTURE_COMPARISON.md)的配对统计。
- [Kimble 干涉仪图 4](research/quantum-paper-lab/directions/control/QND_SOURCE_COMPARISON.md)附源图坐标、光学传递计算和频带对照。七个新增入口使用标准库复算。重新提取作者图和传播噪声需单独取得源包、安装 GWINC 0.6.2，作图另需 Matplotlib。
- [中性原子纠错图 8a](research/quantum-paper-lab/directions/qec/ED8A_CORRELATED_COMPARISON.md)附原图坐标、80 组配对计数和 12 组首轮时序比较。重算指标只需标准库，重新采样需要 Stim、NumPy 和 PyMatching。其余六项复用已归档的读数、初态和回放数据。
- [GraphQEC 颜色码](research/quantum-paper-lab/directions/qec/GRAPHQEC_COLOR_COMPARISON.md)随库提供抽样计数、穷举结果、补图坐标和原文对照。重新采样还需作者仓库、模型和两份精度表，链接、版本和命令见报告。其余六项输入、相位、顺序和逻辑基比较可用 Python 3.11 标准库复算。
- [失谐鲁棒门族](research/quantum-paper-lab/directions/control/ROBUST_WAVEFORMS_COMPARISON.md)附控制波形、原图读数和本地参照。演化用 NumPy 1.26.4，作图用 Matplotlib 3.11.2。从正式版 PDF 重读曲线另需 Poppler 26.06.0。未附论文 PDF 或旧训练全量归档。[图 5c 两组计数](research/quantum-paper-lab/directions/qec/SIVAK_FIELDS_COMPARISON.md)、[传态读图误差](research/quantum-paper-lab/directions/control/ZHANG_INTERVALS_COMPARISON.md)和[原子装载分布](research/quantum-paper-lab/directions/rearrangement/PPO_LOADING_COMPARISON.md)可用 Python 3.11 标准库复跑。
- [AlphaQubit 三态读出](research/quantum-paper-lab/directions/qec/ALPHA_READOUT_COMPARISON.md)、[BDSW 纠错](research/quantum-paper-lab/directions/qec/BDSW_COHERENT_COMPARISON.md)和 [RLIonS 置信带](research/quantum-paper-lab/directions/compilation/RLIONS_BANDS_COMPARISON.md)可用 Python 标准库复跑。附 AlphaQubit 读数、重绘图及从 Google DeepMind 公开数据筛出的 58,396 组概率，按 CC BY 4.0 署名。另从指定论文 PDF 提取曲线需 Poppler 26.06.0，重绘用 Matplotlib 3.11.2。[Zen 图 24](research/quantum-paper-lab/directions/qec/ZEN_CONCATENATION_COMPARISON.md)的多故障校验位枚举另用 NumPy 1.26.4。
- [RLIonS 的 MQT](research/quantum-paper-lab/directions/compilation/RLIONS_MQT_COMPARISON.md)和[量子体积仿真](research/quantum-paper-lab/directions/compilation/RLIONS_QV_COMPARISON.md)附作者 CC BY 4.0 数据的精简副本及构建脚本。随库输入可用 Python 标准库直接重放。未附论文 PDF、作者训练代码或权重。
- [Zen 图 10](research/quantum-paper-lab/directions/qec/ZEN_LAYOUTS_COMPARISON.md)附 MIT 许可的电路与位置表，附录两例按门序另行录入。[Peters 图 7](research/quantum-paper-lab/directions/control/PETERS_TRAINING_COMPARISON.md)仅附作者 MIT 许可的仿真日志与图点。两者默认使用 Python 3.11 标准库。[Hu 等表 1](research/quantum-paper-lab/directions/qec/GRAPHQEC_STATISTICS_COMPARISON.md)包含原表计算所需的计数和逐项差值，可另取作者固定版本的统计函数核对。
- [Zen 的 Shor 电路](research/quantum-paper-lab/directions/qec/ZEN_SHOR_COMPARISON.md)附 18 份 MIT 许可电路。例行复算只需标准库，可用 Stim 1.16.0 交叉核算。[Colmenarez 补图 S4](research/quantum-paper-lab/directions/qec/COLMENAREZ_MIRROR_COMPARISON.md)随库含逐点计数和正式版中心读数，重新采样需另取作者 v1 数据，重新提取图值需期刊补充 PDF。
- [Zen 图 9b 二维网格](research/quantum-paper-lab/directions/qec/ZEN_GRID_COMPARISON.md)提供[七份作者电路及 MIT 许可](research/quantum-paper-lab/directions/qec/references/zen-grid.json)。使用 NumPy 1.26.4、Stim 1.16.0，另用 Matplotlib 3.11.2 绘图。抽样结果可能受 CPU 指令集影响。
- [Union-Find 的两个求解分支](research/quantum-paper-lab/directions/qec/CMDA_PEELING_COMPARISON.md)按 Python 3.11、ldpc 2.4.1、SciPy 1.12.0 和下列在线解码依赖复跑。冗余边界和噪声均值的变化属于本地诊断。
- [在线解码与固定权重的同窗对照](research/quantum-paper-lab/directions/qec/CMDA_ONLINE_COMPARISON.md)使用 Stim 1.16.0、PyMatching 2.4.0、NumPy 1.26.4 和随库电路。表 1 中的匹配解码不含 CMDA 策略训练。
- [AtomMovr 图 5c 的失败分类](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_PAIRS_COMPARISON.md)随库提供逐次终态计数，重新生成需固定版本的上游工程。[Fujii 图 14](research/quantum-paper-lab/directions/control/FUJII_ESN_COMPARISON.md)随库包含两组逐网络数据，重算表格用 NumPy，从头仿真另需 SciPy，读图用 Poppler。
- [Peters 新版图 4c](research/quantum-paper-lab/directions/control/PETERS_KERNELS_COMPARISON.md)需要固定版本的作者工程及其仿真输出。按[复算说明](research/quantum-paper-lab/directions/control/results/peters-kernels-20261215/protocol.md)准备 Python 3.10 环境和 inputs 目录。[FAST 全尺寸分配](research/quantum-paper-lab/directions/rearrangement/FAST_MATCHING_COMPARISON.md)需要 C++17、NumPy 与 SciPy。[五对纠错搜索](research/quantum-paper-lab/directions/qec/BDSW_RANDOM_COMPARISON.md)的复振幅测试需要 NumPy。
- [成像阈值和窗口](research/quantum-paper-lab/directions/imaging-readout/DETECTION_THRESHOLD_COMPARISON.md)随库提供模拟测试图、标签、点扩散函数和重算误报与漏报所需的排序数据。复算环境为 Python 3.11、NumPy 1.26.4 和 SciPy 1.12.0。同批光谱、猫码虚线、W 态和接收态通道对照只需标准库。
- [纠缠纯化图 1](research/quantum-paper-lab/directions/qec/BBPSSW_DOMAIN_COMPARISON.md)的门仿真用 Python 3.11、NumPy 1.26.4 和 Matplotlib 3.9.4，随库附顶点，可选从 v2 源包重读。[矩形阵列千例比较](research/quantum-paper-lab/directions/rearrangement/PPM_COLUMNS_COMPARISON.md)需要 NumPy，百例版只需标准库。同批的 Deutsch、Meier 与 Kimble 相位对照只需标准库。
- [AtomFlow 图 8](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_TIMELINE_COMPARISON.md)和同批十项对照可用 Python 3.11 标准库从归档输入复算。重新提取图 8 需要指定版本的笔记本、论文原图及 Pillow，绘图另需 Matplotlib。未收录上游笔记本或论文源包。
- [图 12 的 1+3 分割](research/quantum-paper-lab/directions/control/W_ASYMMETRIC_COMPARISON.md)、[同费用原子分配](research/quantum-paper-lab/directions/rearrangement/MMH_TIES_COMPARISON.md)、[BBPSSW 单轮提纯](research/quantum-paper-lab/directions/qec/BBPSSW_NETQASM_COMPARISON.md)和[解码器乘加数](research/quantum-paper-lab/directions/qec/YAN_RESOURCES_COMPARISON.md)均可用 Python 3.11 标准库复算。逐条读取提纯数据需第三方 JSON。重新测量网络形状需指定版本的作者工程和 PyTorch，主对照超差，程序会写出结果并返回 1。
- [光镊相位](research/quantum-paper-lab/directions/rearrangement/LIN_COMPLEX_COMPARISON.md)附本地仿真数据，可用 PyTorch 重训五组。[单轮提纯](research/quantum-paper-lab/directions/qec/DEJMPS_NETQASM_COMPARISON.md)需下载固定版本的逐次记录，[终轮标签](research/quantum-paper-lab/directions/qec/ALPHA_TRAJECTORY_COMPARISON.md)使用 Stim 1.16.0。[冷却反馈](research/quantum-paper-lab/directions/control/PETERS_UPDATE_COMPARISON.md)需作者新版工程和权重，摩擦曲线有两条超差，对照程序会保留结果并返回 1。
- 新增的 [光子门衰减率](research/quantum-paper-lab/directions/control/CPF_JOINT_COMPARISON.md)、[纠缠纯化折线](research/quantum-paper-lab/directions/qec/BBPSSW_SEGMENTS_COMPARISON.md)、[一维重排 A* 对照](research/quantum-paper-lab/directions/rearrangement/PPO_ASTAR_COMPARISON.md)等计算可用 Python 3.11 标准库复跑。复跑采用归档输入，范围和限制见各篇报告。
- [同偏振光子阻塞谱](research/quantum-paper-lab/directions/control/BIRNBAUM_ZZ_COMPARISON.md)可从归档稳态量复算，重新求解用 QuTiP，重新读图用补充 PDF 和 Poppler。[六比特储备池表 I](research/quantum-paper-lab/directions/control/FUJII_NARMA_COMPARISON.md)使用 NumPy 和 SciPy。[BB72 相邻噪声点](research/quantum-paper-lab/directions/qec/GRAPHQEC_NEIGHBOR_COMPARISON.md)的归档统计只需 Python 标准库，重新采样需作者工程、数据表和锁定依赖。
- [图 11 计时容量](research/quantum-paper-lab/directions/control/FUJII_TIMER_COMPARISON.md)和[图 12 单原子激光](research/quantum-paper-lab/directions/control/BOOZER_RECYCLING_COMPARISON.md)可从归档坐标重算并作图。[W 态纯态下界](research/quantum-paper-lab/directions/control/W_SEPARABLE_COMPARISON.md)区分纯态与混态。[BB72 九点对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_TAIL_COMPARISON.md)复用逐流计数，新增采样需要作者依赖。
- [编译重排](research/quantum-paper-lab/directions/compilation/RLIONS_SHORT_COMPARISON.md)的计数复算使用 NumPy，重读日志需固定版本的作者仓库。[原子重排](research/quantum-paper-lab/directions/rearrangement/PPM_BUDGET_COMPARISON.md)、[随机调谐](research/quantum-paper-lab/directions/control/MOON_RANDOM_COMPARISON.md)和[成像读出](research/quantum-paper-lab/directions/imaging-readout/DETECTION_FIG11_COMPARISON.md)的归档复算只用标准库。重新生成原子重排样本需 NumPy，核对原图坐标需论文 PDF 和 Poppler。[里德堡脉冲](research/quantum-paper-lab/directions/control/RYDBERG_CUTOFF_COMPARISON.md)已附八条序列，传播需 NumPy、SciPy、Gymnasium 和 QuTiP。
- [开链储备池](research/quantum-paper-lab/directions/control/FUJII_CHAIN_COMPARISON.md)和[同偏振光谱](research/quantum-paper-lab/directions/control/BIRNBAUM_FORT_COMPARISON.md)随附原图坐标，重新读图需 Poppler。[五类漂移](research/quantum-paper-lab/directions/qec/CMDA_DRIFT_COMPARISON.md)与[两种解码基线](research/quantum-paper-lab/directions/qec/YAN_BP_COMPARISON.md)使用 Stim，后者还需固定版作者工程。[SNAP 表 1](research/quantum-paper-lab/directions/control/SNAP_TABLE_COMPARISON.md)可用归档预测复算，重训需 JAX。[完全可分混态](research/quantum-paper-lab/directions/control/W_MIXTURE_COMPARISON.md)只需 Python 标准库。
- [逻辑加态的独立复样](research/quantum-paper-lab/directions/qec/COLMENAREZ_SLICE_COMPARISON.md)、[矩形脉冲的双脉冲转移率](research/quantum-paper-lab/directions/control/ROBUST_LOWER_COMPARISON.md)和[BB72 的同版本对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_LOCKED_COMPARISON.md)均可用 Python 3.11 标准库从归档复算。重新采样分别需要作者电路包与作者工程。原 PDF 取点需 Poppler，制图用 Matplotlib。
- [储备池图 8](research/quantum-paper-lab/directions/control/FUJII_SIZE_COMPARISON.md)和[原子检测图 6–10](research/quantum-paper-lab/directions/imaging-readout/DETECTION_VARIANCE_COMPARISON.md)可以用 Python 3.11 标准库从归档复算。重新模拟储备池需要 NumPy、SciPy。原文取点用 Poppler，制图用 Matplotlib。
- [BB72 低噪声点](research/quantum-paper-lab/directions/qec/GRAPHQEC_MULTICHUNK_COMPARISON.md)、[储备池图 10](research/quantum-paper-lab/directions/control/FUJII_NOISE_COMPARISON.md)和[双偏振频谱](research/quantum-paper-lab/directions/control/BIRNBAUM_SIGNS_COMPARISON.md)均可用标准库从归档复算。重新仿真分别需要作者解码项目、NumPy 和 SciPy、QuTiP 等依赖，版本与命令见各报告。
- [归档复算示例](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#从归档数据重算既有结果2026-12-14)包括 Peters、光学读出和魔态蒸馏。[AtomMovr](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_REPLAY.md)另列六份作者数据、图 3 的下界和复算步骤。
- 收录实验脚本、测试、配置、结果表，以及复算所需的预测数组、初始状态、搜索记录和训练轨迹。未随附的论文图像、第三方源码包、外部数据集和训练权重需按报告另取。[早期 Qiskit 漂移对照](research/quantum-paper-lab/directions/qec/QEC_RL_STEERING_COMPARISON.md)依赖未随库提供的 qec-rl-lab 旧版。图 5c 的 Stim 分析不需要它。当前版本已将 [Yan 量化记录](research/quantum-paper-lab/directions/qec/results/yan-mlp-ptq-20261217/protocol.md)的本机路径换为参数占位符。三个种子复跑后逐行结果相同，文件摘要已更新。此修正仅覆盖当前版本。
- [GHZ4 早期探索](research/quantum-paper-lab/directions/control/results/measurement-ghz4-early-exploration-20261104/prepare.py)保留了当时的准备脚本。它需要原训练的设置、初始评估和检查点等未随附文件，无法只用公开版重建那次训练的起点。
- [ED8a 的 20 个电路](research/quantum-paper-lab/directions/qec/ED8A_ROUNDS_COMPARISON.md)随库提供，运行使用 Python 3.11、NumPy 1.26.4、Stim 1.16.0 和 PyMatching 2.4.0。[逻辑加态](research/quantum-paper-lab/directions/qec/COLMENAREZ_PLUS_COMPARISON.md)默认读取采样计数，重新采样需要作者电路包。[SNAP 同宽微调](research/quantum-paper-lab/directions/control/SNAP_MATCHED_COMPARISON.md)和[鲁棒门脉冲](research/quantum-paper-lab/directions/control/ROBUST_RESPONSE_COMPARISON.md)可从归档数组用 NumPy 复算。重新训练 SNAP 另需 JAX、Flax、Optax 等，详见对应报告和运行记录。原图坐标已收录，复查 PDF 需另取论文及 Poppler。
- [Hu 等表 1 的 BB72 解码](research/quantum-paper-lab/directions/qec/GRAPHQEC_BAND_COMPARISON.md)、[DiVincenzo 等猫码图 8 的插值](research/quantum-paper-lab/directions/qec/CAT_INTERPOLATION_COMPARISON.md)、[Yan 等表 1 的原子重排瓶颈](research/quantum-paper-lab/directions/rearrangement/MMH_LATTICE_COMPARISON.md)、[Li 等图 5 的矩形阵列重排](research/quantum-paper-lab/directions/rearrangement/PPM_RECTANGULAR_COMPARISON.md)、[Nie 等图 3a 的四比特 GHZ 态](research/quantum-paper-lab/directions/control/GHZ_CONDITIONAL_COMPARISON.md)、[磁光阱图 4b 的转冷时刻](research/quantum-paper-lab/directions/control/MOT_TRAJECTORIES_COMPARISON.md)、[QRM 图 4 的四轮重排](research/quantum-paper-lab/directions/rearrangement/QRM_REACHABLE_COMPARISON.md)、[Mills 等第 4 节的自适应编译](research/quantum-paper-lab/directions/compilation/ADAPTIVE_REPLAY_COMPARISON.md)、[自适应解码表 1 的平稳噪声](research/quantum-paper-lab/directions/qec/CMDA_FAULTS_COMPARISON.md)、[一维原子重排表 3 的最短步数](research/quantum-paper-lab/directions/rearrangement/PPO_EXACT_COMPARISON.md)、[Tetris 图 3 的三条虚线](research/quantum-paper-lab/directions/rearrangement/TETRIS_FIT_COMPARISON.md)、[原子分配表 1 的最优标签](research/quantum-paper-lab/directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md)、[图像重建亮度的归一化偏差](research/quantum-paper-lab/directions/imaging-readout/PROJECTION_ROUNDING_COMPARISON.md)中，自适应解码表 1 复跑使用 Python 3.11、NumPy 1.26.4、Stim 1.16.0 和 PyMatching 2.4.0，其余各项可用 Python 3.11 标准库复算归档表格。重新生成 GraphQEC 样本还需作者工程、发布表及对应 Stim 和 ldpc 版本，详见报告。
- [Yan 等表 20 的匹配解码](research/quantum-paper-lab/directions/qec/YAN_SI1000_COMPARISON.md)使用 Python 3.11.15、NumPy 1.26.4、Stim 1.16.0 和 PyMatching 2.4.0。跨平台随机序列可能不同。
- 以下五项使用 Python 3.11 标准库读取随库数据。[Sivak 等图 5c 的配对训练](research/quantum-paper-lab/directions/qec/SIVAK_PAIRS_COMPARISON.md)、[Lahiri 与 Marquardt 表 I 的逻辑位串](research/quantum-paper-lab/directions/qec/LAHIRI_GROSS_BASIS_COMPARISON.md)、[AtomMovr 图 5d 的装载与重排](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_SUPPLY_COMPARISON.md)、[Peters 等修订图 4c 的仿射策略](research/quantum-paper-lab/directions/control/PETERS_AFFINE_COMPARISON.md)、[Anteneh 等图 10 的边界误差](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_EDGES_COMPARISON.md)。
- 下列六项可用 Python 标准库复算。[五对纠错的交换关系](research/quantum-paper-lab/directions/qec/BDSW_SYMPLECTIC_COMPARISON.md)、[压缩光谱的频率单位](research/quantum-paper-lab/directions/control/TAKENO_FREQUENCY_COMPARISON.md)、[密集编码的容量交点](research/quantum-paper-lab/directions/control/DENSE_BOUNDS_COMPARISON.md)、[图 9b 的故障阶数](research/quantum-paper-lab/directions/qec/ZEN_FAULT_ORDERS_COMPARISON.md)、[表面码图 5a 的桥接位噪声](research/quantum-paper-lab/directions/qec/COLMENAREZ_BRIDGE_COMPARISON.md)、[储备池容量的零延迟项](research/quantum-paper-lab/directions/control/FUJII_DELAY_COMPARISON.md)。
- [强耦合下的交叉偏振频谱](research/quantum-paper-lab/directions/control/BIRNBAUM_IDEAL_COMPARISON.md)可用 QuTiP 从归档坐标求解。重新提取坐标还需原补充 PDF 和 Poppler。
- 以下七项只用 Python 标准库，输入数据和命令随库提供。[纠缠提纯的停止条件](research/quantum-paper-lab/directions/qec/DEJMPS_STOPPING_COMPARISON.md)、[图 1 的采样网格与对数裁切](research/quantum-paper-lab/directions/qec/BBPSSW_GRID_COMPARISON.md)、[猫态传态的噪声与图心](research/quantum-paper-lab/directions/control/BK_NOISE_COMPARISON.md)、[腔间传输的输入态分布](research/quantum-paper-lab/directions/control/CIRAC_INPUTS_COMPARISON.md)、[中性原子门的共同波包](research/quantum-paper-lab/directions/control/NEUTRAL_MODES_COMPARISON.md)、[多原子纠缠的概率上界](research/quantum-paper-lab/directions/control/DUAN_PATHS_COMPARISON.md)、[宽带传态的采样与频率换算](research/quantum-paper-lab/directions/control/BROADBAND_GRID_COMPARISON.md)。
- 七篇续算沿用已归档的表格与原图坐标。各报告列出命令、容差和逐点输出。[表 I 高精度复算](research/quantum-paper-lab/directions/qec/MEK_PRECISION_COMPARISON.md)、[两层猫码的逻辑轴](research/quantum-paper-lab/directions/qec/CAT_AXES_COMPARISON.md)、[反射波包的时间模式](research/quantum-paper-lab/directions/control/CPF_MODES_COMPARISON.md)、[传态增益与噪声的共同损耗](research/quantum-paper-lab/directions/control/ZHANG_LOSS_COMPARISON.md)、[腔长效应和发射谱](research/quantum-paper-lab/directions/control/BOOZER_SCALING_COMPARISON.md)、[固定压缩角的物理约束](research/quantum-paper-lab/directions/control/QND_FIXED_COMPARISON.md)、[有损测量的可行态](research/quantum-paper-lab/directions/control/W_LOSS_BOUNDS_COMPARISON.md)均可离线复算。
- [量子无损干涉仪](research/quantum-paper-lab/directions/control/QND_OPTICS_COMPARISON.md)与[单原子激光](research/quantum-paper-lab/directions/control/BOOZER_LASER_COMPARISON.md)可离线复算。两篇都附矢量曲线坐标，用各自的预印本 v2 PDF 和 pdftocairo 可重新提取。
- [腔辅助光子门](research/quantum-paper-lab/directions/control/PHOTONIC_CPF_COMPARISON.md)可离线复算式 (1) 和图 2。提供时域方程、时间分箱和频域传递函数三种算法，以及自发辐射衰减系数的对照。
- [W 态纠缠边界](research/quantum-paper-lab/directions/control/W_STATE_COMPARISON.md)附预印本原图坐标和提取脚本，可离线核对图 3–12、两组随机态及 24 组损耗设置。
- [中性原子门](research/quantum-paper-lab/directions/control/NEUTRAL_GATES_COMPARISON.md)可从归档坐标复算图 3 的波形、保真度与光子损失，也可从预印本 v1 的源包提取矢量坐标。
- [多原子纠缠](research/quantum-paper-lab/directions/control/DUAN_COMPARISON.md)可离线复算两腔联合态、各次点击对应的集体激发和单腔路径计数。两组参数取自正式版，预印本只列了一组。
- [连续变量传态与贝尔不等式](research/quantum-paper-lab/directions/control/DOMAINS_COMPARISON.md)可用随库坐标离线复算图 1–5。重新取点需要预印本 v3 的源包和正式版 PDF，预印本缺少图 5。
- [密集编码](research/quantum-paper-lab/directions/control/DENSE_CODING_COMPARISON.md)和[宽带传态](research/quantum-paper-lab/directions/control/BROADBAND_COMPARISON.md)可离线复算。宽带传态随库提供图 5–7 的矢量坐标，也支持从作者源包重新取点。
- 复跑 Bravyi–Haah、Bennett 和 Deutsch 三项仿真，可按[纠错目录中的安装和运行步骤](research/quantum-paper-lab/directions/qec/README.md#魔态蒸馏和纠缠提纯)操作。除安装依赖外，三项都支持使用随库坐标离线运行。
- 下面的命令从 `research/quantum-paper-lab` 运行。建议在新副本操作，光学读出脚本会重写对应结果目录中的文件。

## 图 5c 的局部条件对照

[报告](research/quantum-paper-lab/directions/qec/SIVAK_EMBEDDED_COMPARISON.md)区分整码指标和匹配门的局部指标。复算使用已存的门错误率、原图读数和测量计数，无需训练。先准备 Python 3.11 和[固定版本的三个外部模块](research/quantum-paper-lab/directions/qec/THIRD_PARTY.md#sivak-等图-5a-的-stim-重建)，脚本会核对三个文件的 SHA-256。

```sh
q=directions/qec
python3.11 -m venv "$q/.deps/zen-ppo"
py="$q/.deps/zen-ppo/bin/python"
"$py" -m pip install numpy==1.26.4 scipy==1.13.1 matplotlib==3.11.2 stim==1.16.0 pillow==13.0.0
"$py" -m pip install --no-deps --target "$q/.deps/sivak-match" pymatching==2.4.0 networkx==3.6.1
rev=0610fa04fb09ba3eb5d1031c2cd58e8b59497eb2
up="$q/.upstream/sivak-0610fa0/qec_sparse_exploration"
mkdir -p "$up"
for file in circuit add_noise error_model; do
  curl -fsSL "https://raw.githubusercontent.com/InfiniData-Lab/qec-sparse-exploration/$rev/qec_sparse_exploration/$file.py" -o "$up/$file.py" || exit 1
done
curl -fsSL "https://raw.githubusercontent.com/InfiniData-Lab/qec-sparse-exploration/$rev/LICENSE" -o "$up/../LICENSE" || exit 1
out="$(mktemp -d)/comparison"
MPLBACKEND=Agg python3 scripts/run_experiment.py qec-sivak-embedded --output "$out"
for file in "$q/results/rl-qec-embedded-20261214/"*.csv "$q/results/rl-qec-embedded-20261214/"*.png "$q/results/rl-qec-embedded-20261214/metrics.json"; do
  cmp "$file" "$out/${file##*/}" || exit 1
done
```

六张表、两幅图和摘要均可从上述输入生成。字体及绘图库版本可能影响图片。另一个例子是 [Bravyi–Kitaev 图 2、3](research/quantum-paper-lab/directions/qec/results/bravyi-kitaev-20261213/curves.png)，归档使用 Matplotlib 3.9.4。换用 3.11.2 时表格和指标相同，但图像字节不同。

## 光学读出

下列三张原图已随附，见[来源和 CC BY 4.0 许可](research/quantum-paper-lab/directions/imaging-readout/THIRD_PARTY.md#论文图和数据来源)。保存位置均相对于 `directions/imaging-readout/results/`。

| 论文 | 原图 | 保存位置 |
|---|---|---|
| 图 10 | [2D_rmse.png](https://arxiv.org/html/2509.10756v3/img/2D_rmse.png) | `ensemble-two-parameter-20261210/paper-figure10.png` |
| 图 11 | [abc_ensemble_rmse.png](https://arxiv.org/html/2509.10756v3/img/abc_ensemble_rmse.png) | `ensemble-optomech-fig11-20261211/paper-fig11.png` |
| 图 12b | [hmc_vs_nn_times.png](https://arxiv.org/html/2509.10756v3/img/hmc_vs_nn_times.png) | `ensemble-fig12b-20261211/paper-fig12b.png` |

在装有 NumPy、SciPy、Matplotlib、Pillow 和 PyTorch 的 Python 3.11 环境中执行。图 10 和图 11 用归档的网格和预测重算，图 12b 从原图与归档计时数据重新比较。这里不重新训练网络。

```sh
I=directions/imaging-readout
python -m unittest discover -s "$I/tests" -p test_ensemble_replay.py
python "$I/scripts/ensemble_two_parameter_compare.py" --replay
python "$I/scripts/ensemble_optomech_compare.py" --replay
python "$I/scripts/ensemble_fig12b_compare.py" "$I/results/ensemble-fig12b-20261211"
```
