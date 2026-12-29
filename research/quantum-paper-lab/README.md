# Quantum Paper Lab

复用已有项目，逐篇接入量子计算与 AI 论文。总仓库管理论文、源码关系和方向版本；五个方向使用独立 Git 仓库，通过 submodule 固定提交。各方向只补任务环境、构建适配和评测接口，算法优先复用现成工程。

![三条阅读路线分别追踪测量记录怎样变成控制动作、经典样本怎样经过量子电路得到预测，以及原子态怎样借光子传到远端。](docs/assets/research-reading-map.svg)

[五个实验方向的关系图](docs/RESEARCH_MAP.md) · [AI × 量子计算书目](docs/AI_QUANTUM_PAPERS.md) · [量子机器学习论文](docs/AI_QUANTUM_PAPERS.md#量子机器学习) · [Kimble 时间线与物理机制](docs/KIMBLE_VISUAL_GUIDE.md)

[Anteneh 的量子参数估计](directions/imaging-readout/ENSEMBLE_SEEDS_COMPARISON.md)仍为部分复现。图 5 重新选模八次，七次完成配对。四次集成在多数失谐点更准，七次的平均误差却都高于单网。另一次训练失败。

[Miao 等的四元神经解码](directions/qec/MIAO_BP4_COMPARISON.md)部分复现。1% 噪声下，两个短码增加校验后，用 6 轮达到普通 32 轮约 1/250 和 1/615 的帧错误率。训练能更好地利用简并性，但码距 10、4.5% 噪声下，18 轮神经解码的错误率高于优化基线。

[Chongder 的旋转表面码神经解码](directions/qec/CONFIDENCE_GATE_COMPARISON.md)部分复现。五次重训均支持低置信度时转交能减少错误。固定到原文的 3,093 次转交后，五个模型在各自五万条独立测试上错 552–1,022 次，原表为 94 次。

[Jarapla 与 Gundu 的重复码神经解码](directions/qec/REPETITION_NEURAL_COMPARISON.md)按五轮重复码重训 157 个模型，核心仿真完整复现（含推断设置，作者未确认）。四档码距下匹配平均都胜过三个网络。d=3 全分布复核也得到同一方向。批量计时在 d=5 不稳定。

[Arlt 等的非局域光子门](directions/control/NONLOCAL_GATES_COMPARISON.md)中，13 张图的 90 个基输入全部符合。若只固定光子总数，8 张图仍可能让多个光子走同一路。一般串接的筛选条件未决，整篇部分复现。

[Anteneh 图 5a 的多数档对照](docs/SIMULATION_PROGRESS.md#12-月-28-日晚的五篇核对)中，作者集成在留出测试的 40 档中赢了 33 档，三组重训分别赢了 17、17、13 档。第三组即使计入测试抽样误差也未过半，整篇仍为部分复现。

[12 月 28 日凌晨的八篇对照](docs/SIMULATION_PROGRESS.md#12-月-28-日凌晨的八篇对照)均为已有部分复现的续算。Schuld 的五阶串行电路可达到近零误差，固定预算训练仍未稳定达到原图水平。Wise 逐条校准 T₂ 后，δ 误差仍为 67.455%。Liu–Poulin 的 BP 双侧失败率为 7.06619%，旧训练的漏检和计数口径已更正。

[Tacchino 等 v1 的量子感知机与二值图案识别](directions/control/TACCHINO_PERCEPTRON_COMPARISON.md)。预印本核心仿真完整复现。图 4 的八个样本和全部 65,536 个输入的分类都符合，十字和反色共有 274 个正例。图 3d 柱高只通过 216/256，128 个概率恰为 0.25，反驳正文的严格小于。附加采样解释含推断设置，作者未确认。期刊版的训练另列。

[Schuld 等的量子模型数据编码与频谱](directions/control/SCHULD_ENCODING_COMPARISON.md)。新增部分复现。单次编码只拟合匹配的一阶目标。重复五次后，串行和并行都有五阶频率。原图两条曲线的均方根误差约为 0.02221、0.02682，固定末步的五次训练中位数为 0.15978、0.02241。另取 100 个种子，串行 22 次、并行 73 次达到 0.05 以内。

[Yan 图 3a 的两个码距与两档训练规模](directions/qec/YAN_MLP_SCALE_D5_COMPARISON.md)。码距 3 的两档均值跨过了匹配，码距 5 的两档都未跨过。码距 5 的 Large MLP 从十万条扩到五十万条，选模错误率均值从 8.86933% 降到 3.24400%，分别比原图高 1.35265、0.67611 个百分点。独立测试从 9.24200% 降至 3.38533%，仍高于匹配的 1.46800%。

[Yan 图 3a 的 Large MLP 同架构扩样](directions/qec/YAN_MLP_SCALE_COMPARISON.md)。码距 3 从 10 万条扩到 50 万条，三次选模错误率均值由 1.83000% 降到 1.55267%，匹配为 1.67000%。独立测试由 1.78667% 降到 1.52867%，匹配为 1.59000%。按全信道加权，平均错误率由 1.82384% 降至 1.61314%，匹配为 1.71751%。

[Yan 图 3a 的历史网络和查表对照](directions/qec/YAN_LOOKUP_COMPARISON.md)。十万条训练后，三份历史网络在已见输入上比匹配少错 0.01376 个百分点，在未见输入上多错 0.13941 个百分点，合计多错 0.12565 个百分点。查表在未见或平票时采用匹配，50 万条的 32 组均胜过匹配。默认输出 0 时全部落后。

[磁光阱图 5a 的参考动作与奖励归一化](directions/control/MOT_REFERENCE_COMPARISON.md)。替换模式 +0.82 的冻结末态奖励比为 0.22836，参考动作补偿漂移后为 0.99377，原图为 0.95752。−0.82 同一规则下为 0.58521，原图为 1.02565。分母的选法仍待确认。

[磁光阱末段奖励的期望上界](directions/control/MOT_EXPECTATION_COMPARISON.md)。图 5a 慢档同时覆盖图例 0.33 Γ 与推断的 2 MHz 两种速率。相对本地无漂移末态，四个期望奖励比上界为 0.231 至 0.552，原图末点高度比约 0.941 至 0.944。期望之比限于本地参照及假设的偏移分布，不能判定单次样本比值。

[磁光阱图 5a 慢漂移与末步冷却](directions/control/MOT_SLOW_COMPARISON.md)。慢漂移替换模式 +0.33 和 −0.33 的最低奖励比为 0.02075、0.05245，原图约 0.82186、0.72276。负向第 88,000 回合窗口仅恢复末步冷却，奖励由 0.525 升至 8.223。四个慢档均未达到原图最低水平。末步干预仅解释 32 个回合。

[磁光阱快漂移下初训与末态策略的配对评估](directions/control/MOT_ADAPTATION_COMPARISON.md)。八组末态策略均优于初训，奖励为无漂移组的 1.82% 至 24.36%。与知道漂移终值的固定动作相比，胜两组、负五组，另一组逐回合相同。补充评估限于种子 42 的冻结策略。

[Fujii 与 Nakajima 图 4c 的时间曲线与表 II](directions/control/FUJII_LAG_COMPARISON.md)。延迟 17 的案例 2 和 4，仅用前半段时间曲线得到的全段 NMSE 下界为 0.03351 和 0.02557，超过表 II 的 0.025 和 0.017。原图重算，假定各坐标误差不超过 0.002。图表取例和计分是否一致仍未决。

[磁光阱图 5a 的回合计数和漂移单位](directions/control/MOT_TIMING_COMPARISON.md)。图 5a 的 4,226 个奖励路径端点全部与从第 1,200 回合起每 210 回合一个位置相容。按图例给出的漂移速率通过 587/973 点，按整数 MHz 推断通过 971/973 点。原图推断，作者未确认。只对照时间轴、输入和原有初训形状，未按新推断重训。

[Eisert 等的机械链开关与远端纠缠](directions/control/EISERT_SWITCH_COMPARISON.md)。部分复现。图 1 无损曲线通过 2,695/2,700 点，按共同纵轴比例推断可通过全部。图 2 取第一个局部峰通过 0/100。c=0.1 的无限链在 n=504 仍有 0.000002091 的正峰。

[磁光阱快漂移后的装载和冷却限制](directions/control/MOT_LIMITS_COMPARISON.md)。图 5a 快漂移停止后，末点高度比原图 0.958–1.026，实算奖励比 0.018–0.261。固定末窗偏移和装载噪声，八组上界 0.036–0.310。正向漂移限制冷却，负向漂移限制装载。

[HHPW 低空间开销魔态蒸馏](directions/qec/HHPW_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 5.1 九种电路的 27 项资源和阶数、9 项首项系数均与附表相符，曲线 53/54 点通过。协议 23 的最高噪声点 4.2710×10⁻⁹ 对原图 2.7939×10⁻⁹，重复十批仍超差。

[Dür 等的量子中继器、纯化资源与等待时间](directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md)。部分复现。图 4、7、8 的 229 点均通过。按图注图 12 通过 83/200，取 p₂²=0.95 后通过 200/200。第 12 页 A、B 四个时间及 C 两个额外槽数符合。含推断设置，作者未确认。

[Verstraete 等的四比特九族与混合三缠结](directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md)。部分复现。九个显式映射及四个代表态的 40 个偏迹指标均符合。按印刷式，九族 Jordan 块符合 8/9，G 的零三缠结分解通过 0/12。按超行列式求根后通过 12/12。

[Gutiérrez 等的逐门噪声与 Steane 码伪阈值](directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)。部分复现。表 VI 相干 Z 的三次、四次标度符合。系数原文 558、7870，本次 168、4067.125。表 XII 的失真、距离阈值原文 7.92、39.8 毫弧度，本次 11.016、60.673。含推断设置，作者未确认。

[Lewenstein 等的纠缠见证优化](directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md)。完整复现（横坐标网格为推断设置，作者未确认）。50 档各有 8 个独立零积态。图 1、2 的 200 个值全过 1 pt 和 0.15 pt，最大差 0.09856 pt 以内。两种容噪量同时在 b=0.27 取网格峰值 0.00346374 和 0.00357692。 一般随机秩三投影未算。

[Dennis 等的拓扑量子存储](directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md)。完整复现，限 v1 自身数值。按原连通常数支持 1.14% 充分条件。五个尺寸各 6000 次，时空最短链失败 64、12、2、0、0 次。约 11% 来自引文，熵零点在所引误差范围外。

[Volya 与 Zelevinsky 的开放多体系统超辐射相变](directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md)。部分复现。图 5 两种间距都分出 35 个快态和 35 个慢态。图 6 重现有效占据数越界。图 7 间距 50 时原图升高 84.18 个百分点，32 个样本只升高 39.48–62.35 个百分点。

[AGP 距离三纠错码的阈值与辅助态制备](directions/qec/AGP_THRESHOLD_COMPARISON.md)。完整仿真复现（含推断设置，作者未确认）。三张矩阵 84 格按印刷精度吻合。CNOT 和辅助态分别为 35235、2330 对，定理 3 的下界成立。式 (35) 的倒数比式 (36) 低 5.71×10⁻¹⁰，旧临界率容差 1/4。

[Knill、Laflamme 与 Zurek 的级联容错阈值](directions/qec/KLZ_THRESHOLDS_COMPARISON.md)。完整仿真复现。17 个计数和 4 个保守阈值按显示精度相符。32 种误差共轭保持封闭。表 II 严格相等 7/9，允许相位 8/9，图 1 下半 8/16 列符合。

[Macchiavello 的 Bell 态纯化与收敛域](directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md)。完整复现。6,160 个过半初态全部收敛。图 1 按原初值 0/22，事后推断初值 22/22，作者未确认。式 (7) 存在取等边，式 (9) 驻点为鞍点。

[Douglas 等的光子晶体冷原子多体模型](directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md)。部分复现。图 2 的 11,175 个折点和图 3 主图的 380 个归一化形状点吻合。图 3 绝对值按 5、4.56 MHz 只通过 47、61 点。由原图重建 60 个修正后的 FDTD 点。

[Asenjo-Garcia 等的准一维原子与光相互作用](directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 3 规则反射 456/456，图 5 透明窗口 667/667。图 6 无耦合第一原子点线仅过 24/66，图 7 按共振处衰减率时四线吻合。

[Murao 等的多粒子纠缠纯化](directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md)。部分复现。表 I 的 5 个门槛按首个达标格重现，图 2 两路通过 20/20、19/20。三粒子 f=0.51 时直接效率 0.032696，低于间接的 0.034006。四至六粒子 60 点归一化效率均为直接较高。

[Opatrný、Kurizki 与 Welsch 的减光子传态](directions/control/OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md)。完整复现（含推断设置，作者未确认）。减光子后平均保真度上升 0.09585，条纹可见度上升 20.51 个百分点。原文四个绝对值的严格判据均未过。

[Sørensen 与 Mølmer 的热运动离子纠缠门](directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 3 的 3920 点与图 5 两条解析线 348 点通过。非共振修正把后段均方根差从 0.03204 降至 0.01638。图 4、5 实线仍有逐点偏差。

[Cirac 等的噪声信道分布式相位估计](directions/control/CIRAC_DISTRIBUTED_QC_COMPARISON.md)。完整复现（含推断设置，作者未确认）。理想阈值 11、93。式 (27) 互推通过 122 个点，退相位使优势区间上端从 966.70 降至 798.24。图 3 实际纯化参数未知。

[Adesso、Serafini 与 Illuminati 的连续变量极值纠缠](directions/control/ADESSO_EXTREMAL_ENTANGLEMENT_COMPARISON.md)。部分复现。图 9 的 421 个顶点全部吻合。两族在 p=3、4 换序，但 p=4 的内部态比两端高 0.000031355 nat。图 2 仅 26/106 通过。

[Adesso 与 Illuminati 的高斯纠缠度量与负性排序](directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md)。完整复现（含推断设置，作者未确认）。式 (39) 字面仅 145/955 通过，按式 (37) 确定分支后 955 组吻合。严格反转 89 点。百万组均未越界，另有 50 组凸性反例。

[Wolf 等的高斯形成纠缠与光纤传输](directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md)。完整复现（含推断设置，作者未确认）。32 组混态的联合上下界吻合。两个温度下 60 组正长度排序符合，τ=1 在 0.055533 反超。图 4 通过 784 点。图 2 非对称线仅 1/31 点在线宽内。

[Fiurášek 的高斯变换与双副本蒸馏](directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md)。完整复现。192 组固定输入的反馈与条件协方差一致，96 组双副本分步与直接映射吻合。六类输入保留一对就能达到对数负性上界，最大差 1.45×10⁻¹⁵ 比特。

[Osborne 与 Nielsen 的量子相变和热纠缠](directions/control/OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md)。完整复现（含推断设置，作者未确认）。单点纠缠与次近邻峰在 λ=1，最近邻峰在 0.795986。λ=1.4 时升温使并发度从 0.072162 升至 0.079248。两张热图直接读轴通过 719/1200 点，统一换算后全部符合。

[Browne 等的高斯化与蒸馏](directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md)。部分复现。两版图 2、3 和 v5 图 4 吻合，含推断设置，作者未确认。v1 增益峰位置 λ=0.411760，高度超差。归一化态收敛有反例。

[Dell’Anno 等的非高斯传态与资源性质](directions/control/DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md)。完整复现。单光子相对双模真空的增益最高 53.709%。五种输入与减光子的交点均在原文区间内。等权 Bell 态在相干输入 r=0.5 时输给减光子态。

[Cochrane 等的条件传态](directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 4–8 的增益、相位和与数差曲线均吻合。减光子单独超过 2/3 的区间为 (0.18158038, 1/3]，左端为近似值。成功率与奇猫态保留差异。

[Adesso 与 Illuminati 的最优传态](directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md)。部分复现。图 1 九条曲线的 304 个顶点在横纵各 5 单位内。三模混态 n₁=1、n₂=2、r=0.25 有真正三方纠缠，论文网络的最优保真度为 0.498671，未超过 0.5。

[Adesso 等的多模纠缠标度](directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)。完整复现。图 1 六条曲线的 256 个折点和图 2 的 16 根可测柱均吻合。总模数增大时，双模纠缠趋于零，丢掉一模后的纠缠在 b=1.5 时趋于 0.632227 nat。

[Parker、Bose 与 Plenio 的猫态交换](directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md)仍为部分复现。图 1、2、4 的 856 个点吻合。图 5 按门定义积分，正增益从原图 32 个格点变为 26 个。去掉相位里的 h 能重现图线，但该改法与测量定义不一致。

[Ralph 与 Huntington 的密集编码](directions/control/RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 2–3 的 8523 个线段中心均吻合。n=5 时，0.48、0.33 都是两位小数下严格获胜的最大方差。连续上界仍比原文约数高 0.006446、0.005289，超出原 ±0.005。

[Vedral 与 Plenio 的纠缠度量](directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md)仍为部分复现。例 1–4 的十个原输入在全部双量子比特可分态上优化，相对熵最大差 1.46×10⁻⁹ nat。图 2 的 482 个折点均吻合。最大纠缠态按定义得到 0.585786，式 (42) 给 1。

[Kitaev 量子线](directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md)由部分转为完整仿真复现。链长从 10 站增至 11 站时，两种宇称的能量差反而增大到约 19.87 倍。分离振荡后，四个区间的衰减长度都符合原式。

[Wootters 的最优分解](directions/control/WOOTTERS_EOF_COMPARISON.md)由部分转为完整仿真复现，18 个输入的平均纠缠与闭式最大相差 3.37×10⁻¹⁵ bit。[Sivak 图 5c](directions/qec/SIVAK_JOINT_SWEEP_COMPARISON.md)的五种底噪和灵敏度组合均未达到原图学习速度，仍为部分复现。

[Schuld 等的量子干涉分类器](directions/control/SCHULD_POPULATION_COMPARISON.md)仍为部分复现。期刊表 2 说 Iris 第 2、3 类的错误率从 7% 降至零。固定全体标准化，等概率抽取测试集，先做二阶映射使平均错误率提高约 2.01–2.05 个百分点。

[Sanders 等的微波 SNAP 控制](directions/control/SNAP_SEEDS_COMPARISON.md)维持初版完整仿真复现。固定五个训练种子后，4–8 位的 20 次相邻比较都降低了门误差。4 位均值为 0.008267，仍有一次高于 0.01。位宽与保真度定义含推断，作者未确认。

[Lahiri 与 Marquardt 的容错电路](directions/qec/LAHIRI_TOOLS_COMPARISON.md)仍为部分复现。作者七次搜索的末代，三项容错代价都为零时，工具组电路浅 4–18 层。独立仿真确认其中一条 20 层电路通过 670 种单故障检查，未独立重跑智能体搜索。

[Schier 等的离子搬运](directions/compilation/RLIONS_DEADLINE_COMPARISON.md)仍为部分复现。表 II 的 100 道 6 比特电路中，有 60 道连最快的搜索批次也赶不上同题启发式。给每题至少 1 秒后，5,000 次重排都能按时交出更短方案。50 比特的限时降幅仍未知。

[Anteneh 的量子参数估计](directions/imaging-readout/ENSEMBLE_HOLDOUT_COMPARISON.md)仍为部分复现。用 40 万条新轨迹测试，作者集成在 40 个失谐点中有 33 个更准。三组重训均能在多数点抵抗标签噪声，胜过单网的却只有 17、17、13 个点。

[Fujii 与 Nakajima 的量子储备池](directions/control/FUJII_PHASE_COMPARISON.md)仍为部分复现。图 4c 的混沌案例中，未越界的六量子位模型画出了外轮廓，但漏掉目标经过的部分区域。

[Nie 等的 GHZ4](directions/control/GHZ_POLICY_COMPARISON.md)在互换整条动作后，五批保真度差的区间都含零。[Lee 与 Chae 的光镊重排](directions/rearrangement/PPO_POLICY_COMPARISON.md)按最大概率选动作时四支都未成功，改为抽样后，均匀随机也能完成 973/1,000 例。两篇仍缺原训练设置。[Sivak 等的纠错训练](directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md)在先导组逐码距保持参数越多学习越慢，固定灵敏度组出现反向结果，仍为部分复现。

[五篇量子计算与 AI 论文的重判](docs/AI_REVIEW_20261221.md)均保留部分复现。Hu 的 BB144 网络在指定噪声下错误率约为基线的 1/19.60，但跨尺寸阈值排序反转。Anteneh 的集成模型两次重训在全部 40 档满足抗噪要求，三次均未在多数点胜过单网。

[Kuzmanović 等，抗失谐量子门](directions/control/ROBUST_QUTRIT_COMPARISON.md)仍为部分复现。旧计分把六段不连续的频点合成 45.4 MHz，现已更正。三能级续训后，论文给出的区间内仅 51/384 个采样点超过 99%。

[Schier 等，强化学习离子搬运](directions/compilation/RLIONS_QV_COMPARISON.md#50-比特的限时实测)仍为部分复现。50 比特的 100 题上，本地学习组全部按时完成，比原文启发式少走 13.226%，冻结权重后少走 11.875%。作者 RLIonS 最终方案少走 36.286%，其限时降幅未知。

[Anteneh，量子参数估计](directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md)按 v4 重做 9 组模型搜索。作者权重重现图 9 的 40 个点。时间抖动下 2 组集成优于单网，1 组训练失败。标签噪声下 3 组平均误差均为单网更低。仍为部分复现。

[Peters 等，单原子冷却](directions/control/PETERS_V1_COMPARISON.md)初版按核心结论计入完整复现。沿用 76.8 万回合，图 4 仿真网络在 30 个可比点上均比微分器冷却更快。光子数扫描的平均留存率低 0.91 个百分点，原图低 1.31 个百分点。两侧峰值阻尼约为微分器的两倍。

[文档导航](docs/README.md) · [公共代码结构](docs/ARCHITECTURE.md) · [源码目录](docs/CODE_INDEX.md)

论文复现以**仿真**为范围。每篇按原文的物理模型、方法、基线、主指标、训练预算和结果选取规则报告进展。用作者实验数据做的离线重算单独列出。[实现问题记录](docs/IMPLEMENTATION_ISSUES.md)

Kimble 专题新增[2009 非经典光讲稿](docs/kimble/neoclassical-light-2009.md)，并补全[2005 光子阻塞实验](docs/kimble/blockade-experiment-2005.md)的三幅原图与四页补充材料。此前的[1995 条件相移](docs/kimble/conditional-phase-shifts-1995.md)可与阻塞实验连读。文件获取情况见[全文清单](references/kimble/FULLTEXT_STATUS.md)。

Agent 先读[阅读与数据指南](docs/AGENT_GUIDE.md)，用[机器可读知识索引](catalog/knowledge.json)按主题找文档、论文、实现与运行。[中性原子解码研究](docs/NEUTRAL_ATOM_DECODING.md)整理丢失信息、神经集成、传统基线与作者数据的关系；[作者解码重算报告](directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)给出归档权重推理结果，并区分正式版配置与尚未重建的训练、MLE 求解过程。

[中性原子学习路线](docs/NEUTRAL_ATOM_LEARNING.md)串起光镊、冷却、里德堡门以及[噪声与纠错](docs/NEUTRAL_ATOM_NOISE_QEC.md)，附原文与官方教程；[门指标与比较方法](docs/QUANTUM_GATE_METRICS.md)解释保真度、泄漏及论文基线。[研究知识库](docs/KNOWLEDGE_BASE.md)总结已有工作并连接资料与实现，[实现问题记录](docs/IMPLEMENTATION_ISSUES.md)按论文记录失败结果、方法差异与缺少条件。

## 当前内容

- [Sivak 图 5c 的小参数训练](directions/qec/SIVAK_SENSITIVITY_COMPARISON.md)。码距 3、5、7 下，先导训练每门 1、10 个参数的学习速度分别比图 5c 红线低 29.85%、29.75%，沿用的 30 参数组低 1.28%。
- [BDSW 五对纠错搜索为什么会越跑越短](directions/qec/BDSW_FIRST_HIT_COMPARISON.md)。第 6.3 节最短电路为 11 步、6 个 BXOR。长批预计出现 53.73 次该成本，已有记录中出现 60 次，最终选中 9 步、6 个 BXOR，差 −2 步、0 个 BXOR。
- [图 5 和图 6 能用同一档泵浦解释吗？](directions/control/BROADBAND_PUMP_COMPARISON.md)。图 5、6 按标称泵浦通过 10/10 个峰值和 1/10 个连续带宽。允许同档共用一个未舍入的泵浦时，前三档相容，0.6 和 1 两档无解。
- [Fern 等七位 CSS 码为何第一步下降后仍能收敛](directions/qec/FERN_SOURCE_COMPARISON.md)。取原文系数 7 时，七档首分量都先下降，在第 14 至 107 级达到目标。按原半末位判据通过 4/9 项。
- [宽带传态的两幅图能否共用泵浦和带宽阈值？](directions/control/BROADBAND_JOINT_COMPARISON.md)。两图峰值通过 10/10，按 F=0.51 连续求带宽通过 1/10。即使各档可自选阈值，末两档的图 5 带宽仍分别至少差 0.193596 和 0.338742 才能进入原容差。
- [MEK 正式刊版的图 6 与表 1](directions/qec/MEK_JOURNAL_COMPARISON.md)。刊版图 5、6 的 1,638 个点和图 7 的 28 项读数达标。图 6 的 AA、AAAA 在横纵各放宽半个线宽后仍与表 1 舍入区间分离。
- [中性原子门图 3 的离散光场与波形高度](directions/control/NEUTRAL_BATH_COMPARISON.md)。按输入波形推断的 1,024 点平方和归一，图 3A 四条反射的绝对高度符合 3,833/3,833 点。离散外场下，正文的耦合敏感性达标，图 3B 的八个保真度仍偏低。
- [宽带传态的十个带宽能从期刊图上分辨吗？](directions/control/BROADBAND_JOURNAL_COMPARISON.md)。图 5–7 共 25 个可见的连续带宽和 7 个可见的正文约数均与期刊笔画相容，每图共用一套刻度。十个标称频带内的保真度均至少为 0.51。
- [Fern 等的级联纠错码，临界值两侧的收敛结果](directions/qec/FERN_THRESHOLDS_COMPARISON.md)。七个阈值两侧的收敛方向均符合。等轴时 15 位码门槛 0.850432423，25 位码为 0.916208433。四阶系数末档与原式差 −1.62×10⁻¹¹。
- [宽带传态的两幅图与频率换算](directions/control/BROADBAND_SPECTRA_COMPARISON.md)。图 5–7 的 30 个频带端点均与解析根相差不到 2.17×10⁻¹³。十个正文带宽按 ±0.05 通过 1 个。即使共调频率倍率和保真度阈值，最大误差也至少有 0.10805652。
- [Sivak 图 5c 的筛选阈值与规模效应](directions/qec/SIVAK_TRANSFER_COMPARISON.md)固定在第 220–330 轮时，按式 (8) 重算的原图学习速度下降 5.536%，本地下降 4.780%，相差 +0.756 个百分点。
- [AtomMovr 图 3 与表 1 的三种算法排序](directions/rearrangement/ATOMMOVR_ORDER_COMPARISON.md)三种算法的标度指数为 1.46303、1.25097 和 0.84779，分别比表 1 高 0.01303、低 0.00903 和高 0.00779。2,000 次配对重抽样中排序均未变。
- [Winklmann 图 6、7、10 的成像方差](directions/imaging-readout/DETECTION_EXCESS_COMPARISON.md)81×81 窗口下的空位方差可以用同一常数校正，但要同时解释占据方差，最小偏差仍达原图半线宽的 2.213 倍。

- [Deutsch 图 2 与近边界的提纯倍率](directions/qec/DEJMPS_POOLS_COMPARISON.md)图 2 的 11 点均达标。初始保真度从 0.50 到 0.55 时，全部整数池的倍率至多 793.425，比正文约千倍的中心值至少低 206.575。
- [Duan、Wang 与 Kimble 图 3D 的相位与损失](directions/control/NEUTRAL_CONTINUUM_COMPARISON.md)原图 8 点都在解析下界之下。时变双原子的原图值为 0.075154，损失至少为 0.097476。改变初相位分布无法消除差异。

- [Zhou 等图 3 的单光子贝叶斯读出](directions/imaging-readout/ZHOU_EM_COMPARISON.md)按图注取六个时点，25、12.5 和 6 ms 的平均保真度分别为 99.7766%、99.1400% 和 98.8748%，均达到印刷精度。11 列后验最大总变差为 4.56×10⁻⁹。
- [Peters 修订图 4d 的控制器运算量](directions/control/PETERS_OPERATIONS_COMPARISON.md)按作者分项重建的粒子滤波核心为 39,893,504 次，与表相同。计入逐步更新的噪声后，Kalman 为 336 次，比图中估算少 70 次。

[GraphQEC 表 1 全部颜色码](directions/qec/GRAPHQEC_NETWORKS_COMPARISON.md)采用作者首发模型。网络列通过 5/5 个码距，三种解码器共通过 15/15 项。网络错误率在 5 个码距上低于两个基线。

- [Zhou 等图 4 的三组 Ramsey 干涉曲线](directions/imaging-readout/ZHOU_RAMSEY_COMPARISON.md)等权拟合的相干时间分别为 6.42956、7.00164、6.83399 ms。连同三个频率，6 项都与原文印刷精度相符。
- [猫码两层之间的综合征信息](directions/qec/CAT_SYNDROMES_COMPARISON.md)完整信息下 5×3 和 5×5 均吻合。3×5 的阈值为 0.809748，比注 [36] 低 0.001372，逐块合并重量无法同时解释三项。
- [Duan 与 Kimble 图 2 的偏振选择和总成功率](directions/control/DUAN_DETECTOR_COMPARISON.md)原阈值探测给出正确的总成功率，但 17 项联合概率都超差。数分辨加随机筛选能同时还原两个印刷公式，五原子纠缠概率仍比正文低 0.00001558。

- [鲁棒量子门图 6 的驱动相位与波形误差](directions/control/ROBUST_AREA_COMPARISON.md)固定波形通过 59/179 点，共同调整相位至多 62 点，逐条独立调整至多 94 点。
- [Kimble 图 4 虚线与两只滤波腔](directions/control/QND_PAIR_COMPARISON.md)原设计的频变角对固定角虚线只通过 10/117 点。固定 −π/4 入射后，7 个框内点便能排除任意两个无损滤波腔。
- [Sivak 图 5c 的码距效应](directions/qec/SIVAK_DISTANCES_COMPARISON.md)三档的散点斜率均随码距增大而总体下降。P=10 时，从码距 13 到 15 的变化随筛点而变，在 −6.43% 至 +2.56% 之间。

- [AtomMovr 图 5c 的规模效应](directions/rearrangement/ATOMMOVR_SCALE_COMPARISON.md)从 4 到 144 个位点，NaiveParHung 成功率本地下降 90.4 个百分点，原作下降 93.7 个百分点。两种算法的首末变化分别检验，基线的 Holm 校正 p=0.016。逐档 12 项校正后均未拒绝。
- [Lougovski 图 12 的完全可分混态](directions/control/W_COHORTS_COMPARISON.md)四个未决点中，R=0.3 和 0.4 与原图相容，R=0.1 排除。按输出端单臂损耗模型，九点合计三处相容、五处排除、一处未决。

- [Peters 图 4c 的幸存者与测试误差](directions/control/PETERS_SURVIVAL_COMPARISON.md)重训曲线仍有 97/100 点通过。三个超差点都以幸存者构成差异为主，初始时刻共同幸存者的能量差为零，全部幸存者相差 −12.022 μK。
- [Zen 图 21 两个面板的拟合权重](directions/qec/ZEN_WEIGHTS_COMPARISON.md)仅两条五比特电路各自存在可行正权。每种码的全连接与网格电路均无法共用一组权重匹配两个面板。
- [Zhou 图 3a 的 Rabi 频率和振幅](directions/imaging-readout/ZHOU_RABI_COMPARISON.md)200 ms 阈值组的频率为 24.964190 kHz，作者参数表为 24.964191 kHz，预印本为约 25.1 kHz。振幅 0.870782 符合正文约 0.87。
- [GraphQEC 表 1 的 BB144 网络首批解码](directions/qec/GRAPHQEC_BB144_COMPARISON.md)前 4,000 次有 12 次出错、51 个错位，每逻辑位每周期错误率为 0.000088628，论文为 0.0000955。

[GraphQEC 表 1 的 BB 码](directions/qec/GRAPHQEC_BB72_COMPARISON.md)BB72 网络的每位每周期错误率为 0.0015098，论文为 0.00153，按首发计数判为相容。BB144 基线的每位每周期错误率为 0.0018612，论文为 0.00174，按首发计数判为相容。BB72 基线仍超差。

[GraphQEC 表 1 两列基线](directions/qec/GRAPHQEC_BP_COMPARISON.md)补入码距 7、9、11 的 BP-OSD 解码。两列经典基线共通过 10/10 项。新增的三个 BP-OSD 错误率依次为 0.019011、0.017303、0.016022。

[Deutsch 图 2](directions/qec/DEJMPS_BELL_COMPARISON.md)重算 11 点，最大差 0.003530。双方固定十轮时，允许误差任意分配仍达不到正文提到的约千倍。 [CNN 表 1](directions/rearrangement/CNN_CONSISTENCY_COMPARISON.md)的四项百分数支持全网格计分。改换分母仍不足以复现准确率。

[MEK 图 8b](directions/qec/MEK_POSTSELECTION_COMPARISON.md)第三幅电路筛选后的理想输出相同，但接受率只有 1/4。[BDSW 五对码](directions/qec/BDSW_LOGICAL_COMPARISON.md)的 16 个非零恢复分支均相差同一次逻辑翻转。

GraphQEC 表 1 的[码距 3](directions/qec/GRAPHQEC_VERSIONS_COMPARISON.md)和[码距 5](directions/qec/GRAPHQEC_D5_COMPARISON.md)共六项均通过。图 S1 的匹配基线通过 69/70 点。[原子检测图 10、11](directions/imaging-readout/DETECTION_APERTURE_COMPARISON.md)在同一批图像上放大拟合窗口，八档合计少错 1,026 次。[Winklmann 图 4、5](directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md)按固定背景和剂量换算时间，从点扩散函数算出全部 72 个方差与 48 个误差率。原作者的背景约定仍待确认。[图 6–11](directions/imaging-readout/DETECTION_HALF_COMPARISON.md)仍有差异。[Kimble 图 5–9](directions/control/QND_ELLIPSES_COMPARISON.md)的投影谱与方程吻合。[两层猫码](directions/qec/CAT_CONCATENATED_COMPARISON.md)和[中性原子门](directions/control/NEUTRAL_SAMPLING_COMPARISON.md)仍有偏差。

[MEK 图 8](directions/qec/MEK_IDENTITIES_COMPARISON.md)的逻辑门等式成立，测量化简中的第三电路与相邻电路不等价。[Deutsch 式（11）](directions/qec/DEJMPS_CHSH_COMPARISON.md)新增混合态见证。另有 [Boozer 双偏振模型](directions/control/BOOZER_MODES_COMPARISON.md)的 99 个点和 [QRM](directions/rearrangement/QRM_SUPPLY_COMPARISON.md) 的 100 块原始初态对照。

[Zen 图 21](directions/qec/ZEN_SURFACE_LAYOUTS_COMPARISON.md)补齐九比特逻辑零态两种布局的比较。全连接的接受率和条件逻辑错误率共 40 点全部吻合。按图 8e 门序的网格有 4 个可辨点超差，另列两个作者候选和一像素的读图影响。

[AtomFlow 图 7](directions/rearrangement/ATOMFLOW_GRID_COMPARISON.md)从原图初态生成 38 条指令，中心 320 格全对。外围还有 27 处差异。[BDSW 表 3](directions/qec/BDSW_FRAMES_COMPARISON.md)换算公开实现的坐标后，全部 1,024 个错误的判定都与论文电路相同。

[Peters 冷却图 4](directions/control/PETERS_ENERGY_COMPARISON.md)补跑 30,000 个回合。按三种能量统计，大网络都排在原六种高温反馈控制器首位。[Sivak 图 5c](directions/qec/SIVAK_NONLINEAR_COMPARISON.md)的测量区间仍跨零。

[RLIonS 图 6](directions/compilation/RLIONS_SOURCE_COMPARISON.md)的 24 个均值和 48 个区间端点都在原容差内。[Kimble 干涉仪图 4](directions/control/QND_LAYER_COMPARISON.md)找到了能解释虚线的参数与图层变换，但按图注计算仍有 101 个顶点超差。

[双偏振腔的有限时延](directions/control/BIRNBAUM_DELAY_COMPARISON.md)在 79.993 ns 首次达到泊松值，正文约 80 ns。[图 5c 的逐轮回放](directions/rearrangement/ATOMMOVR_ROUNDS_COMPARISON.md)显示多给 30 轮只能挽回 2,076 次失败中的 19 次。

[并行重排图 5 的两万次模拟](directions/rearrangement/PPM_MARKERS_COMPARISON.md)按原图十个尺寸比较步数和位移。全部初态均完成装配，40 个均值中仍有 39 个超出辅助比较范围。

[Kimble 干涉仪图 4](directions/control/QND_SOURCE_COMPARISON.md)的中心振幅比为 0.31623，与正文约 0.32 一致。固定角降噪带宽按图读为 0.50583，公式给出 0.39317。[七篇论文的原图对照与排查方法](docs/REPRODUCTION_DIAGNOSIS.md#公式吻合后怎样查原图差距)

[图 8a 的 60 个原图标记与三种解码](directions/qec/ED8A_CORRELATED_COMPARISON.md)显示，降低逻辑错误率仍可能使码距比偏离论文。[AtomMovr 图 5c](directions/rearrangement/ATOMMOVR_TRANSPORT_COMPARISON.md)在六个规模下都找到了搬移距离相同、成败相反的初态。

[GraphQEC 图 S1 的码距 3 曲线](directions/qec/GRAPHQEC_COLOR_COMPARISON.md)用作者权重和 Concat-Matching 复现了 28 个点。表 1 的 BP-OSD 仍有偏差。

[宽带传态的耦合腔](directions/control/BROADBAND_CAVITY_COMPARISON.md)与图 5、7 的 626 个坐标吻合。[猫码图 7](directions/qec/CAT_NETWORK_COMPARISON.md)从逐门演化重现五比特阈值，[BDSW 图 12](directions/qec/BDSW_SHARING_COMPARISON.md)从密度矩阵重现按标签保留一半的结果。

[Kuzmanović 等的失谐鲁棒门族](directions/control/ROBUST_WAVEFORMS_COMPARISON.md)用图 6 的 11 组脉冲复算图 5。训练区内 748 个平方系数均落在原图线宽内，图 6 的不保真度曲线只吻合 59/179 个可读点。独立训练得到的平均不保真度比按图中波形重算的结果高。

[AlphaQubit 的三态读出仿真](directions/qec/ALPHA_READOUT_COMPARISON.md)与扩展数据图 2a 上图的 183 个密度折点吻合。下图按图注先验计算尚有 202 个后验读数超差。解码器训练未完成。

RLIonS 在[表 I 的 30 类电路](directions/compilation/RLIONS_MQT_COMPARISON.md)上平均少用 19.754% 的搬运步数。按已给定的动作仿真，[图 4–6 的 84 个均值和表 III](directions/compilation/RLIONS_QV_COMPARISON.md)吻合，未重训策略。

[Zen 图 10](directions/qec/ZEN_LAYOUTS_COMPARISON.md)的八种布局全部复现。[Peters 图 7](directions/control/PETERS_TRAINING_COMPARISON.md)的 106 个蓝点和标准误均吻合，九成奖励的时间取决于统计窗口。[Hu 等表 1](directions/qec/GRAPHQEC_STATISTICS_COMPARISON.md)的 19 项仿真计数重算与独立基线分列。[七篇论文的发现与修正](docs/REPRODUCTION_DIAGNOSIS.md#怎样从公开程序复核原图和统计量)

[W 态图 12](directions/control/W_TANGENT_COMPARISON.md)的 9 个待定点中，1 点在原容差内，4 点与输出端损耗模型不相容，另 4 点未决。[Zen 表 I](directions/qec/ZEN_SHOR_COMPARISON.md)中的 8 份带标签电路均支持第 IV 节逻辑轴。[Colmenarez 补图 S4](directions/qec/COLMENAREZ_MIRROR_COMPARISON.md)已核对全部 487 个标记。[七篇论文对照](docs/REPRODUCTION_DIAGNOSIS.md#如何区分原图差异与仿真假设)

[Zen 等图 9b](directions/qec/ZEN_GRID_COMPARISON.md)的 7 份二维网格电路中，有 2 份通过了全部 20 个点和低噪声倍率要求。[原图与复算](directions/qec/results/zen-grid-20261215/comparison.png)显示了它们与印刷门序的差异。另见[猫码图 8 的虚线端点](directions/qec/CAT_CAPS_COMPARISON.md)和[中性原子门的相位网格](directions/control/NEUTRAL_MOTION_GRID_COMPARISON.md)。

[解码器的求解分支](directions/qec/CMDA_PEELING_COMPARISON.md)解释了为什么同一个参数名会跑出不同算法。[GHZ4 测量反馈](directions/control/GHZ_FEEDBACK_COMPARISON.md)在两万条评估轨迹上得到 56.11%，原文为 99.79%。[本批复现经验](docs/REPRODUCTION_DIAGNOSIS.md#怎样查出算法读图和初值的差异)列出逐篇对照。

[在线解码](directions/qec/CMDA_ONLINE_COMPARISON.md)按六种条件跑完 180 万个评分窗口，严重突变下的误差下降幅度接近表 1，但绝对错误率仍高。另见[磁光阱反馈](directions/control/MOT_RESPONSE_COMPARISON.md)、[原子检测](directions/imaging-readout/DETECTION_JOINT_COMPARISON.md)和[复合脉冲](directions/control/ROBUST_JOINT_COMPARISON.md)。

[图 5c 同初态回放](directions/rearrangement/ATOMMOVR_PAIRS_COMPARISON.md)将双物种重排的失败分为空位和错放。[图 14 经典基线](directions/control/FUJII_ESN_COMPARISON.md)给出 640 对均值和误差棒，原文求和仍未通过。

[Peters 等新版图 4c](directions/control/PETERS_KERNELS_COMPARISON.md)的 12 条摩擦曲线共 764 点全部一致。另见[五对纠错的新电路](directions/qec/BDSW_RANDOM_COMPARISON.md)和[FAST 的全尺寸分配](directions/rearrangement/FAST_MATCHING_COMPARISON.md)。

[成像全量复算](directions/imaging-readout/DETECTION_REPLAY_COMPARISON.md)已经按原种子重建全部 1,440 张图。大窗口光电子率与原文相差约 0.20%，图 10 方差吻合 7/24 点。

[五篇论文的新对照](docs/REPRODUCTION_DIAGNOSIS.md#先判断一项改动最多能解释多少偏差)包括成像窗口、压缩光谱、猫码、W 态和原子传态。成像算法的误报和漏报需要同一个阈值，72 组中有 56 组无法只靠阈值对齐。

五个方向共登记 **133 篇**，按论文去重，**107 篇已有仿真成果**。**累计完整复现 55 篇，部分复现 52 篇**。当前部分复现 52 篇、正在运行 0 篇，缺少条件 24 篇，另列背景或综述 2 篇。[累计进度与逐篇差异](docs/SIMULATION_PROGRESS.md)列出每篇的原文目标和剩余问题。

[Sanders 初版](directions/control/SNAP_STUDENT_COMPARISON.md)按核心仿真结论计入完整复现，**含推断设置，作者未确认**。4 位首轮 0.010273，五次均值 0.008267。[Reinschmidt 磁光阱控制](directions/control/MOT_PAIRED_COMPARISON.md)列为部分复现。固定噪声分别比较反馈和转冷时机，[持续学习](directions/control/MOT_FIG5A_COMPARISON.md)未重现快漂移后的恢复。

[AtomFlow 图 8](directions/rearrangement/ATOMFLOW_TIMELINE_COMPARISON.md)按作者保存的 22 次搬运轨迹重算快慢两套执行时间。两种速度的 88 个起止边界均与原图相差不到 1 像素。[怎么找到这份输入](docs/RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用)

[纠缠提纯的净产率](directions/qec/BDSW_HASHING_COMPARISON.md)、[五对纠错电路](directions/qec/BDSW_FIVE_COMPARISON.md)和[猫码的零率阈值](directions/qec/CAT_ERRATUM_COMPARISON.md)都可从原文图表复算。[四态优化、码字和电路搜索](directions/qec/results/bdsw-search-20261214/protocol.md)分别对照了逐态成本、逻辑标签和操作数。[五比特以内的搜索](directions/qec/results/cat-search-20261214/profiles.csv)还列出了穷举与随机抽样分别找到的码。

[量子无损干涉仪](directions/control/QND_OPTICS_COMPARISON.md)表 II 的四种方案均达标，图 4 的固定压缩角仍有偏差。[单原子激光](directions/control/BOOZER_LASER_COMPARISON.md)图 7、8 的四能级布居全部吻合，图 10 展示了失谐写法对双峰的影响。

[腔辅助光子门](directions/control/PHOTONIC_CPF_COMPARISON.md)的四组输入和图 2a 的峰时、延迟达标。三种方法算出的损失概率一致，都高于图 2c 的圆点。

[W 态纠缠判据](directions/control/W_STATE_COMPARISON.md)的图 2–10 达标。图 11、12 有 23 个有损边界点超差，其中一处可用显式分块态解释为什么增加搜索次数无济于事。

[中性原子门图 3](directions/control/NEUTRAL_GATES_COMPARISON.md)的反射波形与原图吻合。固定空腔分支后，即便其他分支达到理想值，门保真度仍低于原图。文中和所引文献对衰减率的不同写法还会改变光子损失。

[单光子探测制备多原子纠缠](directions/control/DUAN_COMPARISON.md)比较了两腔读出和单腔的两组算例。恰好记录 N 次点击需要每个光子走不同路径。这一条件会改变水平偏振的点击数分布。

[连续变量密集编码](directions/control/DENSE_CODING_COMPARISON.md)比较了相同信号光子数下的四条容量曲线。[宽带传态](directions/control/BROADBAND_COMPARISON.md)对照图 5–7 的保真度，并区分连续带宽与按固定步长扫描的结果。[压缩光谱](directions/control/TAKENO_OPO_COMPARISON.md)与传态的泵浦扫描共用同一个光谱模型。

另两项研究分别对照了[四比特码蒸馏的方案成本](directions/qec/MEK_COMPARISON.md)和[连续变量传态的输出噪声与保真度](directions/control/ZHANG_TELEPORT_COMPARISON.md)。前者列出了比原图更省的操作顺序，后者区分了接收端的理论预测和探测端的实验读数。

[AI × 量子计算逐篇书目](docs/AI_QUANTUM_PAPERS.md)可按任务查原文与方法。[逐篇实现清单](PAPERS.md)统计进入实现登记的论文，五个方向的运行及后处理保存在[运行目录](catalog/runs.json)，可运行配置见[实验入口](catalog/experiments.json)。历史归档继续保留，部分导入记录没有独立的 `run.json`。

[全项目累计进度与逐篇清单](docs/SIMULATION_PROGRESS.md)按五个方向和[四类状态](docs/AGENT_GUIDE.md#论文复现进度分类)汇总。续跑时保留此前达标的图表，当前状态只计一次。具体范围见各篇对照报告。例如，[Bravyi 与 Kitaev 的魔态蒸馏](directions/qec/BRAVYI_KITAEV_COMPARISON.md)已按预印本 v2 完成五进一和十五进一两套主协议的仿真，可逐点对照图 2、图 3 及单轮公式。[Colmenarez 等的表面码制备](directions/qec/COLMENAREZ_COMPARISON.md)仍为部分复现，旋转布局中带辅助位的方案与图 5 有系统偏差。

| 方向子仓库 | 论文与运行 | 已运行内容举例 |
| --- | --- | --- |
| [原子重排](directions/rearrangement/README.md) | [逐篇清单](directions/rearrangement/PAPERS.md) | HiPARS、SciPy 分配/相邻调度、MMH 两阶段匹配及搬运损耗预测、Tetris 第三方并行规划、PPM 参考实现、SB3 PPO 续训与原文对照 |
| [成像与读出](directions/imaging-readout/README.md) | [逐篇清单](directions/imaging-readout/PAPERS.md) | 传统检测、slmsuite GS/WGS、CAPS C++ 重建 |
| [实验控制](directions/control/README.md) | [逐篇清单](directions/control/PAPERS.md) | [连续变量传态的保真度与干涉图](directions/control/BK_MESH_COMPARISON.md)、六类优化器及带噪推荐点对照、作者腔冷却控制器、Pulser 脉冲、四能级里德堡 IU/TU、同模型脉冲搜索、探索尺度对照、完整门分析、新旧目标训练、实际追加控制、缩时代价、Haar 训练取舍及好起点残差训练 |
| [纠错](directions/qec/README.md) | [逐篇清单](directions/qec/PAPERS.md) | Stim/PyMatching、作者 BB72 与 BP+OSD、中性原子作者归档权重推理及缓存 MLE 同数据对照 |
| [编译](directions/compilation/README.md) | [逐篇清单](directions/compilation/PAPERS.md) | PPO/GINE 自适应编译、固定 pass/搜索同集对照、RLIonS 作者测试 |

[逐篇状态与原因](PAPERS.md) · [源码项目](catalog/projects.json) · [运行索引](catalog/runs.json)

<details>
<summary>展开查看早期仿真与后续对照记录</summary>

PPO 四组方法各续训至 90,112 步，确定性评估均为 0/1,000；[方法与原文对照](directions/rearrangement/PPO_METHOD_COMPARISON.md)整理了实现差异、实际结果和未完成原因。MMH 已完成三尺度、每尺度 20 个本地输入的[分配、同步间距与损耗对照](directions/rearrangement/MINIMAX_COMPARISON.md)：模型存活比例为 87.98%/52.08%/26.04%，原文为 87.51%/91.12%/83.20%；中、大尺度本地损失主要来自移动距离和步数项，作者初态及完整控制条件仍未对齐，全息网络的后续训练见[全息模型对照](directions/rearrangement/HOLOGRAM_AI_COMPARISON.md)。GraphQEC 后续已完成[作者权重的 CPU 推理](directions/qec/GRAPHQEC_COMPARISON.md)；MOT 已完成 PyTorch 兼容移植的原预算训练，TensorFlow 1 轨迹逐位对照未做。

[Tetris 第三方实现与原文对照](directions/rearrangement/TETRIS_COMPARISON.md)已完成两种图案各五规模、共 1,000 个初态：985 个生成计划并通过选中原子回放，15 个原子不足。直接复用 MIT 上游核心和公共 SciPy 基线；记录并行位移、批次数及同输入距离对照，并在归档计划上补算分批连续间距、多余原子阻挡、运动段时间与顺序/Tetris 总时间对照（紧凑 L=32 加速比 5.72、交错 1.89）。未模拟多余原子物理清除、连续碰撞响应或硬件，未把有限样本拟合当成论文复现。

[冷原子优化器对照](directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md)已完成六类方法的 240 组、96,000 次调用，并归档逐调用轨迹与真值曲线。10D 低噪声下 PSO 平均推荐点得分最高；高噪声及 18D 多数结果接近合成背景值。观测虚高、GP 警告与原文配置差异均保留，仍是独立合成对照。

[自适应编译参考实现](directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)复用作者 pass、奖励和搜索，以 SB3/PyG 完成三个 seed 的小规模训练及 715 条评估。训练后同分布/外推平均去门为 45.47%/37.81%，两步搜索为 50.52%/39.96%；策略偏向重复单一 pass，尚未显示稳定自适应优势。输入、模型和逐电路结果均已保存，仍非论文完整复现。

[里德堡控制参考实现](directions/control/RYDBERG_CONTROL_COMPARISON.md)复用 QuTiP 和 SB3-Contrib TRPO，完成 IU/TU 各两个种子的短训练与完整 Lindblad 重算。最终四基态平均得分为 0.500000/0.493026；IU 为零驱动，TU 仍有较大泄漏，未学出有效 CNOT。追加诊断确认 IU 幅度动作逐步触及零下界；随机执行、非零初值和去惩罚对照仍未得到有效门。TU 事后中途最高分为 0.562326/0.544351，不能将差距仅归因于报告时刻。模型、脉冲、训练曲线及叠加态表现均已保存，未复现论文的高保真结果。 新增 CMA-ES 两目标各两种子的 4,096 次脉冲评价：原始回报目标偏向近零驱动，基态目标达到 0.952200/0.997676，六实叠加态均分仅 0.362893/0.836064。当前模型允许高基态分数，但奖励取舍与相干门质量仍需区分；独立搜索不能替代论文 IU/TRPO 复现。

首批更新进一步显示，原 IU 两种子的惩罚项普通梯度范数是末端收益项的 16.36/10.63 倍。仅将初始 Gaussian 标准差降至 0.3 后，首批越界动作分量从 32.02% 降到 0.078%，平均训练回报提高，但各 128 回合后仍没有有效门。原、新设置各 256 个训练回合均未超过零驱动回报；首批分析不能解释全程因果，论文保持未复现。

复用 14 条旧脉冲与零驱动的完整通道分析进一步确认四基态目标的相位盲区：两条 CMA 基态得分 95.22%/99.77% 的脉冲，保留泄漏的 Haar 平均门保真度仅 24.96%/80.43%。假想输出控制位相位可解释大部分差距，该次仅做理想诊断，后续实际追加控制见下一段。随后已完成新旧目标等预算训练：原 IU seeds 0/1 复用归档，新 Haar 目标各训练 128 回合。两种子最终仍为零驱动、F_Haar=0.4、Fe=0.25，与原设置相同；单独改目标在此次短预算下没有改善完整门操作。原指标并列保留，失败经过、模型和接续结果已记录，不能推断长训练也无法收敛。

复用两条旧 CMA 基态目标脉冲，分别追加 0.4 μs 受限控制。完整 Lindblad 重算后，seed 2/1 的 F_Haar 从 0.804310/0.249625 提高到 0.996068/0.924169，同总时长的降幅等待对照为 0.726761/0.244179。两条各搜索 512 次，共 1,024 次；没有新增 RL 训练。总时长从 0.4 增至 0.8 μs，泄漏从 0.002002/0.044797 增至 0.003307/0.061536；原始回报从 0.147504/−1.884141 降至 −1.727881/−3.943457。完整门效果改善，但额外激发成本没有解决原奖励偏向零驱动的问题。仅两条固定输入、一个优化器种子，不代表鲁棒性、硬件实现或论文 IU/TRPO 复现。

参考 RydOpt 的时长筛选和 SchusterLab 的占据正则思路，复用两条旧输入，完成三档尾段、两种目标共 12 组、3,084 次评价。seed 1 的最短达标尾段为 0.32 μs，总时长由 0.80 降至 0.72 μs；其中仅优化 Haar 的结果为 F_Haar=0.924404、泄漏=0.061171、额外占据惩罚=1.574294，旧值为 0.924169、0.061536、1.841716。seed 2 没有同时满足保真度、泄漏和占据条件的缩时结果。seed 1 只是相对旧修正的小幅改善，泄漏仍约 6.12%；seed 2 的 0.32 μs 代价目标保持 F_Haar=0.995899，但泄漏 0.003419 仍高于旧值 0.003307。0.24/0.16 μs 的全部结果均未达标，代价目标也未稳定胜过 Haar 目标。只比较两条固定输入和一个优化器种子，预设权重与容差是本地选择，不代表最优时长、鲁棒性、硬件结果或论文复现。

参考 RL4qcWpc 的分项加权思路，比较 Haar 门目标下占据权重 0、0.1、0.3、1，各两个种子、每组 128 回合；权重 1 的两组复用旧训练，其余六组新增 76,800 步。最终 7/8 组为零驱动、F_Haar=0.4；权重 0 的 seed 1 为 0.399033、泄漏 0.004837，完整门效果没有改善。 较合理的奖励排序仍未转化为训练所得的有效门；所有组的中间输出、最终模型及失败结果已保存，限制见[完整报告](directions/control/RYDBERG_CONTROL_COMPARISON.md)。

参考 Residual Policy Learning 的固定基准加残差结构，完成好脉冲／零脉冲 × 初始探索标准差 0.03／1 × 两种子的 8 组对照，各训练 128 回合。好脉冲配合小幅探索，最终完整门 F_Haar 从 0.804310 提高到 0.974731/0.962333；其余六组最终约为 0.4。总时长仍为 0.4 μs，真实衰减与有限相互作用保持开启。 两组改善结果的泄漏由约 0.20% 升至 2.27%/2.43%，旧脉冲搜索成本单列。配对组统一使用含时间观测及零初始化均值末层，旧训练仅作历史背景；一个旧脉冲和两个种子不能证明鲁棒性，仍非原论文复现。[本轮完整结果与中间曲线](directions/control/RYDBERG_CONTROL_COMPARISON.md)。

</details>

## 取得完整仓库

总仓库和五个方向的本地 Git 仓库位于外层项目的 `research/repos/`。以下命令可取得含子模块的开发版本。

在外层论文项目目录执行，目标目录需尚不存在：

```sh
git -c protocol.file.allow=always clone --recurse-submodules \
  research/repos/quantum-paper-lab.git /tmp/quantum-paper-lab
cd /tmp/quantum-paper-lab
git submodule status
```

只对这次命令开放本地 file 协议。以后迁移到同一组织下的远端仓库时，`.gitmodules` 的 `../quantum-*.git` 相对地址可以继续使用；应先推送各方向的提交，再推送引用这些提交的总仓库。

## 开始运行

按各方向 README 创建独立环境与安装锁定依赖；原子重排的 HiPARS 与 PPO 使用不同环境，避免架构和依赖冲突。

```sh
python3 scripts/run_experiment.py --list
python3 scripts/run_experiment.py qec-mwpm --output directions/qec/results/local-mwpm
```

需要上游源码的实验先按 `catalog/experiments.json` 克隆并 checkout 指定提交；作者工程与第三方实现分别标注。例如：

```sh
git clone https://github.com/Fadelis98/graphqec-paper.git .upstream/qec-graphqec
git -C .upstream/qec-graphqec checkout 51c40743d9cb83a468c4512e34752ea807f1ce21
python3 scripts/run_experiment.py qec-graphqec --upstream .upstream/qec-graphqec --output directions/qec/results/local-graphqec
```

CAPS 投影需额外构建 C++，HiPARS 继续使用其方向 README 的固定版构建与运行入口。统一入口默认超时 600 秒，保留命令、环境、日志和指标，拒绝覆盖旧结果；超时/中断会终止子进程组并记录原因。

编辑 `catalog/papers.json` 的逐篇状态和 `catalog/runs.json` 的运行索引后执行：

```sh
python3 scripts/render_catalog.py
python3 scripts/render_code_index.py
```

向现有看板导出数据时使用 `scripts/export_dashboard.py --dashboard /path/to/dashboard`，加 `--check` 可核对是否一致，不会抓取论文或触发模型请求。该命令不负责发布。

先提交推送子仓库，再在总仓库记录 gitlink。现有 checkout 使用 `git submodule update --init --recursive`，本地 origin 加单次 `-c protocol.file.allow=always`；不通过 `--remote` 追踪未经核对的新上游。

## 接入原则

1. 优先采用论文作者工程；没有对应实现时，选现有工具作明确标注的对照。只在已有实现之外补论文任务接口、输入检查和结果记录，保持算法出处与边界清楚。
2. 每次接入固定源码提交、依赖、输入和参数。软件样例、硬件仿真与真实装置实验分别记录。
3. 先统一任务、动作定义和计时范围，再比较论文结果。HiPARS 的并行批次数不能直接与 PPO 的相邻一步动作数比较。
4. 子仓库独立维护依赖与许可说明。缺源码、权重、数据或装置时，在对应论文条目写清原因，保持未复现状态。

## 目录

```text
catalog/                     论文、源码、实验入口与成功运行索引
scripts/run_experiment.py    统一运行和记录
docs/                        研究体系、公共接口、代码目录、运行与开发说明
scripts/catalog_io.py        文档与看板共用的清单读取
scripts/render_catalog.py    生成逐篇状态
scripts/render_code_index.py 从实际签名与注释生成代码目录
scripts/export_dashboard.py  导出看板数据
directions/*/               五个独立 Git submodule：公共计算、论文适配、依赖与结果
```
