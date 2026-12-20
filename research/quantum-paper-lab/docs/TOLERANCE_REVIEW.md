# 论文中的近似数会影响哪些复现结论？

2026 年 12 月 19 日，按[累计清单](SIMULATION_PROGRESS.md)复查。除[连续变量密集编码](../directions/control/DENSE_CODING_COMPARISON.md)外，其余 69 篇中，**没有发现仅因一个有原文依据的近似数超出半个末位，就被挡在完整复现之外的论文**。有些单项确实值得换个角度看，尤其是 BDSW 的制备成本和宽带传态的带宽。

本次按论文去重，查看已有对照、运行记录和原文摘录。对 34 篇部分复现逐篇检查剩余主结果。对已达标、缺条件和背景条目核对既有结论及缺项。未重跑仿真或逐篇重读全部原文。差值均为仿真减论文。

**后续更新。** 首次复核之后，[Fern 等，广义 Shor 码与七位 CSS 码](../directions/qec/FERN_THRESHOLDS_COMPARISON.md)补做了七个临界值相邻输入的完整迭代和四档偏移分界。按[这篇的追加判据](../directions/qec/results/fern-thresholds-20261219/protocol.md)计为第 9 篇。原半末位通过 4/9，未舍入值直接比一个末位为 8/9。四阶系数较 6.14726 高 0.000015747473，用正文 x、k 换算后高 0.000007706216。作者取整顺序未知。ε=0.3 只检验数学迭代。 下文保留复核当时的分类与结果。

