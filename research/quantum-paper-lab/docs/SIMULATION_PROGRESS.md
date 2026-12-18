# 论文仿真累计进度

截至 2026-12-18 08:30（北京时间），五个方向共登记 **70 篇**，其中 **42 篇已有仿真成果**。累计完整复现 5 篇，另有 37 篇至少一项原文仿真达标。下表按[当前状态](AGENT_GUIDE.md#论文复现进度分类)只归类一次。本批续跑已结束。

**与 07:54 相比，已有成果仍为 42 篇，新增完整复现 0 篇，首次部分达标 0 篇。** 本轮 12 篇已有成果的论文增加 12 条记录，从 650 条增至 662 条。Jesse Fern 表 III 七位 Steane 码第 5 至 7 级新达标。Fern 等第 VII 节的七位码在物理 X 旋转下，448 个恢复项逐项吻合。[本轮结果与剩余问题](REPRODUCTION_20261217.md#本轮结果与剩余问题)列出各篇差值和公开版本。

累计成果按每篇已达到的最高程度统计。下表按当前任务归类。已有部分成果的论文续算时移入“正在运行”，累计仍保留。续算结束后按原文对照结果归类，新增一次运行不会多算一篇。 [12 月 17 日 17:43](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/348e48c2040c00a5bb0c7ffdbc4abcd38cc3ed3f/research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md) 表中部分 35、运行 2，Yan 和 GraphQEC 在跑。[18:08](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/f5fea3bdc57c6c0648e37b60020e677c8b04f795/research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md) Jesse Fern 续算，部分降为 34、运行增至 3，先前达标的格子全部保留。[12 月 18 日 06:25](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/e857c270b0bd5e6800b52f045773d66af15b9ff0/research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md) 三篇均已结束，表中部分 37、运行 0。这三次累计均为 42 篇已有成果。

| 方向 | 完整复现 | 部分复现 | 正在运行 | 缺少条件 | 背景或综述 | 登记合计 |
|---|---:|---:|---:|---:|---:|---:|
| [纠错与神经解码](../directions/qec/PAPERS.md) | 4 | 15 | 0 | 3 | 1 | 23 |
| [控制与优化](../directions/control/PAPERS.md) | 1 | 17 | 0 | 10 | 0 | 28 |
| [原子重排](../directions/rearrangement/PAPERS.md) | 0 | 2 | 0 | 8 | 0 | 10 |
| [成像与读出](../directions/imaging-readout/PAPERS.md) | 0 | 2 | 0 | 4 | 1 | 7 |
| [编译](../directions/compilation/PAPERS.md) | 0 | 1 | 0 | 1 | 0 | 2 |
| **总计** | **5** | **37** | **0** | **26** | **2** | **70** |

按[论文登记](../catalog/papers.json)中的稳定 ID 归类。Zen 的两组图只算一篇。Sivak 在控制方向登记，对照文件在纠错方向。累计达标范围沿用[已公开的逐篇成果](../../../README.md#仿真复现进展)。有历史运行的 65 篇共 [**662 条记录**](../catalog/runs.json)，包括基线、诊断与离线重算。缺少条件的 26 篇中，23 篇已做过这些工作，3 篇还没有运行记录。缺少可比仿真目标的条目注明具体范围，不要求搭建硬件。

每篇的链接指向原文对照或论文来源。原条件、容差、数据和代码版本见各篇记录。[12 月 17 日批次明细](REPRODUCTION_20261217.md)与[按偏差查经验](REPRODUCTION_DIAGNOSIS.md#按偏差找案例)可分别查本批变化与排查方法。

## 完整复现（5 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [Braunstein 等，传态与贝尔不等式](../directions/control/DOMAINS_COMPARISON.md) | 图 1–4 的 12,184 个顶点与图 5 的 648 次比较达标。分界为 0.656914，原文约 0.66，差 −0.003086。 |
| [Bravyi–Kitaev，魔态蒸馏](../directions/qec/BRAVYI_KITAEV_COMPARISON.md) | 图 2、3 的五进一与十五进一协议均达标，输入错误率阈值分别为 17.2673% 和 14.1480%。 |
| [Bravyi–Haah，低开销魔态蒸馏](../directions/qec/BRAVYI_HAAH_COMPARISON.md) | 表 I 的 28 个最优序列、84 个数值和图 3 的 56 个点均达标。目标错误率低于 10⁻¹² 时，成本从 418.0 降到 187.9。 |
| [Bennett 等，BBPSSW](../directions/qec/BBPSSW_DOMAIN_COMPARISON.md) | 原图作图条件下图 1 的 114 个顶点和式 (7)–(10) 的 101 个采样点均达标。阈值 0.810710，原文 0.8107，差 +0.000010。 |
| [Rahn 等，级联码](../directions/qec/RAHN_CURVES_COMPARISON.md) | 图 3–6 的 16,414 个折点、表 I 的 10 项和正文 8 项均符合。五比特码阈值 0.137628，原文 0.1376，差 +0.000028。 |

## 部分复现（37 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [Schier 等，离子搬运](../directions/compilation/RLIONS_QV_COMPARISON.md) | 按给定动作复算，图 4–6 的 84 个均值和表 III 的 5 个上限吻合。未重训原策略。 |
| [Peters 等，单原子冷却](../directions/control/CAVITY_COMPARISON.md) | 修订图 4 三种传统控制器及 SAC 的 12 个柱值达标。高温仿射曲线有三个时点超差。 |
| [Sivak 等，强化学习纠错](../directions/qec/SIVAK_TRANSFER_COMPARISON.md) | 图 S8 中档的累计收益和曲线误差达标。图 5c 的规模效应与训练条件仍有差异。 |
| [Kuzmanović 等，失谐鲁棒门](../directions/control/ROBUST_WAVEFORMS_COMPARISON.md) | 图 5 训练区 748 个数值均在原图笔画内。图 6 不保真度仅 59/179 点吻合。 |
| [Fujii 与 Nakajima，量子储备池](../directions/control/FUJII_RESERVOIR_COMPARISON.md) | 图 5 左栏三条曲线达标。图 8 短时记忆整线通过 29/48，正文奇偶校验整线未通过。 [图 8 误差棒](../directions/control/FUJII_SPREAD_COMPARISON.md)有 548 个可读点，其中 534 个仿真标准差比原图大。即使 28 个缺失点全部吻合，仍有 55/96 条均值曲线超出误差上限。原文没有给标准差容差。 <br> [图 8 误差棒的两种读法](../directions/control/FUJII_ERROR_BARS_COMPARISON.md)显示，按标准差读图，短时记忆通过 29/48 条，奇偶校验为 0/48。假设图中为标准误，分别为 37/48 和 0/48。沿用原 20 系统样本。另一个读法只作诊断，未改变均值及整线均方根误差。 <br> [图 5、8 共用五自旋实例](../directions/control/FUJII_SHARED_SETTINGS_COMPARISON.md)。 |
| [Braunstein 与 Kimble，连续变量传态](../directions/control/BRAUNSTEIN_KIMBLE_COMPARISON.md) | 式 (12) 两项保真度 0.6285、0.2487 与原文相符。图 2 的轮廓仍有偏差。 |
| [Cirac 等，腔间态传输](../directions/control/CIRAC_TRANSFER_COMPARISON.md) | 补偿后接收振幅与 1 的差约 2.22×10⁻¹⁶。图 2 三条布居曲线未达标。 |
| [Birnbaum 等，光子阻塞](../directions/control/BIRNBAUM_BLOCKADE_COMPARISON.md) | 表 I 的 36 组简并度相符。补图 1 黑虚线的关联通过 386/386，透射通过 317/344。 [峰区图上线宽](../directions/control/BIRNBAUM_NORMAL_COMPARISON.md)中，两组折线在图上均覆盖 72/72，纵差仍为 45/72、46/72。 <br> [补图 1 的失谐标定](../directions/control/BIRNBAUM_CALIBRATION_COMPARISON.md)显示，72 点各自都有允许的横坐标，共 137 段。左右峰各取三个点就能排除共同的线性缩放加平移。限于已算稳态折线的支撑范围。原图透射仍为 317/344，关联为 386/386。 <br> [补图 1 峰区横移](../directions/control/BIRNBAUM_QUANTIZATION_COMPARISON.md)。 |
| [Zhang 等，连续变量传态](../directions/control/ZHANG_TELEPORT_COMPARISON.md) | 输出保真度 0.68618 和噪声 2.82094 dB，按原文精度为 0.69 和 2.82 dB。图 19 未对齐。 |
| [Takeno 等，压缩光谱](../directions/control/TAKENO_OPO_COMPARISON.md) | 改用角频率后图 3 全部 588 点和图 4 色带边界 5,367 点通过。按印刷式图 3 只通过 78 点，频率单位仍有歧义。 |
| [Braunstein 与 Kimble，密集编码](../directions/control/DENSE_CODING_COMPARISON.md) | 804 个容量值符合公式。理想计数交点 1.883486，原文 1.884，差 −0.000514。 |
| [van Loock 等，宽带传态](../directions/control/BROADBAND_COMPARISON.md) | 图 5–7 的 974 个量子曲线点和 75 个经典参照点相符。连续求根只对齐 1/10 个带宽。 |
| [Duan 与 Kimble，多原子纠缠](../directions/control/DUAN_COMPARISON.md) | 两腔 36 种读出和十原子例达标。五原子概率按原式为 0.00017442，原文 0.00019，差 −0.00001558。 [等待时间分布](../directions/control/DUAN_DURATION_COMPARISON.md)中，按原公式，在正文的平均次数内至少成功一次的概率分别为 63.23% 和 61.01%，属本地推算。 [GHZ 点击记录](../directions/control/DUAN_GHZ_COUNTS_COMPARISON.md)中，N=2 至 12 的非等幅端点目标都只接受全 h，条件概率与推导差不超过 2.78×10⁻¹⁷。 [脉冲数反演](../directions/control/DUAN_PULSES_COMPARISON.md)中，两种模型下十原子均仅 M=50、51 同时符合概率和平均轮数。五原子没有可行整数。 [可分端点误纳](../directions/control/DUAN_ENDPOINTS_COMPARISON.md)中，两算例若要同时吻合，印刷式需误纳两类可分端点各约 90.99% 才能达到下限，直接计数需约 82.67%。原文排除可分态，反推不改变五原子判定。 <br> [复叠加态条件点击概率](../directions/control/DUAN_COMPLEX_CLICKS_COMPARISON.md)显示，九组复目标共 2,044 条偏振记录，校正相位后各有一条达标。保真度与 1 的最大差为 4.44×10⁻¹⁶，十原子全 h 条件概率为 0.00039822。这九组是本地输入，论文未列出对应概率。该结果以各脉冲发出一个光子为条件，不能解决五原子绝对成功率的差异。 |
| [Duan、Wang 与 Kimble，中性原子门](../directions/control/NEUTRAL_GATES_COMPARISON.md) | 图 3 的五条波形按峰值归一后，4,790 个顶点均吻合。八个保真度数值均偏低。 |
| [Lougovski 等，W 态边界](../directions/control/W_STATE_COMPARISON.md) | 图 2 三个极值、图 3–10 抽取的边界点相符。图 12 在 R=0.5 时下界 0.3523 比容差上缘高 0.00033228。 [图 11、12 的 2+2 边界](../directions/control/W_REFLECTIVITY_COMPARISON.md)中，输出端模型在原反射率下只过 2/12。取 η≥0.5 时，同图六点分别需要 0.527173 至 0.549671、0.579208 至 0.601358。 [共同角度](../directions/control/W_COMMON_ANGLE_COMPARISON.md)中，同一角度偏移可覆盖 12 点，印刷值只通过 2/12。 <br> [两类边界的共同角度](../directions/control/W_SHARED_WITNESS_COMPARISON.md)显示，图 12 的 R=0.1、0.3 两点在整个候选角度区间内均被排除，上界分别低于原图容差下沿 0.01938、0.00388。仅限式 (30) 的输出端损耗假设。R=0.2、0.6 缺该组归档输入，其余未排除点不能判为相容。 <br> [图 11、12 混态上界](../directions/control/W_PRODUCT_POINTS_COMPARISON.md)。 |
| [Duan 与 Kimble，腔辅助光子门](../directions/control/PHOTONIC_CPF_COMPARISON.md) | 式 (1) 的四组相位与复位、图 2a 的三项时间达标。图 2b、2c 分别通过 1/5 和 0/5。 |
| [Kimble 等，量子无损干涉仪](../directions/control/QND_OPTICS_COMPARISON.md) | 表 II 四行及图 10、12–14 所比曲线通过。图 4 虚线仅 14/101 点通过。 |
| [Boozer 等，单原子激光](../directions/control/BOOZER_LASER_COMPARISON.md) | 图 7、8 四能级布居吻合。图 13c、14c 的蓝线各有 1,995 个可读位置，分别通过 638、506 个。 [两窗交集](../directions/control/BOOZER_OVERLAP_COMPARISON.md)中，图 13、14 双模预测在各 201 个重叠时刻均未同时命中两窗。 <br> [图 12c、d 偏振权重](../directions/control/BOOZER_POLARIZATION_COMPARISON.md)显示，原双偏振平均只通过 2/99。两面板共用非负权重时，最小最大绝对误差约 0.00120958，达到原容差的 10.25 倍。限于归档常相位模型，不含偏振相干项。未确认原作者场参数和失谐设置。 |
| [Winklmann 等，原子检测](../directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md) | 图 4、5 按推断背景得到的 72 个方差和 48 个误差率均通过。图 6–11 仍有偏差。 |
| [Anteneh 等，光学参数估计](../directions/imaging-readout/ENSEMBLE_COMPARISON.md) | 图 6 的 40 个点均重现集成模型改善，平均降幅 30.66%，原图约 29.54%。双参数误差分母仍需对齐。 |
| [Bausch 等，AlphaQubit](../directions/qec/ALPHA_READOUT_COMPARISON.md) | 扩展数据图 2a 的三态密度 183/183。按图注先验，后验读数 833/1,035。原解码器训练仍缺。 |
| [Yan 等，神经解码基准](../directions/qec/NEURAL_DECODERS_COMPARISON.md) | 图 3a 码距 3 大网络 MLP 均值 1.8200%，原图约 1.6767%，差 +0.1433 个百分点，在容差内。码距 5 均值 8.92800%，原图 7.51669%，差 +1.41131 个百分点。 [训练输入覆盖率](../directions/qec/YAN_COVERAGE_COMPARISON.md)在码距 3 和 5 分别为 94.92% 和 8.714%。 [表 2 双平台周期](../directions/qec/YAN_JOINT_CYCLES_COMPARISON.md)中，按表 6 的网格，码距 3、5、7 各有一组剪枝分配符合两平台周期和乘加数。码距 9 按表 6 多出 14,728,128 次乘加。只有放宽到 720 个位置才能同时吻合，无法组成完整时间层。 <br> [图 3a 的样本覆盖率](../directions/qec/YAN_COVERAGE_SHIFT_COMPARISON.md)显示，固定组内错率，码距 3、5 分别至少需再有 421、6,560 个已见输入，才使两项均值及三次 MLP 的范围约束同时成立。原选模集未改变。覆盖率反演只要求三次预测都落入原图范围，不能确认端点或作者的样本构成。 <br> [图 3a 逐轮选模](../directions/qec/YAN_SELECTION_BOUND_COMPARISON.md)。 |
| [Hu 等，GraphQEC](../directions/qec/GRAPHQEC_BB144_COMPARISON.md) | 图 S1 码距 3 的网络和匹配基线通过 28/28。BB144 解码 40 万次，表 1 为 0.0000955，本次 0.0000949776，差 −0.0000005224，与首发计数相容。采用发布权重，未重训或还原动态停机。 <br> [表 1 标准误](../directions/qec/GRAPHQEC_TABLE_ERRORS_COMPARISON.md)显示，表 1 的 19 个发布标准误均与独立逻辑位公式相符。BB144 网络印数为 1.30×10⁻⁶，按整次解码的下界为 2.69×10⁻⁶。四个 BB 项的印数均低于按整次计算的最小标准误。首发直方图未知，原有解码比较仍按整次统计。 <br> [表 1 累计样本和 12 组倍率](../directions/qec/GRAPHQEC_TABLE_JOINT_COMPARISON.md)中，19/19 个错误率与首发计数相容。 |
| [Colmenarez 等，表面码编码](../directions/qec/COLMENAREZ_COMPARISON.md) | 表 1 的 30 种设计相符，补图 S4 通过 361/362。旋转 ME 码距 11 每百万次多 1.55 个错误。 [加态计数](../directions/qec/COLMENAREZ_RESIDUES_COMPARISON.md)中，候选 4000 万次下，仅 105/362 个区间强制错误数为 4 的倍数。 <br> [图 5 与补图 S4 相邻码距的抑制比](../directions/qec/COLMENAREZ_DISTANCE_COMPARISON.md)显示，两版各 272 组中 271 组方向相同。旋转 ME 码距 9 到 11 的抑制比，正式版约 11.9296，固定双批为 5.5926，差 −6.3370。固定双批通过 360/362 点，加入四处追样后为 361/362。比值比较未加入追样，也未另设容差。 |
| [Lahiri 与 Marquardt，容错电路](../directions/qec/LAHIRI_STATE_PREPARATION_COMPARISON.md) | 逻辑零态的四条基线、逻辑 H 门的 21 项和双向转换的 14 项吻合。未重现语言模型搜索。 |
| [Zen 等，容错态制备](../directions/qec/ZEN_FIVE_VERIFICATION_COMPARISON.md) | 图 6、13b、21 的指定曲线达标。图 9b 印刷门序只通过 13/20 个点，替代门序未确认为作者方案。 [图 9b 全部共同恢复表](../directions/qec/ZEN_RECOVERY_SPACE_COMPARISON.md)中，固定两条印刷电路，65,536 张共同恢复表中仅原最低重量表达到 33/40，换表无法提高覆盖数。 [联合搜索前用[图 9 基线筛选恢复表](../directions/qec/ZEN_JOINT_RECOVERY_COMPARISON.md)，65,536 张表里有 60 张符合基线条件。联合搜索找到 384 个符合图示条件的组合，涉及 48 类门序和 16 张表。印刷门序仍无合格表，不能据替代组合确定作者设置。 <br> [图 9 条件错误率曲线](../directions/qec/ZEN_CURVE_CLASSES_COMPARISON.md)显示，384 个兼容组合给出 73 组不同的曲线对。印刷组合不属于其中任何一组，flag 仍为 13/20，基线 20/20。每个电路族内的接受率都相同。实际门序与恢复表仍未知。 <br> [图 9b 共同拟合权重](../directions/qec/ZEN_COEFFICIENTS_COMPARISON.md)。 |
| [Deutsch 等，DEJMPS](../directions/qec/DEJMPS_COMPARISON.md) | 图 1、2 的 132 点均达标。正文效率倍率的初值与停止条件仍不明确。 |
| [Meier、Eastin 与 Knill，魔态蒸馏](../directions/qec/MEK_COMPARISON.md) | 图 5、6 共 1,638 个点和图 7 成本相符。表 I 仅 7/10 行全符，图 8b 的印刷电路与正文公式仍有差异。 [修订端点的单轮曲线](../directions/qec/MEK_REPAIRED_COMPARISON.md)中，把 CZ 端点改到第 2 线后，单轮幂基系数与第 III 节最大差 1.14×10⁻¹²。此修订为本地诊断。 [图 8b 单端点穷举](../directions/qec/MEK_WIRING_COMPARISON.md)中，52 种合法改线中只有把 CZ(0,3) 改成 CZ(0,2) 可恢复等式，最大误差从 1.41421 降到 1.11×10⁻¹⁶。 <br> [图 4 和图 8b 的蒸馏阈值](../directions/qec/MEK_FIXED_POINTS_COMPARISON.md)显示，图 4 单输出阈值为 0.0891682612，比正文 0.089 高 0.0001682612，在 ±0.0005 内。按印刷第三电路替代后，整个 0<p<1/2 均不能降低单输出错误率。只限已有独立 Y 错误枚举恢复出的有理系数。表 I 仍有三行超差，未知作者作图门序。 |
| [Bennett 等，纠缠提纯与纠错](../directions/qec/BDSW_HASHING_COMPARISON.md) | 图 7–9 共 731 点相符。五对纠错可同时满足 11 步与 6 个双边异或，该最短电路的门序未公布。[图 18 的固定印刷列](../directions/qec/BDSW_LOGICAL_COMPARISON.md)对应辅助串 0000。 [递推切换位置](../directions/qec/BDSW_SWITCHES_COMPARISON.md)中，DR、DM 分别找到 20、11 个切换点，图 8、9 通过 182/182。与旧表净率按未舍入值比较通过 84/100，保留同样位数后全部一致。 [图 18 双侧振幅](../directions/qec/BDSW_ALICE_COMPARISON.md)中，预共享四位串后，表 1 恢复 256/256 组，4,096 个读出分支没有非预期泄漏，纠缠保真度与 1 最大相差 4.44×10⁻¹⁶。式 (73) 的顺序只恢复 96/256 组。辅助串 0000 的印刷码字振幅仍差 0.25。 <br> [五位码的约化矩阵](../directions/qec/BDSW_SUBSYSTEMS_COMPARISON.md)显示，两套列各 256 对单错内积的两项最大残差均为 0。任取一位或两位都读不出逻辑信息，10 个三位子集均能分辨，码距为 3。印刷逻辑列与电路固定列的最大振幅差仍为 0.25。 <br> [图 18 共同换基](../directions/qec/BDSW_CONVENTIONS_COMPARISON.md)。 |
| [DiVincenzo 等，猫码](../directions/qec/CAT_CAPACITY_COMPARISON.md) | 表 I 的 15 行及图 9 的 43 项达标。图 8 仍有 245 个点在半线宽外。 <br> [图 8 最优码长切换](../directions/qec/CAT_ENVELOPE_COMPARISON.md)显示，图 8 的最高产率码长从 5 变为 3 再到 1。两处交点与原图相差 +1.05×10⁻⁶、−1.76×10⁻⁶，均在半线宽内。七条线仍通过 1,014/1,259 个点。注 [36] 内 3 外 5 的阈值低 0.001372095。 |
| [Fern 与 Whaley，信道容量下界](../directions/qec/FERN_WHALEY_COMPARISON.md) | 表 III 达标 27/30。表 I 原码序通过 4/6，另有 16 种轴排列相容。多层下界的抽样精度不足。 [散列界增益](../directions/qec/FERN_GAIN_COMPARISON.md)中，用正文中心值算，超过散列界的阈值增量之比为 6.081，物理熵增量之比为 6.592。双 Pauli 多层下界的外码长仅有近似值。 [第 4 页两例](../directions/qec/FERN_SYNDROME_COMPARISON.md)中，合成恢复 IIIXIY 和加权熵 8p−16p² 均与原文相同。两种解码在 4,096 个误差串上一致。 [表 VI 外码长度扩展](../directions/qec/FERN_OUTER_TAIL_COMPARISON.md)中，外码长扩至 512，八行最优长度与印数仍吻合，5 in 77 的阈值为 11.274584341976%，差 +1.98×10⁻⁹ 个百分点。 [表 VII 双 Pauli 长度扩展](../directions/qec/FERN_TWO_TAIL_COMPARISON.md)中，双 Pauli 的两层码在 1 至 512 中仍以 5 in 74 阈值最高。表 VII 印数为 11.39425214%，实算 11.394252141218%，差 +1.22×10⁻⁹ 个百分点。本项只检查两层码，不补足多层下界所需的外码长。 <br> [表 VI 外码长度上界](../directions/qec/FERN_INDEPENDENT_TAIL_COMPARISON.md)显示，结合已有 1 至 512 扫描，八行都未发现更优外码长。5 in 77 的阈值为 11.274584341976%，比表 VI 高 1.98×10⁻⁹ 个百分点。只适用于表 VI 八行。解析界的起点与有限段按双精度核算，未全程定向舍入。 <br> [图 3 放大图五条边界](../directions/qec/FERN_INSET_GRID_COMPARISON.md)。 |
| [Fern 等，七比特 CSS 码](../directions/qec/FERN_DISK_COMPARISON.md) | 圆盘边界 0.92733387157 至 0.92733387159，与原文 0.927334 相符。广义 Shor 码仍有两个印数超差。 [式 (8) 至 (10)](../directions/qec/FERN_GATES_COMPARISON.md)中，含噪门的 162 个输入与精确合成最大相差 2.22×10⁻¹⁶。按式 (10) 印数，144 个非零门噪声输入不保迹。 [一般门噪声](../directions/qec/FERN_GENERAL_NOISE_COMPARISON.md)中，54 个输入的一阶预测加回二阶项后最大差 2.22×10⁻¹⁶。 [第 11 页纠错例子](../directions/qec/FERN_DISTANCE_COMPARISON.md)中，两级五比特码逐层解码漏掉 81,000 个重量四错误，保留全部综合征后 1,089,526 个输入无逻辑冲突。 [七位码的物理输入](../directions/qec/FERN_PHYSICAL_ROW_COMPARISON.md)中，四例 X 行与第 10 页目标 [1,0,0,0] 最大差 1.11×10⁻¹⁶。第 120 级相对恒等的平均保真度为 0.5。 [两层 Steane 码](../directions/qec/FERN_STEANE_DISTANCE_COMPARISON.md)中，逐层解码漏掉 287,091 个重量四错误，算得联合距离 9，完整综合征无重量四以内的逻辑冲突，符合第 11 页。 [广义 Shor 码联合信道](../directions/qec/FERN_CSS_CHANNEL_COMPARISON.md)中，V.B 四个轴阈值仍有两个超差。位翻转内码以 10% 纯 X 与纯 Z 分别核对方向，三位时输出为 2.8% 和 24.4%。 [VI.A.1 盘内边界](../directions/qec/FERN_CSS_REGION_COMPARISON.md)中，1,001 个高度的一级闭式与迭代最大差 2.07×10⁻¹⁴。相对 120 级，第 1、2 级最大宽度差分别为 3.72×10⁻⁴ 和 1.47×10⁻¹¹。轴临界值 0.870807521334 比印数高 5.21×10⁻⁷，略超 5×10⁻⁷。 <br> [第 VI 节的旋转信道](../directions/qec/FERN_CSS_ROTATION_COMPARISON.md)显示，原文临界角 0.383572 rad，完整矩阵递推为 0.383571771271 rad，差 −2.29×10⁻⁷ rad。八个角度三层展开最大差 3.33×10⁻¹⁶。限于 X 旋转及其级联信道，有限层检查未证明无限层极限。轴阈值仍超差。 <br> [第 VII 节 64 个恢复操作](../directions/qec/FERN_CSS_BRANCHES_COMPARISON.md)在 7 个角度逐项吻合。 |
| [Smith 与 Smolin，退化码](../directions/qec/SMITH_SMOLIN_COMPARISON.md) | 图 2 的 44 个折点和 2/3 条基线相符。图 1 的噪声轴按正文和图注读法不同。 [散列点的码长与速率](../directions/qec/SMITH_ASYMPTOTIC_COMPARISON.md)中，相位翻转率 0.001 时最大每位速率为 0.003009，原文渐近式在此为 0.0071485。最低熵和最高速率分别取码长 155 和 25。 [双 Pauli 速率](../directions/qec/SMITH_TWO_PAULI_COMPARISON.md)中，总错误率 0.227091 时，后续级联码比正散列率高 1.414×10⁻⁶ 比特/物理位。 [通道矩阵](../directions/qec/SMITH_CHOI_COMPARISON.md)中，第 4 页的降解矩阵有两个符号超差，独立计算的 Choi 矩阵与印刷值相符。 [固定噪声速率](../directions/qec/SMITH_BEST_RATE_COMPARISON.md)中，总错误率 0.227091 时，外长 14 首次超过散列率，27 的每物理位速率最高，较散列率高 2.01275×10⁻⁵ 比特。 [双 Pauli 数值区间](../directions/qec/SMITH_WINDOW_COMPARISON.md)中，固定 5 in 27 码与两条基线的交点约 0.22708357、0.22749511。区间内 257 个样点均严格胜过两者。 [图 1 码长切换](../directions/qec/SMITH_TRANSITIONS_COMPARISON.md)中，正文比值下最优码长经 32 次切换从 1 逐步升至 33，图注字面比值下始终为 1。 将[图 1 扩至 128 个码长](../directions/qec/SMITH_LENGTHS_COMPARISON.md)后，按正文比值计算，阈值最高的码长仍为 33，较次优 32 高 1.71×10⁻⁶。图注字面方向的最优长度为 1，阈值 0.27358953，较图注约 0.295 低 0.02141047。 <br> [图 1 长码阈值界](../directions/qec/SMITH_LENGTH_BOUND_COMPARISON.md)显示，正文方向 m=33 的阈值 0.295170720410，比图注约值高 0.00017072。四层下界排除了 m≥129 超过原有最优值的可能。限于 p≤0.3 的重复码模型。图注字面方向最优仍为 m=1，m=33 只得 0.24602324。 |
| [Shor 与 Smolin，分块纯化](../directions/qec/SHOR_SMOLIN_COMPARISON.md) | 表 I 的 16 个输入均相符，表 II 通过 9/14。图 3 同横坐标通过 609/832。图外起点假设能解释全部 409 个虚线中点。 [式 (9) 双边旋转](../directions/qec/SHOR_TWIRL_COMPARISON.md)中，参照 Φ⁺ 时第二侧取复共轭，四个输入的保真度差均在 1.34×10⁻¹⁵ 以内。 [图 3 次序和交点](../directions/qec/SHOR_ORDER_COMPARISON.md)中，原图最右共用位置与公式均给出 k=1…7。最高产率从 5 切到 3 再到 1，与图上两处交点分别相差 +1.05×10⁻⁶、−1.76×10⁻⁶。 [表 II 停机规则](../directions/qec/SHOR_BISECTION_COMPARISON.md)中，固定轮数最多相符 12/14，按熵或产率残差首次停机均最多 11/14。 [图 3 的产率比较](../directions/qec/SHOR_ENVELOPE_COMPARISON.md)扩展到块长 40 后，图中最高产率的两处交点仍在原图容差内。块长至少 41 时产率至多约 2.21×10⁻⁷，低于图框下缘。前 40 个块长的端点比较采用双精度。 <br> [表 II 产率截断](../directions/qec/SHOR_YIELD_FLOOR_COMPARISON.md)显示，零产率阈值命中 9/14 行。每对或每块共用一个正下限时各最多解释 11/14 行，均缺 k=6、9、14。原文没有说明是否设过正下限，保留零产率判定。 <br> [表 II 舍入区间与图 3 零点](../directions/qec/SHOR_RATE_BRACKETS_COMPARISON.md)。 |
| [Jesse Fern，自适应级联](../directions/qec/FERN_ADAPTIVE_COMPARISON.md) | 表 III、IV 的第一和第二级共 8 格达标。表 IV 七比特码第 0–5 级通过，第 6、7 级超差。五位码高层[独立复算](../directions/qec/FERN_FIVE_CELLS_COMPARISON.md)完成 9/9 格，其中 5 格达标。最后一格为表 IV 第 7 级，原文 10.950(8)%，本次 10.95074790%，差 +0.00074790 个百分点，三倍标准误 0.00043863 个百分点。未通过的有表 III 第 7 级、表 IV 第 4 级、表 IV 第 6 级、表 IV 第 7 级。 [纯相位与独立翻转](../directions/qec/FERN_PHASE_COMPARISON.md)中，独立枚举的表 IV 前两级均达标。10.963% 可同时解释 0.4988 和 0.9976 比特，极限未独立求出。 [双 Pauli 五比特码](../directions/qec/FERN_FIVE_TWO_COMPARISON.md)中，二级临界物理熵为 0.993115 比特，较原文 0.993 高 0.000115 比特，极限尚未确定。 [第一版特殊码](../directions/qec/FERN_SPECIAL_V1_COMPARISON.md)中，第一版特殊码 6/8 格通过。表 IV 第三级为 11.25155076919%，原文 11.25155077%，差 −8.09×10⁻¹⁰ 个百分点。后两版删除了该列。 <br> [表 III 和 IV 的高层括号读法](../directions/qec/FERN_BRACKET_DIGITS_COMPARISON.md)显示，按原判据五比特码通过 5/9 格，Steane 码通过 2/4 格。若把括号解释成下一位，13 格的三倍标准误区间都与舍入区间相交，但只有 5 个点估计落在其中。括号含义未获作者确认，原判据合计仍为 7/13。 <br> [表 III 七位码第 3 至 7 级](../directions/qec/FERN_STEANE_JOINT_COMPARISON.md)中，第 5 至 7 级通过，第 3、4 级点值超差。 |
| [AtomFlow，原子搬运](../directions/rearrangement/ATOMFLOW_EDGES_COMPARISON.md) | 图 7 中心 320 格相同。按作者序列，外围 27 格不同，保留原子数比原图多 5。 [图 8 读包间隔](../directions/rearrangement/ATOMFLOW_PACING_COMPARISON.md)中，固定间隔通过 107/109 个边界。两处超差同属第 11 次搬运的同一时刻，差 +1.025 像素。用作者的实际到达记录回放通过 109/109。 [到达时刻反演](../directions/rearrangement/ATOMFLOW_ARRIVALS_COMPARISON.md)中，第 11 包的时间戳 14 只需提前 1.900217 μs，全部 109 个边界就落入原图容差。这是反演的最小改动。 <br> [图 8 共用读包周期](../directions/rearrangement/ATOMFLOW_CLOCK_COMPARISON.md)显示，图 8 允许 0.773658 至 0.774342 ms。作者注释 0.7745 ms 通过 107/109，记录首尾估计 0.773963 ms 通过 109/109，扣除两个生成锚点仍为 108/108。限于图 8 一条轨迹。反演周期不能替代表 I 的十次平均或说明作者真实时钟。 <br> [图 7 固定动作下的缺位](../directions/rearrangement/ATOMFLOW_ROUTING_COMPARISON.md)。 |
| [AtomMovr，双物种重排](../directions/rearrangement/ATOMMOVR_FIG5C_COMPARISON.md) | 图 5c 的六种规模中 InsideOut 均为 1,000/1,000，与作者一致。并行匈牙利基线最多差 3.2 个百分点。 |

## 正在运行（0 篇）

当前没有在跑的论文仿真。

## 缺少条件（26 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [Mills 等，自适应编译](../directions/compilation/ADAPTIVE_REPLAY_COMPARISON.md) | 已跑本地短训练。原版训练器、网络和权重不全，尚未按公开电路集与原预算重训。 |
| [冷原子磁光阱控制](../directions/control/MOT_MIXTURE_COMPARISON.md) | 图 4b 已按作者版训练，转冷提前。还缺原文噪声与插值设置、图 5a 漂移叠加规则。 |
| [里德堡门最优控制](../directions/control/RYDBERG_CONTROL_COMPARISON.md) | 短训练与原文 25,000 轮预算不同，初始化、动作边界和占据计分未对齐。 |
| [静磁场回归](https://arxiv.org/abs/2305.18822) | 缺线圈单位电流、地磁场的空间响应或标注数组，以及两层网络与优化设置。 |
| [冷原子实验优化算法基准](https://arxiv.org/abs/2312.13397) | 已做带噪与无噪合成基线。缺对应目标函数或原始逐次记录和完整优化器配置。 |
| [资源受限量子控制](https://doi.org/10.1002/qute.70483) | 目前只有摘要，缺哈密顿量、噪声、资源约束、主指标和训练预算。 |
| [Nie 等，测量反馈控制](../directions/control/GHZ_RETRY_COMPARISON.md) | GHZ 训练未达到原文 99.79%。作者训练超参数与权重选取规则未对齐。 |
| [多能级系统 SNAP 控制](../directions/control/SNAP_SEARCH100_COMPARISON.md) | 量化与微调仍超差。缺原始标签、样条节点、归一化和各区域权重选择规则。 |
| [Moon 等，量子点自动调谐](../directions/control/MOON_RANDOM_COMPARISON.md) | 两种搜索已运行。作者演示只给末阶段电压坐标，缺判读成功率所需的二维电流图。 |
| [Auctopus 协作实验](https://arxiv.org/abs/2610.40589) | 离线演示已跑。论文使用的提示、NV 仪器描述和历史提案记录未公开。 |
| [NV 传感与科学推理](https://arxiv.org/abs/2607.25145) | 评分与补表重算沿用作者归档。原文的自主测量没有可独立对齐的仿真目标，单列说明。 |
| [光镊阵列相位生成](https://arxiv.org/abs/2401.06014) | 已跑 GS/WGS 基线。缺 2,000 组 CCD 与 GS 相位训练对、校准及残差网络结构。 |
| [Zhou 等，贝叶斯量子比特读出](../directions/imaging-readout/ZHOU_EM_COMPARISON.md) | 图 3 的后验与公开表值吻合，属于离线重算。神经网络配置、标定和训练预算未齐。 |
| [中性原子图像重建](../directions/imaging-readout/PROJECTION_ROUNDING_COMPARISON.md) | 相关 HLS 代码指向后续版本。缺论文输入、占据阈值和原周期模型。 |
| [模糊聚类量子读出](https://doi.org/10.1145/3847660) | 目前只有摘要，缺 I/Q 数据或生成模型、标签划分、聚类参数和置信阈值。 |
| [自适应纠错与 CMDA](../directions/qec/CMDA_PEELING_COMPARISON.md) | 平稳 MWPM 基线已运行。作者逐门噪声、热点、边界和 PPO 训练细节未确认。 |
| [QCOP，校准与解码](https://doi.org/10.1098/rsos.260812) | 已跑独立匹配基线。作者演示未训练 CNN/GRU，缺完整错误模型及解码配置。 |
| [Bluvstein 等，中性原子容错架构](../directions/qec/ED8A_JOINT_COMPARISON.md) | 图 2d、2e 仅重算公开数据。扩展图 8a 缺原电路时序、匹配图和预算。未分解图尚未排除。 |
| [大规模光镊阵列组装](../directions/rearrangement/LIN_COMPLEX_COMPARISON.md) | 已跑缩小网格和静态样本。缺作者 CNN、动态训练样本和位置误差标定。 |
| [Yan 等，实时中性原子组装](../directions/rearrangement/MMH_LOADING_COMPARISON.md) | MMH 中大规模的距离和步数未同时吻合。缺原始初态、目标坐标和 TDH 费用规则。 |
| [大规模阵列快速组装](../directions/rearrangement/FAST_MATCHING_COMPARISON.md) | 已做匹配基线。缺 GNN 训练样本、改进竞价与相位更新细则。 |
| [光镊一维重排 PPO](../directions/rearrangement/PPO_LONG_COMPARISON.md) | 已测试多种装载与动作选择。原 A* 规则、初态和奖励细节仍缺。 |
| [卷积网络单原子分配](../directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md) | 已复算匈牙利标签。训练集、并列解处理、通道数与训练预算不明。 |
| [Wang 等，Tetris](../directions/rearrangement/TETRIS_COMPARISON.md) | 图 2a 活动行列相符，整帧为 9/10。图 3 位移仍有系统偏差，缺原配对、重抽与分母规则。 |
| [FPGA 原子重排 QRM](../directions/rearrangement/QRM_CYCLES_COMPARISON.md) | 部分可见位吻合，全板与时序仍不符。缺四轮使能调度和原测试向量。 |
| [Li 等，并行重排 PPM](../directions/rearrangement/PPM_MARKERS_COMPARISON.md) | 原图 40 个均值仅 1 个相容。缺约简匹配、轨迹修正和批次计分规则。 |

## 另列背景或综述（2 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [光镊深度学习综述](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013) | 提供方法与文献索引，没有单一仿真任务。 |
| [可重构原子阵列逻辑处理器](https://www.nature.com/articles/s41586-023-06927-3) | 2023 年实验架构背景，未确定独立仿真目标。与扩展图 8a 的论文分别登记。 |
