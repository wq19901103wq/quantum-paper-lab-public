# AI × 量子计算论文订阅

## 仿真复现进展

[全项目累计进度与逐篇清单](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md)按五个方向和[四类状态](research/quantum-paper-lab/docs/AGENT_GUIDE.md#论文复现进度分类)汇总。续跑时保留此前达标的图表，当前状态只计一次。另见[逐篇容差复核](research/quantum-paper-lab/docs/TOLERANCE_REVIEW.md)。

五个方向共登记 **133 篇**，按论文去重，**107 篇已有仿真成果**。**累计完整复现 55 篇，部分复现 52 篇**。当前部分复现 52 篇、正在运行 0 篇，缺少条件 24 篇，另列背景或综述 2 篇。128 篇有过运行，共 925 项。下表保留历次对照，最新状态见[逐篇清单](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md)。

[Anteneh 的量子参数估计](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_SEEDS_COMPARISON.md)仍为部分复现。图 5 重新选模八次，七次完成配对。四次集成在多数失谐点更准，七次的平均误差却都高于单网。另一次训练失败。

[Miao 等的四元神经解码](research/quantum-paper-lab/directions/qec/MIAO_BP4_COMPARISON.md)部分复现。1% 噪声下，两个短码增加校验后，用 6 轮达到普通 32 轮约 1/250 和 1/615 的帧错误率。训练能更好地利用简并性，但码距 10、4.5% 噪声下，18 轮神经解码的错误率高于优化基线。

[Chongder 的旋转表面码神经解码](research/quantum-paper-lab/directions/qec/CONFIDENCE_GATE_COMPARISON.md)部分复现。五次重训均支持低置信度时转交能减少错误。固定到原文的 3,093 次转交后，五个模型在各自五万条独立测试上错 552–1,022 次，原表为 94 次。

[Jarapla 与 Gundu 的重复码神经解码](research/quantum-paper-lab/directions/qec/REPETITION_NEURAL_COMPARISON.md)按五轮重复码重训 157 个模型，核心仿真完整复现（含推断设置，作者未确认）。四档码距下匹配平均都胜过三个网络。d=3 全分布复核也得到同一方向。批量计时在 d=5 不稳定。

[Arlt 等的非局域光子门](research/quantum-paper-lab/directions/control/NONLOCAL_GATES_COMPARISON.md)中，13 张图的 90 个基输入全部符合。若只固定光子总数，8 张图仍可能让多个光子走同一路。一般串接的筛选条件未决，整篇部分复现。

[Anteneh 图 5a 的多数档对照](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-28-日晚的五篇核对)中，作者集成在留出测试的 40 档中赢了 33 档，三组重训分别赢了 17、17、13 档。第三组即使计入测试抽样误差也未过半，整篇仍为部分复现。

[12 月 28 日凌晨的八篇对照](research/quantum-paper-lab/docs/SIMULATION_PROGRESS.md#12-月-28-日凌晨的八篇对照)均为已有部分复现的续算。Schuld 的五阶串行电路可达到近零误差，固定预算训练仍未稳定达到原图水平。Wise 逐条校准 T₂ 后，δ 误差仍为 67.455%。Liu–Poulin 的 BP 双侧失败率为 7.06619%，旧训练的漏检和计数口径已更正。

[Tacchino 等 v1 的量子感知机与二值图案识别](research/quantum-paper-lab/directions/control/TACCHINO_PERCEPTRON_COMPARISON.md)。预印本核心仿真完整复现。图 4 的八个样本和全部 65,536 个输入的分类都符合，十字和反色共有 274 个正例。图 3d 柱高只通过 216/256，128 个概率恰为 0.25，反驳正文的严格小于。附加采样解释含推断设置，作者未确认。期刊版的训练另列。

[Schuld 等的量子模型数据编码与频谱](research/quantum-paper-lab/directions/control/SCHULD_ENCODING_COMPARISON.md)。新增部分复现。单次编码只拟合匹配的一阶目标。重复五次后，串行和并行都有五阶频率。原图两条曲线的均方根误差约为 0.02221、0.02682，固定末步的五次训练中位数为 0.15978、0.02241。另取 100 个种子，串行 22 次、并行 73 次达到 0.05 以内。

[Yan 图 3a 的两个码距与两档训练规模](research/quantum-paper-lab/directions/qec/YAN_MLP_SCALE_D5_COMPARISON.md)。码距 3 的两档均值跨过了匹配，码距 5 的两档都未跨过。码距 5 的 Large MLP 从十万条扩到五十万条，选模错误率均值从 8.86933% 降到 3.24400%，分别比原图高 1.35265、0.67611 个百分点。独立测试从 9.24200% 降至 3.38533%，仍高于匹配的 1.46800%。

[Yan 图 3a 的 Large MLP 同架构扩样](research/quantum-paper-lab/directions/qec/YAN_MLP_SCALE_COMPARISON.md)。码距 3 从 10 万条扩到 50 万条，三次选模错误率均值由 1.83000% 降到 1.55267%，匹配为 1.67000%。独立测试由 1.78667% 降到 1.52867%，匹配为 1.59000%。按全信道加权，平均错误率由 1.82384% 降至 1.61314%，匹配为 1.71751%。

[Yan 图 3a 的历史网络和查表对照](research/quantum-paper-lab/directions/qec/YAN_LOOKUP_COMPARISON.md)。十万条训练后，三份历史网络在已见输入上比匹配少错 0.01376 个百分点，在未见输入上多错 0.13941 个百分点，合计多错 0.12565 个百分点。查表在未见或平票时采用匹配，50 万条的 32 组均胜过匹配。默认输出 0 时全部落后。

[磁光阱图 5a 的参考动作与奖励归一化](research/quantum-paper-lab/directions/control/MOT_REFERENCE_COMPARISON.md)。替换模式 +0.82 的冻结末态奖励比为 0.22836，参考动作补偿漂移后为 0.99377，原图为 0.95752。−0.82 同一规则下为 0.58521，原图为 1.02565。分母的选法仍待确认。

[磁光阱末段奖励的期望上界](research/quantum-paper-lab/directions/control/MOT_EXPECTATION_COMPARISON.md)。图 5a 慢档同时覆盖图例 0.33 Γ 与推断的 2 MHz 两种速率。相对本地无漂移末态，四个期望奖励比上界为 0.231 至 0.552，原图末点高度比约 0.941 至 0.944。期望之比限于本地参照及假设的偏移分布，不能判定单次样本比值。

[磁光阱图 5a 慢漂移与末步冷却](research/quantum-paper-lab/directions/control/MOT_SLOW_COMPARISON.md)。慢漂移替换模式 +0.33 和 −0.33 的最低奖励比为 0.02075、0.05245，原图约 0.82186、0.72276。负向第 88,000 回合窗口仅恢复末步冷却，奖励由 0.525 升至 8.223。四个慢档均未达到原图最低水平。末步干预仅解释 32 个回合。

[磁光阱快漂移下初训与末态策略的配对评估](research/quantum-paper-lab/directions/control/MOT_ADAPTATION_COMPARISON.md)。八组末态策略均优于初训，奖励为无漂移组的 1.82% 至 24.36%。与知道漂移终值的固定动作相比，胜两组、负五组，另一组逐回合相同。补充评估限于种子 42 的冻结策略。

[Fujii 与 Nakajima 图 4c 的时间曲线与表 II](research/quantum-paper-lab/directions/control/FUJII_LAG_COMPARISON.md)。延迟 17 的案例 2 和 4，仅用前半段时间曲线得到的全段 NMSE 下界为 0.03351 和 0.02557，超过表 II 的 0.025 和 0.017。原图重算，假定各坐标误差不超过 0.002。图表取例和计分是否一致仍未决。

[磁光阱图 5a 的回合计数和漂移单位](research/quantum-paper-lab/directions/control/MOT_TIMING_COMPARISON.md)。图 5a 的 4,226 个奖励路径端点全部与从第 1,200 回合起每 210 回合一个位置相容。按图例给出的漂移速率通过 587/973 点，按整数 MHz 推断通过 971/973 点。原图推断，作者未确认。只对照时间轴、输入和原有初训形状，未按新推断重训。

[Eisert 等的机械链开关与远端纠缠](research/quantum-paper-lab/directions/control/EISERT_SWITCH_COMPARISON.md)。部分复现。图 1 无损曲线通过 2,695/2,700 点，按共同纵轴比例推断可通过全部。图 2 取第一个局部峰通过 0/100。c=0.1 的无限链在 n=504 仍有 0.000002091 的正峰。

[磁光阱快漂移后的装载和冷却限制](research/quantum-paper-lab/directions/control/MOT_LIMITS_COMPARISON.md)。图 5a 快漂移停止后，末点高度比原图 0.958–1.026，实算奖励比 0.018–0.261。固定末窗偏移和装载噪声，八组上界 0.036–0.310。正向漂移限制冷却，负向漂移限制装载。

[HHPW 低空间开销魔态蒸馏](research/quantum-paper-lab/directions/qec/HHPW_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 5.1 九种电路的 27 项资源和阶数、9 项首项系数均与附表相符，曲线 53/54 点通过。协议 23 的最高噪声点 4.2710×10⁻⁹ 对原图 2.7939×10⁻⁹，重复十批仍超差。

[Dür 等的量子中继器、纯化资源与等待时间](research/quantum-paper-lab/directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md)。部分复现。图 4、7、8 的 229 点均通过。按图注图 12 通过 83/200，取 p₂²=0.95 后通过 200/200。第 12 页 A、B 四个时间及 C 两个额外槽数符合。含推断设置，作者未确认。

[Verstraete 等的四比特九族与混合三缠结](research/quantum-paper-lab/directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md)。部分复现。九个显式映射及四个代表态的 40 个偏迹指标均符合。按印刷式，九族 Jordan 块符合 8/9，G 的零三缠结分解通过 0/12。按超行列式求根后通过 12/12。

[Gutiérrez 等的逐门噪声与 Steane 码伪阈值](research/quantum-paper-lab/directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)。部分复现。表 VI 相干 Z 的三次、四次标度符合。系数原文 558、7870，本次 168、4067.125。表 XII 的失真、距离阈值原文 7.92、39.8 毫弧度，本次 11.016、60.673。含推断设置，作者未确认。

[Lewenstein 等的纠缠见证优化](research/quantum-paper-lab/directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md)。完整复现（横坐标网格为推断设置，作者未确认）。50 档各有 8 个独立零积态。图 1、2 的 200 个值全过 1 pt 和 0.15 pt，最大差 0.09856 pt 以内。两种容噪量同时在 b=0.27 取网格峰值 0.00346374 和 0.00357692。 一般随机秩三投影未算。

[Dennis 等的拓扑量子存储](research/quantum-paper-lab/directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md)。完整复现，限 v1 自身数值。按原连通常数支持 1.14% 充分条件。五个尺寸各 6000 次，时空最短链失败 64、12、2、0、0 次。约 11% 来自引文，熵零点在所引误差范围外。

[Volya 与 Zelevinsky 的开放多体系统超辐射相变](research/quantum-paper-lab/directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md)。部分复现。图 5 两种间距都分出 35 个快态和 35 个慢态。图 6 重现有效占据数越界。图 7 间距 50 时原图升高 84.18 个百分点，32 个样本只升高 39.48–62.35 个百分点。

[AGP 距离三纠错码的阈值与辅助态制备](research/quantum-paper-lab/directions/qec/AGP_THRESHOLD_COMPARISON.md)。完整仿真复现（含推断设置，作者未确认）。三张矩阵 84 格按印刷精度吻合。CNOT 和辅助态分别为 35235、2330 对，定理 3 的下界成立。式 (35) 的倒数比式 (36) 低 5.71×10⁻¹⁰，旧临界率容差 1/4。

[Knill、Laflamme 与 Zurek 的级联容错阈值](research/quantum-paper-lab/directions/qec/KLZ_THRESHOLDS_COMPARISON.md)。完整仿真复现。17 个计数和 4 个保守阈值按显示精度相符。32 种误差共轭保持封闭。表 II 严格相等 7/9，允许相位 8/9，图 1 下半 8/16 列符合。

[Macchiavello 的 Bell 态纯化与收敛域](research/quantum-paper-lab/directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md)。完整复现。6,160 个过半初态全部收敛。图 1 按原初值 0/22，事后推断初值 22/22，作者未确认。式 (7) 存在取等边，式 (9) 驻点为鞍点。

[Douglas 等的光子晶体冷原子多体模型](research/quantum-paper-lab/directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md)。部分复现。图 2 的 11,175 个折点和图 3 主图的 380 个归一化形状点吻合。图 3 绝对值按 5、4.56 MHz 只通过 47、61 点。由原图重建 60 个修正后的 FDTD 点。

[Asenjo-Garcia 等的准一维原子与光相互作用](research/quantum-paper-lab/directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 3 规则反射 456/456，图 5 透明窗口 667/667。图 6 无耦合第一原子点线仅过 24/66，图 7 按共振处衰减率时四线吻合。

[Murao 等的多粒子纠缠纯化](research/quantum-paper-lab/directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md)。部分复现。表 I 的 5 个门槛按首个达标格重现，图 2 两路通过 20/20、19/20。三粒子 f=0.51 时直接效率 0.032696，低于间接的 0.034006。四至六粒子 60 点归一化效率均为直接较高。

[Opatrný、Kurizki 与 Welsch 的减光子传态](research/quantum-paper-lab/directions/control/OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md)。完整复现（含推断设置，作者未确认）。减光子后平均保真度上升 0.09585，条纹可见度上升 20.51 个百分点。原文四个绝对值的严格判据均未过。

[Sørensen 与 Mølmer 的热运动离子纠缠门](research/quantum-paper-lab/directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 3 的 3920 点与图 5 两条解析线 348 点通过。非共振修正把后段均方根差从 0.03204 降至 0.01638。图 4、5 实线仍有逐点偏差。

[Cirac 等的噪声信道分布式相位估计](research/quantum-paper-lab/directions/control/CIRAC_DISTRIBUTED_QC_COMPARISON.md)。完整复现（含推断设置，作者未确认）。理想阈值 11、93。式 (27) 互推通过 122 个点，退相位使优势区间上端从 966.70 降至 798.24。图 3 实际纯化参数未知。

[Adesso、Serafini 与 Illuminati 的连续变量极值纠缠](research/quantum-paper-lab/directions/control/ADESSO_EXTREMAL_ENTANGLEMENT_COMPARISON.md)。部分复现。图 9 的 421 个顶点全部吻合。两族在 p=3、4 换序，但 p=4 的内部态比两端高 0.000031355 nat。图 2 仅 26/106 通过。

[Adesso 与 Illuminati 的高斯纠缠度量与负性排序](research/quantum-paper-lab/directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md)。完整复现（含推断设置，作者未确认）。式 (39) 字面仅 145/955 通过，按式 (37) 确定分支后 955 组吻合。严格反转 89 点。百万组均未越界，另有 50 组凸性反例。

[Wolf 等的高斯形成纠缠与光纤传输](research/quantum-paper-lab/directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md)。完整复现（含推断设置，作者未确认）。32 组混态的联合上下界吻合。两个温度下 60 组正长度排序符合，τ=1 在 0.055533 反超。图 4 通过 784 点。图 2 非对称线仅 1/31 点在线宽内。

[Fiurášek 的高斯变换与双副本蒸馏](research/quantum-paper-lab/directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md)。完整复现。192 组固定输入的反馈与条件协方差一致，96 组双副本分步与直接映射吻合。六类输入保留一对就能达到对数负性上界，最大差 1.45×10⁻¹⁵ 比特。

[Osborne 与 Nielsen 的量子相变和热纠缠](research/quantum-paper-lab/directions/control/OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md)。完整复现（含推断设置，作者未确认）。单点纠缠与次近邻峰在 λ=1，最近邻峰在 0.795986。λ=1.4 时升温使并发度从 0.072162 升至 0.079248。两张热图直接读轴通过 719/1200 点，统一换算后全部符合。

[Browne 等的高斯化与蒸馏](research/quantum-paper-lab/directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md)。部分复现。两版图 2、3 和 v5 图 4 吻合，含推断设置，作者未确认。v1 增益峰位置 λ=0.411760，高度超差。归一化态收敛有反例。

[Dell’Anno 等的非高斯传态与资源性质](research/quantum-paper-lab/directions/control/DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md)。完整复现。单光子相对双模真空的增益最高 53.709%。五种输入与减光子的交点均在原文区间内。等权 Bell 态在相干输入 r=0.5 时输给减光子态。

[Cochrane 等的条件传态](research/quantum-paper-lab/directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 4–8 的增益、相位和与数差曲线均吻合。减光子单独超过 2/3 的区间为 (0.18158038, 1/3]，左端为近似值。成功率与奇猫态保留差异。

[Adesso 与 Illuminati 的最优传态](research/quantum-paper-lab/directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md)。部分复现。图 1 九条曲线的 304 个顶点在横纵各 5 单位内。三模混态 n₁=1、n₂=2、r=0.25 有真正三方纠缠，论文网络的最优保真度为 0.498671，未超过 0.5。

[Adesso 等的多模纠缠标度](research/quantum-paper-lab/directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)。完整复现。图 1 六条曲线的 256 个折点和图 2 的 16 根可测柱均吻合。总模数增大时，双模纠缠趋于零，丢掉一模后的纠缠在 b=1.5 时趋于 0.632227 nat。

[Parker、Bose 与 Plenio 的猫态交换](research/quantum-paper-lab/directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md)仍为部分复现。图 1、2、4 的 856 个点吻合。图 5 按门定义积分，正增益从原图 32 个格点变为 26 个。去掉相位里的 h 能重现图线，但该改法与测量定义不一致。

[Ralph 与 Huntington 的密集编码](research/quantum-paper-lab/directions/control/RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 2–3 的 8523 个线段中心均吻合。n=5 时，0.48、0.33 都是两位小数下严格获胜的最大方差。连续上界仍比原文约数高 0.006446、0.005289，超出原 ±0.005。

[Vedral 与 Plenio 的纠缠度量](research/quantum-paper-lab/directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md)仍为部分复现。例 1–4 的十个原输入在全部双量子比特可分态上优化，相对熵最大差 1.46×10⁻⁹ nat。图 2 的 482 个折点均吻合。最大纠缠态按定义得到 0.585786，式 (42) 给 1。

[Kitaev 量子线](research/quantum-paper-lab/directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md)由部分转为完整仿真复现。链长从 10 站增至 11 站时，两种宇称的能量差反而增大到约 19.87 倍。分离振荡后，四个区间的衰减长度都符合原式。

[Wootters 的最优分解](research/quantum-paper-lab/directions/control/WOOTTERS_EOF_COMPARISON.md)由部分转为完整仿真复现，18 个输入的平均纠缠与闭式最大相差 3.37×10⁻¹⁵ bit。[Sivak 图 5c](research/quantum-paper-lab/directions/qec/SIVAK_JOINT_SWEEP_COMPARISON.md)的五种底噪和灵敏度组合均未达到原图学习速度，仍为部分复现。

[Schuld 等的量子干涉分类器](research/quantum-paper-lab/directions/control/SCHULD_POPULATION_COMPARISON.md)仍为部分复现。期刊表 2 说 Iris 第 2、3 类的错误率从 7% 降至零。固定全体标准化，等概率抽取测试集，先做二阶映射使平均错误率提高约 2.01–2.05 个百分点。

[Sanders 等的微波 SNAP 控制](research/quantum-paper-lab/directions/control/SNAP_SEEDS_COMPARISON.md)维持初版完整仿真复现。固定五个训练种子后，4–8 位的 20 次相邻比较都降低了门误差。4 位均值为 0.008267，仍有一次高于 0.01。位宽与保真度定义含推断，作者未确认。

[Lahiri 与 Marquardt 的容错电路](research/quantum-paper-lab/directions/qec/LAHIRI_TOOLS_COMPARISON.md)仍为部分复现。作者七次搜索的末代，三项容错代价都为零时，工具组电路浅 4–18 层。独立仿真确认其中一条 20 层电路通过 670 种单故障检查，未独立重跑智能体搜索。

[Schier 等的离子搬运](research/quantum-paper-lab/directions/compilation/RLIONS_DEADLINE_COMPARISON.md)仍为部分复现。表 II 的 100 道 6 比特电路中，有 60 道连最快的搜索批次也赶不上同题启发式。给每题至少 1 秒后，5,000 次重排都能按时交出更短方案。50 比特的限时降幅仍未知。

[Anteneh 的量子参数估计](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_HOLDOUT_COMPARISON.md)仍为部分复现。用 40 万条新轨迹测试，作者集成在 40 个失谐点中有 33 个更准。三组重训均能在多数点抵抗标签噪声，胜过单网的却只有 17、17、13 个点。

[Fujii 与 Nakajima 的量子储备池](research/quantum-paper-lab/directions/control/FUJII_PHASE_COMPARISON.md)仍为部分复现。图 4c 的混沌案例中，未越界的六量子位模型画出了外轮廓，但漏掉目标经过的部分区域。

[Nie 等的 GHZ4](research/quantum-paper-lab/directions/control/GHZ_POLICY_COMPARISON.md)在互换整条动作后，五批保真度差的区间都含零。[Lee 与 Chae 的光镊重排](research/quantum-paper-lab/directions/rearrangement/PPO_POLICY_COMPARISON.md)按最大概率选动作时四支都未成功，改为抽样后，均匀随机也能完成 973/1,000 例。两篇仍缺原训练设置。[Sivak 等的纠错训练](research/quantum-paper-lab/directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md)在先导组逐码距保持参数越多学习越慢，固定灵敏度组出现反向结果，仍为部分复现。

[Sanders 初版](research/quantum-paper-lab/directions/control/SNAP_STUDENT_COMPARISON.md)按核心仿真结论计入完整复现，**含推断设置，作者未确认**。4 位首轮 0.010273，五次均值 0.008267。[Reinschmidt 磁光阱控制](research/quantum-paper-lab/directions/control/MOT_PAIRED_COMPARISON.md)列为部分复现。固定噪声分别比较反馈和转冷时机，仍缺持续学习对照。

[五篇量子计算与 AI 论文的重判](research/quantum-paper-lab/docs/AI_REVIEW_20261221.md)均保留部分复现。Hu 的 BB144 网络在指定噪声下错误率约为基线的 1/19.60，但跨尺寸阈值排序反转。Anteneh 的集成模型两次重训在全部 40 档满足抗噪要求，三次均未在多数点胜过单网。

[Kuzmanović 等，抗失谐量子门](research/quantum-paper-lab/directions/control/ROBUST_QUTRIT_COMPARISON.md)仍为部分复现。旧计分把六段不连续的频点合成 45.4 MHz，现已更正。三能级续训后，论文给出的区间内仅 51/384 个采样点超过 99%。

[Schier 等，强化学习离子搬运](research/quantum-paper-lab/directions/compilation/RLIONS_QV_COMPARISON.md#50-比特的限时实测)仍为部分复现。50 比特的 100 题上，本地学习组全部按时完成，比原文启发式少走 13.226%，冻结权重后少走 11.875%。作者 RLIonS 最终方案少走 36.286%，其限时降幅未知。

[Anteneh，量子参数估计](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md)按 v4 重做 9 组模型搜索。作者权重重现图 9 的 40 个点。时间抖动下 2 组集成优于单网，1 组训练失败。标签噪声下 3 组平均误差均为单网更低。仍为部分复现。

[Peters 等，单原子冷却](research/quantum-paper-lab/directions/control/PETERS_V1_COMPARISON.md)初版按核心结论计入完整复现。沿用 76.8 万回合，图 4 仿真网络在 30 个可比点上均比微分器冷却更快。光子数扫描的平均留存率低 0.91 个百分点，原图低 1.31 个百分点。两侧峰值阻尼约为微分器的两倍。

| 论文与报告 | 已复现的范围 |
| --- | --- |
| [Braunstein 等，传态与贝尔不等式](research/quantum-paper-lab/directions/control/DOMAINS_COMPARISON.md) | 完整复现。图 1–4 的 12,184 个顶点与图 5 的 648 次比较达标。分界为 0.656914，原文约 0.66，差 −0.003086。 |
| [Bravyi–Kitaev，魔态蒸馏](research/quantum-paper-lab/directions/qec/BRAVYI_KITAEV_COMPARISON.md) | 完整复现。图 2、3 的五进一与十五进一协议均达标，输入错误率阈值分别为 17.2673% 和 14.1480%。 |
| [Bravyi–Haah，低开销魔态蒸馏](research/quantum-paper-lab/directions/qec/BRAVYI_HAAH_COMPARISON.md) | 完整复现。表 I 的 28 个最优序列、84 个数值和图 3 的 56 个点均达标。目标错误率低于 10⁻¹² 时，成本从 418.0 降到 187.9。 |
| [Bennett 等，BBPSSW](research/quantum-paper-lab/directions/qec/BBPSSW_DOMAIN_COMPARISON.md) | 完整复现。**含推断设置，作者未确认。** 原图作图条件下图 1 的 114 个顶点和式 (7)–(10) 的 101 个采样点均达标。阈值 0.810710，原文 0.8107，差 +0.000010。 |
| [Rahn 等，级联码](research/quantum-paper-lab/directions/qec/RAHN_CURVES_COMPARISON.md) | 完整复现。图 3–6 的 16,414 个折点、表 I 的 10 项和正文 8 项均符合。五比特码阈值 0.137628，原文 0.1376，差 +0.000028。 |
| [Smith 与 Smolin，退化码](research/quantum-paper-lab/directions/qec/SMITH_VERSIONS_COMPARISON.md) | 完整复现。**含推断设置，作者未确认。** 期刊图 1 按正文方向符合 1,117/1,117 点，最优码长 33，阈值 0.29517072，原文约 0.295。图 2 的 44 个折点与按初版正文精度显示的 3 条参考线均符合。图 1 照修订图注计算仅 261/670 个最佳速率点符合，[图 2 未舍入根直接比较](research/quantum-paper-lab/directions/qec/SMITH_SMOLIN_COMPARISON.md)仍为 2/3 条。 <br> 补充对照见[散列点的码长与速率](research/quantum-paper-lab/directions/qec/SMITH_ASYMPTOTIC_COMPARISON.md)中，相位翻转率 0.001 时最大每位速率为 0.003009，原文渐近式在此为 0.0071485。最低熵和最高速率分别取码长 155 和 25。 [双 Pauli 速率](research/quantum-paper-lab/directions/qec/SMITH_TWO_PAULI_COMPARISON.md)中，总错误率 0.227091 时，后续级联码比正散列率高 1.414×10⁻⁶ 比特/物理位。 [通道矩阵](research/quantum-paper-lab/directions/qec/SMITH_CHOI_COMPARISON.md)中，第 4 页的降解矩阵有两个符号超差，独立计算的 Choi 矩阵与印刷值相符。 [固定噪声速率](research/quantum-paper-lab/directions/qec/SMITH_BEST_RATE_COMPARISON.md)中，总错误率 0.227091 时，外长 14 首次超过散列率，27 的每物理位速率最高，较散列率高 2.01275×10⁻⁵ 比特。 [双 Pauli 数值区间](research/quantum-paper-lab/directions/qec/SMITH_WINDOW_COMPARISON.md)中，固定 5 in 27 码与两条基线的交点约 0.22708357、0.22749511。区间内 257 个样点均严格胜过两者。 [图 1 码长切换](research/quantum-paper-lab/directions/qec/SMITH_TRANSITIONS_COMPARISON.md)中，正文比值下最优码长经 32 次切换从 1 逐步升至 33，图注字面比值下始终为 1。 将[图 1 扩至 128 个码长](research/quantum-paper-lab/directions/qec/SMITH_LENGTHS_COMPARISON.md)后，按正文比值计算，阈值最高的码长仍为 33，较次优 32 高 1.71×10⁻⁶。图注字面方向的最优长度为 1，阈值 0.27358953，较图注约 0.295 低 0.02141047。 <br> [图 1 长码阈值界](research/quantum-paper-lab/directions/qec/SMITH_LENGTH_BOUND_COMPARISON.md)显示，正文方向 m=33 的阈值 0.295170720410，比图注约值高 0.00017072。四层下界排除了 m≥129 超过原有最优值的可能。限于 p≤0.3 的重复码模型。图注字面方向最优仍为 m=1，m=33 只得 0.24602324。 <br> [第 3 页不对称信道的零速率最佳码长](research/quantum-paper-lab/directions/qec/SMITH_BIASED_ZERO_COMPARISON.md)　qz 为 0.01、0.005 时，原文近似尺度 1/qz 为 100、200，最高零速率根的码长为 107、217，分别多 7、17。对应 qx 为 0.3659485051、0.4045399139。 <br> [第 3 页固定相位翻转率时的全码长最优性](research/quantum-paper-lab/directions/qec/SMITH_BIASED_TAIL_COMPARISON.md)　qz 为 0.01、0.005 时，原文近似尺度为 100、200，最佳码长为 107、217，差 +7、+17。已排除所有更长码，较小的尾段起点比为 1.058018。 <br> [图 1 两种重复码基的逻辑信道和速率](research/quantum-paper-lab/directions/qec/SMITH_DUAL_AXES_COMPARISON.md)　图 1 正文方向 Z 码与交换物理轴后的 X 码各通过 766/766 点，阈值 0.29517072，比图注高 0.00017072。字面方向 Z 码仅 348/766。 <br> [图 1 原始曲线能否分辨最优重复码长](research/quantum-paper-lab/directions/qec/SMITH_PLOT_LENGTHS_COMPARISON.md)　图 1 正文方向阈值 0.29517072，比图注约 0.295 高 0.00017072。766 点中 510 点唯一确定码长，解释全线至少需 10 种。 <br> [第 2 页一般 Pauli 信道的联合概率公式](research/quantum-paper-lab/directions/qec/SMITH_JOINT_LAW_COMPARISON.md)　第 2 页联合概率原式的 3838 个非零整数系数与逐串枚举完全一致。三信道 1524 项数值比较的最大差为 1.39×10⁻¹⁶。 <br> [图 1 从散列线反推偏置比并独立预测最佳速率](research/quantum-paper-lab/directions/qec/SMITH_FIG1_BIAS_COMPARISON.md)　原图阈值约 0.295。散列线允许的偏置中点给出正文方向 0.29518044，差 +0.00018044，符合 766/766 点。图注方向 0.27359808，差 −0.02140192，仅符合 348/766 点。 |
| [Braunstein 与 Kimble，连续变量密集编码](research/quantum-paper-lab/directions/control/DENSE_CODING_COMPARISON.md) | 完整复现。**含推断设置，作者未确认。** 密集编码及三条基线的 804 个容量值达标，压缩零拍交点 n=1。理想计数交点 1.883485761829，原文约 1.884，差 −0.000514238171。[六项原始差值](research/quantum-paper-lab/directions/control/DENSE_CROSSINGS_COMPARISON.md)与[计数区间](research/quantum-paper-lab/directions/control/DENSE_FOCK_COMPARISON.md)均保留。按原协议六项通过五项。正文压缩量 0.7809 回代可得 1.884，本篇接受这一处派生约数，作者舍入顺序未知。 |
| [Fern 等，广义 Shor 码与七位 CSS 码](research/quantum-paper-lab/directions/qec/FERN_THRESHOLDS_COMPARISON.md) | 完整复现。**含推断设置，作者未确认。** 七个阈值两侧的收敛方向均符合。等轴时 15 位码门槛 0.850432423，25 位码为 0.916208433。四阶系数末档与原式差 −1.62×10⁻¹¹。 原半末位通过 4/9，未舍入值直接比一个末位为 8/9。四阶系数较 6.14726 高 0.000015747473，用正文 x、k 换算后高 0.000007706216。作者取整顺序未知。ε=0.3 只检验数学迭代。 [判据](research/quantum-paper-lab/directions/qec/results/fern-thresholds-20261219/protocol.md) · [差值](research/quantum-paper-lab/directions/qec/results/fern-thresholds-20261219/comparison.csv) · [复跑](research/quantum-paper-lab/directions/qec/results/fern-thresholds-20261219/run.json) |
| [van Loock 等，宽带传态](research/quantum-paper-lab/directions/control/BROADBAND_COMPARISON.md) | **完整复现（含推断设置，作者未确认）。** 图 5–7 的 1,049 个点、十个峰值和式 (78) 数值例均符合。用推断的 0.1 步长扫描，正文十个近似带宽全部吻合。连续求根按原 ±0.05 通过 1/10。式 (62) 换算得 0.501266，较正文 0.56 低 0.058734。 [十组扫描](research/quantum-paper-lab/directions/control/results/broadband-20261214/grid.csv) · [连续解与差值](research/quantum-paper-lab/directions/control/results/broadband-spectra-20261219/comparison.csv) |
| [van Loock 与 Braunstein，连续变量多部位传态网络](research/quantum-paper-lab/directions/control/MULTIPARTITE_CV_COMPARISON.md) | 完整复现。图 1（N 个等压缩态）与图 2（单压缩态）共 12 条曲线、357 个矢量顶点全部吻合，最大绝对差 1.15×10⁻⁵。零压缩基线 1/2、无限压缩极限（1 与 1/√2）、最优辅助增益 g^(N) 以及 N=27 出现极值、N=30 极小值 0.499850 跌破 1/2 均复算成立。 [判据](research/quantum-paper-lab/directions/control/results/multipartite-cv-20261219/protocol.md) · [逐项差值](research/quantum-paper-lab/directions/control/results/multipartite-cv-20261219/comparison.csv) · [复跑](research/quantum-paper-lab/directions/control/results/multipartite-cv-20261219/run.json) |
| [Christandl 等，自旋网络完美传态](research/quantum-paper-lab/directions/control/CHRISTANDL_PERFECT_TRANSFER_COMPARISON.md) | 完整复现。普通超立方体、三顶点路径的笛卡尔积和工程链均达到单位传输概率。路径积直接演化与解析值最大差 6.67×10⁻¹⁶。 均匀链有限时间扫描只检验选定时窗。任意时刻能否完美传输沿用原文谱条件，未由采样推断。 [结果](research/quantum-paper-lab/directions/control/results/christandl-perfect-transfer-20261219/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/christandl-perfect-transfer-20261219/run.json) |
| [Gottesman–Kitaev–Preskill，振子量子比特编码](research/quantum-paper-lab/directions/qec/GKP_CODEWORDS_COMPARISON.md) | 完整复现。Δ=0.5、0.25 的误码率为 1.21915% 和 5.35165×10⁻⁷，符合约 1% 和低于 10⁻⁶。图 2 恢复奇偶两族峰，九个峰与高斯包络最大差 3.94×10⁻⁶。九个错误子空间正交。 图 2 为分布和包络对照。式 (39) 是量级估计，Δ=0.25 的二阶矩光子数 7.51492，估算 16，二者不可当成恒等式。 [结果](research/quantum-paper-lab/directions/qec/results/gkp-codewords-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/qec/results/gkp-codewords-20261220/run.json) |
| [Glancy 与 Knill，振子编码误差分析](research/quantum-paper-lab/directions/qec/GLANCY_KNILL_GKP_COMPARISON.md) | 完整复现。图 6、7 的无错概率 0.9 和 0.99 分别对应 Δ=0.214371、0.148873，光子数 10.39168、22.06547，对原文 10.4、22.1 差 −0.00832、−0.03453。先解析积掉一个变量复核，两档概率误差均小于 10⁻⁹。 旧求和截断漏掉梳齿。原文第 4 页按无错概率指定光子数。若先把 Δ 舍入到 0.149 再代回，得到 22.02706，差 −0.07294，未过 ±0.05。此项作为提前舍入的敏感性对照。 [结果](research/quantum-paper-lab/directions/qec/results/glancy-knill-gkp-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/qec/results/glancy-knill-gkp-20261220/run.json) |
| [Duan、Giedke、Cirac 与 Zoller，高斯纠缠纯化](research/quantum-paper-lab/directions/control/DUAN_GAUSSIAN_PURIFICATION_COMPARISON.md) | 完整复现。m 模投影子空间维数为 C(j+m−1,j)。m=16 时每对 2.03237 ebits，初始 2.33691。式 (9) 给出 2.487 至 28.809 ns，原文 8 ns 在窗内。 固定 j 的条件纠缠保持不变，损耗降低选中概率和总产率。有限 m 不等于渐近极限。 [结果](research/quantum-paper-lab/directions/control/results/duan-gaussian-purification-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/duan-gaussian-purification-20261220/run.json) |
| [Christandl 等，任意态完美传态](research/quantum-paper-lab/directions/control/CHRISTANDL_ARBITRARY_TRANSFER_COMPARISON.md) | 完整复现。量子传输时间 π/√2，概率与 1 相差小于 10⁻¹¹。d=2、3、4 的经典精确值 18、55.285714、155.657143，与缩并链差小于 10⁻⁹。 式 (52) 是渐近估计，相应值 14、40、114，差 4、15.285714、41.657143。均匀链限制沿用原文谱论证，有限分母逼近仅作示例。 [结果](research/quantum-paper-lab/directions/control/results/christandl-arbitrary-transfer-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/christandl-arbitrary-transfer-20261220/run.json) |
| [Duan、Giedke、Cirac 与 Zoller，连续变量不可分判据](research/quantum-paper-lab/directions/control/DUAN_GIEDKE_INSEPARABILITY_COMPARISON.md) | 完整复现。对称热损耗临界时间和部分转置判据一致。另算 123 个非对称损耗点，按两端局域方差选取权重，判定一致。高温近似与精确值之比 0.997845，距 1 为 0.002155。 非对称样例用于检验推广范围，有限采样不能证明一般定理。 [结果](research/quantum-paper-lab/directions/control/results/duan-giedke-inseparability-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/duan-giedke-inseparability-20261220/run.json) |
| [Simon，连续变量 Peres–Horodecki 判据](research/quantum-paper-lab/directions/control/SIMON_PERES_HORODECKI_CV_COMPARISON.md) | 完整复现。500 个物理样本中 215 个纠缠，式 (34) 与部分转置谱分歧 0。另有 300 个物理可分样本和 100 组标准形检查。可分组方差和最小 5.29819，高于下界 4。 随机测试只覆盖所列样本，真空方差为 1/2。充分性结论限于两模高斯态。 [结果](research/quantum-paper-lab/directions/control/results/simon-peres-horodecki-cv-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/simon-peres-horodecki-cv-20261220/run.json) |
| [Vidal 与 Werner，可计算纠缠度量](research/quantum-paper-lab/directions/control/VIDAL_WERNER_NEGATIVITY_COMPARISON.md) | 完整复现。纯态与同向态负性公式最大误差分别为 1.00×10⁻¹⁵、6.67×10⁻¹⁶。传态上界成立。r=0.6、透射率 0.7 时对数负性 0.969068 bit，符合解析值。 高斯算例使用部分转置后的谱。同向态的 PPT 与可分等价不外推至任意混态。 [结果](research/quantum-paper-lab/directions/control/results/vidal-werner-negativity-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/vidal-werner-negativity-20261220/run.json) |
| [Dür、Vidal 与 Cirac，三比特不等价纠缠](research/quantum-paper-lab/directions/control/DUER_VIDAL_CIRAC_GHZ_W_COMPARISON.md) | 完整复现。实际施加局域矩阵后最大误差 2.49×10⁻¹⁶。GHZ 和 W 三缠结分别为 1、0。W 约化并发度 2/3，平均平方 4/9，N=3 至 7 符合 2/N。 比较时去除归一化和整体相位，数值例只检验所选轨道及不变量。 [结果](research/quantum-paper-lab/directions/control/results/duer-vidal-cirac-ghz-w-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/duer-vidal-cirac-ghz-w-20261220/run.json) |
| [Hofmann 等，连续变量传态转移算符](research/quantum-paper-lab/directions/control/HOFMANN_TRANSFER_OPERATOR_COMPARISON.md) | 完整复现。式 (13) 原计算误差 1.55×10⁻⁵，升至 Fock 数 0–80 和 160 点求积后为 2.49×10⁻¹⁴，低于 10⁻⁹。式 (18) 最大差 1.39×10⁻¹⁶，相位模长距 1 不超过 3.34×10⁻¹⁶。平均保真度符合 (1+q)/2。 保留原精度失败记录。增加截断和求积阶数只改善数值精度，输入、物理模型和容差保持原样。 [结果](research/quantum-paper-lab/directions/control/results/hofmann-transfer-operator-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/hofmann-transfer-operator-20261220/run.json) |
| [Shor 与 Smolin，分块纯化](research/quantum-paper-lab/directions/qec/SHOR_CHART_COMPARISON.md) | 完整复现。完整复现（含推断设置，作者未确认）。表 I 的 16 种输入均吻合。表 II 用步长 0.000060 扫描、遇半取偶，14 个印数全部吻合。图 3 按 0.0001 取点，202 个实线正产率节点和 832 个图形位置均符合。k=5 的连续阈值为 0.809643912，原文 0.8096，差 +0.000043912。表和图分别推断，作者的工作簿和制表程序未取得。连续根按原 ±0.00005 通过 9/14，同横坐标产率按半线宽通过 609/832。 [阈值原始差值](research/quantum-paper-lab/directions/qec/results/shor-chart-20261219/comparison.csv) · [显示值](research/quantum-paper-lab/directions/qec/results/shor-chart-20261219/display.csv) · [复跑](research/quantum-paper-lab/directions/qec/results/shor-chart-20261219/run.json) |
| [Peters 等，单原子冷却](research/quantum-paper-lab/directions/control/PETERS_V1_COMPARISON.md) | 完整复现（仅初版仿真）。图 4 仿真网络在 30/30 个共同点冷却更快，38/38 个共同点能量更低。表 I 三组综合排名一致。原数值标准下，冷却时间通过 69/100，表 I 通过 4/36，图 7 首达九成奖励晚 500 回合。[原仿真 2a5e8271](https://github.com/wq19901103wq/quantum-paper-lab-public/commit/2a5e8271d4cce9ecae4a6730a4933c0aa73bbe30) · [修订版](research/quantum-paper-lab/directions/control/PETERS_BLOCKS_COMPARISON.md) · [结果](research/quantum-paper-lab/directions/control/results/peters-v1-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/peters-v1-20261220/protocol.md) |
| [Sanders 等，微波 SNAP 控制](research/quantum-paper-lab/directions/control/SNAP_STUDENT_COMPARISON.md) | 完整复现（仅初版仿真）。**含推断设置，作者未确认。** 由参数量推断门控宽度和表 3 学生对应关系。五专家平均不保真度 0.000462，表 2 为 0.000694。蒸馏在 514 参数时更差，在 1,608、4,308 参数时更好。4–8 位逐档下降，首轮 7/8 档符合分界，4 位合计 4/5 次低于 0.01。最大误差仍超差。 |
| [Reinschmidt 等，冷原子磁光阱控制](research/quantum-paper-lab/directions/control/MOT_PAIRED_COMPARISON.md) | 部分复现。图 4b 下一步响应，补偿 82.90%，原图约 93.98%。反馈令 200/200 对奖励提高，均值增加 2.10782。转冷提前一步，曲线符合 3/50 点。图 5 的持续学习还未验证。 |
| [Adesso、Serafini 与 Illuminati 的连续变量极值纠缠](research/quantum-paper-lab/directions/control/ADESSO_EXTREMAL_ENTANGLEMENT_COMPARISON.md) | 部分复现。图 9 的 421 个顶点全部吻合。两族在 p=3、4 换序，但 p=4 的内部态比两端高 0.000031355 nat。图 2 仅 26/106 通过。 [反例矩阵](research/quantum-paper-lab/directions/control/results/entropy-inversion-20261226/counterexample.json) · [复跑](research/quantum-paper-lab/directions/control/results/entropy-inversion-20261226/run.json) |
| [Cavalcanti、Jones、Wiseman 与 Reid，EPR 导引实验判据](research/quantum-paper-lab/directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md) | 部分复现。式 (74) 按 (1+4n)/(4√(n(1+n))) 计算，n=1 得 0.883883。式 (64) 在 μ=0.65 的比值由 1.30 改为 0.919239。式 (57)、(66) 独立求根均为 0.577350。 普通导引理论界 μ=1/2 仍为引用值，图 2 的完整边界尚未独立对照。 [结果](research/quantum-paper-lab/directions/control/results/cavalcanti-steering-criteria-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/cavalcanti-steering-criteria-20261220/run.json) |
| [Horodecki、Horodecki 与 Horodecki，一般传态信道与单态份额](research/quantum-paper-lab/directions/control/HORODECKI_TELEPORTATION_SINGLET_FRACTION_COMPARISON.md) | 部分复现。同向信道与 (Fd+1)/(d+1) 最大差 2.23×10⁻¹⁶。加入混态准蒸馏，n=16 时单态份额 0.997403，成功率 0.002350。 缺满秩和阈值混态优化。有限族的输入平均不能证明一般最优信道等式。 [结果](research/quantum-paper-lab/directions/control/results/horodecki-teleportation-singlet-fraction-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/horodecki-teleportation-singlet-fraction-20261220/run.json) |
| [Verstraete 等的四比特九族与混合三缠结](research/quantum-paper-lab/directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md) | 部分复现。九个显式映射及四个代表态的 40 个偏迹指标均符合。按印刷式，九族 Jordan 块符合 8/9，G 的零三缠结分解通过 0/12。按超行列式求根后通过 12/12。 [偏迹](research/quantum-paper-lab/directions/control/results/verstraete-jordan-20261226/reductions.csv) · [复跑](research/quantum-paper-lab/directions/control/results/verstraete-jordan-20261226/run.json) |
| [Lewenstein 等的纠缠见证优化](research/quantum-paper-lab/directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md) | 完整复现（横坐标网格为推断设置，作者未确认）。50 档各有 8 个独立零积态。图 1、2 的 200 个值全过 1 pt 和 0.15 pt，最大差 0.09856 pt 以内。两种容噪量同时在 b=0.27 取网格峰值 0.00346374 和 0.00357692。 一般随机秩三投影未算。 [逐点差值](research/quantum-paper-lab/directions/qec/results/lewenstein-boundaries-20261226/comparison.csv) · [复跑](research/quantum-paper-lab/directions/qec/results/lewenstein-boundaries-20261226/run.json) |
| [Cirac 等的噪声信道分布式相位估计](research/quantum-paper-lab/directions/control/CIRAC_DISTRIBUTED_QC_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。理想阈值 11、93。式 (27) 互推通过 122 个点，退相位使优势区间上端从 966.70 降至 798.24。图 3 实际纯化参数未知。 [逐点对照](research/quantum-paper-lab/directions/control/results/cirac-node-costs-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/cirac-node-costs-20261226/run.json) |
| [Macchiavello 的 Bell 态纯化与收敛域](research/quantum-paper-lab/directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md) | 完整复现。6,160 个过半初态全部收敛。图 1 按原初值 0/22，事后推断初值 22/22，作者未确认。式 (7) 存在取等边，式 (9) 驻点为鞍点。 [逐点对照](research/quantum-paper-lab/directions/control/results/bell-trajectories-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/bell-trajectories-20261226/run.json) |
| [Asenjo-Garcia 等的准一维原子与光相互作用](research/quantum-paper-lab/directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 3 规则反射 456/456，图 5 透明窗口 667/667。图 6 无耦合第一原子点线仅过 24/66，图 7 按共振处衰减率时四线吻合。 [逐点对照](research/quantum-paper-lab/directions/control/results/green-spectra-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/green-spectra-20261226/run.json) |
| [Douglas 等的光子晶体冷原子多体模型](research/quantum-paper-lab/directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md) | 部分复现。图 2 的 11,175 个折点和图 3 主图的 380 个归一化形状点吻合。图 3 绝对值按 5、4.56 MHz 只通过 47、61 点。由原图重建 60 个修正后的 FDTD 点。 [逐点对照](research/quantum-paper-lab/directions/control/results/induced-cavity-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/induced-cavity-20261226/run.json) |
| [Adesso 与 Illuminati 的高斯纠缠度量与负性排序](research/quantum-paper-lab/directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。式 (39) 字面仅 145/955 通过，按式 (37) 确定分支后 955 组吻合。严格反转 89 点。百万组均未越界，另有 50 组凸性反例。 [逐点对照](research/quantum-paper-lab/directions/control/results/ordering-bounds-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/ordering-bounds-20261226/run.json) |
| [Dür 等的量子中继器、纯化资源与等待时间](research/quantum-paper-lab/directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md) | 部分复现。图 4、7、8 的 229 点均通过。按图注图 12 通过 83/200，取 p₂²=0.95 后通过 200/200。第 12 页 A、B 四个时间及 C 两个额外槽数符合。 含推断设置，作者未确认。图 14 有 28 个点计入容差后仍低于整步消耗下限。方案 B 的 20,301 组初态均未复现资源量，方案 C 的 Werner 初态首层未达 0.96。 [结果](research/quantum-paper-lab/directions/control/results/dur-loops-20261226/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/dur-loops-20261226/run.json) |
| [Murao 等的多粒子纠缠纯化](research/quantum-paper-lab/directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md) | 部分复现。表 I 的 5 个门槛按首个达标格重现，图 2 两路通过 20/20、19/20。三粒子 f=0.51 时直接效率 0.032696，低于间接的 0.034006。四至六粒子 60 点归一化效率均为直接较高。 [逐点对照](research/quantum-paper-lab/directions/control/results/ghz-survival-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/ghz-survival-20261226/run.json) |
| [Vedral 与 Plenio，相对熵纠缠与 Bures 度量](research/quantum-paper-lab/directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md) | 部分复现。例 1–4 的十个原输入在全部双量子比特可分态上优化，相对熵最大差 1.46×10⁻⁹ nat。图 2 的 482 个折点均吻合。最大纠缠态按定义得到 0.585786，式 (42) 给 1。 [逐例结果](research/quantum-paper-lab/directions/control/results/vedral-ppt-20261226/examples.csv) · [复跑](research/quantum-paper-lab/directions/control/results/vedral-ppt-20261226/run.json) |
| [Ralph 与 Huntington，无条件连续变量密集编码](research/quantum-paper-lab/directions/control/RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 2–3 的 8523 个线段中心均吻合。n=5 时，0.48、0.33 都是两位小数下严格获胜的最大方差。连续上界仍比原文约数高 0.006446、0.005289，超出原 ±0.005。 [方差扫描](research/quantum-paper-lab/directions/control/results/ralph-variance-20261226/variance.csv) · [复跑](research/quantum-paper-lab/directions/control/results/ralph-variance-20261226/run.json) |
| [Gutiérrez 等的逐门噪声与 Steane 码伪阈值](research/quantum-paper-lab/directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md) | 部分复现。表 VI 相干 Z 的三次、四次标度符合。系数原文 558、7870，本次 168、4067.125。表 XII 的失真、距离阈值原文 7.92、39.8 毫弧度，本次 11.016、60.673。 含推断设置，作者未确认。六个校验的 120 类次序均未解释非对角系数。原始门表、重试规则及其他轴的逐门仿真仍缺。 [结果](research/quantum-paper-lab/directions/qec/results/gutierrez-cat-20261226/metrics.json) · [复跑](research/quantum-paper-lab/directions/qec/results/gutierrez-cat-20261226/run.json) |
| [HHPW 低空间开销魔态蒸馏](research/quantum-paper-lab/directions/qec/HHPW_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 5.1 九种电路的 27 项资源和阶数、9 项首项系数均与附表相符，曲线 53/54 点通过。协议 23 的最高噪声点 4.2710×10⁻⁹ 对原图 2.7939×10⁻⁹，重复十批仍超差。 [逐点对照](research/quantum-paper-lab/directions/qec/results/hhpw-circuits-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/qec/results/hhpw-circuits-20261226/run.json) |
| [Bose，未调制自旋链量子通信](research/quantum-paper-lab/directions/control/BOSE_SPIN_CHAIN_COMPARISON.md) | 部分复现。图 2 的 79 根柱和 79 个纠缠点最大绝对差分别为 0.000457、0.000787。N=80 时保真度 0.687688，高于 2/3。 旧报告将绘图顶点数写成 320 个独立值。图 3 的最优时间尚未逐点对照。 [结果](research/quantum-paper-lab/directions/control/results/bose-spin-chain-20261219/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/bose-spin-chain-20261219/run.json) |
| [Adesso 与 Illuminati，最优传态](research/quantum-paper-lab/directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md) | 部分复现。图 1 九条曲线的 304 个顶点在横纵各 5 单位内。三模混态 n₁=1、n₂=2、r=0.25 有真正三方纠缠，论文网络的最优保真度为 0.498671，未超过 0.5。 [九条曲线](research/quantum-paper-lab/directions/control/results/adesso-teleportation-20261226/figure.csv) · [复跑](research/quantum-paper-lab/directions/control/results/adesso-teleportation-20261226/run.json) |
| [Sørensen 与 Mølmer 的热运动离子纠缠门](research/quantum-paper-lab/directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 3 的 3920 点与图 5 两条解析线 348 点通过。非共振修正把后段均方根差从 0.03204 降至 0.01638。图 4、5 实线仍有逐点偏差。 [逐点对照](research/quantum-paper-lab/directions/control/results/thermal-ion-gate-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/thermal-ion-gate-20261226/run.json) |
| [Knill、Laflamme 与 Zurek 的级联容错阈值](research/quantum-paper-lab/directions/qec/KLZ_THRESHOLDS_COMPARISON.md) | 完整仿真复现。17 个计数和 4 个保守阈值按显示精度相符。32 种误差共轭保持封闭。表 II 严格相等 7/9，允许相位 8/9，图 1 下半 8/16 列符合。 [逐项计数](research/quantum-paper-lab/directions/qec/results/klz-networks-20261226/counts.csv) · [复跑](research/quantum-paper-lab/directions/qec/results/klz-networks-20261226/run.json) |
| [Dell’Anno 等，非高斯传态](research/quantum-paper-lab/directions/control/DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md) | 完整复现。单光子相对双模真空的增益最高 53.709%。五种输入与减光子的交点均在原文区间内。等权 Bell 态在相干输入 r=0.5 时输给减光子态。 [逐点对照](research/quantum-paper-lab/directions/control/results/dellanno-properties-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/dellanno-properties-20261226/run.json) |
| [Eisert 等，纳米机械振子阵列纠缠](research/quantum-paper-lab/directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md) | 部分复现。修正模序后，c=0.1 开链在 t≤6 的峰由 0.174695 降至数值零，延至 t=50 得 0.071377。双振子直接耦合峰 1.09861，超过 0.6，使用自然对数。 弹簧耦合是另一模型，峰 0.39419。缺图 3 的有限温度和品质因数。 [结果](research/quantum-paper-lab/directions/control/results/eisert-nems-entanglement-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/eisert-nems-entanglement-20261220/run.json) |
| [Parker、Bose 与 Plenio，连续变量纠缠量化与纯化](research/quantum-paper-lab/directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md) | 部分复现。图 1、2、4 的 856 个点吻合。图 5 按门定义积分，正增益从原图 32 个格点变为 26 个。去掉相位里的 h 能重现图线，但该改法与测量定义不一致。 [图 5 逐点表](research/quantum-paper-lab/directions/control/results/parker-surfaces-20261226/fig5.csv) · [复跑](research/quantum-paper-lab/directions/control/results/parker-surfaces-20261226/run.json) |
| [Olivares、Paris 与 Bonifacio，非结论性光子减除传态](research/quantum-paper-lab/directions/control/OLIVARES_IPS_TELEPORTATION_COMPARISON.md) | 部分复现。截断到 48 阶，式 (21) 与 (22) 误差不超过 3.6×10⁻¹⁵。图 5 的阈值次序通过，缺失交点用空值表示。 图 4 仍缺原曲线的逐点比较。 [结果](research/quantum-paper-lab/directions/control/results/olivares-ips-teleportation-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/olivares-ips-teleportation-20261220/run.json) |
| [Cochrane、Ralph 与 Milburn，条件传态](research/quantum-paper-lab/directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 4–8 的增益、相位和与数差曲线均吻合。减光子单独超过 2/3 的区间为 (0.18158038, 1/3]，左端为近似值。成功率与奇猫态保留差异。 [逐点对照](research/quantum-paper-lab/directions/control/results/cochrane-protocols-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/cochrane-protocols-20261226/run.json) |
| [Opatrný、Kurizki 与 Welsch 的减光子传态](research/quantum-paper-lab/directions/control/OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。减光子后平均保真度上升 0.09585，条纹可见度上升 20.51 个百分点。原文四个绝对值的严格判据均未过。 [逐点对照](research/quantum-paper-lab/directions/control/results/odd-cat-transfer-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/odd-cat-transfer-20261226/run.json) |
| [Wolf 等，高斯形成纠缠](research/quantum-paper-lab/directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。32 组混态的联合上下界吻合。两个温度下 60 组正长度排序符合，τ=1 在 0.055533 反超。图 4 通过 784 点。图 2 非对称线仅 1/31 点在线宽内。 [逐点对照](research/quantum-paper-lab/directions/control/results/wolf-fiber-20261226/lines.csv) · [复跑](research/quantum-paper-lab/directions/control/results/wolf-fiber-20261226/run.json) |
| [Adesso、Serafini 与 Illuminati，多模连续变量纠缠](research/quantum-paper-lab/directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md) | 完整复现。图 1 六条曲线的 256 个折点和图 2 的 16 根可测柱均吻合。总模数增大时，双模纠缠趋于零，丢掉一模后的纠缠在 b=1.5 时趋于 0.632227 nat。 [逐柱读数](research/quantum-paper-lab/directions/control/results/adesso-scaling-20261226/fig2.csv) · [复跑](research/quantum-paper-lab/directions/control/results/adesso-scaling-20261226/run.json) |
| [Osborne 与 Nielsen，量子相变中的纠缠](research/quantum-paper-lab/directions/control/OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。单点纠缠与次近邻峰在 λ=1，最近邻峰在 0.795986。λ=1.4 时升温使并发度从 0.072162 升至 0.079248。两张热图直接读轴通过 719/1200 点，统一换算后全部符合。 [逐点对照](research/quantum-paper-lab/directions/control/results/osborne-surfaces-20261226/surfaces.csv) · [复跑](research/quantum-paper-lab/directions/control/results/osborne-surfaces-20261226/run.json) |
| [Wootters，双量子比特形成纠缠](research/quantum-paper-lab/directions/control/WOOTTERS_EOF_COMPARISON.md) | 完整复现。12 个原输入和 6 个对照的显式分解均达到闭式下界，最大误差 3.37×10⁻¹⁵ bit。360 个随机分解均符合下界。旧 BFGS 与旧闭式的最大差 1.25×10⁻⁸ bit 仍保留。[逐态结果](research/quantum-paper-lab/directions/control/results/wootters-optimal-20261226/comparison.csv) · [复跑](research/quantum-paper-lab/directions/control/results/wootters-optimal-20261226/run.json) |
| [Raussendorf、Browne 与 Briegel，簇态单向量子计算](research/quantum-paper-lab/directions/control/RAUSSENDORF_CLUSTER_QC_COMPARISON.md) | 部分复现。归一化后检查 384 个旋转和 Hadamard 门分支，最低保真度在数值精度内为 1。四比特链在指定 Z 测量后剩余并发度为 1。 尚缺步骤 3 的 π/2 相位门与最少局域测量数。 [结果](research/quantum-paper-lab/directions/control/results/raussendorf-cluster-qc-20261220/metrics.json) · [复跑](research/quantum-paper-lab/directions/control/results/raussendorf-cluster-qc-20261220/run.json) |
| [Dennis 等的拓扑量子存储](research/quantum-paper-lab/directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md) | 完整复现，限 v1 自身数值。按原连通常数支持 1.14% 充分条件。五个尺寸各 6000 次，时空最短链失败 64、12、2、0、0 次。约 11% 来自引文，熵零点在所引误差范围外。 [时空对照](research/quantum-paper-lab/directions/qec/results/dennis-spacetime-20261226/matching.csv) · [复跑](research/quantum-paper-lab/directions/qec/results/dennis-spacetime-20261226/run.json) |
| [Browne 等，高斯化与蒸馏](research/quantum-paper-lab/directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md) | 部分复现。两版图 2、3 和 v5 图 4 吻合，含推断设置，作者未确认。v1 增益峰位置 λ=0.411760，高度超差。归一化态收敛有反例。 [两版对照](research/quantum-paper-lab/directions/control/results/browne-iterations-20261226/curves.csv) · [复跑](research/quantum-paper-lab/directions/control/results/browne-iterations-20261226/run.json) |
| [Fiurášek，高斯变换与双副本蒸馏](research/quantum-paper-lab/directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md) | 完整复现。192 组固定输入的反馈与条件协方差一致，96 组双副本分步与直接映射吻合。六类输入保留一对就能达到对数负性上界，最大差 1.45×10⁻¹⁵ 比特。 [逐组对照](research/quantum-paper-lab/directions/control/results/fiurasek-optimum-20261226/cases.csv) · [复跑](research/quantum-paper-lab/directions/control/results/fiurasek-optimum-20261226/run.json) |
| [Volya 与 Zelevinsky 的开放多体系统超辐射相变](research/quantum-paper-lab/directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md) | 部分复现。图 5 两种间距都分出 35 个快态和 35 个慢态。图 6 重现有效占据数越界。图 7 间距 50 时原图升高 84.18 个百分点，32 个样本只升高 39.48–62.35 个百分点。 [三档曲线](research/quantum-paper-lab/directions/control/results/volya-occupancies-20261226/fractions.csv) · [复跑](research/quantum-paper-lab/directions/control/results/volya-occupancies-20261226/run.json) |
| [Kitaev，量子线未配对 Majorana 费米子](research/quantum-paper-lab/directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md) | 完整仿真复现。四个区间的劈裂包络长度均为 0.9102392266 个格距，与式 (15) 最大差 2.22×10⁻¹⁶。用 16–32 站预测 33–96 站，64 个能差均符合容差。旧七点直接拟合仍偏高 7.95%。 [逐点表](research/quantum-paper-lab/directions/control/results/kitaev-splitting-20261226/splitting.csv) · [复跑](research/quantum-paper-lab/directions/control/results/kitaev-splitting-20261226/run.json) |
| [Fern，自适应级联的临界噪声](research/quantum-paper-lab/directions/qec/FERN_ADAPTIVE_COMPARISON.md) | 表 III、IV 前三级通过 10/12 格，两个编码层均通过。两处超差来自同一个未编码基线。 [逐项结果](research/quantum-paper-lab/directions/qec/results/fern-adaptive-20261217/comparison.csv) [未优化基线通过 3/4 格。](research/quantum-paper-lab/directions/qec/FERN_UNOPTIMIZED_COMPARISON.md) [双比特码及两层恢复的 40 项正文对照均相符。](research/quantum-paper-lab/directions/qec/FERN_RECOVERY_COMPARISON.md) [表 III 五比特码第三级](research/quantum-paper-lab/directions/qec/FERN_THIRD_COMPARISON.md) [后续对照](research/quantum-paper-lab/directions/qec/FERN_FIVE_MC_COMPARISON.md)中，首轮五比特码九个高层阈值中，四个点估计与印数相差不超过 0.0005 个百分点。九个阈值的三倍标准误均超过该限值。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_STEANE_BITS_COMPARISON.md)中，四级全部达标。第三级 10.9599601207%，原文 10.960(0)%，差 −0.0000398793 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_STEANE_HIGH_COMPARISON.md)中，第 4、5 级达标。第 6、7 级分别比原文括号前的数高 0.000698 和 0.000983 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_PHASE_COMPARISON.md)中，表 IV 两级独立重算与原文相差 +4.45×10⁻⁹ 和 −1.10×10⁻⁹ 个百分点。10.963% 与两个物理熵印数相容。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_FIVE_TWO_COMPARISON.md)中，第 0、1、2 级的临界物理熵为 1、0.993617898、0.993114689 比特。二级距原文 0.993 高 0.000114689 比特。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_FIVE_CELLS_COMPARISON.md)中，五比特码表 III、IV 的九格独立复算已完成 9 格，5 格同时满足差值和精度要求。表 IV 第 7 级算得 10.95074790%，差 +0.00074790 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_SPECIAL_V1_COMPARISON.md)中，第一版特殊码 6/8 格达标。表 IV 第三级为 11.25155076919%，原文 11.25155077%，差 −8.09×10⁻¹⁰ 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_BRACKET_DIGITS_COMPARISON.md)中，按原判据五比特码通过 5/9 格，Steane 码通过 2/4 格。若把括号解释成下一位，13 格的三倍标准误区间都与舍入区间相交，但只有 5 个点估计落在其中。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_STEANE_JOINT_COMPARISON.md)中，74,448,896 棵树，5 格抽样精度均达标。第 5、6、7 级原文均取 6.270%，实算 6.27002038%、6.27042163%、6.27026970%，均通过。第 3、4 级高出 0.00091948、0.00065960 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_TWO_DEPTHS_COMPARISON.md)中，4,063,232 棵树得到 0.99319848 至 0.99335431 比特，比原文约 0.993 高 0.00019848 至 0.00035431。五级的差值及三倍标准误均小于 0.0005 比特。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_TABLE_JOINT_COMPARISON.md)中，表 III、IV 的 32 个有限级单元按原容差通过 21 格，分别为 10/16、11/16。18 个括号格按原判据为 10/18。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_TABLE_PRINT_COMPARISON.md)中，表 III、IV 的 40 格中 36 格有可比值，24 格符合原判据。其中有限级 21/32，非自适应 3/4。补录 Steane 第三级的 10.960(0)% 后，有限级括号格为 11/19。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_CODE_GAP_COMPARISON.md)中，表 III、IV 两码优劣方向符合 14/14，有限级减非自适应阈值方向符合 28/28。表 IV 第 2 级五比特减 Steane 原差 −0.00955199，本地 −0.0095519933，偏差 −3.31×10⁻⁹ 个百分点。 |
| [Fern 与 Whaley 表 III 的位翻转码阈值](research/quantum-paper-lab/directions/qec/FERN_WHALEY_COMPARISON.md) | 30 格中 27 格达标。退极化信道以 5 位码最佳，阈值 6.345202934876%，原文 6.34520293%。直接散列和两个无限长阈值超差。 [逐项结果](research/quantum-paper-lab/directions/qec/results/fern-whaley-20261217/comparison.csv) [表 V 前五行通过四行，图 2 通过 10/81 点。](research/quantum-paper-lab/directions/qec/FERN_DEPOLARIZING_COMPARISON.md) [独立噪声表 VI 八行和直接散列均达标。](research/quantum-paper-lab/directions/qec/FERN_INDEPENDENT_COMPARISON.md) [双 Pauli 表 VII 前三项达标，图 4 通过 2/50 点。](research/quantum-paper-lab/directions/qec/FERN_TWO_PAULI_COMPARISON.md) [表 VII 前三行阈值通过 7/9 格，表 VIII 物理熵通过 8/9 格。](research/quantum-paper-lab/directions/qec/FERN_BOUNDS_COMPARISON.md) [表 II 前八级通过 22/24 格。](research/quantum-paper-lab/directions/qec/FERN_LEVELS_COMPARISON.md) [表 IV 八行达标，正文引数另列。](research/quantum-paper-lab/directions/qec/FERN_OPTIMAL_COMPARISON.md) [图 3 概览交点通过 5/5，放大图通过 1/5。](research/quantum-paper-lab/directions/qec/FERN_GEOMETRY_COMPARISON.md) [图 2、4 绘图对照](research/quantum-paper-lab/directions/qec/FERN_SMOOTHING_COMPARISON.md) [图 3 散列线](research/quantum-paper-lab/directions/qec/FERN_HASHING_COMPARISON.md) [表 IV 全部外码长](research/quantum-paper-lab/directions/qec/FERN_OUTER_COMPARISON.md) [图 5 两条阈值曲线](research/quantum-paper-lab/directions/qec/FERN_ENVELOPE_COMPARISON.md) [表 I 的两种级联](research/quantum-paper-lab/directions/qec/FERN_DOMINANT_COMPARISON.md) [表 VII、VIII 的理论上界](research/quantum-paper-lab/directions/qec/FERN_UPPER_COMPARISON.md) [图 3 图注的两个交点](research/quantum-paper-lab/directions/qec/FERN_CROSSING_COMPARISON.md) [图 1 的三条熵曲线](research/quantum-paper-lab/directions/qec/FERN_ENTROPY_COMPARISON.md) [表 II 的高层抽样](research/quantum-paper-lab/directions/qec/FERN_HIGH_COMPARISON.md) [图 3 单层码的全部顶点](research/quantum-paper-lab/directions/qec/FERN_SINGLE_COMPARISON.md) [两层级联与图 3 汇总](research/quantum-paper-lab/directions/qec/FERN_PAIR_COMPARISON.md) [低噪声码长近似](research/quantum-paper-lab/directions/qec/FERN_SMALLQ_COMPARISON.md) [散列边界上的 5 in 16](research/quantum-paper-lab/directions/qec/FERN_HASH16_COMPARISON.md) [后续对照](research/quantum-paper-lab/directions/qec/FERN_LOWER_COMPARISON.md)中，三种信道共抽取 32,256 棵完整级联树。码长明确的两项均未达到正文精度，双 Pauli 用 84 作近似码长。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_FRAMES_COMPARISON.md)中，648 个排列组合中有 16 个夹住原印数，两个代表均得到 49.669613846558%，比 49.66961385% 低约 3.44×10⁻⁹ 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_GAIN_COMPARISON.md)中，以正文精度计算，阈值增量比是 6.081，物理熵增量比是 6.592。以码长 84 近似的本地值分别为 6.038、6.545。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_SYNDROME_COMPARISON.md)中，合成恢复 IIIXIY 与原文相同。16 个双比特串给出 8p−16p²，四点差均为零。两种解码对 4,096 个六位串全部一致。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_OUTER_TAIL_COMPARISON.md)中，4,096 组有限长度比较中，八行的最优码长与阈值均符合表 VI。5 in 77 算得 11.274584341976%，较原文高 1.98×10⁻⁹ 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_TWO_TAIL_COMPARISON.md)中，表 VII 三行均通过。1 至 512 的最优外码长仍为 74，阈值 11.394252141218%，较印数高 1.22×10⁻⁹ 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_INDEPENDENT_TAIL_COMPARISON.md)中，结合已有 1 至 512 扫描，八行都未发现更优外码长。5 in 77 的阈值为 11.274584341976%，比表 VI 高 1.98×10⁻⁹ 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_INSET_GRID_COMPARISON.md)中，直接模型 35/58 点在半线宽内，散列 0/4、单层 0/12、级联 35/42。事后平滑候选符合 58/58，能同时取整的有 53/58。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_XZ_DEPTH_COMPARISON.md)中，原文 11.28061%，追加批算得 11.28051347%，差 −0.00009653 个百分点。标准误 0.00002956、插值变化 0.00000088 个百分点，均达到正文精度。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_DEPOL_DEPTH_COMPARISON.md)中，第 6 页退极化下界为 6.376753%，本次 6.37671328%，差 −0.00003972 个百分点。标准误为 0.00002054 个百分点，较前次缩小约 10.9 倍。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_TWO_RESAMPLED_COMPARISON.md)中，双 Pauli 八级原文为 11.40030%，固定外码长 84 得 11.40036280%，差 +0.00006280 个百分点。标准误为 0.00004224 个百分点，按合并误差及插值判据通过。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_LIMIT_COMPARISON.md)中，表 III 无限长三列中 1/3 通过。独立翻转和双 Pauli 分别低 7.87×10⁻⁹ 和 6.21×10⁻⁹ 个百分点。160 亿至 240 亿之间任一整数码长可同时在三个印数窗口内夹根。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_DEPOL_RESAMPLED_COMPARISON.md)中，原文为 6.376753%，扩大批得到 6.37675807%，差 +0.00000507 个百分点。标准误 0.00000490 达到要求，插值变化 0.00001184 仍超过 0.000006 个百分点。 [后续对照](research/quantum-paper-lab/directions/qec/FERN_DEPOL_PAIRED_COMPARISON.md)中，原文 6.376753%，本次 6.37675846%，差 +0.00000546 个百分点。标准误 0.00000540、插值变化 0.00000089 均低于 0.000006 个百分点，此项达标。 |
| [Winklmann 等，原子检测图 4、5](research/quantum-paper-lab/directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md) | 按推断的固定背景与剂量换算时间，从点扩散函数计算[六种条件的方差及误差率](research/quantum-paper-lab/directions/imaging-readout/results/detection-background-20261216/comparison.png)，72 个方差和 48 个误差率均通过。作者的背景约定尚未确认，[图 6–11](research/quantum-paper-lab/directions/imaging-readout/DETECTION_HALF_COMPARISON.md)仍有差异。 |
| [Hu 等，GraphQEC 图 S1](research/quantum-paper-lab/directions/qec/GRAPHQEC_COLOR_COMPARISON.md) | 码距 3 的神经网络和 Concat-Matching 基线[两条曲线](research/quantum-paper-lab/directions/qec/results/graphqec-color-20261216/comparison.png)共 28/28 点通过。表 1 的 BP-OSD 补回空闲噪声后为 0.03868，原文 0.0384。[码距 3 与 5 共六项通过](research/quantum-paper-lab/directions/qec/GRAPHQEC_D5_COMPARISON.md)。 码距 5 [网络曲线](research/quantum-paper-lab/directions/qec/GRAPHQEC_D5_COMPARISON.md#图-s1-码距-5-的-graphqec-网络列2026-12-17)按首发计数通过 14/14 点。 [BB144 网络 40 万次](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB144_COMPARISON.md)每逻辑位每周期错误率为 0.0000949776，论文 0.0000955。 |
| [Yan 等，神经解码器基准](research/quantum-paper-lab/directions/qec/NEURAL_DECODERS_COMPARISON.md) | [图 3a 码距 3 的 Large CNN](research/quantum-paper-lab/directions/qec/YAN_CNN_COMPARISON.md)三次均值 1.93133%，原图约 1.8447%。 [Large MLP](research/quantum-paper-lab/directions/qec/NEURAL_DECODERS_COMPARISON.md)三次均值 1.82000%，原图约 1.67667%。 [码距 5 的 Large MLP](research/quantum-paper-lab/directions/qec/NEURAL_DECODERS_COMPARISON.md)三次均值 8.92800%，原图约 7.51669%。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_COVERAGE_COMPARISON.md)中，码距 3 和 5 的选模集输入覆盖率分别为 94.92% 和 8.714%。码距 5 未见输入中，三次都错而 MWPM 正确的有 2,130 条。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_JOINT_CYCLES_COMPARISON.md)中，表 6 网格下码距 3、5、7 同时满足两平台周期和 MAC。码距 9 需要放宽为 720 个位置，周期为 778.8 和 313.5。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_COVERAGE_SHIFT_COMPARISON.md)中，固定组内错率，码距 3、5 分别至少需再有 421、6,560 个已见输入，才使两项均值及三次 MLP 的范围约束同时成立。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_SELECTION_BOUND_COMPARISON.md)中，原文 d3、d5 均值 1.676666%、7.516686%，实算 1.820000%、8.928000%，差 +0.143334、+1.411314 个百分点。各一百万种组合中同时符合均值和三次初始化范围的均为 0。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_BP_EDGES_COMPARISON.md)中，码距 3、5 的 BP 加 OSD 原文为 2.05%、1.59%，本次 1.73267%、1.35067%，差 −0.31733、−0.23933 个百分点。BP 也超差。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_SHARED_COVERAGE_COMPARISON.md)中，图 3a 码距 5 大网络选模均值 8.928%，比原文 7.516686% 高 1.411314 个百分点。固定组内错误率时，码距 3 和 5 的选模数据都找不到满足均值、两端和 MWPM 的共同已见比例。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_LAYER_CLOCKS_COMPARISON.md)中，表 2 码距 5 的周期数为 75 和 35，按表 6 的尺寸逐层算得 78.1 和 31.9，差 +3.1 和 −3.1。四个码距均无同时命中乘加数及两个周期数的位置数。 [后续对照](research/quantum-paper-lab/directions/qec/YAN_FIGURE3_MWPM_COMPARISON.md)中，图 3a 匹配基线 4/4 符合。码距 7、9 的原图约为 0.9300%、0.6400%，本次为 1.0480%、0.6400%，差 +0.1180、约 0 个百分点。 |
| [Kuzmanović 等，失谐鲁棒量子门](research/quantum-paper-lab/directions/control/ROBUST_QUTRIT_COMPARISON.md) | 部分复现。三能级续训后零失谐转移率仅 94.19%，旧报 45.4 MHz 横跨六段，已更正。按图 6 波形重放，图 5 训练区 748/748 点吻合。 |
| [Bausch 等，AlphaQubit](research/quantum-paper-lab/directions/qec/ALPHA_READOUT_COMPARISON.md) | 扩展数据图 2a 的三态密度 183/183 个折点吻合。按图注先验计算的后验有 833/1035 项吻合。未完成解码器训练。 |
| [Schier 等，RLIonS 离子搬运](research/quantum-paper-lab/directions/compilation/RLIONS_QV_COMPARISON.md) | 按给定动作逐步仿真。6 至 50 比特的步数降幅从 16.197% 增至 36.286%，图 4–6 的 84 个均值和表 III 的 5 项上限均吻合。[表 I](research/quantum-paper-lab/directions/compilation/RLIONS_MQT_COMPARISON.md)的 30 行全部相同。图 3 有 3 题与启发式持平。尚缺 50 比特在原文时限内的最佳方案。 |
| [AtomFlow，原子搬运图 8](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_TIMELINE_COMPARISON.md) | 用作者保存的 22 次搬运轨迹计算，慢速 0 次等待、快速 21 次等待，与原图相同。88 个执行边界最大偏差为 0.714 像素。单次结果不代表表 I 的十次平均。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_PACKETS_COMPARISON.md)中，图 8 按固定读包间隔推算通过 21/22 个边界。图 7 内侧暂存使外围差异从 27 格降至 7 格。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_PACING_COMPARISON.md)中，图 8 固定读包间隔通过 107/109 个计分边界。第 11 条生成结束与快速执行开始同一时刻偏晚 1.025 像素。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_ARRIVALS_COMPARISON.md)中，第 11 包的时间戳 14 至少需提前 1.900217 μs。仅调整这一个时刻后通过 109/109，固定间隔原结果为 107/109。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_CLOCK_COMPARISON.md)中，图 8 允许 0.773658 至 0.774342 ms。作者注释 0.7745 ms 通过 107/109，记录首尾估计 0.773963 ms 通过 109/109，扣除两个生成锚点仍为 108/108。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_ROUTING_COMPARISON.md)中，图 7b 有 247 个原子，作者序列与内侧优先序列均为 252，差 +5。全板分别差 27、7 格，单靠删除至少仍差 11、1 格。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_DECISIONS_COMPARISON.md)中，图 7 作者程序 38 条动作全部复核，中心 320/320，全板比图 7b 多 5 个原子。固定逐行暂存数量时至少差 5 格，来自第 6、10、13 行。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_STORAGE_COMPARISON.md)中，保持各自逐行占据数时，40320 种共用顺序中，原图最少差 4 格，作者输出可零差重建。全板原图 247 个，作者输出 252 个，差 +5，位置差 27 格。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_TABLE_BOUNDS_COMPARISON.md)中，表 I 为 25.3±0.2 ms。公开五次均值 25.44 ms，高 0.14 ms。假设五次属于表 I，精确中心不可行，按末位窗口和 0.1 ms 刻度，总体及样本标准差各有 82 和 36 组非降补全。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_TABLE_STEPS_COMPARISON.md)中，原表每步 1.01 ms，五次按固定接口换算为 1.02 ms，差 +0.01 ms。按总体和样本标准差，先除后舍入时分别有 41、15 种可能，先舍入再除时有 82、36 种。 |
| [Meier、Eastin 与 Knill，四比特码蒸馏](research/quantum-paper-lab/directions/qec/MEK_COMPARISON.md) | 图 5、6 的 1,638 个点和图 7 所列方案的成本、切换点均吻合。表 I 有 3 行超差。枚举 63 种顺序后，发现 6 段目标错误率可用更低成本达到。[表 I 高精度复算](research/quantum-paper-lab/directions/qec/MEK_PRECISION_COMPARISON.md)中，100 位精度和 506 种统一舍入规则均未超过 7/10 行。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_PRINTED_COMPARISON.md)中，图 4 恢复全部 44 项系数。换入图 8b 的第三幅后，输入错误率 1% 时单输出错误率从 0.09337% 升至 4.80396%。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_REPAIRED_COMPARISON.md)中，修订后 1,024 种掩码均与图 4 相符，正文幂基系数最大差 1.14×10⁻¹²。p=0.01 单输出条件错误率为 0.00093370526127，差 +4.34×10⁻¹⁹。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_WIRING_COMPARISON.md)中，52 种改线中只有 CZ(0,3) 改为 CZ(0,2) 同时满足两组等式。原印刷 U 的最大差 1.41421，修正后为 1.11×10⁻¹⁶。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_FIXED_POINTS_COMPARISON.md)中，图 4 单输出阈值为 0.0891682612，比正文 0.089 高 0.0001682612，在 ±0.0005 内。按印刷第三电路替代后，整个 0<p<1/2 均不能降低单输出错误率。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_PREFIX_COST_COMPARISON.md)中，图 7 两种菜单的 13 个可见切换点都容许 p=0.01。表 I 的 AA 误差要求 p≤0.009881408，成本要求 p≥0.009955853，至少相差 0.000074445。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_SIBLINGS_COMPARISON.md)中，表 I 为 7×10⁻⁶，原分块按自身接受计算为 7.873909×10⁻⁶，差 +0.873909×10⁻⁶。两块同时接受概率 0.9865922。同一块内重接线 945 种均未进舍入窗。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_PARTIAL_PAIRS_COMPARISON.md)中，表 I AA 原分块输出误差为 7.87391×10⁻⁶，比印数高 0.87391×10⁻⁶。9496 种配对中 72 种满足误差窗，三项同时满足为 0。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_CZ_LOCATION_COMPARISON.md)中，图 8b 印刷等式目标残差为 0，第三块全矩阵残差 1.414214。19 条线路中仅第 4 列改接 (0,2) 后六种比较均通过，最大残差约 1.11×10⁻¹⁶。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_JOINT_BOUND_COMPARISON.md)中，两列都四舍五入时表 I 相邻四格逐对相容 8/8。成本统一截断在两处各差至少 0.1，错误率统一截断在 BB 到 BBA 至少差 6×10⁻²⁴。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_EXPONENTS_COMPARISON.md)中，原文 A、B 指数约 0.43、0.4，本次 0.43067656、0.40568387，差 +0.00067656、+0.00568387，均达标。 [后续对照](research/quantum-paper-lab/directions/qec/MEK_TABLE_CHAIN_COMPARISON.md)中，表 I 共 26/30 格、7/10 行达标。即使放宽共同初始错误率，按原式仍至少有四格超差。 |
| Bennett 等，纠缠提纯与量子纠错 | [图 7–9、表 1、2、4](research/quantum-paper-lab/directions/qec/BDSW_HASHING_COMPARISON.md) 的 731 个图点、80 项表格对照和附录 40 项全部达标。直接 hashing 阈值为 0.810710，原文为 0.8107。F = 5/8 时双向产率为 0.004570055，高于原文下界 0.00457。四态优化得到 0.117619，与解析式吻合，逐态与正文 0.117 的差值均超出预设容差。[图 18 的电路](research/quantum-paper-lab/directions/qec/BDSW_FIVE_COMPARISON.md)重现了表 3 全部 16 行，按式 (77)、(78) 计算则只吻合 14 行。式 (89)、(90) 的 256 个错误对全部通过，但两个逻辑码字的标签互换。随机搜索最短 31 步，原文 11 步。另用精确搜索找到 [9 步电路](research/quantum-paper-lab/directions/qec/results/bdsw-search-20261214/metrics.json)，按表 1 可恢复全部 16 种输入。[五对纠错的交换关系](research/quantum-paper-lab/directions/qec/BDSW_SYMPLECTIC_COMPARISON.md)中，原矩阵有六对列违反交换关系。只有同时翻转第 2 列第 8、9 行才能在两格内恢复辛条件、吻合表 3 和图 18 的全部 1,024 个输入。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_COST_COMPARISON.md)中，先减少 BXOR 可达原文的 11 步、6 个 BXOR，优先总成本则为 10 步、7 个 BXOR。两条电路均恢复全部 16 种输入。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_SWITCHES_COMPARISON.md)中，两种方法分别找到 20 和 11 处轮数切换，图内 182 个顶点均符合原图。旧表轮数吻合 100/100，净率按未舍入值通过 84/100。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_ALICE_COMPARISON.md)中，图 18 按表 1 恢复 256/256 组，纠缠保真度与 1 最大相差 4.44×10⁻¹⁶。式 (73) 的顺序只通过 96 组。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_SUBSYSTEMS_COMPARISON.md)中，两套列各 256 对单错内积的两项最大残差均为 0。任取一位或两位都读不出逻辑信息，10 个三位子集均能分辨，码距为 3。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_CONVENTIONS_COMPARISON.md)中，24 种共同 Clifford 换基下相对迹均为 0，共同相位相等要求绝对值为 2。表 3 配表 1 恢复 16/16，按式 73 为 6/16，少 10 种。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_PARITY_COMPARISON.md)中，图 10 按原掩码测量 256 串，结果与正文点积相符 256/256。图 11 复原 256/256，最大保真度差 6.66×10⁻¹⁶。图注称 00,11,00,00 测得 1 后可保留，实算为 0。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_FIVE_LINK_COMPARISON.md)中，图 14 至 16 按表 1 和表 3 恢复的 48 项纠缠保真度均达到目标 1，最大差 4.44×10⁻¹⁶。按式 (73) 每路只有 6/16 达到 1。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_DIRECT_COMPARISON.md)中，BDSW 原态 p=1/2 的 11 概率 1/8、条件保真度 1、每输入对产率 1/16，与原文差均为 0。全区间产率 p²/4，17 点全符。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_SEQUENTIAL_COMPARISON.md)中，论文最短为 11 步含 6 个 BXOR。无上限批 262144 次选出 14/6，差 +3/0。16 步截断批 2³¹ 次有 60 次恰为 11/6，选出 9/6，差 −2/0。73 个代表按表 1 均恢复 16/16。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_COLLISIONS_COMPARISON.md)中，式 (46) 的 9996 组差串与条件均未超界。五对四轮原界 0.0625，空掩码丢首对的最大值 0.05246196，差 −0.01003804，空时重抽为 0.04692082。 [后续对照](research/quantum-paper-lab/directions/qec/BDSW_OPTIMAL_RECOVERY_COMPARISON.md)中，无错与单错应恢复 16 种。表 1 恢复 16 种，式 (73) 仅 6 种，差 −10。固定测量、独立 Werner 输入且 1/2 ≤ F < 1 时，表 1 达到逐综合征最优，式 (73) 严格较低。 |
| [DiVincenzo、Shor 与 Smolin，猫码](research/quantum-paper-lab/directions/qec/CAT_CAPACITY_COMPARISON.md) | 表 I 的 15 行和图 9 的 41 个标记、两条参考线全部吻合。内外码长均为 5 时，临界保真度为 0.809439，原文为 0.80944。[图 8 的绘图复算和正式勘误](research/quantum-paper-lab/directions/qec/CAT_ERRATUM_COMPARISON.md)。采用样条与方端帽，1,259 个位置全在半线宽内（含推断设置，作者未确认）。内 3 外 5 的阈值为 0.809747905，原文 0.81112，差 −0.001372095。次序与原注相反，仍为部分复现。原连续曲线的 245 个超差点中，[196 个（80%）集中在低传输率区](research/quantum-paper-lab/directions/qec/results/cat-capacity-20261214/sampling.png)。[穷举用一至五个物理比特编码一个逻辑比特的稳定子码](research/quantum-paper-lab/directions/qec/results/cat-search-20261214/profiles.csv)，五比特猫码的阈值最低，为 0.809644。本地随机搜索漏了这一组。注 [36] 内 3 外 5 的阈值仍有差异。[两层猫码的逻辑轴](research/quantum-paper-lab/directions/qec/CAT_AXES_COMPARISON.md)中，注 [36] 内长 3、外长 5 的最近阈值为 0.810919，原文为 0.81112。 [后续对照](research/quantum-paper-lab/directions/qec/CAT_CORNERS_COMPARISON.md)中，图 8 的 416 条完整短划中有 24 条即使计入取整误差也不足 4 个单位。统一方端帽解释不成立。 [后续对照](research/quantum-paper-lab/directions/qec/CAT_ENVELOPE_COMPARISON.md)中，图 8 的最高产率码长从 5 变为 3 再到 1。两处交点与原图相差 +1.05×10⁻⁶、−1.76×10⁻⁶，均在半线宽内。 [后续对照](research/quantum-paper-lab/directions/qec/CAT_OUTER_FLAG_COMPARISON.md)中，原文 3×5 阈值为 0.81112，按重量排序后删末位得到 0.811125707864，差 +0.000005707864，略超 0.000005。三种码长的两种漏位规则均超差。 [后续对照](research/quantum-paper-lab/directions/qec/CAT_OUTER_PARITY_COMPARISON.md)中，3×5 原文 0.81112，最接近的重量排序合并为 0.811125707864，差 +0.000005707864。两种顺序下 66 项均超出 ±0.000005。 [后续对照](research/quantum-paper-lab/directions/qec/CAT_BLOCK_AXES_COMPARISON.md)中，注 [36] 的 3×5 原值 0.81112，最近根 0.810918641420，差 −0.000201358580。7,776 种固定轴在印数窗口内均有严格正率。5×3、5×5 各有一类符合。 |
| [Kimble 等，量子无损干涉仪](research/quantum-paper-lab/directions/control/QND_OPTICS_COMPARISON.md) | 表 II 的四种方案、图 10 的两个滤波腔的参数和图 12–14 的量子噪声曲线均达标。图 4 固定角虚线原抽样 101 点中有 87 点超差，[完整 117 点](research/quantum-paper-lab/directions/control/QND_LAYER_COMPARISON.md)中有 101 点超差。[固定压缩角的物理约束](research/quantum-paper-lab/directions/control/QND_FIXED_COMPARISON.md)中，固定协方差的最大相对偏差至少为 13.18%，超过 3% 容差。 [后续对照](research/quantum-paper-lab/directions/control/QND_DASHED_COMPARISON.md)中，原条件下固定角虚线通过 16/117 点，其余五线 197/197。85 对同频点限制的压缩因子为 0.088698 至 0.112740，允许虚线独立缩放和平移两条对数轴后仍不相容。 [补充对照](research/quantum-paper-lab/directions/control/QND_JOURNAL_COMPARISON.md)中，正式版图 4 可分辨的固定角虚线与预印本折线相容。152 个位置中有 84 个在计入读图误差后仍超差，另外五条参照线没有这样的点。 [补充对照](research/quantum-paper-lab/directions/control/QND_SCALES_COMPARISON.md)中，图 4 固定角虚线通过 16/117 点，其余五线 197/197。固定角振幅原图约 1.018312，计算 1.298065，差 +0.279753。允许虚线单独平移并按任意正倍数缩放两个对数轴，仍无法与参照线共用同一压缩因子。 |
| [Boozer 等，单原子激光](research/quantum-paper-lab/directions/control/BOOZER_LASER_COMPARISON.md) | 正文参数下图 7、8 有 192/244 点达标，四能级布居全部吻合。图 10 按式 (1) 有 12/57 点达标，另列衰减率和失谐写法对双峰的影响。[腔长效应和发射谱](research/quantum-paper-lab/directions/control/BOOZER_SCALING_COMPARISON.md)中，图 2、4–6、9、11 按正文参数有 1,145/1,351 点达标。 |
| [Duan 与 Kimble，腔辅助光子门](research/quantum-paper-lab/directions/control/PHOTONIC_CPF_COMPARISON.md) | 式 (1) 四组输入的相位与原子复位均正确，图 2a 三项时间读数达标。图 2b 保真度有 1/5 个点达标，图 2c 损失概率为 0/5。[反射波包的时间模式](research/quantum-paper-lab/directions/control/CPF_MODES_COMPARISON.md)中，条件存活时图 2b 有 2/5 点达标，图 2c 仍为 0/5。 [本次复算](research/quantum-paper-lab/directions/control/CPF_RESERVOIR_COMPARISON.md)中，离散外场下门序及图 2a 三项时间通过。图 2b、2c 分别通过 1/5、0/5。逐支归一且振幅衰减系数为 0.5 至 1 时，连续场下平均泄漏至少为 1.5418%，高于原文约 0.8%。 |
| [Lougovski 等，W 态纠缠边界](research/quantum-paper-lab/directions/control/W_STATE_COMPARISON.md) | 图 2 三个极值吻合，图 3–12 的 311 个边界点有 288 个达标。23 个超差点均为有损曲线，改变损耗位置可对齐图 11，仍无法同时对齐图 12。[有损测量的可行态](research/quantum-paper-lab/directions/control/W_LOSS_BOUNDS_COMPARISON.md)中，图 11、12 的可行态排除了 24 组测量设置中的 20 组。 [后续对照](research/quantum-paper-lab/directions/control/W_MIXTURES_COMPARISON.md)中，图 12 的 R=0.5 处，48 个起点中 19 个可行，最佳 Δ 为 0.35254933，比旧上界高 0.00012615。 [后续对照](research/quantum-paper-lab/directions/control/W_CERTIFICATE_COMPARISON.md)中，R=0.5 的 Δ 至少为 0.3523，高于图示容差上端 0.00033228。九点合计三处相容、六处排除。 [后续对照](research/quantum-paper-lab/directions/control/W_REFLECTIVITY_COMPARISON.md)中，原反射率 0.50 和 0.55 各通过 1/6。按输出端损耗模型，η≥0.5 时整图六点分别要求 0.527173 至 0.549671、0.579208 至 0.601358。 [后续对照](research/quantum-paper-lab/directions/control/W_COMMON_ANGLE_COMPARISON.md)中，图 11 和 12 印刷反射率仅通过 2/12。共同角度偏移取 0.029460 至 0.049753 rad 时 12 点可同时满足容差。 [后续对照](research/quantum-paper-lab/directions/control/W_SHARED_WITNESS_COMPARISON.md)中，图 12 的 R=0.1、0.3 两点在整个候选角度区间内均被排除，上界分别低于原图容差下沿 0.01938、0.00388。 [后续对照](research/quantum-paper-lab/directions/control/W_PRODUCT_POINTS_COMPARISON.md)中，补齐两种输入后，十二点中五点可排除、七点未决。图 11 的 R=0.6 原图 0.246453，全局下界 0.300000，差至少 +0.053547。 [后续对照](research/quantum-paper-lab/directions/control/W_JOINT_BOUNDS_COMPARISON.md)中，37 点中 12 点的最小值区间全部落在容差内，21 点可排除，4 点未决。图 12 完全可分态 R=0.5 原图 0.33196772，下界 0.35230000，至少高 0.02033228。 [后续对照](research/quantum-paper-lab/directions/control/W_HIGH_R_COMPARISON.md)中，R=0.2 原图 0.58279015，全局最小值 0.60123193，差 +0.01844178，达标。R=0.7 至 0.9 均超差。图 11、12 的 37 点合计 13 点在容差内，24 点排除，未决 0 点。 [补充对照](research/quantum-paper-lab/directions/control/W_PHASES_COMPARISON.md)中，W 态图 10–12 固定第二输入端损耗并限制同相时，55 个旧坐标和 61 个新增坐标均在 ±0.02 内。图 12 的 R=0.4 原图约 0.415923，允许反相后可达 0.346986，差 −0.068936。 |
| [Duan、Wang 与 Kimble，中性原子门图 3](research/quantum-paper-lab/directions/control/NEUTRAL_GATES_COMPARISON.md) | 五条波形按峰值归一后，4,790 个顶点均吻合。保真度的八个值全部偏低。按正文计算的损失偏高，改用所引文献的衰减约定可对齐图 3C 全部 48 个损失点。[中性原子门的共同波包](research/quantum-paper-lab/directions/control/NEUTRAL_MODES_COMPARISON.md)的复算显示，图 3B 在两种衰减下均为 0/8 点达标。T=100、N=2 时原图为 0.993573，正文衰减下条件存活得到 0.990540。 |
| [Duan 与 Kimble，单光子探测制备多原子纠缠](research/quantum-paper-lab/directions/control/DUAN_COMPARISON.md) | 两腔的 36 种读出和单腔的总成功率吻合。10 个原子的算例达标，5 个原子的纠缠概率为 0.00018，低于原文的 0.00019。保留 N 次点击后，偏振分布也有差异。[多原子纠缠的概率上界](research/quantum-paper-lab/directions/control/DUAN_PATHS_COMPARISON.md)的复算显示，五原子纠缠概率上界为 0.00018，比正文低 0.00001。十原子例按正文精度吻合。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_EFFICIENCY_COMPARISON.md)中，十原子的原文公式允许标称效率 70%。五原子要同时符合 0.00019 和 5400 次，公式要求效率为 20.237% 至 20.279%，标称 20% 超差。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_DURATION_COMPARISON.md)中，按正文公式，十原子在 56 次内、五原子在 5400 次内至少成功一次的概率分别为 63.23% 和 61.01%。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_GHZ_COUNTS_COMPARISON.md)中，N=2 至 12 的成功概率与解析式最大差 2.78×10⁻¹⁷。非等幅目标均仅全 h 成功，等幅 GHZ 在偶数 N 时有 2^(N/2) 条成功记录。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_PULSES_COMPARISON.md)中，两种模型下，十原子均只有 50 或 51 个脉冲同时符合，五原子没有可行整数。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_ENDPOINTS_COMPARISON.md)中，按原式五原子概率 0.00017442，低于 0.00019。若让两例同时吻合，按印刷式至少要误纳两端各 90.99%，按直接计数为 82.67%。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_COMPLEX_CLICKS_COMPARISON.md)中，九组复目标共 2,044 条偏振记录，校正相位后各有一条达标。保真度与 1 的最大差为 4.44×10⁻¹⁶，十原子全 h 条件概率为 0.00039822。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_CONDITIONAL_COMPARISON.md)中，两至十原子的 4079 条前缀中，条件态保真度与 1 最大相差 4.45×10⁻¹⁶ 以下。五原子末步全 h 的正文二项参照为 1/32，逐步集体产生条件下为 1/6，差 +13/96。 [后续对照](research/quantum-paper-lab/directions/control/DUAN_POLARIZATION_BIAS_COMPARISON.md)中，五原子正文为 0.00019、5400 次，印刷式为 0.00017442、5733.29 次。直接占用模型在均匀偏振处取得最高 0.00018，差 −0.00001，平均次数高 155.56。十原子两项仍符合。 |
| [Birnbaum 等，光子阻塞](research/quantum-paper-lab/directions/control/BIRNBAUM_BLOCKADE_COMPARISON.md) | 表 I 的 36 组简并度吻合。[强耦合下的交叉偏振频谱](research/quantum-paper-lab/directions/control/BIRNBAUM_IDEAL_COMPARISON.md)中，补充图 1 红色透射曲线 291/291 点达标，零延迟关联曲线为 496/504。[原图与仿真对照](research/quantum-paper-lab/directions/control/results/birnbaum-ideal-20261215/comparison.png)。 |
| [Braunstein 与 Kimble，连续变量密集编码](research/quantum-paper-lab/directions/control/DENSE_CODING_COMPARISON.md) | **完整复现。** 密集编码及三条基线的 804 个容量值达标，压缩零拍交点 n=1。理想计数交点 1.883485761829，原文约 1.884，差 −0.000514238171。按原协议六项通过五项。正文压缩量 0.7809 回代可得 1.884，本篇接受这一处派生约数，作者舍入顺序未知。可查[交点区间](research/quantum-paper-lab/directions/control/DENSE_BOUNDS_COMPARISON.md)、[六项差值](research/quantum-paper-lab/directions/control/DENSE_CROSSINGS_COMPARISON.md)与[光子数截断对照](research/quantum-paper-lab/directions/control/DENSE_FOCK_COMPARISON.md)。 |
| [van Loock 等，宽带传态](research/quantum-paper-lab/directions/control/BROADBAND_COMPARISON.md) | **完整复现（含推断设置，作者未确认）。** 图 5–7 的 1,049 个点、十个峰值和式 (78) 数值例均符合。用推断的 0.1 步长扫描，正文十个近似带宽全部吻合。连续求根按原 ±0.05 通过 1/10。式 (62) 换算得 0.501266，较正文 0.56 低 0.058734。 [十组扫描](research/quantum-paper-lab/directions/control/results/broadband-20261214/grid.csv) · [连续解与差值](research/quantum-paper-lab/directions/control/results/broadband-spectra-20261219/comparison.csv) |
| [Takeno 等，压缩光谱](research/quantum-paper-lab/directions/control/TAKENO_OPO_COMPARISON.md) | 图 3 按印刷式计算有 78/588 点达标。把频率换算为角频率后，图 3 的 588 点和图 4 色带边界的 5,367 点全部达标。按标称 3.9° 计算，无损极限比正文低 0.0137 dB。小角近似和角度取整都能解释差异。[压缩光谱的频率单位](research/quantum-paper-lab/directions/control/TAKENO_FREQUENCY_COMPARISON.md)中，计入电噪时，允许系数约为 6.25570 至 6.29813。用 2π 时 588 点全过，用 1 时通过 78 点。 [后续对照](research/quantum-paper-lab/directions/control/TAKENO_DYNAMICS_COMPARISON.md)中，角频率下图 3 通过 588/588 点，图 4 色带通过 5,367/5,367 点，沿泵浦路径的黑线通过 200/200 点。3.9° 的理想极限为 −8.673703 dB，较原文低 0.013703 dB。 [补充对照](research/quantum-paper-lab/directions/control/TAKENO_IDEAL_COMPARISON.md)中，3.9° 时，即使取相同均方根下最不利的分布，无损极限也只有 −8.673703 dB，较正文 −8.66 dB 低 0.013703 dB。1.5° 时差 −0.001998 dB。 |
| [Zhang 等，连续变量传态](research/quantum-paper-lab/directions/control/ZHANG_TELEPORT_COMPARISON.md) | Bob 输出保真度 0.68618、噪声 2.82094 dB，按原文精度为 0.69 和 2.82 dB。保留 99/1 分束镜后，图 2–5 的 7,111 个点均达标。图 15 用探测前增益作横轴时 189/189 点达标。[传态增益与噪声的共同损耗](research/quantum-paper-lab/directions/control/ZHANG_LOSS_COMPARISON.md)中，130 mW 时，两组原文转换系数下图 8 和图 10 给出的损耗区间均不相交。 [后续对照](research/quantum-paper-lab/directions/control/ZHANG_TRANSFER_COMPARISON.md)中，给定图 10 的两组谱，图 19 方块和三角在同一 Victor 输出面通过 14/14。由图 8 独立前推，60 mW 三角比原图高 0.03476。 [补充对照](research/quantum-paper-lab/directions/control/ZHANG_PUMP_MODEL_COMPARISON.md)中，图 10 允许每档分别选损耗后，按图注 0.019/W 和正文半高半宽 5.4 MHz，仍有 6/8 档无法同时解释两支谱。 |
| [Deutsch 等，纠缠提纯，图 1、2](research/quantum-paper-lab/directions/qec/DEJMPS_COMPARISON.md) | 两幅图的 132 个点全部达标。初始保真度为 0.55 时，十轮后达到 0.999835，每百万对输入平均留下 30.38 对。另对初始保真度高于 1/2 的 22,100 组网格点仿真，均在 19 轮内收敛到距 1 不超过 10⁻¹²。正文中“约千倍”的比较缺少停止条件，暂未确认。[纠缠提纯的停止条件](research/quantum-paper-lab/directions/qec/DEJMPS_STOPPING_COMPARISON.md)的复算显示，双方固定十轮的留存率之比不超过 3.273340。初始保真度为 0.55、首次达到 0.90 时为 1049.24 倍。 [后续对照](research/quantum-paper-lab/directions/qec/DEJMPS_BASELINES_COMPARISON.md)中，图 1、2 的 132 点和 22,100 组收敛均达标。初始保真度在 0.50 至 0.55 时，同跑十轮的三种双对基线倍率至多 30.234789，变长分组至多 25.195658，均达不到正文约千倍。 |
| [Colmenarez 等，表面码编码图 5a](research/quantum-paper-lab/directions/qec/COLMENAREZ_COMPARISON.md) | [表面码图 5a 的桥接位噪声](research/quantum-paper-lab/directions/qec/COLMENAREZ_BRIDGE_COMPARISON.md)中，旋转 UEA 的原电路有 4/67 点达标。按整次试验选择电路，额外噪声分支至少要占 97.40% 才能覆盖 67 个可读点。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_DISTANCE_COMPARISON.md)中，两版各 272 组中 271 组方向相同。旋转 ME 码距 9 到 11 的抑制比，正式版约 11.9296，固定双批为 5.5926，差 −6.3370。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_DEM_COMPARISON.md)中，索引 5 原图每百万次 1.4000 个错误，原方法 2.9500，差 +1.5500。改权重为 2.8333，差 +1.4334，均超出 1.2151 的容差。相邻两点仍通过。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_LAYOUT_COMPARISON.md)中，加态 225 组中 178 组两布局均有图值，两版各 174 同向、3 反向、1 并列，布局差均在两侧原容差之和内。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_BEST_COMPARISON.md)中，150 组中有 109 组读数齐全，两版均为 UE 错误率最低，本地一致 109/109。最差的 S4 最低率读数 0.14666052，本地 0.14725750，差 +0.00059698。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_CROSSINGS_COMPARISON.md)中，两个版本各 24 组原图和固定双批曲线均有交点。非旋转 UE 码距 9 至 11 的交点从图上约 0.0717286 移到 0.0720148，差 +0.0002862。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_P_SLOPES_COMPARISON.md)中，正式版 S4 的 332 个可比区间与仿真全部同向。斜率最大差在旋转 ME 码距 11，原图 7.695453、双批 5.575638，差 −2.119815。预印本同处差 −2.120182。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_BRIDGE_RATE_COMPARISON.md)中，67 个可读点中，原电路符合 4 点，末端等概率逻辑翻转仅符合 3 点，额外桥接 X 仿真符合 67 点。码距 11、p=0.0719686 时原图 0.409249，逻辑翻转预测 0.385596，差 −0.023654。 |
| [Zen 等，表面码图 9b](research/quantum-paper-lab/directions/qec/ZEN_SURFACE17_COMPARISON.md) | [图 9b 的故障阶数](research/quantum-paper-lab/directions/qec/ZEN_FAULT_ORDERS_COMPARISON.md)中，稳定子测量方法通过 20/20 点，flag 电路通过 13/20 点。两种方法均从双门故障开始出现逻辑失败。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_DISTINGUISH_COMPARISON.md)中，图 8e 门序仍为 13/20，稳定子基线 20/20。与图示门序比较 14 个备选，按 280 处校正后 12 条至少一处超过门槛。 |
| [Braunstein 与 Kimble，连续变量量子传态](research/quantum-paper-lab/directions/control/BRAUNSTEIN_KIMBLE_COMPARISON.md) | 式 (12) 给出的量子和经典纠缠保真度分别为 0.6285、0.2487。[猫态传态的噪声与图心](research/quantum-paper-lab/directions/control/BK_NOISE_COMPARISON.md)的复算显示，两项保真度与正文一致，图 2b 中心约为 −0.270，计算为 −0.22053。 [后续对照](research/quantum-paper-lab/directions/control/BK_KERNEL_COMPARISON.md)中，量子、经典保真度 0.628458 和 0.248745 均通过。图 2b 归一化中心 −0.22053，较原图高 0.04947。只改纵轴能贴合轮廓，积分却变成 1.22072。 [图 2 网格与光子数](research/quantum-paper-lab/directions/control/BK_MESH_COMPARISON.md)。图 2b 中心约 −0.270，原条件为 −0.220533，差 +0.049467。原图谷底在第 892 行，放宽投影后的行号上界为 857.54。网格为推断设置，作者未确认。 |
| [Duan、Kuzmich 与 Kimble，热囚禁原子单光子源](research/quantum-paper-lab/directions/control/DUAN_HOT_COMPARISON.md) | 精确积分式 (20)–(23)。图 2、3、5、7、8 的理想虚线（各 256 点）在推断驱动峰值比与显示比例 √（T/255）下全部落在 1 EPS 点内；图 4 中 ḡ/κ=2,…,6 的圆圈差值不超过 0.00019；正文图 2 的 P_spon=4.0277%（原文 4.0%）、P_tran=0.03966%（原文 0.04%）符合。短脉冲、相位细节与运动原子噪声仍有差异。含推断设置，作者未确认。 |
| Cirac 等，腔间量子态传输 | [图 3](research/quantum-paper-lab/directions/control/CIRAC_LOSS_COMPARISON.md) 按正文损耗计算接收概率，仅 3/150 个点落在原图半线宽内。[腔间传输的输入态分布](research/quantum-paper-lab/directions/control/CIRAC_INPUTS_COMPARISON.md)的复算显示，等权输入吻合 50/150 点。两处读数分别要求平均激发占比至少为 0.93885、至多为 0.52366。 [后续对照](research/quantum-paper-lab/directions/control/CIRAC_PULSES_COMPARISON.md)中，图 2 耦合模值通过，插图补回符号后接收振幅为 0.999597，三条布居仍超差。首谷差 0.01029，绘图误差上界 0.000459。图 3 通过 3/150 点。 |
| Fujii 与 Nakajima，量子储备池，图 5 | [中栏](research/quantum-paper-lab/directions/control/FUJII_MIDDLE_COMPARISON.md) 的 12 条曲线中，仅 5 个虚拟节点的短时记忆曲线整条达标。[储备池容量的零延迟项](research/quantum-paper-lab/directions/control/FUJII_DELAY_COMPARISON.md)中，按原定义 12 条曲线仅 1 条达标。仅算过去的延迟时有 2 条达标，仍没有能统一解释所有曲线的权重。 |

