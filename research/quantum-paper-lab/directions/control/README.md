# 实验控制与自动优化

## 从原图和公式核对仿真

- [Tacchino 等 v1 的量子感知机与二值图案识别](TACCHINO_PERCEPTRON_COMPARISON.md)。预印本核心仿真完整复现。图 4 的八个样本和全部 65,536 个输入的分类都符合，十字和反色共有 274 个正例。图 3d 柱高只通过 216/256，128 个概率恰为 0.25，反驳正文的严格小于。附加采样解释含推断设置，作者未确认。期刊版的训练另列。

- [Schuld 等的量子模型数据编码与频谱](SCHULD_ENCODING_COMPARISON.md)。新增部分复现。单次编码只拟合匹配的一阶目标。重复五次后，串行和并行都有五阶频率。原图两条曲线的均方根误差约为 0.02221、0.02682，固定末步的五次训练中位数为 0.15978、0.02241。另取 100 个种子，串行 22 次、并行 73 次达到 0.05 以内。

- [Dür 等的量子中继器、纯化资源与等待时间](DUR_QUANTUM_REPEATERS_COMPARISON.md)。部分复现。图 4、7、8 的 229 点均通过。按图注图 12 通过 83/200，取 p₂²=0.95 后通过 200/200。第 12 页 A、B 四个时间及 C 两个额外槽数符合。含推断设置，作者未确认。
- [Verstraete 等的四比特九族与混合三缠结](VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md)。部分复现。九个显式映射及四个代表态的 40 个偏迹指标均符合。按印刷式，九族 Jordan 块符合 8/9，G 的零三缠结分解通过 0/12。按超行列式求根后通过 12/12。

- [Macchiavello 的 Bell 态纯化与收敛域](MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md)。完整复现。6,160 个过半初态全部收敛。图 1 按原初值 0/22，事后推断初值 22/22，作者未确认。式 (7) 存在取等边，式 (9) 驻点为鞍点。

- [Douglas 等的光子晶体冷原子多体模型](DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md)。部分复现。图 2 的 11,175 个折点和图 3 主图的 380 个归一化形状点吻合。图 3 绝对值按 5、4.56 MHz 只通过 47、61 点。由原图重建 60 个修正后的 FDTD 点。