**第 10 篇更新。** [van Loock 等，宽带传态](../directions/control/BROADBAND_COMPARISON.md)按[近似数和推断设置](AGENT_GUIDE.md#近似数和推断设置)计入完整复现。归一化步长 0.1 为整组数据推断，作者未确认。扫描复算十个约数全部吻合。连续求根按原 ±0.05 通过 1/10。式 (62) 换算得 0.501266，较正文 0.56 低 0.058734。下表保留首次复核时的结果。

**第 11 篇更新。** [Shor 与 Smolin，分块纯化](../directions/qec/SHOR_CHART_COMPARISON.md)按[近似数规则](AGENT_GUIDE.md#近似数和推断设置)计入完整复现。完整复现（含推断设置，作者未确认）。表 I 的 16 种输入均吻合。表 II 用步长 0.000060 扫描、遇半取偶，14 个印数全部吻合。图 3 按 0.0001 取点，202 个实线正产率节点和 832 个图形位置均符合。表和图分别推断，作者的工作簿和制表程序未取得。连续根按原 ±0.00005 通过 9/14，同横坐标产率按半线宽通过 609/832。下表保留首次复核时的分类。

## 第 8 篇的判定依据

[正式版第 3 页式 (14)](https://authors.library.caltech.edu/api/records/ar1s5-xbt97/files/BRApra00.pdf/content#page=3)给出压缩量约 0.7809，对应约 6.78 dB 和约 1.884 个光子。按[未舍入的解](../directions/control/results/dense-crossings-20261218/comparison.csv)，前两项符合，光子数 1.883485761829 比文中约数低 0.000514238171，比项目原定的误差上限 0.0005 多 0.000014238171。先用文中压缩量换算，得到 1.883697419，显示为 1.884。作者未交代计算顺序。

四种方案的 804 个容量值、相对优劣和另一处精确交点 n=1 均符合。[有限光子数计算](../directions/control/DENSE_FOCK_COMPARISON.md)也支持同一计数交点。按本次决定接受这一处派生近似数，整篇计入完整复现。原协议仍是 5/6。将同样的回代用于零拍交点会得到 0.999981567，故不能把回代当成通用的求根方法。

## 部分复现中最值得复核的 9 篇

其中 5 篇涉及印刷或输入精度，2 篇涉及取点规则，另 2 篇已有抽样或回放对照。按印刷末位的一半判断是本项目对部分确定性数值采用的办法，不能直接套用到抽样结果或图线。

| 论文与记录 | 哪一处可能受精度或读值方式影响 | 整篇还差什么 |
|---|---|---|
| [Bennett 等，纠缠提纯与纠错](../directions/qec/BDSW_HASHING_COMPARISON.md) | BDSW 第 16 页写 0.117 ebit。[精确下界和可达解](../directions/qec/BDSW_FORMATION_COMPARISON.md)均为 0.117618873771，差 +0.000618873771，超出 ±0.0005。截断可得 0.117，四舍五入得 0.118。 | [搜索中曾找到](../directions/qec/BDSW_FIRST_HIT_COMPARISON.md)原文的 11 步、6 个 BXOR，最终选中 9 步、6 个 BXOR。原搜索预算、选取细节和对应门序不全。 |
| [Meier、Eastin 与 Knill，魔态蒸馏](../directions/qec/MEK_COMPARISON.md) | MEK 表 I 的 AAAA 成本为 696.6651，对 696.6 差 +0.0651，原限 ±0.05。将[原表复算值](../directions/qec/results/mek-precision-20261215/comparison.csv)中 exact 组的错误率统一截到一位有效数字，能对上 AA、AAA、AAAA，却让 B、BB 不符。 | [刊版图 6 和表 1](../directions/qec/MEK_JOURNAL_COMPARISON.md)的 AA、AAAA 区间仍不相交。成本统一截到一位小数又会错开 AA、BAA、BAAA。印刷电路也存在连线差异。 |
| [Fern 与 Whaley，信道容量下界](../directions/qec/FERN_WHALEY_COMPARISON.md) | 表 III 的[两处无限长阈值](../directions/qec/FERN_LIMIT_COMPARISON.md)差 −7.87×10⁻⁹ 和 −6.21×10⁻⁹ 个百分点，原限 ±5×10⁻⁹。有限码长可使印数吻合。 | 表中明列无限长。退极化 n=1 另差 −1.996159×10⁻⁶ 个百分点，表 I 原码序仅 4/6。十层退极化的[配对抽样已通过](../directions/qec/FERN_DEPOL_PAIRED_COMPARISON.md)。 |
| [Fern 等，七比特 CSS 码](../directions/qec/FERN_DISK_COMPARISON.md) | 对角临界值 0.870807521334 对 0.870807，差 +5.21334×10⁻⁷，刚超出 ±5×10⁻⁷。圆盘边界已通过。 | [九项联合检查](../directions/qec/FERN_PRECISION_COMPARISON.md)按原精度通过 4/9，54 种统一中间精度及取整组合最多符合 6/9。临界值和导数的印数也无法同时满足。 |
| [Takeno 等，压缩光谱](../directions/control/TAKENO_OPO_COMPARISON.md) | 标称 3.9° 代入式 (1) 得 −8.673703 dB，对正文 −8.66 差 −0.013703 dB。另作小角近似得 −8.660280 dB，差 −0.000280 dB。若角度是约数，3.907872° 至 3.916805° 也能同时解释正文和图 3 曲线。 | [原计算细节](../directions/control/TAKENO_IDEAL_COMPARISON.md)未确认。图 4 色带已通过 5,367/5,367，图 3 的理论方块还缺八档实测标定。 |
| [van Loock 等，宽带传态](../directions/control/BROADBAND_COMPARISON.md) | 图 5、6 的带宽连续求根只符合 1/10。按频率步长 0.1 取最后一个合格点再乘二，[10/10 均能解释](../directions/control/BROADBAND_GRID_COMPARISON.md)。例如 5.996666 变为原文 5.8。 | 原文未给取点步长。式 (62) 回算的频率 0.501266 与正文 0.56 另差 −0.058734。 |
| [Shor 与 Smolin，分块纯化](../directions/qec/SHOR_SMOLIN_COMPARISON.md) | 表 II 连续根符合 9/14。其余五项低约 0.000059 至 0.000087，原限 ±0.00005。改成扫描到首个正产率点能解释部分差异。 | [任意共同等距网格](../directions/qec/SHOR_GRID_CONFLICT_COMPARISON.md)最多解释 13/14。[图 3](../directions/qec/SHOR_NODES_COMPARISON.md)同横坐标只有 609/832，原始采样节点未确定。 |
| [Hu 等，GraphQEC](../directions/qec/GRAPHQEC_BB144_COMPARISON.md) | BB144 表 1 为 0.0000955000，40 万次得 0.0000949776，差 −0.0000005224。按整次解码计入 12 个逻辑位之间的相关性，与首发计数相容，已经通过。 | 按正文筛选拟合，BP-OSD 和 GraphQEC 的阈值差分别为 +0.000293737 和 −0.000289693。[BB 阈值拟合](../directions/qec/GRAPHQEC_BB_SUBSETS_COMPARISON.md)在已查的 15,848 种共同选点中无一同时符合。 |
| [AtomFlow，原子搬运](../directions/rearrangement/ATOMFLOW_EDGES_COMPARISON.md) | [图 8 固定间隔](../directions/rearrangement/ATOMFLOW_PACING_COMPARISON.md)的两个边界同属一个时刻，各超出 1 像素容差约 0.025 像素。按[原始到达时刻](../directions/rearrangement/ATOMFLOW_ARRIVALS_COMPARISON.md)回放已有 109/109。 | 表 I 的[公开五次时延](../directions/rearrangement/ATOMFLOW_TABLE_STEPS_COMPARISON.md)可与十次统计量的舍入范围相容，另五次未知。图 7 外围仍差 27 格，多 5 个原子。 |

## 其余 25 篇部分复现

| 论文与记录 | 现有结果及不能由显示末位消除的差异 |
|---|---|
| [Schier 等，离子搬运](../directions/compilation/RLIONS_QV_COMPARISON.md) | 给定动作下图 4–6 的 84 个均值、表 III 的 5 个上限相符。仍缺原策略重训。 |
| [Sivak 等，强化学习纠错](../directions/qec/SIVAK_TRANSFER_COMPARISON.md) | 图 S8 中档通过。图 5c 从码距 13 到 15 的学习速度变化为 −4.780%，原图 −5.536%，差 +0.756 个百分点。[两档原始训练设置](../directions/qec/SIVAK_FIG5C_SETTINGS.md)未齐。 |
| [Kuzmanović 等，失谐鲁棒门](../directions/control/ROBUST_WAVEFORMS_COMPARISON.md) | 图 5 训练区 748 个值通过，图 6 不保真度仅 59/179。给定波形的仿真也未覆盖原训练过程。 |
| [Fujii 与 Nakajima，量子储备池](../directions/control/FUJII_RESERVOIR_COMPARISON.md) | 图 8 奇偶校验的整线通过数为 0/48，[改变误差棒解释](../directions/control/FUJII_ERROR_BARS_COMPARISON.md)仍为 0/48。另有 NARMA 和基线差异。 |
| [Braunstein 与 Kimble，连续变量传态](../directions/control/BRAUNSTEIN_KIMBLE_COMPARISON.md) | 式 (12) 两数的差均在 ±0.00005 内。[图 2b 中心高度](../directions/control/BK_KERNEL_COMPARISON.md)仍差约 0.04947，轮廓偏差超出读图误差。 |
| [Cirac 等，腔间态传输](../directions/control/CIRAC_TRANSFER_COMPARISON.md) | 末态振幅已达标。[图 2 首谷](../directions/control/CIRAC_PULSES_COMPARISON.md)偏差 0.01029，量化和插值至多解释 0.000459。图 3 仅 3/150。 |
| [Birnbaum 等，光子阻塞](../directions/control/BIRNBAUM_BLOCKADE_COMPARISON.md) | 简并模型 0.034983 对约 0.03 已通过。正文修正模型 0.053929 对 0.02，差 +0.033929，远超 ±0.005。 |
| [Zhang 等，连续变量传态](../directions/control/ZHANG_TELEPORT_COMPARISON.md) | 保真度 0.68618 和噪声 2.82094 dB 可显示为 0.69 和 2.82 dB。[多档泵浦下的两支谱](../directions/control/ZHANG_PUMP_MODEL_COMPARISON.md)按借用的损耗模型仍有六档不能同时解释，原绘图函数未给出。 |
| [Duan 与 Kimble，多原子纠缠](../directions/control/DUAN_COMPARISON.md) | 五原子概率 0.00017442 对 0.00019，差 −0.00001558，原限 ±0.000005。加回正文排除的端点会改变事件定义，另有联合概率差异。 |
| [Duan、Wang 与 Kimble，中性原子门](../directions/control/NEUTRAL_GATES_COMPARISON.md) | 图 3A 波形已吻合。[离散外场对照](../directions/control/NEUTRAL_BATH_COMPARISON.md)下图 3B 八个保真度仍全部偏低，静态损失依赖衰减约定。 |
| [Lougovski 等，W 态边界](../directions/control/W_STATE_COMPARISON.md) | 图 12 有一点只超边界约 0.00033。图 11、12 原条件下仍有 24/37 点超差。[限制同相](../directions/control/W_PHASES_COMPARISON.md)能解释虚线，但相位条件尚未确认。 |
| [Duan 与 Kimble，腔辅助光子门](../directions/control/PHOTONIC_CPF_COMPARISON.md) | 图 2b 仅 1/5，图 2c 的五个损失点均超差。g=3 时差 +0.145417，原限 ±0.004。 |
| [Kimble 等，量子无损干涉仪](../directions/control/QND_OPTICS_COMPARISON.md) | 表 II 和多幅曲线通过。[期刊图 4](../directions/control/QND_JOURNAL_COMPARISON.md) 的固定压缩角虚线计入读图误差后仍有 84/152 个位置超差。 |
| [Boozer 等，单原子激光](../directions/control/BOOZER_LASER_COMPARISON.md) | 图 7、8 布居已通过。图 10 按式 (1) 得 12/57，[图 12c、d](../directions/control/BOOZER_MODE_SYMMETRY_COMPARISON.md) 原模型仅 2/99。失谐与场参数未对齐。 |
| [Winklmann 等，原子检测](../directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md) | 用作者给出的方差时图 4、5 的指定项均通过。本地相机方差和后续分类仍有差异，[图 11 的联合高斯阈值](../directions/imaging-readout/DETECTION_JOINT_COMPARISON.md)仅 6/64 组可行。 |
| [Anteneh，光学参数估计](../directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md) | v4 图 9 用作者模型和代码取样通过 40/40。图 10 两面板为 38/39、36/38。独立重训图 5 三次均未重现集成的平均优势。图 11 统一误差后也未重现边界优势。 |
| [Bausch 等，AlphaQubit](../directions/qec/ALPHA_READOUT_COMPARISON.md) | 密度曲线 183/183。按图注 0.5% 泄漏先验后验仅符合 833/1,035 点，改先验会改变条件。仍缺原解码器训练和逻辑错误率。 |
| [Yan 等，神经解码基准](../directions/qec/NEURAL_DECODERS_COMPARISON.md) | 图 3a 大网络码距 3 均值已通过，[码距 5 选模均值](../directions/qec/YAN_SHARED_COVERAGE_COMPARISON.md)差 +1.41131 个百分点。四个码距的 [MWPM 基线](../directions/qec/YAN_FIGURE3_MWPM_COMPARISON.md)已通过，但共同样本覆盖比例无法同时解释网络均值、端点和 MWPM，原训练数据量等未齐。 |
| [Colmenarez 等，表面码编码](../directions/qec/COLMENAREZ_COMPARISON.md) | 图 5 旋转 UEA 原电路 4/67，[给桥接位再加一次 X 噪声](../directions/qec/COLMENAREZ_DEM_COMPARISON.md)可达 67/67。实际作图电路未公开，这一步改变了噪声模型。 |
| [Lahiri 与 Marquardt，容错电路](../directions/qec/LAHIRI_STATE_PREPARATION_COMPARISON.md) | 表 I 四条基线的电路规模和故障检查相符。尚未复现语言模型搜索。 |
| [Zen 等，容错态制备](../directions/qec/ZEN_FIVE_VERIFICATION_COMPARISON.md) | 图 9b 印刷门序为 13/20。[固定电路枚举](../directions/qec/ZEN_RECOVERY_SPACE_COMPARISON.md) 65,536 张恢复表最多 33/40，实际门序与恢复表未确认。 |
| [Deutsch 等，DEJMPS](../directions/qec/DEJMPS_COMPARISON.md) | 图 1、2 的 132 点通过。初值 0.55 的十轮留存比值为 3.103513 或 1。正文约千倍的初值、版本和停止条件不全。 |
| [DiVincenzo 等，猫码](../directions/qec/CAT_CAPACITY_COMPARISON.md) | 表 I 与图 9 已通过。图 8 有 245 个点超出半线宽。[注 36 的 3×5 阈值](../directions/qec/CAT_BLOCK_AXES_COMPARISON.md)在 7,776 种固定轴下最近为 0.810918641420，对 0.81112 仍差 −0.000201358580。 |
| [Jesse Fern，自适应级联](../directions/qec/FERN_ADAPTIVE_COMPARISON.md) | [表 III、IV](../directions/qec/FERN_TABLE_PRINT_COMPARISON.md)有限级通过 21/32。括号可能涉及统计精度，仍有点估计偏离，四个无穷级未复现。 |
| [AtomMovr，双物种重排](../directions/rearrangement/ATOMMOVR_FIG5C_COMPARISON.md) | 图 5c 的六种规模均达 1,000/1,000。并行匈牙利基线最多差 3.2 个百分点，目标规模有冲突，另有原料足够仍重排失败的例子。 |

## 已完整复现的另外 7 篇

这些论文的原判定已考虑对应数值精度、图线或统计误差。Smith 与 Smolin 的参考线有直接的原文精度依据，未舍入的结果仍可查。

| 论文与记录 | 既有判定 |
|---|---|
| [Braunstein 等，传态与贝尔不等式](../directions/control/DOMAINS_COMPARISON.md) | 分界 0.656914 对原文约 0.66，差 −0.003086。图 1–5 通过。 |
| [Bravyi–Kitaev，魔态蒸馏](../directions/qec/BRAVYI_KITAEV_COMPARISON.md) | 两套协议的阈值与曲线均已通过。 |
| [Bravyi–Haah，低开销魔态蒸馏](../directions/qec/BRAVYI_HAAH_COMPARISON.md) | 表 I 的 28 个序列、84 个数值和图 3 的 56 点已通过。 |
| [Bennett 等，BBPSSW](../directions/qec/BBPSSW_DOMAIN_COMPARISON.md) | 阈值 0.810710 对 0.8107，差 +0.000010。图 1 和公式比较已通过。 |
| [Rahn 等，级联码](../directions/qec/RAHN_CURVES_COMPARISON.md) | 五比特码阈值 0.137628 对 0.1376，差 +0.000028。曲线和表 I 已通过。 |
| [Smith 与 Smolin，退化码](../directions/qec/SMITH_VERSIONS_COMPARISON.md) | 按初版正文给出的精度显示，图 2 参考线 3/3。直接使用未舍入根为 2/3。图 1 按正文噪声方向通过。 |
| [Peters 等，单原子冷却](../directions/control/PETERS_BLOCKS_COMPARISON.md) | 作者修订版的主要仿真通过。按原预算重训，高温仿射曲线 100/100 个时点在同时带内。首轮 97/100 分开保留。后续初版核对因冷却时间、表 I 和图 7 超差一度列为部分复现。12 月 21 日[重判初版](../directions/control/PETERS_V1_COMPARISON.md#初版核心结论复核)，提速、留存、阻尼与跨工况表现支持核心结论，初版仿真计入完整复现。原容差和单项结果保留。 |

## 缺少条件的 26 篇及另列的 2 篇

这些条目按缺少的可比条件核对。部分做过基线、短训练或公开数据重算，放宽数值精度仍然补不上下列条件。

| 论文与记录 | 主要缺项或范围 |
|---|---|
| [Mills 等，自适应编译](../directions/compilation/ADAPTIVE_REPLAY_COMPARISON.md) | 完整 GINE、PPO 训练程序及原预算重训。 |
| [冷原子磁光阱控制](../directions/control/MOT_MIXTURE_COMPARISON.md) | 噪声、插值和图 5a 漂移叠加规则。 |
| [里德堡门最优控制](../directions/control/RYDBERG_CONTROL_COMPARISON.md) | 原 25,000 轮预算、初始化、动作边界与计分。 |
| [静磁场回归](https://arxiv.org/abs/2305.18822) | 磁场响应或标注数组及网络设置。 |
| [冷原子实验优化算法基准](https://arxiv.org/abs/2312.13397) | 原始逐次记录或目标函数及优化配置。 |
| [资源受限量子控制](https://doi.org/10.1002/qute.70483) | 全文模型、噪声、资源约束和预算。 |
| [Nie 等，测量反馈控制](../directions/control/GHZ_RETRY_COMPARISON.md) | 训练超参数和选取权重规则。仍未达到 99.79%。 |
| [多能级系统 SNAP 控制](../directions/control/SNAP_SEARCH100_COMPARISON.md) | 标签、样条节点、归一化和分区选模。 |
| [Moon 等，量子点自动调谐](../directions/control/MOON_RANDOM_COMPARISON.md) | 判定成功率所需的二维电流图。 |
| [Auctopus 协作实验](https://arxiv.org/abs/2610.40589) | 原提示、仪器描述和历史提案。 |
| [NV 传感与科学推理](https://arxiv.org/abs/2607.25145) | 目前仅能重算作者归档，自主测量没有可独立对齐的仿真目标。 |
| [光镊阵列相位生成](https://arxiv.org/abs/2401.06014) | 2,000 组训练对、标定和残差网络结构。 |
| [Zhou 等，贝叶斯量子比特读出](../directions/imaging-readout/ZHOU_EM_COMPARISON.md) | 图 3 属于离线重算。缺网络、标定及原训练预算。 |
| [中性原子图像重建](../directions/imaging-readout/PROJECTION_ROUNDING_COMPARISON.md) | 原输入、占据阈值和周期模型。发现的代码属于后续版本。 |
| [模糊聚类量子读出](https://doi.org/10.1145/3847660) | I/Q 数据或生成模型、标签、聚类参数和置信阈值。 |
| [自适应纠错与 CMDA](../directions/qec/CMDA_PEELING_COMPARISON.md) | 逐门噪声、热点、边界和策略训练设置。 |
| [QCOP，校准与解码](https://doi.org/10.1098/rsos.260812) | 完整错误模型、CNN/GRU 训练和解码配置。 |
| [Bluvstein 等，中性原子容错架构](../directions/qec/ED8A_JOINT_COMPARISON.md) | 扩展图 8a 的电路时序、匹配图和预算。图 2 为公开数据重算。 |
| [大规模光镊阵列组装](../directions/rearrangement/LIN_COMPLEX_COMPARISON.md) | 作者网络、动态样本和误差标定。 |
| [Yan 等，实时中性原子组装](../directions/rearrangement/MMH_LOADING_COMPARISON.md) | 原始初态、目标坐标和费用规则。距离与步数未同时吻合。 |
| [大规模阵列快速组装](../directions/rearrangement/FAST_MATCHING_COMPARISON.md) | 图网络样本、改进竞价和相位更新规则。 |
| [光镊一维重排 PPO](../directions/rearrangement/PPO_LONG_COMPARISON.md) | 原 A* 规则、初态与奖励细节。 |
| [卷积网络单原子分配](../directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md) | 训练集、并列标签处理、通道数和训练预算。 |
| [Wang 等，Tetris](../directions/rearrangement/TETRIS_COMPARISON.md) | 配对、重抽和分母规则。图 3 位移有系统偏差。 |
| [FPGA 原子重排 QRM](../directions/rearrangement/QRM_CYCLES_COMPARISON.md) | 四轮使能调度、时序模型与原测试向量。 |
| [Li 等，并行重排 PPM](../directions/rearrangement/PPM_MARKERS_COMPARISON.md) | 约简匹配、轨迹修正和批次计分规则。40 个均值仅 1 个相容。 |

另列的两篇为[光镊深度学习综述](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013)和[可重构原子阵列逻辑处理器](https://www.nature.com/articles/s41586-023-06927-3)，分别用于方法索引和实验架构背景，均无单独登记的仿真验收目标。