### 学习速度、重排时间与占据方差

- [Sivak 图 5c 的小参数训练](research/quantum-paper-lab/directions/qec/SIVAK_SENSITIVITY_COMPARISON.md)。码距 3、5、7 下，先导训练每门 1、10 个参数的学习速度分别比图 5c 红线低 29.85%、29.75%，沿用的 30 参数组低 1.28%。
- [BDSW 五对纠错搜索为什么会越跑越短](research/quantum-paper-lab/directions/qec/BDSW_FIRST_HIT_COMPARISON.md)。第 6.3 节最短电路为 11 步、6 个 BXOR。长批预计出现 53.73 次该成本，已有记录中出现 60 次，最终选中 9 步、6 个 BXOR，差 −2 步、0 个 BXOR。
- [图 5 和图 6 能用同一档泵浦解释吗？](research/quantum-paper-lab/directions/control/BROADBAND_PUMP_COMPARISON.md)。图 5、6 按标称泵浦通过 10/10 个峰值和 1/10 个连续带宽。允许同档共用一个未舍入的泵浦时，前三档相容，0.6 和 1 两档无解。
- [Fern 等七位 CSS 码为何第一步下降后仍能收敛](research/quantum-paper-lab/directions/qec/FERN_SOURCE_COMPARISON.md)。取原文系数 7 时，七档首分量都先下降，在第 14 至 107 级达到目标。按原半末位判据通过 4/9 项。
- [宽带传态的两幅图能否共用泵浦和带宽阈值？](research/quantum-paper-lab/directions/control/BROADBAND_JOINT_COMPARISON.md)。两图峰值通过 10/10，按 F=0.51 连续求带宽通过 1/10。即使各档可自选阈值，末两档的图 5 带宽仍分别至少差 0.193596 和 0.338742 才能进入原容差。
- [MEK 正式刊版的图 6 与表 1](research/quantum-paper-lab/directions/qec/MEK_JOURNAL_COMPARISON.md)。刊版图 5、6 的 1,638 个点和图 7 的 28 项读数达标。图 6 的 AA、AAAA 在横纵各放宽半个线宽后仍与表 1 舍入区间分离。
- [中性原子门图 3 的离散光场与波形高度](research/quantum-paper-lab/directions/control/NEUTRAL_BATH_COMPARISON.md)。按输入波形推断的 1,024 点平方和归一，图 3A 四条反射的绝对高度符合 3,833/3,833 点。离散外场下，正文的耦合敏感性达标，图 3B 的八个保真度仍偏低。
- [宽带传态的十个带宽能从期刊图上分辨吗？](research/quantum-paper-lab/directions/control/BROADBAND_JOURNAL_COMPARISON.md)。图 5–7 共 25 个可见的连续带宽和 7 个可见的正文约数均与期刊笔画相容，每图共用一套刻度。十个标称频带内的保真度均至少为 0.51。
- [Fern 等的级联纠错码，临界值两侧的收敛结果](research/quantum-paper-lab/directions/qec/FERN_THRESHOLDS_COMPARISON.md)。七个阈值两侧的收敛方向均符合。等轴时 15 位码门槛 0.850432423，25 位码为 0.916208433。四阶系数末档与原式差 −1.62×10⁻¹¹。
- [宽带传态的两幅图与频率换算](research/quantum-paper-lab/directions/control/BROADBAND_SPECTRA_COMPARISON.md)。图 5–7 的 30 个频带端点均与解析根相差不到 2.17×10⁻¹³。十个正文带宽按 ±0.05 通过 1 个。即使共调频率倍率和保真度阈值，最大误差也至少有 0.10805652。
- [Sivak 图 5c 的筛选阈值与规模效应](research/quantum-paper-lab/directions/qec/SIVAK_TRANSFER_COMPARISON.md)固定在第 220–330 轮时，按式 (8) 重算的原图学习速度下降 5.536%，本地下降 4.780%，相差 +0.756 个百分点。
- [AtomMovr 图 3 与表 1 的三种算法排序](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_ORDER_COMPARISON.md)三种算法的标度指数为 1.46303、1.25097 和 0.84779，分别比表 1 高 0.01303、低 0.00903 和高 0.00779。2,000 次配对重抽样中排序均未变。
- [Winklmann 图 6、7、10 的成像方差](research/quantum-paper-lab/directions/imaging-readout/DETECTION_EXCESS_COMPARISON.md)81×81 窗口下的空位方差可以用同一常数校正，但要同时解释占据方差，最小偏差仍达原图半线宽的 2.213 倍。