- [Asenjo-Garcia 等的准一维原子与光相互作用](ASENJO_QUASI_1D_GREEN_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 3 规则反射 456/456，图 5 透明窗口 667/667。图 6 无耦合第一原子点线仅过 24/66，图 7 按共振处衰减率时四线吻合。

- [Murao 等的多粒子纠缠纯化](MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md)。部分复现。表 I 的 5 个门槛按首个达标格重现，图 2 两路通过 20/20、19/20。三粒子 f=0.51 时直接效率 0.032696，低于间接的 0.034006。四至六粒子 60 点归一化效率均为直接较高。

- [Opatrný、Kurizki 与 Welsch 的减光子传态](OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md)。完整复现（含推断设置，作者未确认）。减光子后平均保真度上升 0.09585，条纹可见度上升 20.51 个百分点。原文四个绝对值的严格判据均未过。

- [Sørensen 与 Mølmer 的热运动离子纠缠门](SORENSEN_MOLMER_GATE_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 3 的 3920 点与图 5 两条解析线 348 点通过。非共振修正把后段均方根差从 0.03204 降至 0.01638。图 4、5 实线仍有逐点偏差。

- [Cirac 等的噪声信道分布式相位估计](CIRAC_DISTRIBUTED_QC_COMPARISON.md)。完整复现（含推断设置，作者未确认）。理想阈值 11、93。式 (27) 互推通过 122 个点，退相位使优势区间上端从 966.70 降至 798.24。图 3 实际纯化参数未知。

- [Adesso、Serafini 与 Illuminati 的连续变量极值纠缠](ADESSO_EXTREMAL_ENTANGLEMENT_COMPARISON.md)。部分复现。图 9 的 421 个顶点全部吻合。两族在 p=3、4 换序，但 p=4 的内部态比两端高 0.000031355 nat。图 2 仅 26/106 通过。

- [Adesso 与 Illuminati 的高斯纠缠度量与负性排序](ADESSO_GAUSSIAN_ORDERING_COMPARISON.md)。完整复现（含推断设置，作者未确认）。式 (39) 字面仅 145/955 通过，按式 (37) 确定分支后 955 组吻合。严格反转 89 点。百万组均未越界，另有 50 组凸性反例。

- [Wolf 等的高斯形成纠缠与光纤传输](WOLF_GAUSSIAN_EOF_COMPARISON.md)。完整复现（含推断设置，作者未确认）。32 组混态的联合上下界吻合。两个温度下 60 组正长度排序符合，τ=1 在 0.055533 反超。图 4 通过 784 点。图 2 非对称线仅 1/31 点在线宽内。

- [Fiurášek 的高斯变换与双副本蒸馏](FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md)。完整复现。192 组固定输入的反馈与条件协方差一致，96 组双副本分步与直接映射吻合。六类输入保留一对就能达到对数负性上界，最大差 1.45×10⁻¹⁵ 比特。

- [Osborne 与 Nielsen 的量子相变和热纠缠](OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md)。完整复现（含推断设置，作者未确认）。单点纠缠与次近邻峰在 λ=1，最近邻峰在 0.795986。λ=1.4 时升温使并发度从 0.072162 升至 0.079248。两张热图直接读轴通过 719/1200 点，统一换算后全部符合。

- [Browne 等，高斯化与蒸馏](BROWNE_GAUSSIFICATION_COMPARISON.md)。部分复现。两版图 2、3 和 v5 图 4 吻合，含推断设置，作者未确认。v1 增益峰位置 λ=0.411760，高度超差。归一化态收敛有反例。

- [Dell’Anno 等，非高斯传态与资源性质](DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md)。完整复现。单光子相对双模真空的增益最高 53.709%。五种输入与减光子的交点均在原文区间内。等权 Bell 态在相干输入 r=0.5 时输给减光子态。

- [Cochrane 等，条件传态](COCHRANE_CONDITIONAL_EPR_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 4–8 的增益、相位和与数差曲线均吻合。减光子单独超过 2/3 的区间为 (0.18158038, 1/3]，左端为近似值。成功率与奇猫态保留差异。

- [Adesso 与 Illuminati，最优传态](ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md)。部分复现。图 1 九条曲线的 304 个顶点在横纵各 5 单位内。三模混态 n₁=1、n₂=2、r=0.25 有真正三方纠缠，论文网络的最优保真度为 0.498671，未超过 0.5。

- [Adesso 等，多模纠缠标度](ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)。完整复现。图 1 六条曲线的 256 个折点和图 2 的 16 根可测柱均吻合。总模数增大时，双模纠缠趋于零，丢掉一模后的纠缠在 b=1.5 时趋于 0.632227 nat。

- [Parker、Bose 与 Plenio，双模猫态交换](PARKER_CV_ENTANGLEMENT_COMPARISON.md)。部分复现。图 1、2、4 的 856 个点吻合。图 5 按门定义积分，正增益从原图 32 个格点变为 26 个。去掉相位里的 h 能重现图线，但该改法与测量定义不一致。

- [Ralph 与 Huntington，密集编码的方差上界](RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md)。完整复现（含推断设置，作者未确认）。图 2–3 的 8523 个线段中心均吻合。n=5 时，0.48、0.33 都是两位小数下严格获胜的最大方差。连续上界仍比原文约数高 0.006446、0.005289，超出原 ±0.005。

- [Vedral 与 Plenio，双量子比特纠缠度量](VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md)。部分复现。例 1–4 的十个原输入在全部双量子比特可分态上优化，相对熵最大差 1.46×10⁻⁹ nat。图 2 的 482 个折点均吻合。最大纠缠态按定义得到 0.585786，式 (42) 给 1。

- [Hofmann 等，连续变量传态转移算符](HOFMANN_TRANSFER_OPERATOR_COMPARISON.md)。完整复现。式 (13) 原计算误差 1.55×10⁻⁵，升至 Fock 数 0–80 和 160 点求积后为 2.49×10⁻¹⁴，低于 10⁻⁹。式 (18) 最大差 1.39×10⁻¹⁶，相位模长距 1 不超过 3.34×10⁻¹⁶。平均保真度符合 (1+q)/2。保留原精度失败记录。增加截断和求积阶数只改善数值精度，输入、物理模型和容差保持原样。

- [Volya 与 Zelevinsky 的开放多体系统超辐射相变](VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md)。部分复现。图 5 两种间距都分出 35 个快态和 35 个慢态。图 6 重现有效占据数越界。图 7 间距 50 时原图升高 84.18 个百分点，32 个样本只升高 39.48–62.35 个百分点。

- [Kitaev，量子线未配对 Majorana 费米子](KITAEV_MAJORANA_WIRE_COMPARISON.md)。完整仿真复现。四个区间的劈裂包络长度均为 0.9102392266 个格距，与式 (15) 最大差 2.22×10⁻¹⁶。用 16–32 站预测 33–96 站，64 个能差均符合容差。旧七点直接拟合仍偏高 7.95%。


- [Simon，连续变量 Peres–Horodecki 判据](SIMON_PERES_HORODECKI_CV_COMPARISON.md)。完整复现。500 个物理样本中 215 个纠缠，式 (34) 与部分转置谱分歧 0。另有 300 个物理可分样本和 100 组标准形检查。可分组方差和最小 5.29819，高于下界 4。随机测试只覆盖所列样本，真空方差为 1/2。充分性结论限于两模高斯态。

- [Vidal 与 Werner，可计算纠缠度量](VIDAL_WERNER_NEGATIVITY_COMPARISON.md)。完整复现。纯态与同向态负性公式最大误差分别为 1.00×10⁻¹⁵、6.67×10⁻¹⁶。传态上界成立。r=0.6、透射率 0.7 时对数负性 0.969068 bit，符合解析值。高斯算例使用部分转置后的谱。同向态的 PPT 与可分等价不外推至任意混态。

- [Wootters，双量子比特形成纠缠](WOOTTERS_EOF_COMPARISON.md)。完整仿真复现。18 个输入的显式分解均达到下界，平均熵与闭式最大相差 3.37×10⁻¹⁵ bit，360 个随机分解均符合原容差。[旧优化与旧闭式](results/wootters-eof-20261220/metrics.json)的最大差为 1.25×10⁻⁸ bit，超过 10⁻⁹。固定优化输出，改用稳定闭式后最大差降至 6.16×10⁻¹³ bit。[逐态对照](results/wootters-optimal-20261226/comparison.csv)

- [Dür、Vidal 与 Cirac，三比特 GHZ/W 不等价纠缠](DUER_VIDAL_CIRAC_GHZ_W_COMPARISON.md)。完整复现。实际施加局域矩阵后最大误差 2.49×10⁻¹⁶。GHZ 和 W 三缠结分别为 1、0。W 约化并发度 2/3，平均平方 4/9，N=3 至 7 符合 2/N。比较时去除归一化和整体相位，数值例只检验所选轨道及不变量。

- [Raussendorf 等，簇态单向量子计算](RAUSSENDORF_CLUSTER_QC_COMPARISON.md)。部分复现。归一化后检查 384 个旋转和 Hadamard 门分支，最低保真度在数值精度内为 1。四比特链在指定 Z 测量后剩余并发度为 1。尚缺步骤 3 的 π/2 相位门与最少局域测量数。

- [Olivares、Paris 与 Bonifacio，非结论性光子减除传态](OLIVARES_IPS_TELEPORTATION_COMPARISON.md)。部分复现。截断到 48 阶，式 (21) 与 (22) 误差不超过 3.6×10⁻¹⁵。图 5 的阈值次序通过，缺失交点用空值表示。图 4 仍缺原曲线的逐点比较。

- [Duan 等，高斯连续变量纠缠纯化](DUAN_GAUSSIAN_PURIFICATION_COMPARISON.md)。完整复现。m 模投影子空间维数为 C(j+m−1,j)。m=16 时每对 2.03237 ebits，初始 2.33691。式 (9) 给出 2.487 至 28.809 ns，原文 8 ns 在窗内。固定 j 的条件纠缠保持不变，损耗降低选中概率和总产率。有限 m 不等于渐近极限。

- [Christandl 等，自旋网络任意态完美传态](CHRISTANDL_ARBITRARY_TRANSFER_COMPARISON.md)。完整复现。量子传输时间 π/√2，概率与 1 相差小于 10⁻¹¹。d=2、3、4 的经典精确值 18、55.285714、155.657143，与缩并链差小于 10⁻⁹。式 (52) 是渐近估计，相应值 14、40、114，差 4、15.285714、41.657143。均匀链限制沿用原文谱论证，有限分母逼近仅作示例。

- [Duan 等，连续变量不可分判据](DUAN_GIEDKE_INSEPARABILITY_COMPARISON.md)。完整复现。对称热损耗临界时间和部分转置判据一致。另算 123 个非对称损耗点，按两端局域方差选取权重，判定一致。高温近似与精确值之比 0.997845，距 1 为 0.002155。非对称样例用于检验推广范围，有限采样不能证明一般定理。

- [Eisert 等，纳米机械振子阵列纠缠](EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)。部分复现。修正模序后，c=0.1 开链在 t≤6 的峰由 0.174695 降至数值零，延至 t=50 得 0.071377。双振子直接耦合峰 1.09861，超过 0.6，使用自然对数。弹簧耦合是另一模型，峰 0.39419。缺图 3 的有限温度和品质因数。

- [Bose，未调制自旋链量子通信](BOSE_SPIN_CHAIN_COMPARISON.md)。部分复现。图 2 的 79 根柱和 79 个纠缠点最大绝对差分别为 0.000457、0.000787。N=80 时保真度 0.687688，高于 2/3。旧报告将绘图顶点数写成 320 个独立值。图 3 的最优时间尚未逐点对照。

- [Christandl 等，自旋网络完美传态](CHRISTANDL_PERFECT_TRANSFER_COMPARISON.md)。完整复现。普通超立方体、三顶点路径的笛卡尔积和工程链均达到单位传输概率。路径积直接演化与解析值最大差 6.67×10⁻¹⁶。均匀链有限时间扫描只检验选定时窗。任意时刻能否完美传输沿用原文谱条件，未由采样推断。

- [van Loock 与 Braunstein，连续变量多部位传态网络](MULTIPARTITE_CV_COMPARISON.md)。完整复现。图 1、2 共 12 条保真度曲线、357 个矢量顶点全部吻合（最大差 1.15×10⁻⁵）；零压缩与无限压缩极限、最优辅助增益及 N=27/30 极值结论均成立。

- [Duan、Kuzmich 与 Kimble，热囚禁原子单光子源](DUAN_HOT_COMPARISON.md)。精确积分式 (20)–(23)，图 2、3、5、7、8 的理想虚线（各 256 点）在推断驱动峰值比 Ω_m/g=3,20,2,5,5 与显示比例 √（T/255）下全部落在 1 EPS 点内。图 4 的 ḡ/κ=2,…,6 五个圆圈差值不超过 0.00019；图 2 的 P_spon=4.0277%（原文 4.0%）、P_tran=0.03966%（原文 0.04%）符合。短脉冲、相位细节与运动原子噪声仍有差异。含推断设置，作者未确认。

- [Braunstein 与 Kimble，连续变量传态](BK_MESH_COMPARISON.md)。式 (12) 两项保真度 0.628458、0.248745 均符合。图 2a 推断每轴 60 格，按整列比较，输入、量子输出各有 1、974 个距离超过 12 像素。图 2b 中心约 −0.270，原条件为 −0.220533，差 +0.049467。原图谷底在第 892 行，放宽投影后的行号上界为 857.54。含推断设置，作者未确认。仅改显示可解释图 2b 的轮廓，不能当作归一化分布。未取得作者数组、绘图代码或显示约定。

- [宽带传态的两幅图与频率换算](BROADBAND_SPECTRA_COMPARISON.md)。图 5–7 的 30 个频带端点均与解析根相差不到 2.17×10⁻¹³。十个正文带宽按 ±0.05 通过 1 个。即使共调频率倍率和保真度阈值，最大误差也至少有 0.10805652。

- [宽带传态的十个带宽能从期刊图上分辨吗？](BROADBAND_JOURNAL_COMPARISON.md)。图 5–7 共 25 个可见的连续带宽和 7 个可见的正文约数均与期刊笔画相容，每图共用一套刻度。十个标称频带内的保真度均至少为 0.51。

- [中性原子门图 3 的离散光场与波形高度](NEUTRAL_BATH_COMPARISON.md)。按输入波形推断的 1,024 点平方和归一，图 3A 四条反射的绝对高度符合 3,833/3,833 点。离散外场下，正文的耦合敏感性达标，图 3B 的八个保真度仍偏低。

- [宽带传态的两幅图能否共用泵浦和带宽阈值？](BROADBAND_JOINT_COMPARISON.md)。两图峰值通过 10/10，按 F=0.51 连续求带宽通过 1/10。即使各档可自选阈值，末两档的图 5 带宽仍分别至少差 0.193596 和 0.338742 才能进入原容差。

- [图 5 和图 6 能用同一档泵浦解释吗？](BROADBAND_PUMP_COMPARISON.md)。图 5、6 按标称泵浦通过 10/10 个峰值和 1/10 个连续带宽。允许同档共用一个未舍入的泵浦时，前三档相容，0.6 和 1 两档无解。

- [图 4 的固定角虚线能否用坐标缩放解释](QND_SCALES_COMPARISON.md)。图 4 固定角虚线通过 16/117 点，其余五线 197/197。固定角振幅原图约 1.018312，计算 1.298065，差 +0.279753。允许虚线单独平移并按任意正倍数缩放两个对数轴，仍无法与参照线共用同一压缩因子。

- [W 态图 10–12 的相位选择与最小方差](W_PHASES_COMPARISON.md)。W 态图 10–12 固定第二输入端损耗并限制同相时，55 个旧坐标和 61 个新增坐标均在 ±0.02 内。图 12 的 R=0.4 原图约 0.415923，允许反相后可达 0.346986，差 −0.068936。

- [Peters 图 7 的在线学习速度](PETERS_ONLINE_COMPARISON.md)。旧模型图 7 从头训练 10,544 个回合，首次达到末箱平均奖励的九成在第 2,750 回合所在箱，较正文约 2,250 回合差 +500，超出 ±50 回合。

- [Peters 单原子反馈冷却的全预算仿射重训](PETERS_BLOCKS_COMPARISON.md)。部分复现。作者 ad938ca 修订版图 3a、b 共 86,000 回合。图 4 柱值 12/12，三条曲线各 100/100，图 5 标定达标。图 7 按末箱奖励的九成计，本地 2750 对正文约 2250 回合，差 +500，超出 ±50，作者日志为 2650。初版图 4 和表 I 与修订版分列。

- [Zhang 图 10 单独使用一套腔损耗能否解释原曲线？](ZHANG_PUMP_MODEL_COMPARISON.md)。图 10 允许每档分别选损耗后，按图注 0.019/W 和正文半高半宽 5.4 MHz，仍有 6/8 档无法同时解释两支谱。

- [Takeno 的 3.9° 偏差能否由相位分布解释](TAKENO_IDEAL_COMPARISON.md)。3.9° 时，即使取相同均方根下最不利的分布，无损极限也只有 −8.673703 dB，较正文 −8.66 dB 低 0.013703 dB。1.5° 时差 −0.001998 dB。

- [密集编码与理想光子计数的交点](DENSE_FOCK_COMPARISON.md)。原文 1.884 与计数交点相差 0.000514238，超出半末位 0.000014238。用 257 个光子数态和无限空间上界得到的区间宽度小于 1.1×10⁻¹²。

- [期刊图 4 的固定角虚线是否改过](QND_JOURNAL_COMPARISON.md)。正式版图 4 可分辨的固定角虚线与预印本折线相容。152 个位置中有 84 个在计入读图误差后仍超差，另外五条参照线没有这样的点。

- [Peters 修订图 4 首轮训练的选模与冷却曲线](PETERS_SELECTION_COMPARISON.md)。30 份策略的 3,000 个入选验证回合和 30,000 个测试回合均与训练归档相符。修订图 4 的 12 根柱和两条 MLP 曲线达标，仿射仍通过 97/100 点。高温 546 μs 大 MLP 能量最低。

- [有限频带外场下的腔辅助光子门](CPF_RESERVOIR_COMPARISON.md)。离散外场下门序及图 2a 三项时间通过。图 2b、2c 分别通过 1/5、0/5。逐支归一且振幅衰减系数为 0.5 至 1 时，连续场下平均泄漏至少为 1.5418%，高于原文约 0.8%。

- [Kimble 等的量子无损干涉仪](QND_OPTICS_COMPARISON.md)比较四种方案的最低噪声、所需功率和图 4、10、12–14，附滤波腔的角度还原检查。[固定压缩角的物理约束](QND_FIXED_COMPARISON.md)中，固定协方差的最大相对偏差至少为 13.18%，超过 3% 容差。 [本轮对照](QND_DASHED_COMPARISON.md)中，原条件下固定角虚线通过 16/117 点，其余五线 197/197。85 对同频点限制的压缩因子为 0.088698 至 0.112740，允许虚线独立缩放和平移两条对数轴后仍不相容。
- [Boozer 等的单原子激光](BOOZER_LASER_COMPARISON.md)对照图 7、8 的四能级稳态与半经典基线，用图 10 检验真空拉比分裂。[腔长效应和发射谱](BOOZER_SCALING_COMPARISON.md)中，图 2、4–6、9、11 按正文参数有 1,145/1,351 点达标。
- [Duan 与 Kimble 的腔辅助光子门](PHOTONIC_CPF_COMPARISON.md)对照式 (1) 和图 2，分别报告反射波包的时延、保真度与自发辐射损失。[反射波包的时间模式](CPF_MODES_COMPARISON.md)中，条件存活时图 2b 有 2/5 点达标，图 2c 仍为 0/5。
- [Lougovski 等的 W 态纠缠边界](W_STATE_COMPARISON.md)核对图 2–12。图 11、12 的有损虚线有 23 个点超差，附 24 组测量条件和两套独立抽样。[有损测量的可行态](W_LOSS_BOUNDS_COMPARISON.md)中，图 11、12 的可行态排除了 24 组测量设置中的 20 组。
- [Duan、Wang 和 Kimble 的中性原子门](NEUTRAL_GATES_COMPARISON.md)比较图 3 的五条脉冲、门保真度和光子损失。图 3A 归一波形与图 3C 经验式吻合，正文衰减率下的损失偏高。另列两种衰减定义和 32 组运动相位的结果。[中性原子门的共同波包](NEUTRAL_MODES_COMPARISON.md)的复算显示，图 3B 在两种衰减下均为 0/8 点达标。T=100、N=2 时原图为 0.993573，正文衰减下条件存活得到 0.990540。
- [单光子探测制备多原子纠缠](DUAN_COMPARISON.md)对照 36 种两腔读出、81 个条件态和两组路径计数。10 个原子的算例达标，5 个原子的平均次数为 5555.56，较正文多 155.56 次。复系数目标还需区分旋转矩阵与激发算符的相位约定。[多原子纠缠的概率上界](DUAN_PATHS_COMPARISON.md)的复算显示，五原子纠缠概率上界为 0.00018，比正文低 0.00001。十原子例按正文精度吻合。
- [连续变量传态与贝尔不等式](DOMAINS_COMPARISON.md)整篇仿真达标。图 1–5 比较传态保真度、位移宇称和不同先验下的最佳增益。效率为 90% 时，CHSH 关联量回落到 2 的保真度为 0.656914，符合论文的约 0.66。
- [Birnbaum 等，光子阻塞](BIRNBAUM_BLOCKADE_COMPARISON.md)的表 I 的 36 组简并度吻合。[强耦合下的交叉偏振频谱](BIRNBAUM_IDEAL_COMPARISON.md)中，补充图 1 红色透射曲线 291/291 点达标，零延迟关联曲线为 496/504。[原图与仿真对照](results/birnbaum-ideal-20261215/comparison.png)。
- [连续变量密集编码](DENSE_CODING_COMPARISON.md)（含推断设置，作者未确认）已计入完整复现。密集编码及三条基线的 804 个容量值达标，压缩零拍交点 n=1。理想计数交点 1.883485761829，原文约 1.884，差 −0.000514238171。按原协议六项通过五项。正文压缩量 0.7809 回代可得 1.884，本篇接受这一处派生约数，作者舍入顺序未知。见[交点区间](DENSE_BOUNDS_COMPARISON.md)与[六项差值](DENSE_CROSSINGS_COMPARISON.md)。
- [宽带传态](BROADBAND_COMPARISON.md)　**完整复现（含推断设置，作者未确认）。** 图 5–7 的 1,049 个点、十个峰值和式 (78) 数值例均符合。用推断的 0.1 步长扫描，正文十个近似带宽全部吻合。连续求根按原 ±0.05 通过 1/10。式 (62) 换算得 0.501266，较正文 0.56 低 0.058734。 [双侧连续解](BROADBAND_SPECTRA_COMPARISON.md) · [步长分析](BROADBAND_GRID_COMPARISON.md) · [频率换算](BROADBAND_SCALING_COMPARISON.md)
- [Takeno 等的压缩光谱](TAKENO_OPO_COMPARISON.md)比较普通频率与角频率两种解释。用角频率时图 3 和图 4 的色带边界均吻合。若让腔损耗随泵浦一起变化，图 4 的黑线也吻合。[压缩光谱的频率单位](TAKENO_FREQUENCY_COMPARISON.md)中，计入电噪时，允许系数约为 6.25570 至 6.29813。用 2π 时 588 点全过，用 1 时通过 78 点。 [本轮对照](TAKENO_DYNAMICS_COMPARISON.md)中，角频率下图 3 通过 588/588 点，图 4 色带通过 5,367/5,367 点，沿泵浦路径的黑线通过 200/200 点。3.9° 的理想极限为 −8.673703 dB，较原文低 0.013703 dB。
- [Zhang 等的连续变量传态](ZHANG_TELEPORT_COMPARISON.md)对照了图 2–5 的 15 条理论曲线。区分理想探测与 99/1 分束镜后，两条偏离原图的曲线也全部吻合。第 IV D 节的保真度与噪声同时符合正文预测。图 15 改用探测前的增益后，四条曲线共 189 个点全部吻合。[传态增益与噪声的共同损耗](ZHANG_LOSS_COMPARISON.md)中，130 mW 时，两组原文转换系数下图 8 和图 10 给出的损耗区间均不相交。 [本轮对照](ZHANG_TRANSFER_COMPARISON.md)中，给定图 10 的两组谱，图 19 方块和三角在同一 Victor 输出面通过 14/14。由图 8 独立前推，60 mW 三角比原图高 0.03476。
- [Fujii 与 Nakajima 图 5 中栏](FUJII_MIDDLE_COMPARISON.md)按 20 个实例的均值比较短时记忆和奇偶校验容量。12 条曲线中有 1 条整线达标。[储备池容量的零延迟项](FUJII_DELAY_COMPARISON.md)中，按原定义 12 条曲线仅 1 条达标。仅算过去的延迟时有 2 条达标，仍没有能统一解释所有曲线的权重。
- [Braunstein 与 Kimble，连续变量量子传态](BRAUNSTEIN_KIMBLE_COMPARISON.md)的式 (12) 给出的量子和经典纠缠保真度分别为 0.6285、0.2487。[猫态传态的噪声与图心](BK_NOISE_COMPARISON.md)的复算显示，两项保真度与正文一致，图 2b 中心约为 −0.270，计算为 −0.22053。 [本轮对照](BK_KERNEL_COMPARISON.md)中，量子、经典保真度 0.628458 和 0.248745 均通过。图 2b 归一化中心 −0.22053，较原图高 0.04947。只改纵轴能贴合轮廓，积分却变成 1.22072。
- [Cirac 等图 3](CIRAC_LOSS_COMPARISON.md)按正文损耗计算的接收概率偏离原图。报告分别检查了观测量、损耗约定和积分窗口。[腔间传输的输入态分布](CIRAC_INPUTS_COMPARISON.md)的复算显示，等权输入吻合 50/150 点。两处读数分别要求平均激发占比至少为 0.93885、至多为 0.52366。 [本轮对照](CIRAC_PULSES_COMPARISON.md)中，图 2 耦合模值通过，插图补回符号后接收振幅为 0.999597，三条布居仍超差。首谷差 0.01029，绘图误差上界 0.000459。图 3 通过 3/150 点。

## 只有测量读数时，怎样决定下一步驱动？

![循环策略用测量设置和读数更新记忆，给仿真器下一步驱动和测量设置。终点用仿真态评估 GHZ 保真度。](figures/measurement-feedback.svg)

目标是让四个量子比特处于 `|0000⟩` 与 `|1111⟩` 的等权同相叠加态。策略根据连续测量记录选择动作，完整量子态只在仿真器内演化。报告解释了为什么已有训练会停在接近初态的保真度。

[算法源码](scripts/measurement_ppo.py) · [和原论文的对照](MEASUREMENT_FEEDBACK_COMPARISON.md) · [反馈探索对照的终点保真度](results/measurement-ghz4-early-exploration-20261104/final-comparison/comparison.json)

## 本方向的实现与运行

[代码目录](CODE_INDEX.md)；总仓库 checkout 内可查看[体系文档](../../docs/README.md)。

`scripts/optimization.py` 共用目标函数、真实调用预算与最优值轨迹，六种搜索方法继续复用现成库；腔冷却和脉冲控制保留各自任务。

复用已有库和作者工程，实际运行从[运行目录](../../catalog/runs.json)读取。[逐篇实现登记](PAPERS.md) · [早期运行记录（节选）](RESULTS.md) · [第三方来源与许可](THIRD_PARTY.md)。

- **自旋全自动调参**：已沿作者程序完成共振定位、指定重复/替代振荡拟合与全部归档计时的离线重算；保留拟合失败及正式表/计时差异，未完成整篇论文仿真。[结果、原输出对照与范围](SPIN_TUNING_COMPARISON.md)。

- **Moon 双量子点自动调参**：沿用作者 AutoDot v1.0.1 Playground 的模拟 3D 器件，原样完成 5 次 × 500 迭代全预算运行，分段调查结构与补表 1 一致；图 5 的双器件期望耗时需硬件墙钟，未复现。[流程运行与论文对照](MOON_SIMULATION_COMPARISON.md)。

- **Auctopus 多智能体研究编排**：作者 v1.0.0 引擎离线 dry-run 两场景（默认、lab-redo）原样运行，8 阶段全 done、exit 0；决策日志含批次拒绝/修订重选、verify REVISE、SAFETY REJECT/APPROVE 与 RERUN-DECISION AMEND。论文 NV 实验与 L²+1 定律验证的 prompts/仪器描述未发布，未复现；64/66 离线测试通过（2 项 macOS 平台差异）。[上游入口和公开范围](../../../../SYNC_SCOPE.md)。

- **k-agents 合成结果判断**：作者四类输入已生成；用户暂时无法配置模型授权，评估暂缓，accuracy 尚未取得。[范围、输入、论文参考值与拟合异常](K_AGENTS_SYNTHETIC_COMPARISON.md)。

- **六种现成优化器**：2 个函数 × 2 个种子 × 6 个方法，每组 64 次目标调用，共 1,536 次。 合成函数对照；LILDE、AX、商业 JCM 和冷原子装置目标尚未接入。
- **带噪优化器对照**：10/18D × 两档噪声 × 10 重复 × 6 类方法，共 240 组、96,000 次调用。区分观测最好值与推荐点真值；[原文协议、结果与限制](OPTIMIZER_BENCHMARK_COMPARISON.md)。
- **作者腔冷却控制器**：13 组冻结控制器各运行 2 回合，并重算作者数据摘要。 小样本仿真，未重训；作者数据摘要不是新真实实验。
- **Pulser 脉冲与阻塞基线**：理想单原子 π 脉冲优化及双原子阻塞检查通过。 无噪声 MockDevice；没有论文 DRL 策略或真实门标定。
- **里德堡 IU/TU 参考实现**：QuTiP 四能级模型与 SB3-Contrib TRPO，各两个种子、每组 128 回合；最终 IU/TU 四基态平均得分 0.500000/0.493026，未学出有效 CNOT。[模型、结果与论文对照](RYDBERG_CONTROL_COMPARISON.md)。`rydberg_control.py` 共用动力学、动作映射与门输出评分。

- **里德堡失败原因分析**：复用归档模型、随机执行和中途轨迹，另做非零初值/去训练惩罚各两种子对照。确认最终 IU 幅度逐步触及零下界，但两个改动均未恢复有效门，失败原因仍待区分。[完整诊断](RYDBERG_CONTROL_COMPARISON.md)。

- **同模型平滑脉冲搜索**：复用 pycma 4.4.0，原始回报与四基态目标各两种子、每组 1,024 次评价。前者趋向近零驱动；后者基态得分达 0.952200/0.997676，但六实叠加态均分仅 0.362893/0.836064。后续完整通道评估见下项，仍非 IU/TRPO 复现。[配置、曲线与结果](RYDBERG_CONTROL_COMPARISON.md)。

- **首批更新与探索尺度**：原 IU 首批惩罚梯度范数为末端收益项的 16.36/10.63 倍。仅将初始 Gaussian 标准差从 1 降为 0.3 后，首批越界分量降至 0.078%，两种子各 128 回合后仍无有效门。原基线直接复用；失败结果、首批数组和最终模型均已保存。[分析与限制](RYDBERG_CONTROL_COMPARISON.md)。

- **训练目标与完整门质量**：复用 14 条旧脉冲与零驱动，计算保留泄漏的完整通道。两条 CMA 基态高分脉冲的 Haar 平均门保真度为 0.249625/0.804310；原四基态目标不能约束相对相位。理想相位修正仅作诊断；该次只重放旧脉冲，后续实际追加控制见下项。[完整指标与目标分析](RYDBERG_CONTROL_COMPARISON.md)。

- **新旧目标训练对照**：复用原 IU seeds 0/1，Haar 完整门目标各训练 128 回合，其余配置不变。最终两种子仍为零驱动，F_Haar=0.4、Fe=0.25，与原设置相同。目标补上相位约束，但此次短训练没有改善门操作；模型、失败经过与接续结果均已保存。[等预算结果](RYDBERG_CONTROL_COMPARISON.md)。

- **实际追加控制与相位修正**：复用两条旧 CMA 基态目标脉冲，分别追加 0.4 μs 受限控制。完整 Lindblad 重算后，seed 2/1 的 F_Haar 从 0.804310/0.249625 提高到 0.996068/0.924169，同总时长的降幅等待对照为 0.726761/0.244179。两条各搜索 512 次，共 1,024 次；没有新增 RL 训练。总时长从 0.4 增至 0.8 μs，泄漏从 0.002002/0.044797 增至 0.003307/0.061536；原始回报从 0.147504/−1.884141 降至 −1.727881/−3.943457。完整门效果改善，但额外激发成本没有解决原奖励偏向零驱动的问题。仅两条固定输入、一个优化器种子，不代表鲁棒性、硬件实现或论文 IU/TRPO 复现。[结果与成本](RYDBERG_CONTROL_COMPARISON.md)。

- **修正尾段的缩时与代价**：参考 RydOpt 的时长筛选和 SchusterLab 的占据正则思路，复用两条旧输入，完成三档尾段、两种目标共 12 组、3,084 次评价。seed 1 的最短达标尾段为 0.32 μs，总时长由 0.80 降至 0.72 μs；其中仅优化 Haar 的结果为 F_Haar=0.924404、泄漏=0.061171、额外占据惩罚=1.574294，旧值为 0.924169、0.061536、1.841716。seed 2 没有同时满足保真度、泄漏和占据条件的缩时结果。seed 1 只是相对旧修正的小幅改善，泄漏仍约 6.12%；seed 2 的 0.32 μs 代价目标保持 F_Haar=0.995899，但泄漏 0.003419 仍高于旧值 0.003307。0.24/0.16 μs 的全部结果均未达标，代价目标也未稳定胜过 Haar 目标。只比较两条固定输入和一个优化器种子，预设权重与容差是本地选择，不代表最优时长、鲁棒性、硬件结果或论文复现。[完整对照](RYDBERG_CONTROL_COMPARISON.md)。

- **Haar 训练收益与占据代价**：参考 RL4qcWpc 的分项加权思路，比较 Haar 门目标下占据权重 0、0.1、0.3、1，各两个种子、每组 128 回合；权重 1 的两组复用旧训练，其余六组新增 76,800 步。最终 7/8 组为零驱动、F_Haar=0.4；权重 0 的 seed 1 为 0.399033、泄漏 0.004837，完整门效果没有改善。旧好脉冲奖励排序改善，但短训练仍未学会有效门。[训练结果与公开代码参考](RYDBERG_CONTROL_COMPARISON.md)。

- **从好脉冲起步的残差训练**：参考 Residual Policy Learning 的固定基准加残差结构，完成好脉冲／零脉冲 × 初始探索标准差 0.03／1 × 两种子的 8 组对照，各训练 128 回合。好脉冲配合小幅探索，最终完整门 F_Haar 从 0.804310 提高到 0.974731/0.962333；其余六组最终约为 0.4。总时长仍为 0.4 μs，真实衰减与有限相互作用保持开启。 泄漏升至 2.27%/2.43%，旧搜索成本单列；一个旧脉冲和两种子不能证明鲁棒性，仍非论文复现。[中间曲线、失败组与完整结果](RYDBERG_CONTROL_COMPARISON.md)。

- **降低末端泄漏**：复用上一轮两条好脉冲，完成原目标与新增末端泄漏惩罚（λ=0/10）、各两个学习种子的八组对照。λ=10 在四个配对中均比原目标减少泄漏 9.8%–20.8%，完整门 F_Haar 略有提高；最低泄漏为 1.2829%，对应 F_Haar=98.1963%。所有组均保住起点门效果，但没有一组达到预设的“泄漏减半”。 占据代价未一致下降；参考 qopt 与 Q-CTRL，仍属本地数值对照。[全部配对与布居分析](RYDBERG_CONTROL_COMPARISON.md)。

- **泄漏改善的种子稳定性**：固定原设置新增学习种子 2–5，两条起点 × λ=0/10，共完成 16 次训练、204,800 步。八个新配对的泄漏均下降，相对降幅 14.44%–38.74%；其中 7/8 同时保住门效果，6/8 的 F_Haar 严格不下降。origin0／seed5 的 F_Haar 从 97.6455% 降至 97.1196%，下降 0.526 个百分点，超过预设 0.2 个百分点容差。因此不能认定泄漏与门效果的联合改善在新种子中一致重复。 只研究固定仿真条件下的训练随机性；两条起点同源，每起点仅四个新种子，未覆盖独立起点、长预算、物理参数扰动或硬件。新增组的泄漏减半且保 F 达标数为 λ0 0/8、λ10 2/8；软惩罚不保证门效果或泄漏硬阈值，占据代价也未一致下降。旧种子只作描述性补充，仍非原论文 IU/TRPO 复现。 [全部配对与训练曲线](RYDBERG_CONTROL_COMPARISON.md)。

- **每步保护门效果**：在已查看的两条起点、学习种子 2–5 上，新增八组“λ10 + 保真度保护”训练，并只读复用原 λ0/λ10 基线。此前退步最明显的 origin0／seed5，完整门 F_Haar 从 97.1196% 提高到 98.0397%，但泄漏从 1.2871% 增至 1.5753%。按原标准，相对 λ0 同时降低泄漏并保住门效果的组数从无保护的 7/8 降到 4/8；八组泄漏全部高于无保护 λ10。每步 F 不下降没有带来更好的最终联合表现，不建议直接替换原训练。 已见种子上的本地对照，未完成论文复现。[全部结果与被拒更新](RYDBERG_CONTROL_COMPARISON.md)。

**其他报告入口**：[Auctopus 公开范围](../../../../SYNC_SCOPE.md)、[Moon 自动调参](MOON_SIMULATION_COMPARISON.md)、[优化器带噪对照](OPTIMIZER_BENCHMARK_COMPARISON.md)、[腔冷却](CAVITY_COMPARISON.md)、[冷原子 MOT](COLD_ATOM_COMPARISON.md)、[磁梯度回归](MAGNETIC_REGRESSION_COMPARISON.md)、[测量反馈](MEASUREMENT_FEEDBACK_COMPARISON.md)、[SNAP qudit](QUDIT_SNAP_COMPARISON.md)、[资源感知优化](RESOURCE_AWARE_COMPARISON.md)、[鲁棒门](ROBUST_GATE_COMPARISON.md)、[里德堡控制](RYDBERG_CONTROL_COMPARISON.md)；训练前设定见[降低泄漏](RYDBERG_LEAKAGE_PROTOCOL.md)、[稳定性](RYDBERG_LEAKAGE_STABILITY_PROTOCOL.md)和[门效果保护](RYDBERG_FIDELITY_GUARD_PROTOCOL.md)。

## 环境与运行

命令在本方向目录执行。已验证 Python 3.11、macOS ARM CPU；锁文件为该平台解析结果，CUDA 或其他平台应单独解析，不能假定完全兼容。

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
```

随后在总仓库运行下列入口，输出目录必须尚不存在：

```sh
python3 scripts/run_experiment.py control-cavity --upstream .upstream/control-cavity --output directions/control/results/local-control-cavity
python3 scripts/run_experiment.py control-rydberg --output directions/control/results/local-control-rydberg
python3 scripts/run_experiment.py control-optimizers --output directions/control/results/local-control-optimizers
python3 scripts/run_experiment.py control-optimizer-benchmark --timeout 1800 --output directions/control/results/local-optimizer-benchmark
python3 scripts/run_experiment.py control-rydberg-iu --timeout 3600 --output directions/control/results/local-rydberg-iu
python3 scripts/run_experiment.py control-rydberg-diagnostics --timeout 1800 --output directions/control/results/local-rydberg-diagnostics
python3 scripts/run_experiment.py control-rydberg-pulse-search --timeout 1800 --output directions/control/results/local-rydberg-pulse-search
python3 scripts/run_experiment.py control-rydberg-exploration --timeout 600 --output directions/control/results/local-rydberg-exploration
python3 scripts/run_experiment.py control-rydberg-gate-objective --timeout 600 --output directions/control/results/local-rydberg-gate-objective
python3 scripts/run_experiment.py control-rydberg-objective-training --timeout 600 --output directions/control/results/local-rydberg-objective-training
python3 scripts/run_experiment.py control-rydberg-phase-correction --timeout 1800 --output directions/control/results/local-rydberg-phase-correction
python3 scripts/run_experiment.py control-rydberg-correction-cost --timeout 1800 --output directions/control/results/local-rydberg-correction-cost
python3 scripts/run_experiment.py control-rydberg-training-tradeoff --timeout 1200 --output directions/control/results/local-rydberg-training-tradeoff
python3 scripts/run_experiment.py control-rydberg-warm-start --timeout 1200 --output directions/control/results/local-rydberg-warm-start
python3 scripts/run_experiment.py control-rydberg-leakage --timeout 1200 --output directions/control/results/local-rydberg-leakage
python3 scripts/run_experiment.py control-rydberg-leakage-stability --timeout 3600 --output directions/control/results/local-rydberg-leakage-stability
python3 scripts/run_experiment.py control-rydberg-fidelity-guard --timeout 1800 --output directions/control/results/local-rydberg-fidelity-guard
```

作者 checkout 的克隆地址和精确提交见总仓库 `catalog/experiments.json`。在总仓库的 `.upstream/<实验 ID>` 克隆、checkout 指定提交；上游已跟踪文件必须保持干净。依赖与作者源码均不打包进子仓库。

MOT 作者旧环境依赖 Python 3.7 / TensorFlow 1.x；未与这里的 ARM Python 3.11 环境混装，改用 PyTorch 兼容移植。已按 release 预算完成训练（25,000 预热步 + 1,500,000 训练步），结果见 [MOT 对照](COLD_ATOM_COMPARISON.md)。

`PAPERS.md` 从总仓库目录生成。每个结果保留运行范围与未完成原因；合成数据、作者随仓数据和新运行结果分别记录。