### 提纯倍率和腔内原子损失的取值范围

- [Deutsch 图 2 与近边界的提纯倍率](research/quantum-paper-lab/directions/qec/DEJMPS_POOLS_COMPARISON.md)图 2 的 11 点均达标。初始保真度从 0.50 到 0.55 时，全部整数池的倍率至多 793.425，比正文约千倍的中心值至少低 206.575。
- [Duan、Wang 与 Kimble 图 3D 的相位与损失](research/quantum-paper-lab/directions/control/NEUTRAL_CONTINUUM_COMPARISON.md)原图 8 点都在解析下界之下。时变双原子的原图值为 0.075154，损失至少为 0.097476。改变初相位分布无法消除差异。

### 单光子读出和反馈控制器的计算成本

- [Zhou 等图 3 的单光子贝叶斯读出](research/quantum-paper-lab/directions/imaging-readout/ZHOU_EM_COMPARISON.md)按图注取六个时点，25、12.5 和 6 ms 的平均保真度分别为 99.7766%、99.1400% 和 98.8748%，均达到印刷精度。11 列后验最大总变差为 4.56×10⁻⁹。
- [Peters 修订图 4d 的控制器运算量](research/quantum-paper-lab/directions/control/PETERS_OPERATIONS_COMPARISON.md)按作者分项重建的粒子滤波核心为 39,893,504 次，与表相同。计入逐步更新的噪声后，Kalman 为 336 次，比图中估算少 70 次。

![六个时点的平均保真度与贝叶斯迭代后验对照](research/quantum-paper-lab/directions/imaging-readout/results/zhou-em-20261216/comparison.png)

### GraphQEC 表 1 的全部颜色码

[逐项对照与复跑方法](research/quantum-paper-lab/directions/qec/GRAPHQEC_NETWORKS_COMPARISON.md)覆盖三个解码器和五个码距。网络列通过 5/5 个码距，三种解码器共通过 15/15 项。网络错误率在 5 个码距上低于两个基线。本次新增 44 万次发布模型推理，未重训。

![颜色码每轮逻辑错误率与相对首发计数的偏差](research/quantum-paper-lab/directions/qec/results/graphqec-networks-20261216/comparison.png)

### Ramsey 曲线、猫码阈值和光子计数

- [Zhou 等图 4 的三组 Ramsey 干涉曲线](research/quantum-paper-lab/directions/imaging-readout/ZHOU_RAMSEY_COMPARISON.md)等权拟合的相干时间分别为 6.42956、7.00164、6.83399 ms。连同三个频率，6 项都与原文印刷精度相符。
- [猫码两层之间的综合征信息](research/quantum-paper-lab/directions/qec/CAT_SYNDROMES_COMPARISON.md)完整信息下 5×3 和 5×5 均吻合。3×5 的阈值为 0.809748，比注 [36] 低 0.001372，逐块合并重量无法同时解释三项。
- [Duan 与 Kimble 图 2 的偏振选择和总成功率](research/quantum-paper-lab/directions/control/DUAN_DETECTOR_COMPARISON.md)原阈值探测给出正确的总成功率，但 17 项联合概率都超差。数分辨加随机筛选能同时还原两个印刷公式，五原子纠缠概率仍比正文低 0.00001558。

### 量子门波形、干涉仪滤波腔与图 5c 码距效应

- [鲁棒量子门图 6 的驱动相位与波形误差](research/quantum-paper-lab/directions/control/ROBUST_AREA_COMPARISON.md)固定波形通过 59/179 点，共同调整相位至多 62 点，逐条独立调整至多 94 点。
- [Kimble 图 4 虚线与两只滤波腔](research/quantum-paper-lab/directions/control/QND_PAIR_COMPARISON.md)原设计的频变角对固定角虚线只通过 10/117 点。固定 −π/4 入射后，7 个框内点便能排除任意两个无损滤波腔。
- [Sivak 图 5c 的码距效应](research/quantum-paper-lab/directions/qec/SIVAK_DISTANCES_COMPARISON.md)三档的散点斜率均随码距增大而总体下降。P=10 时，从码距 13 到 15 的变化随筛点而变，在 −6.43% 至 +2.56% 之间。

### 图 5c 规模效应与图 12 可分混态界限

- [AtomMovr 图 5c 的规模效应](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_SCALE_COMPARISON.md)从 4 到 144 个位点，NaiveParHung 成功率本地下降 90.4 个百分点，原作下降 93.7 个百分点。两种算法的首末变化分别检验，基线的 Holm 校正 p=0.016。逐档 12 项校正后均未拒绝。
- [Lougovski 图 12 的完全可分混态](research/quantum-paper-lab/directions/control/W_COHORTS_COMPARISON.md)四个未决点中，R=0.3 和 0.4 与原图相容，R=0.1 排除。按输出端单臂损耗模型，九点原有一处未决，[新下界](research/quantum-paper-lab/directions/control/W_CERTIFICATE_COMPARISON.md)将其排除，现为三处相容、六处排除。

### 控制器回放、电路拟合与读出数据对照

- [Peters 图 4c 的幸存者与测试误差](research/quantum-paper-lab/directions/control/PETERS_SURVIVAL_COMPARISON.md)重训曲线仍有 97/100 点通过。三个超差点都以幸存者构成差异为主，初始时刻共同幸存者的能量差为零，全部幸存者相差 −12.022 μK。
- [Zen 图 21 两个面板的拟合权重](research/quantum-paper-lab/directions/qec/ZEN_WEIGHTS_COMPARISON.md)仅两条五比特电路各自存在可行正权。每种码的全连接与网格电路均无法共用一组权重匹配两个面板。
- [Zhou 图 3a 的 Rabi 频率和振幅](research/quantum-paper-lab/directions/imaging-readout/ZHOU_RABI_COMPARISON.md)200 ms 阈值组的频率为 24.964190 kHz，作者参数表为 24.964191 kHz，预印本为约 25.1 kHz。振幅 0.870782 符合正文约 0.87。
- [GraphQEC 表 1 的 BB144 网络全量解码](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB144_COMPARISON.md)。BB144 全部 40 万次中有 1,277 次出错、错 5,465 位。每逻辑位每周期错误率 0.0000949776，相对首发计数判定为相容。

### GraphQEC 表 1 的 BB 码

[原表对照与复跑方法](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB72_COMPARISON.md)新增两组各 8 万次解码。BB72 网络的每位每周期错误率为 0.0015098，论文为 0.00153，按首发计数判为相容。BB144 基线的每位每周期错误率为 0.0018612，论文为 0.00174，按首发计数判为相容。BB72 基线首批 8 万次超差，合并至 40 万次后按整次统计相容。

![BB 码的错误率和同时出错的位数](research/quantum-paper-lab/directions/qec/results/graphqec-bb72-20261216/comparison.png)

### GraphQEC 表 1 的两列颜色码基线

[五个码距的原文对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_BP_COMPARISON.md)中，两列经典基线共通过 10/10 项。新增的三个 BP-OSD 错误率依次为 0.019011、0.017303、0.016022。本批增加 24 万次独立解码。

### 从原图到多项指标的共同约束

- [Deutsch 图 2 与十轮提纯效率的全域界](research/quantum-paper-lab/directions/qec/DEJMPS_BELL_COMPARISON.md)图 2 的 11 点仍通过。联立两轮后，十轮留存之比不超过 178.523362，网格及边界细化最高约 10.489。
- [CNN 原子分配表 1 的四项准确率](research/quantum-paper-lab/directions/rearrangement/CNN_CONSISTENCY_COMPARISON.md)只统计原子时两组无法同时满足四项。全网格计分三组均有解，但即使空格全对，旧模型的准确率仍至少低 20.40 个百分点。

### 按原文逐项核对仍有差距的结果

- [Lahiri 表 I 的环面平移与逻辑标签](research/quantum-paper-lab/directions/qec/LAHIRI_NORMALIZER_COMPARISON.md)384 种群自同构下，原串与目标的轨道秩始终为 6 和 4，无法相互变换。
- [Zhang 图 19 的两轴增益](research/quantum-paper-lab/directions/control/ZHANG_AXES_COMPARISON.md)单位增益下四组分别通过 2、8、8、9 点。四组都不存在覆盖全部 14 点的非负增益对。
- [RLIonS 表 II 的五项联合重放](research/quantum-paper-lab/directions/compilation/RLIONS_JOINT_COMPARISON.md)0.1 秒档的五项期望均超差。两万次整行重放中没有一行同时达标，联合尾概率为 7.67%。
- [Zen 图 21 的有限区间拟合](research/quantum-paper-lab/directions/qec/ZEN_FITS_COMPARISON.md)两类拟合各检查 171 个公共区间，均不能同时还原图例系数。
- [MEK 图 8b 的实际筛选与图 4 的接受率](research/quantum-paper-lab/directions/qec/MEK_POSTSELECTION_COMPARISON.md)理想输入时图 4 接受率为 1，图 8b 第三幅为 0.25。其余三幅的十输入枚举与正文公式最大差 1.89×10⁻¹⁵。
- [BDSW 图 18 的逻辑列与相干恢复](research/quantum-paper-lab/directions/qec/BDSW_LOGICAL_COMPARISON.md)16 个非零分支保留相同的逻辑 X，纠缠保真度为 0。补一次固定 X 后，信道与相干检查误差小于 10⁻¹²。

### GraphQEC 表 1 的码距 5 和图 S1 匹配基线

[表 1 逐项对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_D5_COMPARISON.md)中，三种方法各采样 8 万次。GraphQEC、Concat-Matching、BP-OSD 每轮逻辑错误率分别为 0.01407、0.02257、0.02324，论文为 0.0143、0.0226、0.0236，三项和排序均通过。[图 S1 的匹配曲线](research/quantum-paper-lab/directions/qec/results/graphqec-d5-20261216/comparison.png)通过 69/70 点，码距 7 有一点超差。首发计数可重算两个颜色码阈值，独立仿真的匹配阈值仍有差距。网络沿用发布权重。

以下五篇继续核对尚未解释的差异。

[Duan–Kimble 受控相位门图 2 的线宽约定](research/quantum-paper-lab/directions/control/CPF_LINEWIDTH_COMPARISON.md) · [Kimble 图 4 的输入压缩角与单腔旋转](research/quantum-paper-lab/directions/control/QND_ROTATION_COMPARISON.md) · [宽带传态图 5、6 的有限时间投影](research/quantum-paper-lab/directions/control/BROADBAND_WINDOW_COMPARISON.md) · [光子阻塞图 6 的时间校准与曲线差异](research/quantum-paper-lab/directions/control/BIRNBAUM_TIMING_COMPARISON.md) · [鲁棒量子门图 5、6 的自适应积分](research/quantum-paper-lab/directions/control/ROBUST_DOPRI_COMPARISON.md)

### GraphQEC 表 1 的码距 3 颜色码

[三种方法的原文对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_VERSIONS_COMPARISON.md)中，GraphQEC、Concat-Matching、BP-OSD 的每轮错误率分别为 0.02597、0.03627、0.03868，原文为 0.0252、0.0364、0.0384。保留完整物理电路后只读 Z 检查，补回三个物理位的空闲噪声。BP-OSD 与首发计数相容的点从 7/14 增至 14/14。神经网络使用发布权重。

[Duan–Kimble 图 2 的分路、损耗和联合点击](research/quantum-paper-lab/directions/control/DUAN_SPLIT_COMPARISON.md) · [Tetris 图 3 的固定半装载与独立装载](research/quantum-paper-lab/directions/rearrangement/TETRIS_RESERVOIR_COMPARISON.md) · [Lahiri 表 I 的逻辑标签与平移约束](research/quantum-paper-lab/directions/qec/LAHIRI_COMMUTANT_COMPARISON.md)

### 同一批原子图像上，扩大拟合窗口能少错多少次

[图 10、11 的配对仿真](research/quantum-paper-lab/directions/imaging-readout/DETECTION_APERTURE_COMPARISON.md)复用了 50% 装载下的 1,440 张图像。图 11 八档共 128 万个测试位点，拟合窗口从 41×41 改为 81×81，错分从 64,035 次降至 63,009 次。已知相位的 SR 错分 64,084 次。两种方法的排序与正文相同，各档误报和漏报仍有差异。

[宽带传态图 5、6 的频率间隔与计宽方法](research/quantum-paper-lab/directions/control/BROADBAND_MODES_COMPARISON.md) · [Li 等图 5a 的矩形源缺额与搬运步数](research/quantum-paper-lab/directions/rearrangement/PPM_SHORTAGE_COMPARISON.md) · [Deutsch 等图 2 的有限输入与十轮效率](research/quantum-paper-lab/directions/qec/DEJMPS_FINITE_COMPARISON.md) · [AtomFlow 图 8 的队列等待与生成速度](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_QUEUE_COMPARISON.md) · [Sivak 图 5c 的共同筛点规则与规模效应](research/quantum-paper-lab/directions/qec/SIVAK_CUTOFF_COMPARISON.md)

### 原子检测的背景项怎样影响误报和漏报率

Winklmann 图 5 约半数邻位占据、57.627 个光电子时，原表漏报率为 0.00367。用成像器的平均背景速率计算为 0.00216004。改用每帧固定项加杂散光，按理论光子收集速率换算曝光，得到 0.00367363，差 +0.00000363。[四种组合](research/quantum-paper-lab/directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md)仅用于理论界，保留成像器原规则。另用 50% 装载概率生成 1,440 张图像，对照[图 11 的五种方法](research/quantum-paper-lab/directions/imaging-readout/results/detection-half-20261216/comparison.png)。

| 论文与复跑 | 本次结果 | 范围与缺口 |
|---|---|---|
| [Winklmann 图 5–11 的理论界与图像分类](research/quantum-paper-lab/directions/imaging-readout/DETECTION_HALF_COMPARISON.md) | 给定原表方差，图 5 六条理论曲线 48/48 点通过。用本地相机模型计算方差，0/48 点通过。 | 图 6–10 的七种配置在 50% 装载下通过 60/168 点。图 11 两率同时通过 1/40 组，相机配置和实际阈值程序仍缺。 |
| [Kimble 干涉仪图 5–9 的投影谱](research/quantum-paper-lab/directions/control/QND_ELLIPSES_COMPARISON.md) | 五组投影谱均与原式吻合。图 7 和图 8 在同一频率的噪声椭圆不同，读出谱相同。 | 图 5–9 是示意图，比较对象为原文方程。图 4 固定角虚线仍只通过 16/117 点。 |
| [DiVincenzo 等图 7 与注 [36] 的两层猫码](research/quantum-paper-lab/directions/qec/CAT_CONCATENATED_COMPARISON.md) | 内 5 外 3 阈值为 0.809522，原文 0.80952。内 3 外 5 为 0.809748，原文 0.81112，差 −0.001372。 | 两种层序的结果都与分层计算一致。内 3 外 5 和图 8 的偏差仍未解释。 |
| [Duan 等中性原子门图 3D 的抽样次数](research/quantum-paper-lab/directions/control/NEUTRAL_SAMPLING_COMPARISON.md) | 正文衰减下，N=2 原图为 0.075154，计算均值为 0.141338，最低也有 0.138667。四种原子数均超差。 | 限于六节点均匀相位模型。作者未说明运动相位分布和重复次数。 |

### 电路等式、光子关联和同批初态的对照

MEK 图 8a 的逻辑门和 Deutsch 式（11）后的存在性结论得到验证。另两篇还存在明显差距。按 [Boozer 图 12d 的逐点比较](research/quantum-paper-lab/directions/control/results/boozer-modes-20261216/comparison.png)，泵浦比为 2.34936 时，原图每模光子数约 0.004510，本次为 0.023557，差 +0.019047。

| 论文与复跑 | 本次结果 | 范围与缺口 |
|---|---|---|
| [MEK 图 8 的逻辑门和辅助位测量](research/quantum-paper-lab/directions/qec/MEK_IDENTITIES_COMPARISON.md) | 图 8a 相邻电路的最大振幅差为 1.12×10⁻¹⁶ 以内。图 8b 取编码零态，第三电路与第二电路的正号概率均为 1/2，条件态保真度却只有 1/4。 | 仅将第三电路的 CZ 改接到控制位才恢复相邻等式。表 I 仍有三行超差。 |
| [Deutsch 式（11）和 CHSH 不等式](research/quantum-paper-lab/directions/qec/DEJMPS_CHSH_COMPARISON.md) | A=0.75 时完全纠缠分数为 0.75，最大 CHSH 值为 1.88562。旋转后固定 Bell 态布居均为 0.25，先校正再纯化，十轮后分数接近 1。 | 见证满足原文存在性主张。正文所说约千倍的初值和停止条件仍未知。 |
| [Boozer 图 12c、d 及图 13、14 的零延迟关联](research/quantum-paper-lab/directions/control/BOOZER_MODES_COMPARISON.md) | 图 12c、d 仅两个原点吻合。图 13、14 的零延迟关联为 0.162 和 0.241，分别比正文约值低 0.138 和 0.359。 | 实际赝场、失谐、偶极归一化及轨迹预算未确认。尚缺运动模型和完整时延曲线。 [后续对照](research/quantum-paper-lab/directions/control/BOOZER_DELAY_COMPARISON.md)中，图 13d、14d 蓝线零点约为 0.283 和 0.882，本地为 0.162 和 0.241，402 点均偏低并超出 0.05。 [后续对照](research/quantum-paper-lab/directions/control/BOOZER_LONG_COMPARISON.md)中，图 13c 和 14c 可读点各 1995 个，通过 638 和 506 个。与短时延计算重叠的 402 点完全一致。 [后续对照](research/quantum-paper-lab/directions/control/BOOZER_OVERLAP_COMPARISON.md)中，图 13、14 每档 201 个时刻分别有 187、180 个长短窗区间相交，双模预测两档均为 0/201。 [后续对照](research/quantum-paper-lab/directions/control/BOOZER_POLARIZATION_COMPARISON.md)中，原双偏振平均只通过 2/99。两面板共用非负权重时，最小最大绝对误差约 0.00120958，达到原容差的 10.25 倍。 [后续对照](research/quantum-paper-lab/directions/control/BOOZER_COHERENCE_COMPARISON.md)中，原双偏振平均通过 2/99。等权时两面板最难点需要的归一相干幅度分别为 0.74177 和 0.80428。逐点允许任意相干项时，共同权重可在 0.21175 至 0.80521 之间。 [后续对照](research/quantum-paper-lab/directions/control/BOOZER_MODE_SYMMETRY_COMPARISON.md)中，图 12c、d 原模型通过 2/99。即使逐点选择无损偏振投影，97 个非零点仍超差。两面板最大偏差处的理论最低光子数为 0.01545628、0.02157247，比原图高 0.01112501、0.01706211。 |
| [QRM 的几何配对与四轮调度](research/quantum-paper-lab/directions/rearrangement/QRM_SUPPLY_COMPARISON.md) | 原来 100 块板均能给全部 900 个目标分配不同原子。固定调度四轮后没有一块填满，共缺 1,167 个位置。 | 匹配放宽了移动和碰撞限制。原文四轮调度的使能时序仍缺。 |

### 九比特逻辑零态的仿真与原图对照

[Zen 图 21 的逐点对照图](research/quantum-paper-lab/directions/qec/results/zen-surface-layouts-20261216/comparison.png)圈出了二维网格的四个超差点。举例看门错误率 0.0379269 处，全连接的接受率原图约 0.872549，计算为 0.874478，差 +0.001929。下表也列出用已有样本重新计算的结果。论文完成等级保持不变。

| 论文与复跑 | 本次结果 | 未解决的问题 |
|---|---|---|
| [Zen 图 21 的九比特逻辑零态](research/quantum-paper-lab/directions/qec/ZEN_SURFACE_LAYOUTS_COMPARISON.md) | 全连接电路新增两亿次抽样，40 点全部吻合。网格按图 8e 通过 24/28，作者另两份电路各通过 28/28。按图 8e，门错误率超过约 28.49% 时网格条件错误率才高于全连接。 | 另有 12 个网格标记难以辨认，四个超差点对一像素偏移敏感。原作图门序未确认。 |
| [AtomMovr 图 3 的目标规模](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_AXIS_COMPARISON.md) | 按公开 Notebook 的规模计算，原图 12 个读数均在同时 95% 区间内。按横轴目标数计算，12 个均在区间外。 | 仍缺作图批次的初态和逐次下界，无法确定作者实际用的目标数。 |
| [AtomMovr 图 4 和图 5](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_PAPER_COMPARISON.md) | 图 4 的 20 档平滑分界寿命平均相差 2.54 秒。图 5c、5d 共同目标下 InsideOut 均全成功，基线的跨图变化比作者低 3.95 个百分点。 | 分区装载率 30% 时仍有一例原料足够却只填对 64 个目标位点。 |
| [RLIonS 图 4、5 的区间端点](research/quantum-paper-lab/directions/compilation/RLIONS_RANKS_COMPARISON.md) | 图 4 的 X 型六比特下界有 13.50% 的概率落入原容差。启发式十八比特下界落在容差外的概率为 0.79%。 | 原随机种子和策略权重仍未知，没有重训或重新搜索。 |
| [Bluvstein 扩展数据图 8a 的整条曲线](research/quantum-paper-lab/directions/qec/ED8A_SHAPE_COMPARISON.md) | 按计数中心，所有固定权重中最小的最大偏差在原图误差棒半长的 17.0405 至 17.0582 倍之间。 | 图上半长的统计含义未知。考虑抽样误差的保守区间仍允许全部点相容。 [后续对照](research/quantum-paper-lab/directions/qec/ED8A_JOINT_COMPARISON.md)中，普通匹配有 16 轮、关联匹配有 19 轮与原图不相容。未分解匹配在 20 轮中均未被排除，原六个判定点仍为 0/6。 |
| [Yan 表 2 的三维卷积解码器](research/quantum-paper-lab/directions/qec/YAN_CNN_COMPARISON.md) | 按公开网络的层宽，四行乘加次数与周期均有可行分配。计入容量后只有码距 3 仍可能吻合。 | 首个全连接层加倍能解释表 9，但与公开代码不同。还缺剪枝掩码和原训练结果。 |
| [Winklmann 图 11 的误报和漏报](research/quantum-paper-lab/directions/imaging-readout/DETECTION_COUNTS_COMPARISON.md) | 空位和占据各 8 万时，80 个读数都可表示。按本地分母只能表示 69 个，余下 11 个集中在 35 和 40 ms。 | 这是分母的必要条件，作者真实占据数未知。算法仿真仍未达标。 |

### 从初态逐格对照到五比特码的逐项比较

[AtomFlow 的逐格对照图](research/quantum-paper-lab/directions/rearrangement/results/atomflow-grid-20261216/comparison.png)标出外围暂存区的 27 处差异。下表区分已对齐的仿真结果和还需确认的条件。

| 论文与复跑 | 本次结果 | 未解决的问题 |
|---|---|---|
| [AtomFlow 图 7 的 24×24 重排](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_GRID_COMPARISON.md) | 两个版本均用 38 条指令完成中心 320 格，120 个占据位和 200 个空位都正确。 | 外围有 27 格不同，表 I 的十次时延与图 9 的资源曲线仍未复现。 [后续对照](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_EDGES_COMPARISON.md)中，图 7b 外围的 27 格偏差在内侧优先时降至 7 格。固定奇数靠左仍差 7 格，三行合计多出 5 个原子。 |
| [BDSW 五对码的坐标和逻辑基](research/quantum-paper-lab/directions/qec/BDSW_FRAMES_COMPARISON.md) | 五个位置各做一次 Hadamard 变换，原有的 360 个成功判定差异降为零，综合征和逻辑轴也全部吻合。 | 印刷矩阵的两处差异和原文码字换列仍在。 |
| [QRM 图 7a 的时延和加速比](research/quantum-paper-lab/directions/rearrangement/QRM_CYCLES_COMPARISON.md) | 90×90 的原图比值为 148.91 倍，正文约 134 倍。即使考虑线宽，区间下端仍有 138.60 倍。 | 两种移位时序均与原图有冲突。完整流水线的延迟还未复现。 |
| [MMH 表 1 的装载率下界](research/quantum-paper-lab/directions/rearrangement/MMH_LOADING_COMPARISON.md) | 在独立装载模型下，中、大规模分别要求超过 86.72% 和 84.36%，均高于本地的 75%。 | 必要下界不能确定作者的装载率、初态和实际匹配代价。 |
| [Deutsch 协议的千倍留存率](research/quantum-paper-lab/directions/qec/DEJMPS_TOLERANCE_COMPARISON.md) | 目标为 0.90、0.94 时，留存率之比在 900 至 1,100 的区间长度分别占 4.31% 和 5.72%。 | 停止规则为本地设定，作者所指的约千倍条件仍未知。 |
| [Bluvstein 扩展数据图 8a 的共同解码条件](research/quantum-paper-lab/directions/qec/ED8A_ENVELOPE_COMPARISON.md) | 五组已有计数的固定比例混合不能同时满足六个原图窗口，其中三个窗口已构成冲突。 | 考虑抽样区间后未决。尚不能排除真实概率的混合，原文时序和解码配置未确定。 |
| [Zhang 图 19 的增益和输入强度](research/quantum-paper-lab/directions/control/ZHANG_GAIN_COMPARISON.md) | 图 10 中心值下，即使允许增益和输入强度共同变化，也找不到能同时覆盖 14 点的解。 | 允许逐点改变图 10 的读数后存在相容解，原增益条件仍未通过。 |
| [Takeno 图 3 的阈值与损耗拟合](research/quantum-paper-lab/directions/control/TAKENO_THRESHOLD_COMPARISON.md) | 一组反推参数同时满足 18 支光谱和损耗直线。三种估计为 179.39、180.11、180.17 mW，论文为 180±2 mW。 | 缺少八档实测增益与损耗，不能把拟合相容当作独立预测。 |
| [W 态图 11 和 12 的损耗路径](research/quantum-paper-lab/directions/control/W_PATHS_COMPARISON.md) | 32 组均有反例。图 11 一例 Δ 为 0.14436，原图为 0.17027，低了 0.02591。 | 单元素衰减不能直接用作被动网络，原图的实际损耗位置仍未确认。 |

### 九篇论文的补跑和原文对照

[冷却能量差与配对区间](research/quantum-paper-lab/directions/control/results/peters-energy-20261216/comparison.png)展示同一组策略在不同幸存条件下的差距。下表列出本次能确认的范围，整篇达标数仍为 4。

| 论文与复跑 | 本次结果 | 未解决的问题 |
|---|---|---|
| [Peters 冷却图 4 的三种能量比较](research/quantum-paper-lab/directions/control/PETERS_ENERGY_COMPARISON.md) | 高温下大网络比普通小网络低 29.030 μK，作者差距为 31.976 μK。三种统计下大网络都排在原六种反馈控制器首位。 | 冻结策略与重训策略分开报告，高温仿射曲线的三个超差点仍保留。 |
| [Fujii 图 14 的背景和点序](research/quantum-paper-lab/directions/control/FUJII_JOINT_COMPARISON.md) | 正文求和最多通过 63 点。去掉 PC 当步后最多通过 618 点。 | 即使同时放开背景和点序，仍有至少 22 点超差。 |
| [猫码注 36 的综合征分组](research/quantum-paper-lab/directions/qec/CAT_FLAGS_LOSS_COMPARISON.md) | 内 3 外 5 的五种分组都未达到原注释。另两组各有一种通过，均需保留全部重量。 | 该类信息丢失也无法解释 3×5 的差异。 |
| [中性原子门图 3D 的相位分布](research/quantum-paper-lab/directions/control/NEUTRAL_EXCHANGEABLE_COMPARISON.md) | 两种衰减下各 252 个顶点的任意混合均不能同时吻合四点。 | 结论限于共同五元分布的六节点网格。 |
| [光子门图 2 的旁路延迟](research/quantum-paper-lab/directions/control/CPF_DELAY_COMPARISON.md) | 两种保真度在 T=100 时均比允许上限至少高 0.00272。 | 只覆盖既有频域模型和旁路延迟范围。 |
| [GHZ 四比特反馈的中途重试](research/quantum-paper-lab/directions/control/GHZ_RETRY_COMPARISON.md) | 平均保真度 54.2581%，比本地固定反馈低 1.8519 个百分点。 | 这条重试策略没有复现原文 PPO 的 99.79%。 |
| [Sivak 图 5c 的规模效应](research/quantum-paper-lab/directions/qec/SIVAK_NONLINEAR_COMPARISON.md) | 按式（8）从码距 13 到 15，原图降幅约 5.54%，本地为 2.64%，测量区间跨零。 | 结论限于固定训练及中心，不能确定规模变化方向。 |
| [鲁棒门图 5 与图 6 的相容性](research/quantum-paper-lab/directions/control/ROBUST_COMPATIBILITY_COMPARISON.md) | 两图在训练区的 179 个可读点均可相容。按读出的脉冲传播仍只通过 59 点。 | 逐点相容不能确定共用脉冲，图 6 还缺 8 个读数。 |
| [单原子激光的多能级暗态](research/quantum-paper-lab/directions/control/BOOZER_DARK_COMPARISON.md) | θ=0 时亮态耦合低于 10⁻¹⁰。θ=π/2 时两组峰值均为 0.353553。 | 局部自旋结果未覆盖图 12c、d 的双模跳跃动力学。 |

### 从原始绘图文件找回的区间和曲线

[干涉仪图 4 逐点对照](research/quantum-paper-lab/directions/control/results/qnd-layer-20261216/comparison.png)展示了正文计算与单独调整虚线坐标的差异。下列七篇沿用原登记，整篇达标数不变。

| 论文与复跑 | 本次结果 | 仍未解决的问题 |
|---|---|---|
| [Kimble 干涉仪图 4 的固定角虚线](research/quantum-paper-lab/directions/control/QND_LAYER_COMPARISON.md) | 正文参数通过 16/117 点。取 R=1 并用五点标定虚线纵坐标，其余 112 点全部吻合。 | 该解释改变了原文功率因子，作者的绘图参数未确认。 |
| [RLIonS 图 6 的置信区间](research/quantum-paper-lab/directions/compilation/RLIONS_SOURCE_COMPARISON.md) | 图 6 的 24 个均值与 48 个区间端点全部吻合。42 比特 X 型下界比原图低 0.000069 步/门。 | 本次固定随机流在图 4、5 分别有 4、1 个端点超差。训练和等时搜索差异仍在。 |
| [QRM 图 4 的两步调度](research/quantum-paper-lab/directions/rearrangement/QRM_INVERSE_COMPARISON.md) | 允许扩展槽时，两帧 128 格中 126 格吻合。左上象限每帧都多画出一个占据点。 | 图示计数不守恒，命令也不唯一。不能由逆推得到作者调度。 |
| [连续变量传态图 2 的纵轴刻度](research/quantum-paper-lab/directions/control/BK_VIEW_COMPARISON.md) | 原图输出与输入标尺比为 0.999575，按谷底得到 1.231119。 | 按原刻度计算的输出轮廓最大差 68.74 像素，超过 12 像素。 |
| [双腔传输图 3 的自发损耗](research/quantum-paper-lab/directions/control/CIRAC_FLUX_COMPARISON.md) | 按正文取等权投影仅通过 50/150 点。两种全线吻合的改法都需要秩二自发损耗。 | 原文的单虚激发态只给出秩一损耗，不能把吻合归因于相位约定。 |
| [单腔制备 GHZ 态的条件点击概率](research/quantum-paper-lab/directions/control/DUAN_CLICKS_COMPARISON.md) | 十原子时固定全水平记录的概率为 1/5632，合计 32 条无需修正的成功记录为 1/176。 | 计算以发射记录为条件，未解决正文绝对成功率的差异。 |
| [W 态图 12 的混态下界](research/quantum-paper-lab/directions/control/W_HULL_COMPARISON.md) | 四个未决点的下界提高约 0.00017 至 0.00046。 | 该阶段有四点未决，后续已完成九点判断。原图损耗位置未确认。 |

### 七篇论文的新增仿真与原文对照

[光子探测后的相关曲线](research/quantum-paper-lab/directions/control/results/birnbaum-delay-20261216/comparison.png)给出了 501 个时刻的逐点差值。七篇均沿用既有论文条目，未增加整篇达标数。

| 原文与复跑 | 本次结果 | 仍未解决的问题 |
|---|---|---|
| [光子阻塞的有限时延](research/quantum-paper-lab/directions/control/BIRNBAUM_DELAY_COMPARISON.md) | 首次上穿 1 的时间为 79.993 ns，正文约 80 ns。501 点中 450 点落在半线宽内。 | 同组理论稿的 51 点仍超差，不能将该图截断推广到静态频谱。 |
| [AtomMovr 图 5c 的规划轮数](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_ROUNDS_COMPARISON.md) | 144 位点原图 6.3%，本地基线 9.5%。六规模合计仅 19 次在追加规划后成功。 | 其余 2,057 次有配对但未生成可执行路径。追加规划仅为本地对照。 |
| [宽带传态图 6 的四模噪声](research/quantum-paper-lab/directions/control/BROADBAND_NETWORK_COMPARISON.md) | 398 个量子曲线点、25 个经典点和 5 个峰值均吻合。 | 连续带宽仍只通过 1/5 项。 |
| [Deutsch 提纯的同保真度比较](research/quantum-paper-lab/directions/qec/DEJMPS_MATCHED_COMPARISON.md) | 分离出 11 个轮数切换点。该规则下的倍率下界为 28,329 倍，排除约千倍窗口。 | 作者比较的停止规则仍未知。 |
| [MMH 表 1 的原子供给约束](research/quantum-paper-lab/directions/rearrangement/MMH_SUPPLY_COMPARISON.md) | 本地 75% 装载假设下，40² 和 60² 两组概率分别不超过 2.331×10⁻¹²⁴ 和 7.572×10⁻²⁵⁵。 | 小规模尚不能排除，作者装载与坐标规则未知。 |
| [Lahiri 表 I 与 qLDPC 标准形](research/quantum-paper-lab/directions/qec/LAHIRI_STANDARD_COMPARISON.md) | 本地和公开库的 24 个算符全部相同，读数 110001110001 与论文 010101000000 相差 5 位。 | 作者选取的有序逻辑基仍未知。 |
| [中性原子门图 3D 的随机相位](research/quantum-paper-lab/directions/control/NEUTRAL_QUADRATURE_COMPARISON.md) | 相位从 4 节点加密到 6 节点，最大变化 2.80×10⁻⁷。正文和半衰减各通过 0/4 点。 | 独立均匀相位为本地假设，原图分布和样本数仍缺。 |

### 仍待达标的重排与磁光阱仿真

[两万次装配与原图的逐点比较](research/quantum-paper-lab/directions/rearrangement/results/ppm-markers-20261216/comparison.png)覆盖两种源阵列各十个规模。三篇论文均保持已运行、待达标状态。

| 原文与复跑 | 本次结果 | 仍未解决的问题 |
|---|---|---|
| [Li 等图 5 的并行重排](research/quantum-paper-lab/directions/rearrangement/PPM_MARKERS_COMPARISON.md) | 20,000 例全部完成装配。矩形源 1,024 位点时，图上约 34.372 步，正文 35 步，本地 38.528 步。 | 40 个均值中仅 1 个与标记相容，尚缺作者的逐批调度和计分。 |
| [QRM 图 4 的两次移动](research/quantum-paper-lab/directions/rearrangement/QRM_SCHEDULE_COMPARISON.md) | 分区、翻转均为 64/64。第一次移动时原图从 35 个黑点增至 36 个。 | 本地守恒调度填满中央 16 格，最终全板仍与图示相差 13 格。 |
| [磁光阱图 4b 的配对种子](research/quantum-paper-lab/directions/control/MOT_MIXTURE_COMPARISON.md) | 等权通过 3/50 点。突变组第 24 步原图为 2.921Γ，已有轨迹最低为 8.24145Γ。 | 共同重加权也无法补齐。结论只涵盖这批轨迹和固定策略。 |

### Kimble 干涉仪与另外六篇论文的对照

[图 4 虚线与光学仿真叠图](research/quantum-paper-lab/directions/control/results/qnd-source-20261216/comparison.png)显示，两种压缩方案在中心频率都能把振幅降到标准量子极限的约 32%。离开中心后，固定角方案的降噪频带比图上窄。下表的附加假设仅用于解释差距，整篇达标数未变。

| 原文与复跑 | 本次结果 | 仍未解决的问题 |
|---|---|---|
| [Kimble 等图 4 的标准量子极限与降噪频带](research/quantum-paper-lab/directions/control/QND_SOURCE_COMPARISON.md) | 中心振幅比 0.31623 符合正文约 0.32。五条参照线通过 197/197 点，固定角虚线通过 16/117 点。 | 固定角带宽从图上读为 0.50583，计算为 0.39317。任意常系数二次式的最大振幅误差至少为 3.228%。 |
| [DiVincenzo 等猫码图 8 的全图取整](research/quantum-paper-lab/directions/qec/CAT_REGISTRATION_COMPARISON.md) | 方端帽假设下，统一偏移把符合线宽的点从 1,258 增至 1,259 个。 | 连续理论曲线仍为 1,014/1,259，原工作簿与取整方式未确认。 |
| [Takeno 等图 3 的泵浦功率](research/quantum-paper-lab/directions/control/TAKENO_JOINT_COMPARISON.md) | 在同一频率约定下，七档方块可由逐档损耗解释，65 和 100 mW 两档仍超差。 | 若只放开实际功率和模型内的不确定量，两档各需至少增加约 4.021 和 2.316 mW。缺少实测标定。 |
| [Fujii 与 Nakajima 图 14 的经典基线](research/quantum-paper-lab/directions/control/FUJII_BACKGROUND_COMPARISON.md) | 正文完整求和仍为 0/640。去掉 PC 的零延迟项后为 604/640，调整背景扣除次数最多达到 607/640。 | 仍有至少 33 个方标不能同时符合两个坐标的要求。 |
| [Duan 与 Kimble 图 2b 的条件保真度](research/quantum-paper-lab/directions/control/CPF_CONDITIONAL_COMPARISON.md) | 三种衰减与两种指标共六种组合，均无法用同一输入分布解释五个点。 | 原文的波形重叠算法仍待确认。 |
| [Cirac 等图 3 的三类损耗](research/quantum-paper-lab/directions/control/CIRAC_BRANCHES_COMPARISON.md) | 即使每点可独立改变返回率，最大保真度误差也至少为 0.02845，约为半线宽的 14.14 倍。 | 结论限于当前演化和无相干的分支返回模型。 |
| [Braunstein 与 Kimble 图 2 的纵轴标尺](research/quantum-paper-lab/directions/control/BK_SCALE_COMPARISON.md) | 量子输出谷底需至少达到第 880 行，模型至多到 850.93 行，仍差 29.07 像素。 | 仅排除共用纵轴标尺和零点的解释，投影及作图设置仍待确认。 |

### 原图读数和配置差异

[中性原子纠错的完整曲线对照](research/quantum-paper-lab/directions/qec/results/ed8a-correlated-20261216/comparison.png)覆盖三个码距比各 20 轮。下列七项沿用原有判定，论文数按篇去重。

| 原文与复跑 | 本次比较 | 剩余差距 |
|---|---|---|
| [Bluvstein 等扩展数据图 8a 的三条曲线](research/quantum-paper-lab/directions/qec/ED8A_CORRELATED_COMPARISON.md) | 1,600 万次配对中普通匹配通过 2/6 个端点，关联匹配通过 0/6。7/9 的原图降幅为 19.38%，正文概括为约 17%。 | 首轮多等待一次仅通过 1/6 个端点，作者匹配图与时序仍未知。 |
| [AtomMovr 图 5c 的搬移距离与规模](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_TRANSPORT_COMPARISON.md) | 251 次相邻规模恢复中，最小瓶颈距离上升 179 次、不变 72 次。六个规模均有距离相同而成败相反的初态。 | 直达分配不含路径阻挡，无法单靠这一距离解释作者和本地的成功率差异。 |
| [Kimble 等表 II 的有效损失](research/quantum-paper-lab/directions/control/QND_LOSS_COMPARISON.md) | 表 II 要求有效损失为 0.009901 至 0.010078，三种解释中只有 0.01 满足全部八项。图 13、14 的 808 点均吻合。 | 图 14 的标称振幅无法单独区分 0.0096 与 0.01。图 4 的偏差仍未解决。 |
| [AlphaQubit 扩展数据图 2a 的三态先验](research/quantum-paper-lab/directions/qec/ALPHA_SIMPLEX_COMPARISON.md) | 同时满足全部读数要求泄漏先验为 0.09832% 至 0.10175%。图注 0.5% 只通过 833/1,035 项。 | 图形约束无法确认作图参数，公开样本的等效先验 0.1348% 也不在区间内。 |
| [van Loock 等图 5、6 的带宽阈值](research/quantum-paper-lab/directions/control/BROADBAND_THRESHOLD_COMPARISON.md) | 连续模型的共同阈值即使取最优，最大误差仍为 0.11287，大于 0.05。步长 0.1、阈值 0.51 时十项全部吻合。 | 作者未说明带宽搜索步长，不能用离散诊断代替连续模型。 |
| [Wang 等图 3 的装载概率](research/quantum-paper-lab/directions/rearrangement/TETRIS_LOADING_COMPARISON.md) | 50% 装载下，28 点预期不足率为 1.366704%，比正文高 1.186704 个百分点。 | 使期望落入正文窗口要超过 51.606% 的装载率，超出当前计数支持的范围。作者分母和重抽规则未知。 |
| [Winklmann 等图 11 的阈值波动](research/quantum-paper-lab/directions/imaging-readout/DETECTION_MIXTURE_COMPARISON.md) | 72 组中，固定校准阈值通过 2 组，事后挑选单个阈值可解释 16 组，允许随机阈值也只能解释 29 组。 | 其余 43 组的期望误差无法由同一组内与类别及位置无关的阈值波动解释。 |

### 哪些条件还不能解释原图差异

| 原文和复跑说明 | 本次结果 | 剩余限制 |
|---|---|---|
| [Takeno 图 3 的相位混合](research/quantum-paper-lab/directions/control/TAKENO_PHASE_COMPARISON.md) | 角频率约定下，65 和 100 mW 两档仍超差。印刷约定下有 5 档超差。 | 相位混合不能解释九档方块，实测增益和损耗仍不全。 |
| [Duan–Kimble 图 2b 的原子输入分布](research/quantum-paper-lab/directions/control/CPF_ENSEMBLE_COMPARISON.md) | 正文衰减下，等权输入在投影和时间偏迹下分别通过 1/5 和 2/5 点。三个衰减约定均无共同分布能补齐五点。 | 原作者的保真度定义仍待确定。 |
| [Lahiri 等表 I 的逻辑基](research/quantum-paper-lab/directions/qec/LAHIRI_LOGICAL_COMPARISON.md) | 16 种预设规范相对原文 010101000000 相差 2 至 9 位。 | 未取得作者的有序逻辑算符，无法据此判定原文标签有误。 |
| [Fujii 图 14 的谱半径顺序](research/quantum-paper-lab/directions/control/FUJII_ORDER_COMPARISON.md) | 原顺序下两轴同时通过 0/640 点，任意重排后最多 62/640。 | 仅靠重排不能解释差异，求和窗口和逐点权重仍待确认。 |
| [Zhang 图 19 的统一校准偏差](research/quantum-paper-lab/directions/control/ZHANG_CALIBRATION_COMPARISON.md) | 在 Victor 参考面，即使允许探测效率变化，60 mW 的两个标记仍要求互不相容的参数。 | 逐点调整输入能得到的解不能由共同校准偏差解释。 |
| [Duan、Wang 与 Kimble 图 3D 的相关运动](research/quantum-paper-lab/directions/control/NEUTRAL_BINARY_COMPARISON.md) | 两个原子取等概率时，原文损失为 0.075154，正文衰减得到 0.141452，半衰减得到 0.075682。 | 两种衰减下都无法用这一类相关相位解释原图，实际运动分布未知。 |

### 从量子态与光路直接计算

| 原文和复跑说明 | 对照结果 | 仍有差异或限制 |
|---|---|---|
| [宽带传态图 4 的耦合腔](research/quantum-paper-lab/directions/control/BROADBAND_CAVITY_COMPARISON.md) | 图 5 和图 7 的量子曲线 576 点及经典线 50 点全部在半线宽内。按正文频率计算保真度为 0.815239，原文为 0.815。 | 用正文的 MHz 数值换算得到 0.501266，与采用的 0.56 仍相差 −0.058734。 |
| [猫码图 7 的逐门仿真](research/quantum-paper-lab/directions/qec/CAT_NETWORK_COMPARISON.md) | 五比特猫码的 1024 种错误均得到预期的综合征、相位与 Bell 标签。临界保真度为 0.809643912，表 I 为 0.80964。 | 图 8 的曲线与注 [36] 中的两层阈值差异仍未解决。 |
| [BDSW 图 12 的三方共享](research/quantum-paper-lab/directions/qec/BDSW_SHARING_COMPARISON.md) | 两份边缘的单态保真度均为 5/8。按标签保留的比例为 1/2，保真度为 1，与正文一致。 | 保留操作需要位置标签。式（48）的单向零产率依赖不可克隆定理，有限次模拟不能证明渐近上界。 |

### 输入条件与测量误差的影响

| 原文和复跑说明 | 对照结果 | 仍有差异或限制 |
|---|---|---|
| [Sivak 图 5c 的两组灵敏度场](research/quantum-paper-lab/directions/qec/SIVAK_FIELDS_COMPARISON.md) | 图 5c 的速度变化为 −2.73%，原图为 −3.99%。两组相差 9.08 个百分点，计数标准误为 9.55 个百分点。 | 共享理想参照只占两组差值方差的 0.13%。仍不能确定变化方向，未增加训练或解码次数。 |
| [Zhang 图 10 读图误差对图 19 的影响](research/quantum-paper-lab/directions/control/ZHANG_INTERVALS_COMPARISON.md) | 图 10 每支输入允许 ±0.05330 dB 后，图 19 四组基线的 48 个非零点中有 25 个与原图线宽相交。另有共同参数可同时容纳 12 个非零点。 | 逐点输入偏移只用于诊断。原四组固定参数均未同时复现方块与三角。 |
| [一维原子重排表 3 的装载分布](research/quantum-paper-lab/directions/rearrangement/PPO_LOADING_COMPARISON.md) | 300 位点时，原表 A* 为 2452±405 步。失败计零时，独立装载为 2436.94±404.27 步，固定 60% 装载为 2423.49±283.56 步。 | 固定装载是本地诊断。原 A* 的具体实现和初态未知，PPO 训练尚未达标。 |

### 从论文图形和归档样本复核仿真

| 原文和复跑说明 | 对照结果 | 仍有差异或限制 |
|---|---|---|
| [AlphaQubit 扩展数据图 2a 的三态读出](research/quantum-paper-lab/directions/qec/ALPHA_READOUT_COMPARISON.md) | 三态读出密度的 183 个折点全部吻合，图注先验下的后验有 833/1035 项吻合。 | 泄漏先验改为 0.1% 时后验吻合，仅作诊断。图注为 0.5%，未确认作图配置。距离 3 的归档读数对应约 0.1348% 的等效先验。 |
| [BDSW 图 19 的非对称噪声恢复](research/quantum-paper-lab/directions/qec/BDSW_COHERENT_COMPARISON.md) | 单错空间的 1024 项交叉通道残差均为 0，90 种单位置噪声与参照的最大通道误差为 6.67×10⁻¹⁶ 以内。 | 单错空间的恒等恢复不能推广到任意双位置错误。 |
| [RLIonS 图 4–6 的置信区间](research/quantum-paper-lab/directions/compilation/RLIONS_BANDS_COMPARISON.md) | 84 个均值与 167 个可读端点中的 164 个在容差内。 | 前次图 4 有 3 个端点超差。图 6 的缺失下界已从[原始绘图文件](research/quantum-paper-lab/directions/compilation/RLIONS_SOURCE_COMPARISON.md)找回。 |
| [Zen 图 24 的级联 Steane 电路](research/quantum-paper-lab/directions/qec/ZEN_CONCATENATION_COMPARISON.md) | 得到原文的 49 个数据位、1 个逻辑位和码距 9，49 个状态稳定子全部符合。 | 四故障内的零态恢复用到了额外三位报警块校验，假定末端测量理想。 |

### 从原始电路、训练日志和解码计数复核论文

[公开实现的查找方法](research/quantum-paper-lab/docs/RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用) · [七篇论文的发现与修正](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#怎样从公开程序复核原图和统计量)

| 论文与报告 | 原文对照 | 范围与限制 |
| --- | --- | --- |
| [Zen 图 10 的八种布局](research/quantum-paper-lab/directions/qec/ZEN_LAYOUTS_COMPARISON.md) | 8 种布局的双比特门数与报警位数全部吻合。22 份电路共注入 6,723 个单故障，按 CSS 判据漏报的有害故障为 0。 | 只验证给定电路，未复跑全部布局搜索。 |
| [Peters 图 7 的学习曲线](research/quantum-paper-lab/directions/control/PETERS_TRAINING_COMPARISON.md) | 106 点全部达标。按最后一箱计算，达到最终奖励九成需要 2,650 回合，比正文多 400 回合。 | 取末十箱平均得到正文的 2,250 回合，作者未明示窗口。 |
| [BDSW 图 18 的五对纠错](research/quantum-paper-lab/directions/qec/BDSW_RECOVERY_COMPARISON.md) | 图 18 纠正全部 16 种无错和单错输入，代入式 (77)–(78) 只纠正 14 种。 | 码字换列不影响纠错能力，原文的标签差异仍在。 |
| [Hu 等表 1 的解码错误率](research/quantum-paper-lab/directions/qec/GRAPHQEC_STATISTICS_COMPARISON.md) | 按原计数复算，19 项中心值均吻合。独立仿真在 p=0.005 得到 0.007097，原表为 0.00665。 | 已取得 GitHub v2 精度表，旧版 BB72 基线首批 8 万次超差，合并至 40 万次后按整次统计相容。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_TABLE_ERRORS_COMPARISON.md)中，表 1 的 19 个发布标准误均与独立逻辑位公式相符。BB144 网络印数为 1.30×10⁻⁶，按整次解码的下界为 2.69×10⁻⁶。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_TABLE_JOINT_COMPARISON.md)中，19 项均与首发计数相容，12 组比较中网络都领先。BB144 基线相对网络的错误率倍数由首发 18.1911 到实算 19.5958，差 +1.4047。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_POOLED_FIT_COMPARISON.md)中，正文阈值为 0.005299，首发计数重算 0.005298725，差 −0.000000275。本地合并后为 0.005274648，差 −0.000024352，仍超差。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_JOINT_FIT_COMPARISON.md)中，图 S1 原文阈值 0.005299，合并追加计数后为 0.005274648，差 −0.000024352。首批与合并批对首发计数的双侧抽样尾概率为 0.4953、0.4303。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_RANKING_COMPARISON.md)中，表 1 的 d=7 印数 0.0192 并列，首发 BP 多错 2 次，本地少错 203 次，每轮差 −0.00045873。两批分别校正五个码距后均仅 d=3、9、11 对任意配对稳健。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB_FAILURES_COMPARISON.md)中，BB144 网络原印数 0.0000955，本地 0.0000949776，差 −0.0000005224。基线相对网络的 S11 倍率从首发 18.1911 到本地 19.5958，主要来自错块率的 14.9021 倍。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB_THRESHOLDS_COMPARISON.md)中，BP-OSD 和网络阈值原文为 0.007582、0.007619，首发筛选差 +0.000293737、−0.000289693。原规则 72 个窗口和补回正计数后 77 个窗口均无共同命中。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB_WEIGHTS_COMPARISON.md)中，BP-OSD 与网络正文阈值为 0.007582、0.007619。等权差 +0.000293737、−0.000289693，独立位逆方差加权差 +0.000120420、+0.000207126。四种权重均未命中。 [后续对照](research/quantum-paper-lab/directions/qec/GRAPHQEC_BB_SUBSETS_COMPARISON.md)中，BP-OSD 和网络阈值原文为 0.007582 和 0.007619，等权差 +0.000293737 和 −0.000289693。15,848 种共同选点各有 21 和 28 种单独符合，未能同时符合。 |
| [MEK 第 IV 节的分块蒸馏](research/quantum-paper-lab/directions/qec/MEK_BLOCKS_COMPARISON.md) | 成本比为 9.39342，原文为 9.4。相关性不等式在整个 [0, 1/2] 上成立。 | 有限批次分析不改变表 I 三行超差。 |
| [Lahiri 表 I 的物理位编号](research/quantum-paper-lab/directions/qec/LAHIRI_ROWSPACE_COMPARISON.md) | 已证明 144 个置换覆盖所有保持两类行空间的重编号，最近的读数仍差 3 位。 | 固定逻辑基下无法命中，作者所用有序逻辑基未知。 |
| [Yan 附录 D.4 的增量推理](research/quantum-paper-lab/directions/qec/YAN_INCREMENTAL_COMPARISON.md) | 资源总量一致。267 周期在 350 MHz 下耗时 0.762857 μs，比表 16 低 0.007143 μs。 | 没有共同频率能解释全部时间。尚缺作者 HLS 实现。 |

### 七篇论文的新结果与差距

[怎样找到补图、目标阵列与作者的状态标签](research/quantum-paper-lab/docs/RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用) · [仿真中的发现与修正](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#如何区分原图差异与仿真假设)

| 论文与报告 | 原文对照 | 尚未解决 |
| --- | --- | --- |
| [Lougovski 图 12 的完全可分混态](research/quantum-paper-lab/directions/control/W_TANGENT_COMPARISON.md) | 在输出端损耗模型中，R=0.2 的范围完全落入原图容差，R=0.6 至 0.9 的四点在范围外。 | 后续已完成另四点判断，损耗位置仍待确认。 |
| [Zen 表 I 的 Shor 码](research/quantum-paper-lab/directions/qec/ZEN_SHOR_COMPARISON.md) | 8 份带标签电路均支持第 IV 节的逻辑轴，门数和报警辅助位数均与表 I 相同。 | 其余 10 份没有状态标签，论文两处轴定义仍冲突。 |
| [Colmenarez 图 5a 与补图 S4](research/quantum-paper-lab/directions/qec/COLMENAREZ_MIRROR_COMPARISON.md) | 正式补图与预印本标记中心最大相对差 0.0317%。添加额外 Z 翻转后，X 基旋转 UEA 由首批 64/64 通过降至 1/64。 | 两基不能用同一比例追加共轭轴翻转，作者作图电路未确认。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_S4_REPEAT_COMPARISON.md)中，码距 7 两处新批进入原容差。合并不重叠计数后 S4 通过 361/362，旋转 ME 码距 11 仍超差。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_EXACT_COMPARISON.md)中，旋转 ME 码距 11 累计 177/6,000 万，每百万次比图高 1.55，仍超差。旋转 UEA 码距 7 双批的同率检验取决于原图分母。 [后续对照](research/quantum-paper-lab/directions/qec/COLMENAREZ_RESIDUES_COMPARISON.md)中，按 4000 万次和相对读图误差 10⁻⁴，362 个加态区间中 105 个只允许 4 的倍数，257 个也允许其他余数。 |
| [AtomMovr 图 5c 的双物种供需](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_REGIONS_COMPARISON.md) | 基线从失败变成功共 251 次，均伴随空位和最低外补数量增加。144 位点的成功率为 9.5%，作者为 6.3%。 | 作者逐次初态未取得，不能从分组推断失败原因。 |
| [Zhang 图 19 的共同参数](research/quantum-paper-lab/directions/control/ZHANG_COUPLED_COMPARISON.md) | 在原光学参数与读图容差下，60 mW 的方块和三角要求的有效效率相差至少 0.005310。 | 图 10 的输入误差和非单位增益未纳入。 |
| [Lahiri 表 I 的逻辑位串](research/quantum-paper-lab/directions/qec/LAHIRI_INCIDENCE_COMPARISON.md) | 144 个物理置换给出 36 个不同读数，最近的仍差 3 位。 | 作者有序逻辑基未取得，结论不涵盖只保持行空间的变换。 |
| [Yan 表 1 的目标阵列几何](research/quantum-paper-lab/directions/rearrangement/MMH_CENTER_COMPARISON.md) | 原布局全部 60 例与归档相同。半格平移及等宽展开都未能同时吻合论文的距离和步数。 | 作者目标坐标和初态分布不明，结果只覆盖 MMH 第一阶段。 |

### 作者电路与原图的逐项对照

[Zen 图 9b 对照图](research/quantum-paper-lab/directions/qec/results/zen-grid-20261215/comparison.png)标出了原门序超差的 7 个点。按作者文件复算的两条曲线通过了原来的逐点、斜率和倍率要求，图注与文件之间的对应关系仍待确认。[怎样找到这批材料](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#从完整目录和绘图指令找漏项)

| 论文与报告 | 对照结果 | 仍待确认 |
| --- | --- | --- |
| [Zen 等图 9b 的二维网格电路](research/quantum-paper-lab/directions/qec/ZEN_GRID_COMPARISON.md) | 作者文件 9_0 和 9_5 各通过 20/20 点，低噪声改善 5.286 倍，原文约 5 倍。只交换图 8e 两道门就得到相同曲线。 | 图 8e 印刷门序仍为 13/20 点，改善 4.302 倍。尚不能确定作者作图所用文件。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_ORDERS_COMPARISON.md)中，144 类门序中有 48 类满足图 9b 判据，分属 5 条曲线。图 8e 印刷版仍为 13/20。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_RECOVERY_SPACE_COMPARISON.md)中，65,536 张共同表中，只有原最低重量表达到 33/40 个图点。两条曲线的低噪声改善为 4.3023 倍，比图注约 5 倍低 0.6977 倍。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_JOINT_RECOVERY_COMPARISON.md)中，图 9a 的必要条件留下 60 张表。图 9b 联合搜索找到 384 个符合组合，涉及 48 类门序和 16 张表。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_CURVE_CLASSES_COMPARISON.md)中，384 个兼容组合给出 73 组不同的曲线对。印刷组合不属于其中任何一组，flag 仍为 13/20，基线 20/20。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_COEFFICIENTS_COMPARISON.md)中，原图系数 2.98 和 15.1，严格低噪声范围 2.488889 至 2.844444 和 12.586667 至 13.724444。73 类中 0 类能用同一组 20 点权重解释两个印数。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_SHARED_FIT_COMPARISON.md)中，原图系数 8.22 和 2.98，三个固定电路均不能共同解释。384 组候选中有 148 组可行。门序类 4 配 0xbb5e 恢复表时，两项差值均为 0。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_ALL_P_COMPARISON.md)中，原图为 15.1，印刷基线低噪极限 13.155556，差 −1.944444。印刷基线和 73 类候选在连续噪声区间内均低于舍入下沿 15.05。 [后续对照](research/quantum-paper-lab/directions/qec/ZEN_LAYOUT_HULLS_COMPARISON.md)中，九比特全连接在接受指数 3.42 的舍入窗内，原尺度错误系数最大 3.915788，比图例 3.97 低 0.054212。五条线路中，原尺度 3 条、对数尺度 4 条可同时解释两个系数。 |
| [猫码图 8 的虚线端点](research/quantum-paper-lab/directions/qec/CAT_CAPS_COMPARISON.md) | 连续公式通过 1,014 点。贝塞尔曲线的 11 个超差点中，方端帽假设能解释 10 个，仍有 1 点超出半线宽 0.009985。 | 端帽与取整规则未知，图 8 与两层猫码阈值仍有差异。 |
| [Duan、Wang 与 Kimble 图 3D](research/quantum-paper-lab/directions/control/NEUTRAL_MOTION_GRID_COMPARISON.md) | 两类相位网格的时变损失均值均为 0/4 点达标。N=5 时等间隔相位、半衰减得到 0.052584，原图 0.052969，差 −0.000385。 | 半衰减只在静态对照中通过 4/4 点，原文实际相位分布未知。 |

### 解码、反馈和原图偏差的对照

本批推进了 7 篇已运行论文。下表将原文条件和追加的诊断实验分开，整篇达标数未变。[逐篇排查方法](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#怎样查出算法读图和初值的差异)

| 论文与报告 | 与原文对照 | 尚未解决的问题 |
| --- | --- | --- |
| [Varma 与 Sundari 表 1 的 Union-Find 解码](research/quantum-paper-lab/directions/qec/CMDA_PEELING_COMPARISON.md) | 异质噪声倍率的均值改成 1 后，在线匹配错误率为 1.125%，论文为 1.12%，差 +0.005 个百分点。冗余边界下剥离法 0/6 组相容。 | 尚未确认作者的解码分支、边界处理和热区规则，CMDA 训练仍缺。 |
| [Nie 等图 3a 的 GHZ4 测量反馈](research/quantum-paper-lab/directions/control/GHZ_FEEDBACK_COMPARISON.md) | 本地反馈保真度 56.11%，超过开环上限 6.11 个百分点，低于原文 99.79% 共 43.68 个百分点。 | 仅为本地反馈对照，论文 PPO 训练仍未达标。 |
| [MEK 表 I 和图 7 的相邻轮次](research/quantum-paper-lab/directions/qec/MEK_ROUNDS_COMPARISON.md) | 固定初始错误率 0.01 时有 7/10 行吻合。AAAA 成本 696.6651，表中 696.6，差 +0.0651。 | 放开首轮输入约束的构造能解释相邻递推，仍解释不了固定输入下的三行差异。 |
| [Kimble 等图 4 的固定角噪声谱](research/quantum-paper-lab/directions/control/QND_SPECTRUM_COMPARISON.md) | 原式通过 14/101 点。角度跟踪的一个探索值通过 99 点，另两点要求的比例区间互不相交。 | 固定比例跟踪无法解释虚线，作者作图条件待查。 |
| [Colmenarez 等图 5 与补图 S4](research/quantum-paper-lab/directions/qec/COLMENAREZ_BASIS_COMPARISON.md) | Z 基有 64/370 点超差，X 基有 2/362 点超差。旋转布局加桥接噪声后 Z 基 67/67 点相容。 | 额外噪声是本地诊断，X 基未做相同改动。 |
| [Lougovski 图 12 的混态下界](research/quantum-paper-lab/directions/control/W_ENVELOPE_COMPARISON.md) | 九个点中三点的下界提高。R=0.9 时下界为 0.03970，比原图中心高 0.00716。 | 输出损耗假设下的九个最小值都未确定到原图容差。 |
| [Deutsch 等图 2 的十轮留存率](research/quantum-paper-lab/directions/qec/DEJMPS_UNITS_COMPARISON.md) | 初始保真度趋近 0.5 时，同单位倍率为 0.652571。直接用图 2 纵坐标除以另一协议的留存率会多出 1024 倍。 | 正文“约千倍”的比较条件仍不清楚，不能据此推测作者混用了单位。 |

### 已运行、仍待达标的四篇论文

[在线解码与三组图表的复现经验](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#绝对结果与相对改善分别比较)记录了如何追查原算法、判别模型差异和检查同一条件下的多项指标。

| 论文与报告 | 与原文对照 | 仍缺的条件 |
| --- | --- | --- |
| [Varma 与 Sundari 表 1、2 的在线解码](research/quantum-paper-lab/directions/qec/CMDA_ONLINE_COMPARISON.md) | 在线匹配在六种条件中有四种数值相容。严重突变错误率为 4.1377%，论文 3.27%，差 +0.8677 个百分点。 | 未确认逐门噪声和热点规则，尚未完成 CMDA 训练。 |
| [磁光阱图 4b 的阶跃补偿](research/quantum-paper-lab/directions/control/MOT_RESPONSE_COMPARISON.md) | 第 16 步补偿 82.90%，原图 93.98%，相差 −11.08 个百分点。 | 统一平移一步不能解释两组第 24 步的偏差。 |
| [Winklmann 等图 11 的误报与漏报](research/quantum-paper-lab/directions/imaging-readout/DETECTION_JOINT_COMPARISON.md) | 20 ms 的 GN 81² 漏报率为 1.3218%，原图 1.3000%，差 +0.0218 个百分点。高斯模型只在 6/64 组中有可行阈值。 | 原阈值规则仍缺失，高斯近似无法解释全部曝光。 |
| [图 16 复合脉冲的三项指标](research/quantum-paper-lab/directions/control/ROBUST_JOINT_COMPARISON.md) | 原图上下两部分在 133 个频点均相容，按训练损失选择的波形同时符合三项指标的有 26 点。 | 仍缺作者的最终脉冲参数、完整搜索预算和三能级续训。 |

### 双物种重排、储备池基线与四篇图表对照

这六篇沿用原有整篇判定。[复现经验](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#从原始初态和误差棒定位差异)记录了如何找到原始实现、辨认误差来源和验证新解释。

| 论文与报告 | 与原文对照 | 仍缺的条件 |
| --- | --- | --- |
| [AtomMovr 图 5c 的规模效应](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_PAIRS_COMPARISON.md) | 144 位点的基线成功率为 9.5%，原图 6.3%，差 +3.2 个百分点。905 次失败中 886 次两类错误并存。 | 作者没有提供逐次初态，无法配对两批样本。 |
| [Fujii 与 Nakajima 图 14 的经典基线](research/quantum-paper-lab/directions/control/FUJII_ESN_COMPARISON.md) | 正文条件下 STM 通过 606/640，PC 通过 1/640，两轴同时通过 0 点。去掉 PC 零延迟项后同时通过 604 点。 | 图 14 的逐点谱半径、权重和实际求和范围未确认。 |
| [Duan 与 Kimble 图 2 的光子门](research/quantum-paper-lab/directions/control/CPF_SURVIVAL_COMPARISON.md) | 主条件下 T=240 的最大投影保真度为 0.996921，原图为 0.998696，差 −0.001775。三种衰减约定均没有一组权重通过图 2b 五点。 | 作者的保真度和衰减约定仍待确认。 |
| [Braunstein 与 Kimble 图 2 的相空间轮廓](research/quantum-paper-lab/directions/control/BK_PROJECTION_COMPARISON.md) | 连续投影下输入轮廓的最大偏差为 9.76 像素，归一化输出为 68.99 像素，超过 12 像素容差。 | 原始离散输入轮廓有两处超差，纵幅差异仍待解释。 |
| [Colmenarez 等图 5 加态的采样次数](research/quantum-paper-lab/directions/qec/COLMENAREZ_COUNTS_COMPARISON.md) | 原仿真仍通过 360/362 点。假设坐标相对误差至多万分之一，362 点同时兼容千万次一倍标准误和四千万次两倍标准误。 | 作者采样次数与区间倍数无法分别确认。 |
| [Lahiri 与 Marquardt 表 I 的逻辑字](research/quantum-paper-lab/directions/qec/LAHIRI_AUTOMORPHISMS_COMPARISON.md) | 表 I 为 010101000000，固定基为 010010000011，相差 5 位。144 个合法映射中最少仍差 3 位。 | 未取得完整的有序逻辑算符，未排除其他基或更一般的置换。 |

### 单原子冷却、五对纠错与全尺寸原子分配

[七篇论文的新增对照与排查方法](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#从局部偏差追到整张图)中，Peters 新版图 4c 的两条大网络曲线补齐。FAST 的间距与分配属于同一篇论文。

| 论文与报告 | 与原文对照 | 仍缺的条件 |
| --- | --- | --- |
| [Peters 等新版图 4c](research/quantum-paper-lab/directions/control/PETERS_KERNELS_COMPARISON.md) | 新版图 4c 的 12 条摩擦曲线全部达标，764 个点和 48 项汇总值的最大绝对差均为 0。 | 仅覆盖指定种子和冻结权重。仿射策略从头训练仍有 3 个时点超差。 |
| [Bennett 等五对纠错协议](research/quantum-paper-lab/directions/qec/BDSW_RANDOM_COMPARISON.md) | 20,000 次搜索得到 9 个可行电路。最佳电路含 6 个 BXOR，表 1 恢复 16/16。论文报 11 步，按复合门计为 9 步，拆开为 11 步。 | 原文的计数方式和随机搜索过程未确认。 |
| [FAST 图 3 的目标间距](research/quantum-paper-lab/directions/rearrangement/FAST_SPACING_COMPARISON.md) | 按原图 0.5112 和半末位容差，期望下界排除了间距从 1 到约 1.10277 的范围。 | 仅限假设下的期望，不能排除个别初态。 |
| [FAST 图 3 的全尺寸分配](research/quantum-paper-lab/directions/rearrangement/FAST_MATCHING_COMPARISON.md) | 80% 时平均与最大搬运距离的均值为 0.47838 和 1.75589，图例为 0.5112 和 1.8242。三档均未同时吻合。 | 装载率、目标间距和总平方距离代价是假设。尚未复现 GNN 训练。 |
| [Zhang 等图 19 的传态保真度](research/quantum-paper-lab/directions/control/ZHANG_JOINT_COMPARISON.md) | 四组单参数约束都无共同解。Victor 下方块允许的可见度上限 0.981218，三角下限 0.983994。 | 固定输入坐标和归一化增益，未排除多参数变化。 |
| [Zen 等图 9b 的门噪声](research/quantum-paper-lab/directions/qec/ZEN_CHANNELS_COMPARISON.md) | 原模型的 flag 电路通过 13/20，稳定子测量通过 20/20，低噪声倍率 4.3023，原图约 5。 | 没有一组同时满足点、斜率和倍率要求。 |
| [Lougovski 等图 12 的可分态](research/quantum-paper-lab/directions/control/W_DUAL_COMPARISON.md) | 9 点的可行上界全部收紧，R=0.1 时降低 0.002218。 | 九个最小值的上下界仍未全部落入各自的 ±0.02 容差带。 |
| [Meier 等表 I 的蒸馏成本](research/quantum-paper-lab/directions/qec/MEK_TRUNCATION_COMPARISON.md) | 270 种方案至多通过 7/10 行。AAAA 成本离 696.6 最近仍差 0.0516，容差 0.05。 | 两种截断方式均未解释整张表。 |

### 成像阈值、压缩光谱和三项量子态仿真

[Winklmann 等图 6、7、10、11 的全量复算](research/quantum-paper-lab/directions/imaging-readout/DETECTION_REPLAY_COMPARISON.md)已补齐半径 2 的区域积分、三档 Wiener 配置和 81×81 窗口。1,200 张测试图上，光电子率从 2716.13 提高到 2886.71 e⁻/s，论文约为 2881。图 10 方差从 0/24 提高到 7/24 点吻合。表 I 六个固定参数中，15 比 10 少错 38 次，配对标准误约 97 次，差距不足以判断优劣。[八组原图对照](research/quantum-paper-lab/directions/imaging-readout/results/detection-replay-20261215/comparison.png)

[从作者工程、作图坐标和原文条件定位差距](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#先判断一项改动最多能解释多少偏差)

| 论文与报告 | 与原文对照 | 仍缺的条件 |
| --- | --- | --- |
| [Winklmann 等图 10 和图 11](research/quantum-paper-lab/directions/imaging-readout/DETECTION_THRESHOLD_COMPARISON.md) | 图 11 的 72 组误报与漏报仅 16 组存在共同可行阈值。图 10 的 12 张留存测试图上，窗口扩大后光电子率从 2731 变为 2898，原文约 2881。 | 每档一张的窗口试算已扩到全量。穷举阈值只用于判断可行性。 |
| [Takeno 等图 3 的增益](research/quantum-paper-lab/directions/control/TAKENO_GAIN_COMPARISON.md) | 角频率下，65 和 130 mW 两档反推的阈值范围至少相隔 12.4455 mW。100 mW 实测增益 18.7 落在允许范围内。 | 没有共同阈值，反推区间不能替代各档实际增益。 |
| [DiVincenzo 等猫码图 8](research/quantum-paper-lab/directions/qec/CAT_FLATTEN_COMPARISON.md) | 423 个实线点全部吻合。取整折线有 17 个虚线点超差，按实测统一节距断线后仅 478/836 个虚线点吻合。 | 仅改变这组折线的断线方式无法全过。作者作图规则仍未知。 |
| [Lougovski 等图 12 的混态](research/quantum-paper-lab/directions/control/W_DIRECTION_COMPARISON.md) | 九点都有可行上界。前三点下界提高了 0.007821、0.005973 和 0.001621。 | 输出端损耗假设下，九个最小值的范围仍无法确定是否符合原图容差。 |
| [Cirac 等图 3 的接收态](research/quantum-paper-lab/directions/control/CIRAC_CHANNEL_COMPARISON.md) | 等权输入和 Haar 平均各通过 1/150 点。相同输入分布下最大绝对误差至少约 0.04413，原容差 0.00201。 | 假设全部丢失分支进入接收原子编码基态，自发辐射去向仍不明确。 |

### 纠缠提纯、魔态蒸馏、阵列调度和干涉仪的进一步对照

[怎样从绘图边界和指标定义追查差异](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#从端点分母和同一初态找差异)

| 论文与报告 | 本轮结果 | 限制 |
| --- | --- | --- |
| [Deutsch 等的存留率和净产率](research/quantum-paper-lab/directions/qec/DEJMPS_BREEDING_COMPARISON.md) | 图 2 十轮重算 11/11 点通过。固定标签置换后，补充终段下的 15 组最优净率和轮数与 Dᴹ 一致。 | 新增终段仅供比较。原文约千倍的初值和停止条件仍不明确。 |
| [Meier 等的图 7 和表 I](research/quantum-paper-lab/directions/qec/MEK_SWITCHES_COMPARISON.md) | 精确递推符合 15 个成本和 13 个切换点的定标区间。表 I 中 AA、AAA、AAAA 的误差与图 7 的细坐标不相容。 | 取决于定标误差假设。AAAA 的成本区间仍与表值相交，BAAA 的切换点在图外。 |
| [Li 等的矩形阵列调度](research/quantum-paper-lab/directions/rearrangement/PPM_COLUMNS_COMPARISON.md) | 两种调度都完成 4,928 例。1,024 位点下，平均步数由 38.528 降至 33.499，正文为 35。 | 改进的是本地调度。原文约简匹配和轨迹修正规则未完全恢复。 |
| [Kimble 等图 4 的固定压缩角](research/quantum-paper-lab/directions/control/QND_PHASE_COMPARISON.md) | 三种写法都只通过 14/101 点，最大相对偏差 27.477%。 | 改用臂腔相位可通过 26 点，最大偏差增至 45.329%。15 项比较均未覆盖整条虚线。 |

### 从作者记录复算搬运时间，核对另外十篇的差距

[怎样从旧笔记本和绘图文件找到线索](research/quantum-paper-lab/docs/RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用) · [逐项排查方法](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#从残差定位缺失的输入或规则)

| 论文与对照报告 | 结果 | 仍缺什么 |
| --- | --- | --- |
| [AtomFlow 图 8 的搬运队列](research/quantum-paper-lab/directions/rearrangement/ATOMFLOW_TIMELINE_COMPARISON.md) | 图 8 的 88 个执行边界与 22 个输入时刻均在 1 像素内。慢速无等待，快速等待 21 次。 | 给定单次历史轨迹，未独立生成表 I 的十次平均或图 9 的资源曲线。 |
| [QRM 图 6 的两帧流水线](research/quantum-paper-lab/directions/rearrangement/QRM_PIPELINE_COMPARISON.md) | 25 个可见位全部吻合，其中 19 位新计算。图注的原最低位解释仍有两处冲突。 | 限于两级功能示意，图 7 延迟和图 8 资源未对齐。 |
| [Bennett 等图 1 的自适应采样](research/quantum-paper-lab/directions/qec/BBPSSW_ADAPTIVE_COMPARISON.md) | 半线宽内 113/114，严格舍入 83/114。 | D₀ 底边仍超差，未取得作者绘图程序。 |
| [猫码图 8 的绘图插值](research/quantum-paper-lab/directions/qec/CAT_BEZIER_COMPARISON.md) | 绘图假设有 1,248/1,259 点吻合，其中实线 423 点全过。 | 虚线仍有 11 点超差，原连续模型维持 1,014/1,259。 |
| [Lougovski 等图 12 的混态下界](research/quantum-paper-lab/directions/control/W_ORTHOGONAL_COMPARISON.md) | 图 12 九点下界都提高。R=0.9 时下界比原图中心高 0.003686。 | 仍不能排除原图 ±0.02 容差带，未求得精确最小值。 |
| [Meier 等表 I 的误差首项](research/quantum-paper-lab/directions/qec/MEK_LEADING_COMPARISON.md) | 精确模型图 5、6 共 1,638 点通过。首项解释表 I 误差列 10/10、整行 9/10。 | AAAA 成本仍超差，首项不能解释原图，精确模型表 I 仍为 7/10。 |
| [Takeno 等图 3 的九对光谱标记](research/quantum-paper-lab/directions/control/TAKENO_SQUARES_COMPARISON.md) | 允许各档有独立损耗时，印刷频率式 4/9 档、角频率 7/9 档可同时解释双支。 | 65 和 100 mW 仅改损耗仍有差距，反演值不代表实测值。 |
| [Tetris 图 3 的共享初态](research/quantum-paper-lab/directions/rearrangement/TETRIS_PAIRED_COMPARISON.md) | 按试次为 1.364643%，按随机流去重为 1.414444%，正文为 0.18%。 | 未确定正文全部仿真的分母。 |
| [Boozer 等图 12 的衰减分支](research/quantum-paper-lab/directions/control/BOOZER_BRANCHING_COMPARISON.md) | 24 组参数各有 2/90 个顶点吻合，仅限零泵浦。 | 仅比较图 12a、12b，未解决多能级仿真。 |
| [Duan 与 Kimble 图 2 的输入权重](research/quantum-paper-lab/directions/control/CPF_INPUTS_COMPARISON.md) | 等权输入时投影与偏迹各通过 1/5。三种衰减约定下都没有能解释全部五点的共同权重。 | 结论限于逐支归一模型，原图保真度计算仍待确认。 |
| [一维重排表 3 的抽样波动](research/quantum-paper-lab/directions/rearrangement/PPO_SAMPLING_COMPARISON.md) | N=50 时表 3 的 A* 均值为 75。两种模型均值为 70.397 和 71.486，达到印刷下限的概率上界均小于 0.00301。 | 原 A* 规则不明，此检验不适用于学习策略。 |

### 逐项对照与未解差距

[如何从计算量和反例查出隐藏的假设](research/quantum-paper-lab/docs/RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用)

| 论文与报告 | 原文和本次对照 | 结论范围 |
| --- | --- | --- |
| [Lougovski 等图 12](research/quantum-paper-lab/directions/control/W_ASYMMETRIC_COMPARISON.md) | 三个 1+3 点的可达方差比原图高 0.00703 至 0.01421，均在 ±0.02 内。 | 假定损耗在输出端。混态精确最小值未知。 |
| [Yan 等表 2 的 TCN 计算量](research/quantum-paper-lab/directions/qec/YAN_RESOURCES_COMPARISON.md) | 按表 6 的轮数算，前三行吻合，码距 9 为 7,373 万次乘加，原表为 5,900 万次。 | 作者程序实际多一个时间层，按实际输入形状四行均超差。 |
| [Yan 等表 1 的原子搬运](research/quantum-paper-lab/directions/rearrangement/MMH_TIES_COMPARISON.md) | 保持平方距离和最优，60 例中 39 例能缩短最长边。中、大规模均值仍比原文长 6.03、7.77 μm。 | 沿用本地初态，原文 TDH 的费用定义未确定。 |
| [Bennett 等的单轮提纯](research/quantum-paper-lab/directions/qec/BBPSSW_NETQASM_COMPARISON.md) | 第三方 600 次记录中，六档成功后保真度均值与式 (7) 最大绝对差为 7.382×10⁻⁶。 | 单轮数据不能解释图 1 的端点。 |

### 从公开代码补到的四项对照

[怎样找到有用的实现](research/quantum-paper-lab/docs/RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用) · [具体查词、文件与排除理由](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md#怎样从公开实现找到能改变下一次仿真的材料)

| 论文与报告 | 这次算出了什么 | 还缺什么 |
| --- | --- | --- |
| [Peters 等的冷却反馈](research/quantum-paper-lab/directions/control/PETERS_UPDATE_COMPARISON.md) | 冻结策略的 25,000 回合与作者归档一致。新版图 4c 的 12 条摩擦曲线中，10 条的 655 个点全部吻合。 | 两条大网络曲线已在[后续分块计算](research/quantum-paper-lab/directions/control/PETERS_KERNELS_COMPARISON.md)中对齐。仿射策略重训仍有三个时刻超差。 |
| [Lin 等的光镊相位](research/quantum-paper-lab/directions/rearrangement/LIN_COMPLEX_COMPARISON.md) | 同一批输入只换损失函数，五组平均相位误差从 0.329 降至 0.172 rad，振幅相对误差从 0.098 升至 0.118。 | 这是小网格扩展。原文的训练设置和位置定标仍不完整。 |
| [Deutsch 等的单轮提纯](research/quantum-paper-lab/directions/qec/DEJMPS_NETQASM_COMPARISON.md) | 第三方 600 次试验中，六档成功后保真度与原式的最大绝对差为 4.48×10⁻⁶。 | 单轮数据无法确定正文比较多轮效率时的停止条件。 |
| [AlphaQubit 的终轮标签](research/quantum-paper-lab/directions/qec/ALPHA_TRAJECTORY_COMPARISON.md) | 在第三方简化电路上，36,864 条终轮标签与对应测量记录逐条吻合。 | 中间轮标签、原论文噪声模型和训练预算仍待核对。 |

### 新增仿真与差异排查

已有论文的后续结果按原图列出。补充诊断不改变整篇达标数。

| 论文与报告 | 对照结果 |
| --- | --- |
| [Hu 等的 BB72 解码基线](research/quantum-paper-lab/directions/qec/GRAPHQEC_MULTICHUNK_COMPARISON.md) | BP+OSD 新增五点均在三倍合并标准误内。14 点共 9 点在范围内、4 点超差、1 点未定。表 1 的 p=0.005 仍超差。 |
| [Fujii 与 Nakajima 图 10 的读出噪声](research/quantum-paper-lab/directions/control/FUJII_NOISE_COMPARISON.md) | 图 10 有 113 个可读点。按图注将 σ 当方差，最多配对 40 个。将 σ 当标准差并去掉 PC 零延迟项时可配对 106 个，仅供排查。 |
| [Lougovski 等图 11 的 1+3 混态](research/quantum-paper-lab/directions/control/W_SINGLETON_COMPARISON.md) | 图 11 的四个 1+3 混态最小值已确定。R=0.2 时原图约 0.08186，最小值 0.10349，差 +0.02162，超过 0.02。 |
| [Sivak 等图 5c 的解码次数](research/quantum-paper-lab/directions/qec/SIVAK_ALLOCATION_COMPARISON.md) | 式（8）的变化为 −2.64%，原图 −5.54%。当前解码测量的一阶标准误约 6.09 个百分点，固定总数重分配且每处预期至少 25 次失败时约 4.78 个百分点。 |
| [Birnbaum 等补充图 2 的双偏振频谱](research/quantum-paper-lab/directions/control/BIRNBAUM_SIGNS_COMPARISON.md) | 按式（3），红线透射 88/88、关联 0/101，黑线透射 3/166、关联 30/121。另三组频移符号都不能使四条曲线同时吻合。 |
| [快速原子组装图 3 的搬运下界](research/quantum-paper-lab/directions/rearrangement/FAST_IMPORTS_COMPARISON.md) | 80% 独立装载时平均距离的期望下界为 3.467 格，图 3 的 Hungarian 和 GNN 分别为 0.5112、0.5120。 |

### 储备池规模与原子检测方差

新增两篇的图表对照。储备池图 8 的短时记忆有 29 条曲线达标。原子检测仍列入已运行待达标。

| 论文与报告 | 对照结果 |
| --- | --- |
| [Winklmann 等图 6–10 的原子检测方差](research/quantum-paper-lab/directions/imaging-readout/DETECTION_VARIANCE_COMPARISON.md) | 图 6–10 有 192 个原图读数。两种 GN 权重分别比较，216 项中 47 项落在原图半线宽内。18 条曲线各自调整固定增益，也都无法同时覆盖 12 档曝光。 |
| [Fujii 与 Nakajima 图 8 的储备池规模效应](research/quantum-paper-lab/directions/control/FUJII_SIZE_COMPARISON.md) | 图 8 短时记忆 265/288 点、29/48 条曲线达标。奇偶校验的 260 个可读点全部偏高，其中 24 个仍在容差内，整线 0/48。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_PARITY_COMPARISON.md)中，正文通过 24/260 点、0/48 条线。去掉零延迟项后通过 228 点、23 条线，仍有 32 点无法用调权解释。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_SPREAD_COMPARISON.md)中，图 8 可读的 548 格中，534 格的仿真标准差偏高。96 条曲线中有 55 条即使缺失点全吻合仍超出均值误差上限。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_ERROR_BARS_COMPARISON.md)中，按标准差读图，短时记忆通过 29/48 条，奇偶校验为 0/48。假设图中为标准误，分别为 37/48 和 0/48。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_SHARED_SETTINGS_COMPARISON.md)中，20 个本地实例一致，中栏与图 8 同时通过的短期记忆为 39/48、奇偶任务为 8/44，右栏对应为 8/8、2/8。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_NARMA_LR_COMPARISON.md)中，Fujii 表 I 线性基线从 0 或 1 起算，一步预测均通过 4/5，同步均为 0/5。N5 原值 0.003，从 1 起算得 0.00294178，差 −0.00005822，从 0 起算差 −0.00006202。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_VIRTUAL_GAIN_COMPARISON.md)中，图 8 的短时记忆增益在 48 组中原图平均 3.35636、本地 4.52059，差 +1.16423。奇偶校验 27 个完整组原图平均 3.43565、本地 2.95272，差 −0.48293。 [后续对照](research/quantum-paper-lab/directions/control/FUJII_RANDOM_NARMA_COMPARISON.md)中，量子系统 178/240 点符合，线性回归 0/5、回声网络 2/18。NARMA5 在 τΔ=128、V=50 时，原图 0.00011096，本次 0.00010179，差 −0.00000917。 |

### 表面码、矩形脉冲和 BB72 的原文对照

表面码两批样本的达标点数相同，超差位置却不同。合并两批计数后，编码方案的优劣排序全部与原图一致，仍有两个错误率超差。这三篇均未整篇达标。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Colmenarez 等的逻辑加态图 5](research/quantum-paper-lab/directions/qec/COLMENAREZ_SLICE_COMPARISON.md) | 新增 14.1 亿次采样。新旧两批各有 360/362 个可读点达标，超差点不同。234 组编码排序中，新批 233 组与原图同向，合并后 234 组同向。 |
| [鲁棒门图 16 下半图的转移概率](research/quantum-paper-lab/directions/control/ROBUST_LOWER_COMPARISON.md) | 三、四、五段脉冲在原图笔画内的点数分别为 2/41、13/42、27/50。五段脉冲在 30 MHz 处的原图值为 0.953200，仿真为 0.846762，低 0.106438。 |
| [Hu 等的 BB72 解码基线](research/quantum-paper-lab/directions/qec/GRAPHQEC_LOCKED_COMPARISON.md) | 按作者指定的软件版本新增 32 万次采样。九点中 4 个在范围内，4 个超差，1 个无法判定。物理错误率为 0.50% 时，每逻辑位每轮错误率为 0.709657%，比表 1 高 0.044657 个百分点。 |

### 开链储备池、解码、光谱、混态下界与脉冲微调

当时补做了六篇论文的原文对照。Fujii 与 Nakajima 的短时记忆有六条曲线达标。Varma 等只比较了解码基线，SNAP 当时只对齐了参数量。后续结果见[初版蒸馏与量化](research/quantum-paper-lab/directions/control/SNAP_STUDENT_COMPARISON.md)。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Fujii 与 Nakajima 图 6 的开链储备池](research/quantum-paper-lab/directions/control/FUJII_CHAIN_COMPARISON.md) | 短时记忆的 42 个点都在逐点范围内，7 条曲线中 6 条达标。奇偶校验的 38 个可读点全部超差。 |
| [Varma 等表 1 的五种噪声漂移](research/quantum-paper-lab/directions/qec/CMDA_DRIFT_COMPARISON.md) | 150 万个评分窗口中，固定权重的两档渐变和中度突变与原文相容。严重突变时，已知真实噪声仍比论文高 0.809 个百分点。 |
| [Lougovski 等图 11、12 的完全可分混态](research/quantum-paper-lab/directions/control/W_MIXTURE_COMPARISON.md) | 图 11 有 7 个点低于当前模型允许的范围，图 12 的 9 个点均无法排除。1,152 组定点混态未违反下界。 |
| [SNAP 表 1 两档参数量的微调](research/quantum-paper-lab/directions/control/SNAP_TABLE_COMPARISON.md) | 4308 参数模型的平均失真度为 0.004271，原文为 0.005083。最大失真度为 0.053455，原文为 0.010809。两档模型共六项均超差。 |
| [Birnbaum 等补充图 2 的同偏振光谱](research/quantum-paper-lab/directions/control/BIRNBAUM_FORT_COMPARISON.md) | 零延迟关联有 30/121 点达标，透射有 3/166 点达标。两条曲线的最高采样点均在原图峰位的另一侧。 |
| [Yan 等表 18 的两种经典解码基线](research/quantum-paper-lab/directions/qec/YAN_BP_COMPARISON.md) | 两个码距共 30 万次测试，四项逻辑错误率均低于论文值，超出描述性范围。BP+OSD 的剩余综合征全部为零。 |

### 编译、重排、量子点调谐、成像读出和里德堡门

本批为 5 篇已有运行记录的论文补做原文对照。Li 等的试次数已补齐，Moon 等补做了随机搜索基线。表中记录仍有差距的结果，整篇达标数不变。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Schier 等表 II 的 0.1 秒重排](research/quantum-paper-lab/directions/compilation/RLIONS_SHORT_COMPARISON.md) | 比最优方案多用至少 3 步的比例为 2.20554%，原文为 1.82%。按归档重排，得到 1.82% 或更低的概率约为 0.355%。 |
| [Li 等图 5 每个尺寸 1,000 次的重排](research/quantum-paper-lab/directions/rearrangement/PPM_BUDGET_COMPARISON.md) | 10,000 例中 9,924 例完成，76 例原子不足。矩形源 N=1,024 时为 38.528 步，较正文 35 步多 3.528 步。 |
| [Moon 等图 5 的随机搜索基线](research/quantum-paper-lab/directions/control/MOON_RANDOM_COMPARISON.md) | 每种方法各 2,500 次。随机搜索有 163 次进入末阶段，完整策略有 249 次，相差 3.44 个百分点。 |
| [Winklmann 等图 11 的误报和漏报](research/quantum-paper-lab/directions/imaging-readout/DETECTION_FIG11_COMPARISON.md) | 9 种配置各比较 8 档曝光。误报和漏报各有 4/72 项落在线条半宽内，没有一条完整曲线达标。 |
| [里德堡 CNOT 表 1 的关断时刻](research/quantum-paper-lab/directions/control/RYDBERG_CUTOFF_COMPARISON.md) | 原文 0.336 μs 达 99.910%。本地八组此时为 62.7873%–65.8578%，最高分都在 0.400 μs，最好一组为 98.5131%。 |

### 计时容量、BB72 解码、W 态损耗与单原子激光

本批补充 4 篇原文对照。计时任务的总容量在允许误差内，逐延迟的曲线仍有一半左右超差。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Fujii 与 Nakajima 图 11 的计时任务](research/quantum-paper-lab/directions/control/FUJII_TIMER_COMPARISON.md) | 总容量 4/4 项在 ±1 内。逐延迟的相关系数平方有 198/404 点在 ±0.02 内，短延迟处的低估与后段高估部分抵消。 |
| [Hu 等 BB72 的九个噪声点](research/quantum-paper-lab/directions/qec/GRAPHQEC_TAIL_COMPARISON.md) | 新增 24 万次采样，三个新点中只有 0.60% 在预定范围内。合计 9 点有 5 点符合范围，本地错误率均偏高。 |
| [Lougovski 等图 11、12 的纯态下界](research/quantum-paper-lab/directions/control/W_SEPARABLE_COMPARISON.md) | 25 个原图点中，8 个超出纯态下界允许范围。图 11 在 R=0.2 的 1+3 纯态下界比原图高 0.021408，混态仍不能排除。 |
| [Boozer 等图 12 的四能级激光模型](research/quantum-paper-lab/directions/control/BOOZER_RECYCLING_COMPARISON.md) | 正文参数下，90 个理论曲线顶点仅两个零泵浦点吻合。最大绝对差为 0.003752，改用图注通道后升至 0.103178。 |

### 同偏振光子阻塞、储备池预测和解码基线

本批继续对照 3 篇已有运行记录的论文。黑色虚线中的零延迟关联整条达标，透射峰、储备池的误差值和解码基线仍有差距。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Birnbaum 等补充图 1 的同偏振频谱](research/quantum-paper-lab/directions/control/BIRNBAUM_ZZ_COMPARISON.md) | 同偏振零延迟关联整线 386/386 点达标。透射通过 317/344，27 个超差点均在两处共振峰附近。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_GRID_COMPARISON.md)中，透射峰在原图与步长 0.005、0.001 下分别通过 45、21、46 点，共 72 点。关联三组均为 20/20。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_NORMAL_COMPARISON.md)中，补图 1 两组峰区折线按图上半线宽各覆盖 72/72，原纵差仍只通过 45/72 和 46/72。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_CALIBRATION_COMPARISON.md)中，72 点各自都有允许的横坐标，共 137 段。左右峰各取三个点就能排除共同的线性缩放加平移。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_QUANTIZATION_COMPARISON.md)中，原判据透射 317/344、关联 386/386。分段线性插值下，所有峰点及关联点保持顺序所需的最小最大横移为 0.000483483。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_SYMMETRY_COMPARISON.md)中，原坐标透射 317/344，关联 386/386，变化均为 0。若要求共用严格递增的镜像节点，72 个透射峰区顶点最多配成 8 对，386 个关联顶点最多配成 157 对。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_WIDTH_COMPARISON.md)中，补图 1 左峰高读图 0.05891418、稳态 0.05956424，差 +0.00065006，超过半线宽 0.00039409。两峰位置差均为 0，半高宽差 −0.00046063、−0.00017844 均能用半线宽内的纵移单独重现。 [后续对照](research/quantum-paper-lab/directions/control/BIRNBAUM_DELAY_AREA_COMPARISON.md)中，图 6 正文约 80 ns，原图上穿 79.9792 ns，本地 79.9934 ns，较原图晚 0.0142 ns。首段负面积绝对值为 39.0520 和 39.2256 ns，差 +0.1736 ns。 |
| [Fujii 与 Nakajima 表 I 的六比特储备池](research/quantum-paper-lab/directions/control/FUJII_NARMA_COMPARISON.md) | 表 I 的 25 项 NMSE 有 5 项达标，线性基线 4/5、量子读出 1/20。五个任务均重现增加虚拟节点时误差逐档下降。 |
| [Hu 等 BB72 解码的相邻噪声点](research/quantum-paper-lab/directions/qec/GRAPHQEC_NEIGHBOR_COMPARISON.md) | 物理错误率 0.55% 时，每逻辑位每轮错误率从作者数据的 1.000352% 变为本次的 1.068118%，高 0.067766 个百分点。 |

### 原图对照、共同参数和重排基线

这批继续核对 17 篇已有运行记录的论文，整篇达标数仍为 3 篇。各篇报告列出原文出处、复跑步骤和逐项差值。使用推断网格、变更衰减率或另选权重的结果只用于解释偏差。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Zhang 等图 8 与图 10 的共同参数](research/quantum-paper-lab/directions/control/ZHANG_CONTINUOUS_COMPARISON.md) | 原文的 0.021/W 和图 10 的 0.019/W 都低于必要下界 0.023951/W。即使放开转换系数，90 和 130 mW 两点的 b² 允许区间仍相隔至少 0.000563。 |
| [Wang 等 Tetris 图 3 的初始装载](research/quantum-paper-lab/directions/rearrangement/TETRIS_SUPPLY_COMPARISON.md) | 论文全部仿真中有 0.18% 原子不足。图 3 归档为 3,821/280,000（1.3646%），高 1.1846 个百分点，独立装载模型预计 1.3667%。 |
| [Nie 等四比特 GHZ 态的无反馈上界](research/quantum-paper-lab/directions/control/GHZ_OPEN_LOOP_COMPARISON.md) | 论文反馈控制的保真度为 99.79%。本地无反馈、无后选择的预定局域控制最多达到 50%，相差 49.79 个百分点。零旋转可达上界。 |
| [QRM 的并行搬运顺序](research/quantum-paper-lab/directions/rearrangement/QRM_PARALLEL_COMPARISON.md) | 在四象限可独立调度的本地模型下，8×8 阵列填满中央 4×4 的概率从固定扫描的 75.5024% 升至 89.8461%，提高 14.3437 个百分点。 |
| [一维光镊重排表 3 的 A* 基线](research/quantum-paper-lab/directions/rearrangement/PPO_ASTAR_COMPARISON.md) | 8,000 个初态中 7,968 个有合法最短路，32 个不可达。300 位点时平均移动 2,429.864 次，原表 A* 为 2,452 次，少 22.136 次。 |
| [Duan 与 Kimble 光子门图 2 的共同衰减率](research/quantum-paper-lab/directions/control/CPF_JOINT_COMPARISON.md) | 损耗要求衰减系数在 0.24089 至 0.25899 之间。该区间内 T=100 的保真度至少为 0.988867，原图含容差的上限为 0.987697。 |
| [Duan、Wang 与 Kimble 图 3D 的四组相位](research/quantum-paper-lab/directions/control/NEUTRAL_PHASES_COMPARISON.md) | 正文模型在归档的 32 组相位上，任意非负混合都无法同时解释四点。半衰减模型的等权均值达标 1/4，另选共同权重可达 4/4。 |
| [DiVincenzo 等猫码图 8 的作图坐标](research/quantum-paper-lab/directions/qec/CAT_STROKES_COMPARISON.md) | 206 个实线锚点全部吻合。整数折线解释了全部 209 个低码率点，全图仍有 142/1,259 点超差，整数 PCHIP 有 94 点超差。 |
| [Bennett 等纠缠纯化图 1 的对数边界](research/quantum-paper-lab/directions/qec/BBPSSW_SEGMENTS_COMPARISON.md) | 按推断的内点网格连线，114/114 个顶点与 110/110 个中点在半线宽内。按末位舍入有 113/114 个顶点达标。仅用 E 的步长独立细分时为 110/114。 |
| [Yan 等 MMH 表 1 的两阶段分配](research/quantum-paper-lab/directions/rearrangement/MMH_COST_COMPARISON.md) | 60 例的最小平方距离和与原有计算完全相同。60²→45² 时最长距离的均值为 16.290 μm，比表 1 的 9.40 μm 长 6.890 μm。 |
| [快速组装图 3 的装载条件](research/quantum-paper-lab/directions/rearrangement/FAST_LOADING_COMPARISON.md) | 127²→101² 时，独立装载率从 64% 增至 65%，1024 例不重抽且都够用的概率从 5.84×10⁻¹¹ 升到 99.84%。 |
| [Meier、Eastin 与 Knill 图 6 的连续输入](research/quantum-paper-lab/directions/qec/MEK_CONTINUUM_COMPARISON.md) | 84 个闭区间覆盖全部输入，每个输入至少有一个目标能用 AB 或 AAB 降低成本。输入为 1% 且目标取 AB 输出时，原库最低成本为 87.2316，AB 为 83.9855，节省 3.72%。 |
| [鲁棒量子门图 16 的 Ramsey 频带](research/quantum-paper-lab/directions/control/ROBUST_RAMSEY_COMPARISON.md) | 原图为 [−18.250, 26.500] MHz，本地为 [−13.292, 18.663] MHz。两端分别向内缩了 4.959 和 7.837 MHz，均超过灰线半宽 0.193 MHz。 |
| [Deutsch 等纠缠纯化式 (10) 的收敛条件](research/quantum-paper-lab/directions/qec/DEJMPS_CONVERGENCE_COMPARISON.md) | 429 个内点全部收敛，其中 222 个曾短暂降低保真度。13 个 A=1/2 的输入均未越过分界面。近边界的 104 个输入与旧记录的轮数和留存率均一致。 |
| [W 态图 11、12 的输出端损耗与方差下界](research/quantum-paper-lab/directions/control/W_OUTPUT_COMPARISON.md) | 2+2 分割的 12 个最小值均可构造，其中 10 个超出原图 ±0.02。图 11 的 R=0.3 处，原图 0.227855，理论最小值 0.275，差 +0.047145。 |
| [Li 等图 5 的方形源重排](research/quantum-paper-lab/directions/rearrangement/PPM_SQUARE_COMPARISON.md) | 方形源完成数从 35/500 增至 499/500，余下 1 例原子不足。N=1024 时平均 132.31 批，原拟合 63.36，多 68.95 批。 |
| [Winklmann 等图 5 的方差与阈值联合对照](research/quantum-paper-lab/directions/imaging-readout/FISHER_JOINT_COMPARISON.md) | 用本地方差预测的误差率在图 5 的 47 个可见点全部偏低。把原文拟合代入高斯尾概率公式，部分邻位占据时的漏报率 8/8 在半线宽内。联合求解时，9 和 10 e⁻ 无正解。 |

### 逻辑加态、脉冲响应与其他仿真对照

这 58 篇都有过运行记录。本批新增仿真、补算基线，并核对原图和作者归档。附加诊断和同一篇论文的新图不重复计数。

| 论文与报告 | 本次结果 |
| --- | --- |
| [SNAP 脉冲蒸馏与同宽微调](research/quantum-paper-lab/directions/control/SNAP_MATCHED_COMPARISON.md) | 论文称超过千参数的蒸馏学生平均失真度更低。本地蒸馏为 0.003971，微调为 0.001698，蒸馏高 0.002273，排序相反。 |
| [Bluvstein 等 ED8a 的解码设置](research/quantum-paper-lab/directions/qec/ED8A_ROUNDS_COMPARISON.md) | 新增 400 万次采样。4 到 20 轮的 d3/d5 抑制比原图约 2.00→2.06，主方案 1.841→1.570。未分解图为 2.058→2.130，仅作诊断。 |
| [RLIonS 表 II 的最优步数差距](research/quantum-paper-lab/directions/compilation/RLIONS_GAPS_COMPARISON.md) | 按印刷精度，RLIonS 为 4/20 格、启发式和 SAT 为 10/10 格吻合。10 秒档最优率原文 57.52%，重算 57.16%，低 0.36 个百分点。 |
| [全息光镊图 3 的相位误差](research/quantum-paper-lab/directions/rearrangement/HOLOGRAM_PHASE_COMPARISON.md) | 原图约 0.2 rad，相位型 CNN 为 0.3058 rad，高约 0.1058 rad。投影平均改变 −0.0028 rad，26 个样本的 CNN 误差都高于教师。 |
| [Colmenarez 等的表面码逻辑加态](research/quantum-paper-lab/directions/qec/COLMENAREZ_PLUS_COMPARISON.md) | 14.1 亿次采样。原图可读的 362 点中 360 点在容限内，两点超差。234 组配对的方案优劣全部同向。 |
| [Bennett 等的四态制备成本](research/quantum-paper-lab/directions/qec/BDSW_FORMATION_COMPARISON.md) | 正文写 0.117 ebit，精确最小均值为 0.117619，高 0.000619。四个态无法同时落在约定的印刷区间内。 |
| [Deutsch 等的纯化收敛边界](research/quantum-paper-lab/directions/qec/DEJMPS_BOUNDARY_COMPARISON.md) | 原文预期 A 大于 1/2 时收敛。104 个内点均在 10–536 轮达到误差 10⁻¹²，13 个边界对照均未达到。 |
| [Winklmann 等的原子检测阈值](research/quantum-paper-lab/directions/imaging-readout/FISHER_CURVES_COMPARISON.md) | 在 60 个电子的剂量下，SN 占据方差的论文拟合为 195.568，本次为 185.170，低 10.398 平方电子。低剂量的相对差距更大。 |
| [AtomMovr 图 5e 的重排时间](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_TIME_COMPARISON.md) | 棋盘交叉点从作者数据的 90.249% 移至本地 90.208%，低 0.041 个百分点。水平条纹第二次交叉从 63.876% 移至 72.451%，高 8.575 个百分点。 |
| [Kimble 等图 4 的固定角压缩](research/quantum-paper-lab/directions/control/QND_MINIMAX_COMPARISON.md) | 原文公式最大偏差 27.477%。放开压缩量、固定角和混合度后，最小仍有 13.496%，高于 3% 容差 10.496 个百分点。 |
| [鲁棒量子门图 16 的脉冲响应](research/quantum-paper-lab/directions/control/ROBUST_RESPONSE_COMPARISON.md) | −50 至 50 MHz 内，复合脉冲 159/606 点、神经脉冲 50/202 点在原图半线宽内。零失谐时有 7/8 条曲线吻合。 |
| [Meier 等四比特码的蒸馏成本](research/quantum-paper-lab/directions/qec/MEK_ENVELOPE_COMPARISON.md) | 1,014 个目标区间中，648 段同成本，253 段有更省方案，113 段原图方案库没有可行解。图 7 的 16 段最优次序均与前次一致。 |
| [Birnbaum 等光子阻塞谱的外翼](research/quantum-paper-lab/directions/control/BIRNBAUM_WINGS_COMPARISON.md) | 原图 8 个外翼超差点中，4 点可用共同背景解释，其余 4 点偏差方向相反。全部 8 点的共同可行区间为空。 |

### 新增仿真与差异排查

本批在已有论文上继续核对原图和表格。新的基线、插值或统计口径单独列出，论文篇数按上面的标准统计。

| 论文与报告 | 本次结果 |
| --- | --- |
| [Hu 等表 1 的 BB72 解码](research/quantum-paper-lab/directions/qec/GRAPHQEC_BAND_COMPARISON.md) | 新增 48 万次采样。三个低噪声点均在预定范围内。表 1 的每逻辑位每轮错误率为 0.665%，本次为 0.708296%，按作者锁定版本为 0.709657%。 |
| [DiVincenzo 等猫码图 8 的插值](research/quantum-paper-lab/directions/qec/CAT_INTERPOLATION_COMPARISON.md) | 图 8 的 1,259 个点中，按连续理论曲线、网格折线、保形插值计算，超出半线宽的点分别为 245、135 和 89 个。 |
| [Yan 等表 1 的原子重排瓶颈](research/quantum-paper-lab/directions/rearrangement/MMH_LATTICE_COMPARISON.md) | 独立匹配的 60 个最长距离与本地原值全部相同。表 1 三种规模的平均步数为 16.8、15.7、19.2，本次为 15.4、24.4、32.6。 |
| [Li 等图 5 的矩形阵列重排](research/quantum-paper-lab/directions/rearrangement/PPM_RECTANGULAR_COMPARISON.md) | 旧调度成功 34/500，新调度成功 493/500，其余 7 例供给不足。另做 1,000 次 32×32 重排，正文 35 步，本次平均 39.04 步，多 4.04 步。 |
| [Nie 等图 3a 的四比特 GHZ 态](research/quantum-paper-lab/directions/control/GHZ_CONDITIONAL_COMPARISON.md) | 论文反馈训练的保真度为 99.79%。本地固定等权和正负相消两种测量分别为 48.0363% 和 48.0460%，后者低 51.7440 个百分点。 |
| [磁光阱图 4b 的转冷时刻](research/quantum-paper-lab/directions/control/MOT_TRAJECTORIES_COMPARISON.md) | 第 16 步论文补偿约 93.98%，本地为 82.90%，低 11.08 个百分点。按设定值 6Γ 判断，两组均值曲线本地第 24 步转冷，原图第 25 步转冷。 |
| [QRM 图 4 的四轮重排](research/quantum-paper-lab/directions/rearrangement/QRM_REACHABLE_COMPARISON.md) | 8×8 阵列按本地固定调度四轮填满的概率为 75.50%，比旧样本的 76% 低 0.50 个百分点。允许改变调度时上界为 94.91%。原文未给出成功率。 |
| [Mills 等第 4 节的自适应编译](research/quantum-paper-lab/directions/compilation/ADAPTIVE_REPLAY_COMPARISON.md) | 论文同分布与外推平均去门率为 57.7% 和 55.7%，本地短训练三种子为 45.47% 和 37.81%。离线选择规则比固定 KAK 分别高 0.52 和 0.00 个百分点。 |
| [自适应解码表 1 的平稳噪声](research/quantum-paper-lab/directions/qec/CMDA_FAULTS_COMPARISON.md) | 论文 MWPM 为 1.14%，本地为 1.16%。同批窗口按已知本地分布解码为 0.9643%，少错 587 次。理论最小错误率为 0.9398%。 |
| [一维原子重排表 3 的最短步数](research/quantum-paper-lab/directions/rearrangement/PPO_EXACT_COMPARISON.md) | 50 位点时，论文 PPO 与 A* 分别为 72 和 75 步。最短路径在成功回合平均 71.49 步，失败按零步计时平均 70.40 步。 |
| [Tetris 图 3 的三条虚线](research/quantum-paper-lab/directions/rearrangement/TETRIS_FIT_COMPARISON.md) | 顺序曲线的指数原文为 1.6(1)，原图散点等权拟合为 1.4701，本地仿真为 1.4801。虚线与原图散点的残差只变号两次，无法满足三参数正权拟合的内点条件。 |
| [原子分配表 1 的最优标签](research/quantum-paper-lab/directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md) | 10×10 单位置准确率原文 99.63%，本地短训练 57.62%，低 42.01 个百分点。新测 60 个初态全部有多组最优解，三种尺寸最多分别有 32、51、94 个标签不同。 |
| [图像重建亮度的归一化偏差](research/quantum-paper-lab/directions/imaging-readout/PROJECTION_ROUNDING_COMPARISON.md) | 原文仅定性说明舍入差异。按两份输入去重后，7 组中有 5 组的归档缩放消除了 99.76%–99.96% 的误差能量。16×16 组反而增加 231.31%。 |

<a id="六篇部分复现论文的最新对照"></a>
### 先前六篇部分复现论文的对照

表中第一项为新增的匹配解码仿真，其余五项复算已归档的数据。论文篇数按原有条目统计。

| 论文与报告 | 与原文的对照 |
| --- | --- |
| [Yan 等表 20 的匹配解码](research/quantum-paper-lab/directions/qec/YAN_SI1000_COMPARISON.md) | 表 20 的 8 个均值都在预定范围内，最大差 0.03467 个百分点。TCN 迁移与微调仍待重训。 |
| [Sivak 等图 5c 的配对训练](research/quantum-paper-lab/directions/qec/SIVAK_PAIRS_COMPARISON.md) | 码距 13→15 时，式（8）的学习速度从原图的下降 5.54% 变为本次下降 2.64%。两套灵敏度场下的方向不同。 |
| [Lahiri 与 Marquardt 表 I 的逻辑位串](research/quantum-paper-lab/directions/qec/LAHIRI_GROSS_BASIS_COMPARISON.md) | 原顺序与表 I 相差 5 位。固定逻辑基后，72 种平移中有 6 种再经过重排可以命中，仍缺作者的位序约定。 |
| [AtomMovr 图 5d 的装载与重排](research/quantum-paper-lab/directions/rearrangement/ATOMMOVR_SUPPLY_COMPARISON.md) | 30% 装载、分区布局的成功率比原文低 2.50 个百分点。其中 2.25 个百分点来自数量不足，0.25 来自足量后重排失败。 |
| [Peters 等修订图 4c 的仿射策略](research/quantum-paper-lab/directions/control/PETERS_AFFINE_COMPARISON.md) | 枚举全部 3,125 种配对抽法后，重训曲线仍有 97/100 个时点在容限内。起点能量比作者权重复跑低 12.02 μK。 [本次复算](research/quantum-paper-lab/directions/control/PETERS_SELECTION_COMPARISON.md)中，30 份策略的 3,000 个入选验证回合和 30,000 个测试回合均与训练归档相符。修订图 4 的 12 根柱和两条 MLP 曲线达标，仿射仍通过 97/100 点。高温 546 μs 大 MLP 能量最低。 [补充对照](research/quantum-paper-lab/directions/control/PETERS_BLOCKS_COMPARISON.md)中，按原预算重训整组高温仿射，修订图 4 的柱值通过 12/12，仿射曲线 100/100 个时点在同时带内，两条 MLP 曲线均为 100/100。高温 546 μs 大 MLP 的幸存者能量最低，作者修订版主要仿真全部达标。 [补充对照](research/quantum-paper-lab/directions/control/PETERS_ONLINE_COMPARISON.md)中，旧模型图 7 从头训练 10,544 个回合，首次达到末箱平均奖励的九成在第 2,750 回合所在箱，较正文约 2,250 回合差 +500，超出 ±50 回合。 |
| [Anteneh 等图 10 的边界误差](research/quantum-paper-lab/directions/imaging-readout/ENSEMBLE_EDGES_COMPARISON.md) | 统一 RMSE 定义后，外侧五层的网络误差均高于贝叶斯误差。原图差值为 0.030950，本次为 0.029748，均未显示正文所述的网络优势。 |

要对照多篇论文的实验条件，可从[一次提问读多篇论文](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md#一次提问读多篇论文)进入。按自己的问法找原文、章节或脚本，可从 [AI × 量子书目的问题索引](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md#按问题找材料)进入。每篇附方法、原文和阅读范围，已有解读、实现或运行记录可沿链接继续查找。

按论文查代码和运行结果，打开[逐篇实现登记表](research/quantum-paper-lab/PAPERS.md)。也可以直接浏览算法源码：[原子重排](research/quantum-paper-lab/directions/rearrangement/scripts/) · [成像与读出](research/quantum-paper-lab/directions/imaging-readout/scripts/) · [量子控制](research/quantum-paper-lab/directions/control/scripts/) · [量子纠错](research/quantum-paper-lab/directions/qec/scripts/) · [量子编译](research/quantum-paper-lab/directions/compilation/scripts/)。

自动抓取 arXiv、按研究方向筛选、生成日报，并支持飞书群机器人、企业微信群机器人和邮箱推送。主线是 **AI 帮助量子计算**。

学习与研究资料从[文档分类与阅读导航](research/quantum-paper-lab/docs/README.md)进入，按基础学习、指标方法、论文实现、问题经验、代码维护、资料来源六类查找。[知识库](research/quantum-paper-lab/docs/KNOWLEDGE_BASE.md)汇总已有工作与关联；初学中性原子可沿[学习路线](research/quantum-paper-lab/docs/NEUTRAL_ATOM_LEARNING.md)阅读光镊、里德堡门和噪声纠错，比较论文与本地结果时参考[门指标说明](research/quantum-paper-lab/docs/QUANTUM_GATE_METRICS.md)。

| 优先关注 | 覆盖内容 |
| --- | --- |
| 自动实验与校准 | autonomous / self-driving quantum labs、闭环实验、贝叶斯优化、主动学习、器件校准 |
| AI 量子纠错 | 强化学习寻找纠错码、纠错策略、逻辑量子比特控制 |
| 神经解码 | Transformer / GNN / RNN 解码、syndrome、surface / colour / qLDPC codes |
| 量子控制与编译 | 强化学习控制、脉冲设计、线路优化、门合成 |
| AI 原子重排与光镊生成 | 原子匹配与路径规划、神经全息图、SLM 控制、阵列组装 |
| AI 量子读出与成像 | 荧光态判别、神经贝叶斯读出、原子占据识别；与纠错 syndrome 解码分别标注 |
| 量子表征与态重构 | 神经态重构、量子器件噪声学习与表征 |

默认排除仅将量子计算用于经典分类等任务的量子机器学习论文；需要时可打开 `include_qml`。这是基于标题和摘要的可解释规则初筛，可能漏检或误检；相关性排序不代表论文质量评审。

现有 [Dashboard](output/papers-dashboard.html) 已增加「研究知识库」：按主题浏览文档、源码、论文和运行结果，全文搜索并直接阅读。使用原完整看板链接后加 `#knowledge`，或从首页点击「打开知识地图」。维护方式与内嵌范围见 本地看板说明（公开版不含看板工程）。

## 统一收录标准

Python 日报、本地和云端看板的 arXiv 入口，以及看板的 Crossref / Nature 入口，共用 `dashboard/lib/data/admission-policy.json`。其中统一维护主题、排除条件、相关性权重、默认选项和 arXiv 查询词；Python 与 TypeScript 只负责执行规则。同一标题、摘要、文献类型和 comment 在相同选项下得到相同收录结论。看板把“神经解码”和“AI 量子纠错”合并展示为一个方向，日报保留两个细标签。

默认关闭 QML，开启中性原子平台工程补充（无 AI / 自动实验信号时才归入“非 AI”）；日报配置仍可显式覆盖这两个选项。学位论文按标题、文献类型或 comment 中的明确声明排除；摘要或 comment 仅引用他人学位论文不因此排除。勘误、撤稿、社论和量子密钥分发不进入研究主线。泛 QML、量子传感与计量论文须有具体计算、器件或实验任务，不能仅凭背景中出现纠错、读出或校准进入；显式开启 QML 后可作为独立方向补充。

相关性通过不代表质量通过，仍需人工核对。各渠道的数据源、日期窗口、候选上限和日报发送上限保持各自用途，因此论文列表数量不保证相同。新候选使用统一规则；日报待发积压也会重新筛选。已有看板归档、人工结论和已发送记录不自动清理；旧记录未保存的 comment 无法凭空补回。

## 域名论文看板

现有域名 `wechat.wq19901103wqwechat.cn` 通过宿主的签名文件入口提供 [论文看板](output/papers-dashboard.html)。继续使用原来的完整链接即可，后台会更新同一个文件。该入口复用 `dashboard/` 的页面和主题筛选规则，每小时读取四类 arXiv 最新公告，每 24 小时补抓 Crossref 的期刊、会议元数据及四个 Nature 系列官方公告。相关候选先去重再加入「新近获取」。页面打开时每 5 分钟检查新版，也可点击「查看最新归档」。搜索、方向筛选、详情和 JSON 导出在浏览器内完成；收藏与已读保存在当前浏览器。

本机已安装 `local.quantum-ai-dashboard.sync` LaunchAgent，配置在 `~/Library/LaunchAgents/local.quantum-ai-dashboard.sync.plist`，登录后启动，每小时运行。它直接更新 `output/domain-library.json` 和 `output/papers-dashboard.html`，不使用私有云端 Site 的凭证，也不依赖推送渠道。云端 Site 的数据库和每日任务仍独立运行。

本地看板的论文列表、期刊公告和公开正文抓取优先使用进程已有的代理环境变量；macOS 定时任务未配置这些变量时，读取系统已开启的 HTTP / HTTPS 代理。`curl` 本身不会读取 macOS 系统代理，因此需要这一步。代理软件还须将目标域名分配给 VPN 节点；若规则是 `DIRECT`，请求依然直接连接。程序不会切换全机节点；云端抓取不使用本机 VPN。HTTP 429 应等待后重试，缺摘要或正文则需要补找来源，换 VPN 不一定有用。

```bash
# 查看本机任务与最近获取记录
launchctl print gui/$(id -u)/local.quantum-ai-dashboard.sync
tail -n 5 data/domain-dashboard/scheduler.log
tail -n 5 data/domain-dashboard/scheduler.error.log

# 手动更新同一个域名页面（与上述定时任务共用进程锁）
node scripts/update_domain_dashboard.mjs --scheduled

# 只补充当前候选的公开正文摘录，不重抓论文列表或改动来源获取时间
node scripts/update_domain_dashboard.mjs --evidence-only

# 仅离线应用已有人工核对记录，不发起网络请求
node scripts/update_domain_dashboard.mjs --review-only

# 停用；如需重新启用，使用 bootstrap 替换 bootout
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/local.quantum-ai-dashboard.sync.plist
```

自动获取范围：

| 来源 | 检查频率 | 范围与限制 |
| --- | --- | --- |
| arXiv 官方公告 | 每小时 | 四分类最新 new / cross；非完整历史 |
| Crossref 期刊论文 | 每 24 小时 | 最近 30 天、`journal-article`，6 组标题相关性查询，每组前 200 条 |
| Crossref 会议论文 | 每 24 小时 | 最近 30 天、`proceedings-article`，同样查询上限；不是所有会议的完整目录 |
| Nature / Nature Physics / Nature Communications / npj Quantum Information | 每 24 小时 | 官方当前 RSS 公告，仅保留最近 30 天研究系列 DOI；不含完整历史 |

成功来源复用 24 小时内的记录；失败或部分失败来源在下次小时任务中重试，避免重复高频请求。Crossref 和期刊公告均使用公开接口，无需额外密钥。按 DOI 合并；无共同 DOI 时，完整规范化标题和作者姓氏重合才尝试合并，不同 DOI 不自动合并。保留原 ID、笔记、人工结论和首次收录日期，补充 DOI、刊会名称和发表时间。跨版本关系仍可能需要人工核对。

Crossref 索引延迟、无 DOI、缺摘要、标题查询与相关性排序都会导致漏检；结果超过上限时显示“覆盖不完整”，不把 HTTP 成功视为全覆盖。缺摘要候选只按标题筛选并显示证据不足；元数据中的期刊/会议类型不等于已确认同行评审或质量过关。OpenAlex、Semantic Scholar 与完整会议论文集尚未接入。

索引候选还须命中具体的纠错、控制、读出、自动实验或原子平台任务；不会把分散在标题与摘要不同句子中的通用词拼接为任务证据。标题以量子密钥分发或信息协调为主题的经典通信后处理不在本次收集范围。标题以量子机器学习应用或量子传感为主体时，还须在标题中明确纠错、解码、校准、量子控制或量子比特等计算任务，避免仅凭背景句入库。该规则用于减少误报，仍可能漏掉相关论文，不构成质量认证。

实现：`dashboard/lib/publications.ts` 负责查询、解析和去重；`scripts/collect_publications.mjs` 负责网络、来源状态与每日节流；`scripts/update_domain_dashboard.mjs` 复用原小时任务写入同一个看板。回归检查：`node --test tests/dashboard_screening.test.mjs tests/publications.test.mjs`。

各来源单独记录尝试、成功时间与错误；失败不会删除旧论文。HTML 生成成功后才替换线上文件，上一版保存在 `data/domain-dashboard/previous-*`。每次检查的公告条数可跨分类重复，不等于新增论文数。电脑关闭、未登录、休眠或宿主服务停止时，获取或域名访问会受影响；长时间停机错过的每日公告不会自动回补，云端工作台提供最近 30 天 API 回溯。

新获取的候选自动附上主题匹配依据、作者摘要原句与证据局限，统一标为“自动初筛 · 待人工核对”。规则区分实验、仿真、理论等表述并保留否定和条件语境，不能据此确认实验完成或论文质量；不自动升级为优先阅读。人工筛选结论与笔记不会被重复抓取覆盖。规则版本、限制及现有逐篇结论见 [质量筛选说明](references/quality-screening.md)。这保证的是过程可追溯，尚无实测精确率、召回率或长期可用性保证。

本机小时任务在元数据合并后，为仍处于自动初筛的新增候选补充 `originalEvidence`，与人工结论分开保存。先匹配完整规范化题名；有 DOI 时核对元数据及正文提供的 DOI，按标题查找预印本还要求作者姓氏一致。优先尝试记录中已有的受支持 PDF 下载链接，再尝试 arXiv HTML/PDF、Crossref 指向的受支持出版方公开正文、Europe PMC 开放 JATS，再尝试正式 DOI 页面。仅结构可识别、文本量足够的正文可生成摘录；摘要、付费墙、身份不符或不可靠文本保留待补。不会绕过登录或付费访问。

详情中的“自动原文摘录 · 待人工核对”保留完整段落、原文链接、可取得的版本、章节或 PDF 页码、获取时间及局限。排除引言、背景和相关工作，按章节与作者表述优先级，最多各选 2 段方法、评估、局限相关原句，不裁去句内的否定或条件；没有相应段落就不生成该类内容。这只是基于关键词的作者表述摘录，不是自动确认研究结果，也不纳入“已核对”筛选。PDF 用本机 `pdftotext` 提取前 60 页；扫描件不做 OCR，公式、表格、双栏顺序可能提取不准。

正文补充每轮最多 3 篇，阶段预算 90 秒，每篇最多尝试 10 个来源 URL；单个 URL 连同重定向最多 12 秒、25 MB。arXiv 元数据查询间隔至少 3 秒。成功缓存 30 天；暂时失败至少 1 小时后重试；无公开可靠正文至少 7 天后重试；超出预算的候选留到后续轮次。已有成功摘录在刷新失败时保留，并显示最近问题。获取异常不阻断论文元数据归档，计数单独写入调度日志的 `evidence` 字段。本次仅接入现有域名小时任务，独立云端 Site 与 Python 日报路径不变。

相关文件：`scripts/collect_evidence.mjs` 负责公开正文读取、身份匹配、段落提取、缓存和重试；`scripts/update_domain_dashboard.mjs` 负责接入调度、进程锁与 JSON/HTML 成对归档；`dashboard/lib/papers.ts` 定义正文证据字段；`dashboard/app/page.tsx` 展示逐篇摘录与获取状态。定时任务的完整正文仅临时处理，归档保留摘录及文本哈希。手动补取并核对题名、作者和版本的 PDF 另存 `output/pdf/`，下载来源、版本和文件校验值见该目录的 `recovery-manifest.json`；看板显示公开下载地址及获取情况。取得 PDF 不会自动改变收录结论。

### 逐篇解读与阅读 skill

打开论文详情的「论文详细解读」，可以逐节阅读研究问题、方法直觉、实验与基线、结果条件、局限、复现路径和研究联系。段落分别标为材料所述、解读判断或待确认，并链接到对应材料、版本和位置。搜索也包含解读内容。只有摘要或旧笔记时直接显示材料范围，不将其标作阅读全文；证据不足时只提供材料导读，不补写性能数字、公式或实验结论。解读不改变既有质量筛选结论。

2026-10-23 整理的 34 篇记录中，33 篇已生成逐篇解读，1 篇因材料不足保留导读。其中 23 篇解读基于摘要和已有笔记，10 篇基于已有核对笔记；本轮未逐篇重新阅读全文。引证检查验证格式及材料 ID，不能验证句义一定正确，解读仍待人工核对。

可复用的 `quantum-paper-reader` 支持精读和仿真。安装后，可用 `$quantum-paper-reader 解读这篇论文`，也可指定任务，例如 `$quantum-paper-reader 复现这篇论文的主图，列出原值、本次结果和差值`，并附上论文链接或本地材料。交互式任务使用当前会话，论文、代码和数据均记录版本与来源。

| 文件 | 职责 |
| --- | --- |
| `skills/quantum-paper-reader/SKILL.md` | 按任务进行精读、仿真、原图对照或阻碍排查 |
| [论文完成判定规范](research/quantum-paper-lab/docs/AGENT_GUIDE.md#每篇论文怎样判定完成) | 从论文主张确定仿真条件、比较数字、定位差异及记录经验 |
| `skills/quantum-paper-reader/references/rubric.md` | 解码、强化学习、原子实验、读出和复现的专项核对要点 |
| `skills/quantum-paper-reader/agents/openai.yaml` | skill 展示名称和默认调用提示 |
| `skills/quantum-paper-reader/scripts/reading_protocol.mjs` | 共用提示词、JSON Schema、材料包和哈希、引证结构校验、材料不足时的导读 |
| `scripts/collect_readings.mjs` | 后台模型调用、本机配置、缓存、预算、失败保留与重试 |
| `scripts/update_domain_dashboard.mjs` | 在元数据和原文摘录之后生成解读，锁定任务并归档 JSON 与 HTML |
| `dashboard/lib/papers.ts`、`dashboard/app/page.tsx` | 解读数据类型、逐节展示、材料引用和状态 |
| `paper-reading.config.example.json` | 后台模型及调用预算的配置示例 |

后台解读已接入现有域名的小时任务，**本机已启用 DeepSeek `deepseek-flash`，并通过真实论文生成验证**。任务依次获取元数据、补充公开原文摘录、生成解读；材料齐备的新增论文按发表日期倒序进入生成队列，超预算或失败留待后续轮次，不阻断论文获取。只有元数据，或标为“证据待补”且没有摘要或正文摘录的记录，先保留材料导读。既有交互式解读复用缓存，材料或协议版本变化后标记旧稿待更新，生成失败保留旧稿及原依据。独立云端 Site 与 Python 日报未接入此解读阶段。

本机复用已有授权的模型凭证；定时任务通过私有配置中的 `credentialEnvFile` 读取现有凭证文件中 `apiKeyEnv` 指定的一项，不复制密钥，不加载其他环境设置。读取顺序是进程环境、本项目 `.env`、可选凭证文件；相对路径以项目根目录为起点。已验证不继承终端环境、正常 HTTPS 证书校验时仍能生成七部分解读并复用缓存。该样例基于摘要，不能代表全文精读效果，也不是自动解读准确率评测。

```bash
cp paper-reading.config.example.json paper-reading.config.json
# 在本机配置文件填写可用 model，核对 apiBase 后设置 enabled 为 true。
# 在本机环境或 .env 设置 OPENAI_API_KEY；勿贴到聊天或写入 HTML。
# 也可设置 credentialEnvFile 复用已有本机凭证文件，只读取 apiKeyEnv 指定项。
# 已配置的本机无需重新执行上面的复制命令。

# 只生成/刷新解读，不重抓论文列表或改动来源获取时间
node scripts/update_domain_dashboard.mjs --readings-only

# 导入已按 skill 生成并校验的解读（含 id、inputHash、content）
node scripts/update_domain_dashboard.mjs --readings-only --import-readings /absolute/path/readings.json
```

后台需要 HTTPS Responses API 和支持严格 JSON Schema 的模型；兼容服务也须支持该协议。仅发送已整理的论文材料，使用 `store: false`；服务仍按其 API 条款处理数据和计费，不使用 ChatGPT 订阅额度。密钥和本机配置已忽略，不进入公开归档。代码默认关闭；本机已启用的配置每轮最多 2 篇、阶段预算 100 秒、单次 45 秒、输入材料上限 50,000 字符、输出上限 9,000 tokens；这些是调用上限，不是费用或生成成功保证。失败至少 6 小时后重试，拒绝、截断或格式/引证校验失败的稿件不发布。进程若设置了 `NODE_TLS_REJECT_UNAUTHORIZED=0`，模型调用会拒绝执行；小时任务没有继承该设置。迁移到其他服务前仍须先用一篇验证兼容性。

已核对的作者代码、演示视频和数据集，以及用户提供并确认关联的自建 Demo，在论文列表及详情的“附录 · Demo 与配套资源”中提供，分别注明类型、出处、演示范围和核对日期。资源目录为 `dashboard/lib/data/resources.json`，随每次归档保留；资源不会因存在公开链接而获得质量加分，也未安装、运行或复现。当前资源及强化学习纠错 QEC Lab Demo 的说明见 [配套资源记录](references/paper-resources.md)。

按[飞书参考文献](references/README.md)补入中性原子实验方向，默认也收录重排、成像与控制流水线等**中性原子平台工程**，明确标为“非 AI”，相关性权重低于 AI 主线。只需要 AI 论文时设置 `"include_platform_engineering": false`。冷原子实验可以不含 quantum 一词；光镊研究需要明确原子语境，避免泛生物光镊论文混入。

## 快速开始

需要 Python 3.10+。无 pip 依赖；有系统 `curl` 时优先使用它处理代理和 TLS，否则使用 Python urllib。保留证书校验。

```bash
cp config.example.json config.json
cp .env.example .env
python3 -m quantum_digest preview
```

日报在 `output/` 下生成 Markdown 和 JSON 文件，每次运行单独归档。`preview` 不发送、不标记已推送；若主动启用摘要模型，预览也会调用 API 并产生相应费用。

默认使用 [arXiv 官方 RSS](https://info.arxiv.org/help/rss.html) 的 `quant-ph`、`physics.atom-ph`、`physics.optics`、`cond-mat.quant-gas` 最新公告，跨分类按 arXiv ID 去重。日报标注源更新时间；过滤替换版本，超过4天未更新会报错。任何分类抓取失败都会停止，不把不完整结果冒充完整日报。RSS 不提供最近一周的完整历史回溯；首次启动和任务停机期间的缺口需要切换 API 补抓。

需要首次回溯时，在 `config.json` 设置 `"source": "api"`、`"lookback_days": 7`，使用 [arXiv API](https://info.arxiv.org/help/api/user-manual.html)。API 与 RSS 共用 `rss_categories` 分类配置，查询也包含已启用的 QML / 平台工程入口，分页间隔至少3秒。候选超过上限会明确报错。API 故障会报错，不会用旧数据生成“今日无论文”的通知。日常运行建议 RSS。

上面的 Python 日报命令仍只使用 arXiv。域名看板另外接入 Crossref 期刊/会议检索和四个 Nature 系列官方公告，范围见前文；其他期刊与会议不保证完整覆盖。学位论文不收录看板和日报，原飞书清单中的 4 条仅保留溯源。[参考目录](references/README.md)保存24条文献、核对范围、链接修正和指标解读注意事项。

## 推送渠道

在 `config.json` 设置 `channel`，在本机 `.env` 填写对应字段。密钥文件及运行数据已加入 `.gitignore`；不要把密钥贴到聊天或提交到仓库。

| channel | 配置 |
| --- | --- |
| `feishu` | `PAPER_WEBHOOK_URL`；开启签名校验时填写 `FEISHU_SECRET`。使用[飞书自定义机器人](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot)。 |
| `wecom` | `PAPER_WEBHOOK_URL`，使用[企业微信群机器人](https://developer.work.weixin.qq.com/document/path/91770)。不支持个人微信机器人。 |
| `email` | `SMTP_HOST`、`SMTP_PORT`（默认465，隐式TLS）、`SMTP_USER`、`SMTP_PASSWORD`、`MAIL_FROM`、`MAIL_TO`。使用邮箱授权码。 |

```bash
# 这条命令会真正向已配置的目标发送论文
python3 -m quantum_digest send
```

默认每次最多5篇；飞书/企业微信按论文分条，超长内容按 UTF-8 字节拆分。机器人 HTTP 200 仍需业务成功回执。每个目标独立记录成功推送；版本更新不重复通知；超过上限的论文保留待发。程序崩溃或网络中断发生在远端成功、本地记账之前时，重试可能重复发送，不能保证严格恰好一次。没有新论文时不发空消息。

## 中文摘要（可选）

默认不调用模型，显示研究方向、匹配依据、英文原文摘要、作者、日期、论文/PDF链接，以及作者在摘要或 comment 明确给出的代码仓库链接。不会猜测代码地址。

启用时在 `.env` 配置 `OPENAI_API_KEY`，在 `config.json` 设置 `"summarize": true` 和你可用的 `model`。使用 OpenAI [Responses API 的结构化输出](https://developers.openai.com/api/docs/guides/structured-outputs)，`api_base` 默认为官方地址。模型必须支持该接口和严格 JSON Schema；其他服务不一定兼容。

每篇生成中文标题、两句摘要、方法与贡献、验证证据、局限，并明确注明只读了标题与摘要。会缓存模型结果。模型失败、拒绝或输出不完整时停止本次发送；不编造摘要。启用后按 API 账户计费，不使用 ChatGPT 订阅额度。摘要尚未接入全文/PDF分析，也不会执行论文实验。

## 每天自动运行

默认时间是北京时间09:00。**代码交付不代表定时推送已启用**：需要先配置接收渠道并成功发送一次，再安装定时任务。这里的“自动实验”是订阅主题，不是自动运行实验。

macOS（电脑时区必须与 `timezone` 一致，任务按电脑本地时间执行）：

```bash
python3 -m quantum_digest schedule
# 上一步只在本项目生成 plist。下面两步才安装并启用。
cp output/local.quantum-ai-paper-digest.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/local.quantum-ai-paper-digest.plist
```

停用：

```bash
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/local.quantum-ai-paper-digest.plist
```

Python 可执行文件、项目路径写入 plist；不要移动后继续使用旧任务。日志在 `data/scheduler*.log`。关机或未登录时无法发送；休眠错过的任务由 macOS 唤醒后处理。如果需要全天稳定运行，部署在常开服务器。

Linux cron 示例（用绝对路径替换；确认 cron 的时区，服务器不一定支持 `CRON_TZ`）：

```cron
CRON_TZ=Asia/Shanghai
0 9 * * * cd /absolute/project/path && /usr/bin/python3 -m quantum_digest send >> data/scheduler.log 2>&1
```

不要同时启用多套调度器。进程锁防止同一目录下并发发送。推送失败会返回非零退出码；当前版本需要查看日志发现故障，未接入独立告警。

## 验证

```bash
python3 -m unittest discover -s tests -v
node --test tests/admission.test.mjs tests/dashboard_screening.test.mjs tests/publications.test.mjs
```

覆盖主题过滤、多分类去重与失败、API 分类及选项、过期源拒绝、积压保留、部分发送失败重试、预览不记账、机器人回执、字节限制、模型失败不缓存。跨语言回归还使用同一组收录边界样例，核对默认及显式选项、学位论文声明、相邻领域和各源适配器。主题回归包含10条真实参考论文的标题和短摘要摘录，保存在 `references/papers.json`；其余边界用例为合成数据。摘录回归只能说明这些样本通过，不能据此报告全网召回率或精确率。

也可只做离线链路检查：

```bash
python3 -m quantum_digest preview --feed /path/to/downloaded.atom
```

这会标记为离线预览，不能冒充最新论文。实发、真实模型调用和系统定时任务需要各自配置后单独验证。
