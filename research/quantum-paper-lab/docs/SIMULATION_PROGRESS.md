# 论文仿真累计进度

截至 2026-12-29 20:38（北京时间），五个方向共登记 **133 篇**，按论文去重，**107 篇已有仿真成果**。**累计完整复现 55 篇，部分复现 52 篇**。当前部分复现 52 篇、正在运行 0 篇，缺少条件 24 篇，另列背景或综述 2 篇。

| 方向 | 完整复现 | 部分复现 | 正在运行 | 缺少条件 | 背景或综述 | 登记合计 |
|---|---:|---:|---:|---:|---:|---:|
| [纠错与神经解码](../directions/qec/PAPERS.md) | 15 | 16 | 0 | 3 | 1 | 35 |
| [控制与优化](../directions/control/PAPERS.md) | 40 | 31 | 0 | 8 | 0 | 79 |
| [原子重排](../directions/rearrangement/PAPERS.md) | 0 | 2 | 0 | 8 | 0 | 10 |
| [成像与读出](../directions/imaging-readout/PAPERS.md) | 0 | 2 | 0 | 4 | 1 | 7 |
| [编译](../directions/compilation/PAPERS.md) | 0 | 1 | 0 | 1 | 0 | 2 |
| **总计** | **55** | **52** | **0** | **24** | **2** | **133** |

按[稳定 ID](../catalog/papers.json)和[复现分类](AGENT_GUIDE.md#论文复现进度分类)每篇只列一次。有历史运行的 128 篇共 [**925 条记录**](../catalog/runs.json)，包括基线、诊断和离线重算。缺少条件的 24 篇中，21 篇有过运行，3 篇还没有运行记录。

[本次变更](#本次变更) · [按偏差找案例](REPRODUCTION_DIAGNOSIS.md#复算后怎样修订结论) · [12 月 17 日批次明细](REPRODUCTION_20261217.md)

## 完整复现（55 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [Jarapla 与 Gundu，重复码神经解码](../directions/qec/REPETITION_NEURAL_COMPARISON.md) | 含推断设置，作者未确认。匹配在 d=3、5、7、11 的平均逻辑错误率为 4.12%、1.38%、0.34%、0.02%，各档均低于三个网络。单条解码匹配最快。d=5 批量排序随计时方法变化。 |
| [Braunstein 等，传态与贝尔不等式](../directions/control/DOMAINS_COMPARISON.md) | 图 1–4 的 12,184 个顶点与图 5 的 648 次比较达标。分界为 0.656914，原文约 0.66，差 −0.003086。 |
| [Bravyi–Kitaev，魔态蒸馏](../directions/qec/BRAVYI_KITAEV_COMPARISON.md) | 图 2、3 的五进一与十五进一协议均达标，输入错误率阈值分别为 17.2673% 和 14.1480%。 |
| [Bravyi–Haah，低开销魔态蒸馏](../directions/qec/BRAVYI_HAAH_COMPARISON.md) | 表 I 的 28 个最优序列、84 个数值和图 3 的 56 个点均达标。目标错误率低于 10⁻¹² 时，成本从 418.0 降到 187.9。 |
| [Bennett 等，BBPSSW](../directions/qec/BBPSSW_DOMAIN_COMPARISON.md) | **含推断设置，作者未确认。** 原图作图条件下图 1 的 114 个顶点和式 (7)–(10) 的 101 个采样点均达标。阈值 0.810710，原文 0.8107，差 +0.000010。 |
| [Rahn 等，级联码](../directions/qec/RAHN_CURVES_COMPARISON.md) | 图 3–6 的 16,414 个折点、表 I 的 10 项和正文 8 项均符合。五比特码阈值 0.137628，原文 0.1376，差 +0.000028。 |
| [Smith 与 Smolin，退化码](../directions/qec/SMITH_VERSIONS_COMPARISON.md) | **含推断设置，作者未确认。** 期刊图 1 按正文方向符合 1,117/1,117 点，最优码长 33，阈值 0.29517072，原文约 0.295。图 2 的 44 个折点与按初版正文精度显示的 3 条参考线均符合。图 1 照修订图注计算仅 261/670 个最佳速率点符合，[图 2 未舍入根直接比较](../directions/qec/SMITH_SMOLIN_COMPARISON.md)仍为 2/3 条。 <br> 补充对照见[散列点的码长与速率](../directions/qec/SMITH_ASYMPTOTIC_COMPARISON.md)中，相位翻转率 0.001 时最大每位速率为 0.003009，原文渐近式在此为 0.0071485。最低熵和最高速率分别取码长 155 和 25。 [双 Pauli 速率](../directions/qec/SMITH_TWO_PAULI_COMPARISON.md)中，总错误率 0.227091 时，后续级联码比正散列率高 1.414×10⁻⁶ 比特/物理位。 [通道矩阵](../directions/qec/SMITH_CHOI_COMPARISON.md)中，第 4 页的降解矩阵有两个符号超差，独立计算的 Choi 矩阵与印刷值相符。 [固定噪声速率](../directions/qec/SMITH_BEST_RATE_COMPARISON.md)中，总错误率 0.227091 时，外长 14 首次超过散列率，27 的每物理位速率最高，较散列率高 2.01275×10⁻⁵ 比特。 [双 Pauli 数值区间](../directions/qec/SMITH_WINDOW_COMPARISON.md)中，固定 5 in 27 码与两条基线的交点约 0.22708357、0.22749511。区间内 257 个样点均严格胜过两者。 [图 1 码长切换](../directions/qec/SMITH_TRANSITIONS_COMPARISON.md)中，正文比值下最优码长经 32 次切换从 1 逐步升至 33，图注字面比值下始终为 1。 将[图 1 扩至 128 个码长](../directions/qec/SMITH_LENGTHS_COMPARISON.md)后，按正文比值计算，阈值最高的码长仍为 33，较次优 32 高 1.71×10⁻⁶。图注字面方向的最优长度为 1，阈值 0.27358953，较图注约 0.295 低 0.02141047。 <br> [图 1 长码阈值界](../directions/qec/SMITH_LENGTH_BOUND_COMPARISON.md)显示，正文方向 m=33 的阈值 0.295170720410，比图注约值高 0.00017072。四层下界排除了 m≥129 超过原有最优值的可能。限于 p≤0.3 的重复码模型。图注字面方向最优仍为 m=1，m=33 只得 0.24602324。 <br> [第 3 页不对称信道的零速率最佳码长](../directions/qec/SMITH_BIASED_ZERO_COMPARISON.md)　qz 为 0.01、0.005 时，原文近似尺度 1/qz 为 100、200，最高零速率根的码长为 107、217，分别多 7、17。对应 qx 为 0.3659485051、0.4045399139。 <br> [第 3 页固定相位翻转率时的全码长最优性](../directions/qec/SMITH_BIASED_TAIL_COMPARISON.md)　qz 为 0.01、0.005 时，原文近似尺度为 100、200，最佳码长为 107、217，差 +7、+17。已排除所有更长码，较小的尾段起点比为 1.058018。 <br> [图 1 两种重复码基的逻辑信道和速率](../directions/qec/SMITH_DUAL_AXES_COMPARISON.md)　图 1 正文方向 Z 码与交换物理轴后的 X 码各通过 766/766 点，阈值 0.29517072，比图注高 0.00017072。字面方向 Z 码仅 348/766。 <br> [图 1 原始曲线能否分辨最优重复码长](../directions/qec/SMITH_PLOT_LENGTHS_COMPARISON.md)　图 1 正文方向阈值 0.29517072，比图注约 0.295 高 0.00017072。766 点中 510 点唯一确定码长，解释全线至少需 10 种。 <br> [第 2 页一般 Pauli 信道的联合概率公式](../directions/qec/SMITH_JOINT_LAW_COMPARISON.md)　第 2 页联合概率原式的 3838 个非零整数系数与逐串枚举完全一致。三信道 1524 项数值比较的最大差为 1.39×10⁻¹⁶。 <br> [图 1 从散列线反推偏置比并独立预测最佳速率](../directions/qec/SMITH_FIG1_BIAS_COMPARISON.md)　原图阈值约 0.295。散列线允许的偏置中点给出正文方向 0.29518044，差 +0.00018044，符合 766/766 点。图注方向 0.27359808，差 −0.02140192，仅符合 348/766 点。 |
| [Braunstein 与 Kimble，连续变量密集编码](../directions/control/DENSE_CODING_COMPARISON.md) | **含推断设置，作者未确认。** 密集编码及三条基线的 804 个容量值达标，压缩零拍交点 n=1。理想计数交点 1.883485761829，原文约 1.884，差 −0.000514238171。[六项原始差值](../directions/control/DENSE_CROSSINGS_COMPARISON.md)与[计数区间](../directions/control/DENSE_FOCK_COMPARISON.md)均保留。按原协议六项通过五项。正文压缩量 0.7809 回代可得 1.884，本篇接受这一处派生约数，作者舍入顺序未知。 |
| [Fern 等，广义 Shor 码与七位 CSS 码](../directions/qec/FERN_THRESHOLDS_COMPARISON.md) | **含推断设置，作者未确认。** 七个阈值两侧的收敛方向均符合。等轴时 15 位码门槛 0.850432423，25 位码为 0.916208433。四阶系数末档与原式差 −1.62×10⁻¹¹。 原半末位通过 4/9，未舍入值直接比一个末位为 8/9。四阶系数较 6.14726 高 0.000015747473，用正文 x、k 换算后高 0.000007706216。作者取整顺序未知。ε=0.3 只检验数学迭代。 [判据](../directions/qec/results/fern-thresholds-20261219/protocol.md) · [差值](../directions/qec/results/fern-thresholds-20261219/comparison.csv) · [复跑](../directions/qec/results/fern-thresholds-20261219/run.json) |
| [van Loock 等，宽带传态](../directions/control/BROADBAND_COMPARISON.md) | **完整复现（含推断设置，作者未确认）。** 图 5–7 的 1,049 个点、十个峰值和式 (78) 数值例均符合。用推断的 0.1 步长扫描，正文十个近似带宽全部吻合。连续求根按原 ±0.05 通过 1/10。式 (62) 换算得 0.501266，较正文 0.56 低 0.058734。 [十组扫描](../directions/control/results/broadband-20261214/grid.csv) · [连续解与差值](../directions/control/results/broadband-spectra-20261219/comparison.csv) |
| [van Loock 与 Braunstein，连续变量多部位传态网络](../directions/control/MULTIPARTITE_CV_COMPARISON.md) | 完整复现。图 1（N 个等压缩态）与图 2（单压缩态）共 12 条曲线、357 个矢量顶点全部吻合，最大绝对差 1.15×10⁻⁵。零压缩基线 1/2、无限压缩极限（1 与 1/√2）、最优辅助增益 g^(N) 以及 N=27 出现极值、N=30 极小值 0.499850 跌破 1/2 均复算成立。 [判据](../directions/control/results/multipartite-cv-20261219/protocol.md) · [逐项差值](../directions/control/results/multipartite-cv-20261219/comparison.csv) · [复跑](../directions/control/results/multipartite-cv-20261219/run.json) |
| [Christandl 等，自旋网络完美传态](../directions/control/CHRISTANDL_PERFECT_TRANSFER_COMPARISON.md) | 普通超立方体、三顶点路径的笛卡尔积和工程链均达到单位传输概率。路径积直接演化与解析值最大差 6.67×10⁻¹⁶。 均匀链有限时间扫描只检验选定时窗。任意时刻能否完美传输沿用原文谱条件，未由采样推断。 [结果](../directions/control/results/christandl-perfect-transfer-20261219/metrics.json) · [复跑](../directions/control/results/christandl-perfect-transfer-20261219/run.json) |
| [Gottesman–Kitaev–Preskill，振子量子比特编码](../directions/qec/GKP_CODEWORDS_COMPARISON.md) | Δ=0.5、0.25 的误码率为 1.21915% 和 5.35165×10⁻⁷，符合约 1% 和低于 10⁻⁶。图 2 恢复奇偶两族峰，九个峰与高斯包络最大差 3.94×10⁻⁶。九个错误子空间正交。 图 2 为分布和包络对照。式 (39) 是量级估计，Δ=0.25 的二阶矩光子数 7.51492，估算 16，二者不可当成恒等式。 [结果](../directions/qec/results/gkp-codewords-20261220/metrics.json) · [复跑](../directions/qec/results/gkp-codewords-20261220/run.json) |
| [Glancy 与 Knill，振子编码误差分析](../directions/qec/GLANCY_KNILL_GKP_COMPARISON.md) | 图 6、7 的无错概率 0.9 和 0.99 分别对应 Δ=0.214371、0.148873，光子数 10.39168、22.06547，对原文 10.4、22.1 差 −0.00832、−0.03453。先解析积掉一个变量复核，两档概率误差均小于 10⁻⁹。 旧求和截断漏掉梳齿。原文第 4 页按无错概率指定光子数。若先把 Δ 舍入到 0.149 再代回，得到 22.02706，差 −0.07294，未过 ±0.05。此项作为提前舍入的敏感性对照。 [结果](../directions/qec/results/glancy-knill-gkp-20261220/metrics.json) · [复跑](../directions/qec/results/glancy-knill-gkp-20261220/run.json) |
| [Duan、Giedke、Cirac 与 Zoller，高斯纠缠纯化](../directions/control/DUAN_GAUSSIAN_PURIFICATION_COMPARISON.md) | m 模投影子空间维数为 C(j+m−1,j)。m=16 时每对 2.03237 ebits，初始 2.33691。式 (9) 给出 2.487 至 28.809 ns，原文 8 ns 在窗内。 固定 j 的条件纠缠保持不变，损耗降低选中概率和总产率。有限 m 不等于渐近极限。 [结果](../directions/control/results/duan-gaussian-purification-20261220/metrics.json) · [复跑](../directions/control/results/duan-gaussian-purification-20261220/run.json) |
| [Christandl 等，任意态完美传态](../directions/control/CHRISTANDL_ARBITRARY_TRANSFER_COMPARISON.md) | 量子传输时间 π/√2，概率与 1 相差小于 10⁻¹¹。d=2、3、4 的经典精确值 18、55.285714、155.657143，与缩并链差小于 10⁻⁹。 式 (52) 是渐近估计，相应值 14、40、114，差 4、15.285714、41.657143。均匀链限制沿用原文谱论证，有限分母逼近仅作示例。 [结果](../directions/control/results/christandl-arbitrary-transfer-20261220/metrics.json) · [复跑](../directions/control/results/christandl-arbitrary-transfer-20261220/run.json) |
| [Duan、Giedke、Cirac 与 Zoller，连续变量不可分判据](../directions/control/DUAN_GIEDKE_INSEPARABILITY_COMPARISON.md) | 对称热损耗临界时间和部分转置判据一致。另算 123 个非对称损耗点，按两端局域方差选取权重，判定一致。高温近似与精确值之比 0.997845，距 1 为 0.002155。 非对称样例用于检验推广范围，有限采样不能证明一般定理。 [结果](../directions/control/results/duan-giedke-inseparability-20261220/metrics.json) · [复跑](../directions/control/results/duan-giedke-inseparability-20261220/run.json) |
| [Simon，连续变量 Peres–Horodecki 判据](../directions/control/SIMON_PERES_HORODECKI_CV_COMPARISON.md) | 500 个物理样本中 215 个纠缠，式 (34) 与部分转置谱分歧 0。另有 300 个物理可分样本和 100 组标准形检查。可分组方差和最小 5.29819，高于下界 4。 随机测试只覆盖所列样本，真空方差为 1/2。充分性结论限于两模高斯态。 [结果](../directions/control/results/simon-peres-horodecki-cv-20261220/metrics.json) · [复跑](../directions/control/results/simon-peres-horodecki-cv-20261220/run.json) |
| [Vidal 与 Werner，可计算纠缠度量](../directions/control/VIDAL_WERNER_NEGATIVITY_COMPARISON.md) | 纯态与同向态负性公式最大误差分别为 1.00×10⁻¹⁵、6.67×10⁻¹⁶。传态上界成立。r=0.6、透射率 0.7 时对数负性 0.969068 bit，符合解析值。 高斯算例使用部分转置后的谱。同向态的 PPT 与可分等价不外推至任意混态。 [结果](../directions/control/results/vidal-werner-negativity-20261220/metrics.json) · [复跑](../directions/control/results/vidal-werner-negativity-20261220/run.json) |
| [Dür、Vidal 与 Cirac，三比特不等价纠缠](../directions/control/DUER_VIDAL_CIRAC_GHZ_W_COMPARISON.md) | 实际施加局域矩阵后最大误差 2.49×10⁻¹⁶。GHZ 和 W 三缠结分别为 1、0。W 约化并发度 2/3，平均平方 4/9，N=3 至 7 符合 2/N。 比较时去除归一化和整体相位，数值例只检验所选轨道及不变量。 [结果](../directions/control/results/duer-vidal-cirac-ghz-w-20261220/metrics.json) · [复跑](../directions/control/results/duer-vidal-cirac-ghz-w-20261220/run.json) |
| [Hofmann 等，连续变量传态转移算符](../directions/control/HOFMANN_TRANSFER_OPERATOR_COMPARISON.md) | 式 (13) 原计算误差 1.55×10⁻⁵，升至 Fock 数 0–80 和 160 点求积后为 2.49×10⁻¹⁴，低于 10⁻⁹。式 (18) 最大差 1.39×10⁻¹⁶，相位模长距 1 不超过 3.34×10⁻¹⁶。平均保真度符合 (1+q)/2。 保留原精度失败记录。增加截断和求积阶数只改善数值精度，输入、物理模型和容差保持原样。 [结果](../directions/control/results/hofmann-transfer-operator-20261220/metrics.json) · [复跑](../directions/control/results/hofmann-transfer-operator-20261220/run.json) |
| [Shor 与 Smolin，分块纯化](../directions/qec/SHOR_CHART_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。表 I 的 16 种输入均吻合。表 II 用步长 0.000060 扫描、遇半取偶，14 个印数全部吻合。图 3 按 0.0001 取点，202 个实线正产率节点和 832 个图形位置均符合。k=5 的连续阈值为 0.809643912，原文 0.8096，差 +0.000043912。表和图分别推断，作者的工作簿和制表程序未取得。连续根按原 ±0.00005 通过 9/14，同横坐标产率按半线宽通过 609/832。 [阈值原始差值](../directions/qec/results/shor-chart-20261219/comparison.csv) · [显示值](../directions/qec/results/shor-chart-20261219/display.csv) · [复跑](../directions/qec/results/shor-chart-20261219/run.json) |
| [Olivares 等，非结论性光子减除传态](../directions/control/OLIVARES_IPS_TELEPORTATION_COMPARISON.md) | 式 (21)/(22) 互差 ≤3.6×10⁻¹⁵。图 4 四条 IPS 曲线与 TWB 虚线（140 点）逐点全部通过（3 设备单位 = 1 线宽容差；曲线 a 首点位于底边疑被锚定（推断），偏差 0.0032 单列）；图 5 x_th 实线从 arXiv 源 EPS 提取，六探针点与本地求根最大差 0.00073（x_th(0.9)：EPS 0.70857 对本地 0.708055）；τ_eff=0.5 始终低于 TWB。 [结果](../directions/control/results/olivares-ips-teleportation-20261220/metrics.json) · [复跑](../directions/control/results/olivares-ips-teleportation-20261220/run.json) |
| [Peters 等，单原子冷却](../directions/control/PETERS_V1_COMPARISON.md) | 完整复现（仅初版仿真）。图 4 仿真网络在 30/30 个共同点冷却更快，38/38 个共同点能量更低。表 I 三组综合排名一致。原数值标准下，冷却时间通过 69/100，表 I 通过 4/36，图 7 首达九成奖励晚 500 回合。[原仿真 2a5e8271](https://github.com/wq19901103wq/quantum-paper-lab-public/commit/2a5e8271d4cce9ecae4a6730a4933c0aa73bbe30) · [修订版](../directions/control/PETERS_BLOCKS_COMPARISON.md) · [结果](../directions/control/results/peters-v1-20261220/metrics.json) · [复跑](../directions/control/results/peters-v1-20261220/protocol.md) |
| [Raussendorf、Browne 与 Briegel，簇态单向量子计算](../directions/control/RAUSSENDORF_CLUSTER_QC_COMPARISON.md) | 稳定子与 Procedure 1–3 全部分支（618：旋转 192、Hadamard 192、π/2 相位门 64、CNOT 170）保真度 = 1；CNOT 按式 (24) 在 15 比特簇生成元+随机抽查下 = 1；π/2 相位门按式 (31) = 1。本地扩展：固定 Clifford 基穷举 2 次测量即可实现 U_z(π/2)（论文未主张最少）。 [结果](../directions/control/results/raussendorf-cluster-qc-20261220/metrics.json) · [复跑](../directions/control/results/raussendorf-cluster-qc-20261220/run.json) |
| [Sanders 等，微波 SNAP 控制](../directions/control/SNAP_STUDENT_COMPARISON.md) | 完整复现（仅初版仿真）。**含推断设置，作者未确认。** 由参数量推断门控宽度和表 3 学生对应关系。五专家平均不保真度 0.000462，表 2 为 0.000694。蒸馏在 514 参数时更差，在 1,608、4,308 参数时更好。[同种子对照](../directions/control/SNAP_SEEDS_COMPARISON.md)中，4–8 位五组均逐档下降。首轮 7/8 档符合分界，4 位合计 4/5 次低于 0.01。最大误差仍超差。 |
| [Bennett 等，纠缠浓缩](../directions/control/BENNETT_ENTANGLEMENT_CONCENTRATION_COMPARISON.md) | 式 (6)(8) 显式态矢量误差 ≤1.67×10⁻¹⁶。图 1 峰值 0.25/0.49234/0.68198/0.88916 对读数 0.25/0.492/0.685/0.881 最大差 0.00816。n=2,4 处处不优于 Procrustean 且无交点，n=8、32 各 2 交点，与原文结构一致。 [判据](../directions/control/results/bennett-entanglement-concentration-20261220/protocol.md) · [复跑](../directions/control/results/bennett-entanglement-concentration-20261220/run.json) |
| [Huelga 等，频率标准纠缠](../directions/control/HUELGA_RAMSEY_ENTANGLEMENT_COMPARISON.md) | 式 (14) 共同极限差 0.0；图 3 两种制备同一极小。图 4 虚线最大差 0.091、实线 0.201 个百分点（读数 1.9–6.8%、3.2–9.0%）；脚注 15 改进 1.924% 对原文约 2%。实线用对称子空间精确 QFI 代替原文算法，二者等价。 [判据](../directions/control/results/huelga-ramsey-entanglement-20261220/protocol.md) · [复跑](../directions/control/results/huelga-ramsey-entanglement-20261220/run.json) |
| [Bose，未调制自旋链](../directions/control/BOSE_SPIN_CHAIN_COMPARISON.md) | 图 2 的 79 柱与 79 纠缠点最大差 0.000457、0.000787；图 3 的 79 个最优时间柱按论文口径（\|f\| 三位小数等价时刻、区间并集、1 个量化单位容差）**79/79 通过**；次口径（F 舍入）74/79，5 个显示末位差单列。N=80 保真度 0.687688 高于 2/3；Airy 渐近与四自旋环达标。 [结果](../directions/control/results/bose-spin-chain-20261219/metrics.json) · [复跑](../directions/control/results/bose-spin-chain-20261219/run.json) |
| [Knill–Laflamme–Milburn，线性光学](../directions/control/KLM_LINEAR_OPTICS_COMPARISON.md) | NS₁ 概率 1/4、c-sign 1/16、BM₁ 传送 1/2 误差 ≤2.22×10⁻¹⁶；BMₙ 显式仿真 n=1,2,3 实测成功率 0.5/0.6667/0.75，条件态误差 ≤4.97×10⁻¹⁶、成功率误差 ≤5.6×10⁻¹⁶；傅里叶移位恒等式对每个 k ≤1.9×10⁻¹⁵。初版三处错误已修正，原结果作废，见[事后调整](../directions/control/results/klm-linear-optics-20261220/protocol.md)。 [复跑](../directions/control/results/klm-linear-optics-20261220/run.json) |
| [Bowen 与 Bose，传送退极化信道](../directions/control/BOWEN_TELEPORTATION_DEPOLARIZING_COMPARISON.md) | 式 (1) 显式传送电路误差 1.67×10⁻¹⁶；可分界限违反量 2.22×10⁻¹⁶；d=3 Weyl 谱误差 3.33×10⁻¹⁶；式 (22)–(23) 误差 1.07×10⁻¹⁴。式 (25) 按论文 Haar 平均口径成立：500 资源 × 400 输入平均最大违背 −0.0137，单输入恒等式 C−F = h(r)Σtᵢ(1−tᵢ)xᵢ² 验算至 10⁻¹⁵。论文逐输入推理前提有反例（F = 1.0197 > C = 0.6537），保留为辅助发现。经 codex astra 两轮评审更正检验口径与矩阵对数实现后重判。 [判据](../directions/control/results/bowen-teleportation-depolarizing-20261220/protocol.md) · [复跑](../directions/control/results/bowen-teleportation-depolarizing-20261220/run.json) |
| [Cavalcanti、Jones、Wiseman 与 Reid，EPR 导引实验判据](../directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md) | 式 (74) 按 (1+4n)/(4√(n(1+n))) 计算，n=1 得 0.883883；式 (64) 在 μ=0.65 的比值 0.919239；式 (57)、(66) 独立求根均为 0.577350。图 2 三条边界（式 71 纠缠、式 74 加性导引、式 77 EPR-Reid 导引）按 arXiv 源 EPS 栅格数字化逐点对照全部通过（加性导引 603/603 段、纠缠边界 455/455 段、EPR-Reid 导引 381/381 段，均在 ±4 像素带内）。普通导引理论界 μ=1/2 为引用 Wiseman 2007 的值。 [结果](../directions/control/results/cavalcanti-steering-criteria-20261220/metrics.json) · [复跑](../directions/control/results/cavalcanti-steering-criteria-20261220/run.json) |
| [Horodecki、Horodecki 与 Horodecki，一般传态信道与单态份额](../directions/control/HORODECKI_TELEPORTATION_SINGLET_FRACTION_COMPARISON.md) | 同向信道与 (Fd+1)/(d+1) 最大差 2.23×10⁻¹⁶；式 (29)–(30) 另在 8 组 Bell 对角信道上验证（最大差 6×10⁻⁴）。混态准蒸馏 n=16 单态份额 0.997403、成功率 0.002350。第 VI–VII 节（2026-12-25）：σ_F 按原文滤波闭式 F/(F+(1−F)/n²)→1、p→0；同一滤波使阈值态 ρ_F 的 F→0；滤波优化（含配对近奇异初值，可达构造性 2/3）下 ρ_F 与满秩各向同性态搜索最佳值 0.667/0.667/0.900、0.6444 全 <0.99（下界 F_best≤S≤C<1，引用原文阈值定理）。式 (29)–(30) 另在 8 组 Bell 对角信道验证（可分态取 max(1/2, p_max) 与经典策略分支）；式 (2)–(9) twirl 不变性已数值验证。 [结果](../directions/control/results/horodecki-teleportation-singlet-fraction-20261220/metrics.json) · [复跑](../directions/control/results/horodecki-teleportation-singlet-fraction-20261220/run.json) |
| [Wootters，双量子比特形成纠缠](../directions/control/WOOTTERS_EOF_COMPARISON.md) | 完整复现。12 个原输入和 6 个对照的显式分解均达到闭式下界，最大误差 3.37×10⁻¹⁵ bit。360 个随机分解均符合下界。旧 BFGS 与旧闭式的最大差 1.25×10⁻⁸ bit 仍保留。[逐态结果](../directions/control/results/wootters-optimal-20261226/comparison.csv) · [复跑](../directions/control/results/wootters-optimal-20261226/run.json) |
| [Kitaev，量子线未配对 Majorana 费米子](../directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md) | 完整仿真复现。四个区间的劈裂包络长度均为 0.9102392266 个格距，与式 (15) 最大差 2.22×10⁻¹⁶。用 16–32 站预测 33–96 站，64 个能差均符合容差。旧七点直接拟合仍偏高 7.95%。 [逐点表](../directions/control/results/kitaev-splitting-20261226/splitting.csv) · [复跑](../directions/control/results/kitaev-splitting-20261226/run.json) |
| [Ralph 与 Huntington，无条件连续变量密集编码](../directions/control/RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 2–3 的 8523 个线段中心均吻合。n=5 时，0.48、0.33 都是两位小数下严格获胜的最大方差。连续上界仍比原文约数高 0.006446、0.005289，超出原 ±0.005。 [方差扫描](../directions/control/results/ralph-variance-20261226/variance.csv) · [复跑](../directions/control/results/ralph-variance-20261226/run.json) |
| [Adesso、Serafini 与 Illuminati，多模连续变量纠缠](../directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md) | 完整复现。图 1 六条曲线的 256 个折点和图 2 的 16 根可测柱均吻合。总模数增大时，双模纠缠趋于零，丢掉一模后的纠缠在 b=1.5 时趋于 0.632227 nat。 [逐柱读数](../directions/control/results/adesso-scaling-20261226/fig2.csv) · [复跑](../directions/control/results/adesso-scaling-20261226/run.json) |
| [Cochrane、Ralph 与 Milburn，条件传态](../directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 4–8 的增益、相位和与数差曲线均吻合。减光子单独超过 2/3 的区间为 (0.18158038, 1/3]，左端为近似值。成功率与奇猫态保留差异。 [逐点对照](../directions/control/results/cochrane-protocols-20261226/curves.csv) · [复跑](../directions/control/results/cochrane-protocols-20261226/run.json) |
| [Dell’Anno 等，非高斯传态](../directions/control/DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md) | 完整复现。单光子相对双模真空的增益最高 53.709%。五种输入与减光子的交点均在原文区间内。等权 Bell 态在相干输入 r=0.5 时输给减光子态。 [逐点对照](../directions/control/results/dellanno-properties-20261226/curves.csv) · [复跑](../directions/control/results/dellanno-properties-20261226/run.json) |
| [Osborne 与 Nielsen，量子相变中的纠缠](../directions/control/OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。单点纠缠与次近邻峰在 λ=1，最近邻峰在 0.795986。λ=1.4 时升温使并发度从 0.072162 升至 0.079248。两张热图直接读轴通过 719/1200 点，统一换算后全部符合。 [逐点对照](../directions/control/results/osborne-surfaces-20261226/surfaces.csv) · [复跑](../directions/control/results/osborne-surfaces-20261226/run.json) |
| [Fiurášek，高斯变换与双副本蒸馏](../directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md) | 完整复现。192 组固定输入的反馈与条件协方差一致，96 组双副本分步与直接映射吻合。六类输入保留一对就能达到对数负性上界，最大差 1.45×10⁻¹⁵ 比特。 [逐组对照](../directions/control/results/fiurasek-optimum-20261226/cases.csv) · [复跑](../directions/control/results/fiurasek-optimum-20261226/run.json) |
| [Wolf 等，高斯形成纠缠](../directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。32 组混态的联合上下界吻合。两个温度下 60 组正长度排序符合，τ=1 在 0.055533 反超。图 4 通过 784 点。图 2 非对称线仅 1/31 点在线宽内。 [逐点对照](../directions/control/results/wolf-fiber-20261226/lines.csv) · [复跑](../directions/control/results/wolf-fiber-20261226/run.json) |
| [Adesso 与 Illuminati 的高斯纠缠度量与负性排序](../directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。式 (39) 字面仅 145/955 通过，按式 (37) 确定分支后 955 组吻合。严格反转 89 点。百万组均未越界，另有 50 组凸性反例。 [逐点对照](../directions/control/results/ordering-bounds-20261226/curves.csv) · [复跑](../directions/control/results/ordering-bounds-20261226/run.json) |
| [Cirac 等的噪声信道分布式相位估计](../directions/control/CIRAC_DISTRIBUTED_QC_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。理想阈值 11、93。式 (27) 互推通过 122 个点，退相位使优势区间上端从 966.70 降至 798.24。图 3 实际纯化参数未知。 [逐点对照](../directions/control/results/cirac-node-costs-20261226/curves.csv) · [复跑](../directions/control/results/cirac-node-costs-20261226/run.json) |
| [Sørensen 与 Mølmer 的热运动离子纠缠门](../directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 3 的 3920 点与图 5 两条解析线 348 点通过。非共振修正把后段均方根差从 0.03204 降至 0.01638。图 4、5 实线仍有逐点偏差。 [逐点对照](../directions/control/results/thermal-ion-gate-20261226/curves.csv) · [复跑](../directions/control/results/thermal-ion-gate-20261226/run.json) |
| [Opatrný、Kurizki 与 Welsch 的减光子传态](../directions/control/OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。减光子后平均保真度上升 0.09585，条纹可见度上升 20.51 个百分点。原文四个绝对值的严格判据均未过。 [逐点对照](../directions/control/results/odd-cat-transfer-20261226/curves.csv) · [复跑](../directions/control/results/odd-cat-transfer-20261226/run.json) |
| [Asenjo-Garcia 等的准一维原子与光相互作用](../directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 3 规则反射 456/456，图 5 透明窗口 667/667。图 6 无耦合第一原子点线仅过 24/66，图 7 按共振处衰减率时四线吻合。 [逐点对照](../directions/control/results/green-spectra-20261226/curves.csv) · [复跑](../directions/control/results/green-spectra-20261226/run.json) |
| [HHPW 低空间开销魔态蒸馏](../directions/qec/HHPW_COMPARISON.md) | 完整复现（含推断设置，作者未确认）。图 5.1 九种电路的 27 项资源和阶数、9 项首项系数均与附表相符，曲线 53/54 点通过。协议 23 的最高噪声点 4.2710×10⁻⁹ 对原图 2.7939×10⁻⁹，重复十批仍超差。 [逐点对照](../directions/qec/results/hhpw-circuits-20261226/curves.csv) · [复跑](../directions/qec/results/hhpw-circuits-20261226/run.json) |
| [Macchiavello 的 Bell 态纯化与收敛域](../directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md) | 完整复现。6,160 个过半初态全部收敛。图 1 按原初值 0/22，事后推断初值 22/22，作者未确认。式 (7) 存在取等边，式 (9) 驻点为鞍点。 [逐点对照](../directions/control/results/bell-trajectories-20261226/curves.csv) · [复跑](../directions/control/results/bell-trajectories-20261226/run.json) |
| [Knill、Laflamme 与 Zurek 的级联容错阈值](../directions/qec/KLZ_THRESHOLDS_COMPARISON.md) | 完整仿真复现。17 个计数和 4 个保守阈值按显示精度相符。32 种误差共轭保持封闭。表 II 严格相等 7/9，允许相位 8/9，图 1 下半 8/16 列符合。 [逐项计数](../directions/qec/results/klz-networks-20261226/counts.csv) · [复跑](../directions/qec/results/klz-networks-20261226/run.json) |
| [AGP 距离三纠错码的阈值与辅助态制备](../directions/qec/AGP_THRESHOLD_COMPARISON.md) | 完整仿真复现（含推断设置，作者未确认）。三张矩阵 84 格按印刷精度吻合。CNOT 和辅助态分别为 35235、2330 对，定理 3 的下界成立。式 (35) 的倒数比式 (36) 低 5.71×10⁻¹⁰，旧临界率容差 1/4。 [逐项计数](../directions/qec/results/agp-pairs-20261226/matrices.csv) · [复跑](../directions/qec/results/agp-pairs-20261226/run.json) |
| [Dennis 等的拓扑量子存储](../directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md) | 完整复现，限 v1 自身数值。按原连通常数支持 1.14% 充分条件。五个尺寸各 6000 次，时空最短链失败 64、12、2、0、0 次。约 11% 来自引文，熵零点在所引误差范围外。 [时空对照](../directions/qec/results/dennis-spacetime-20261226/matching.csv) · [复跑](../directions/qec/results/dennis-spacetime-20261226/run.json) |
| [Lewenstein 等的纠缠见证优化](../directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md) | 完整复现（横坐标网格为推断设置，作者未确认）。50 档各有 8 个独立零积态。图 1、2 的 200 个值全过 1 pt 和 0.15 pt，最大差 0.09856 pt 以内。两种容噪量同时在 b=0.27 取网格峰值 0.00346374 和 0.00357692。 一般随机秩三投影未算。 [逐点差值](../directions/qec/results/lewenstein-boundaries-20261226/comparison.csv) · [复跑](../directions/qec/results/lewenstein-boundaries-20261226/run.json) |
| [Tacchino 等 v1，量子感知机与二值图案识别](../directions/control/TACCHINO_PERCEPTRON_COMPARISON.md) | 2018 年 v1 核心仿真完整复现。图 4 八组采样均符合，穷举得 274 个正例。图 3d 的严格柱高只过 216/256，有 128 项取等反例。图 3d 的附加采样解释含推断设置，作者未确认。[逐格记录](../directions/control/results/tacchino-perceptron-20261227/fig3.csv) |
| [Nakajima 等，空间复用量子储备池](../directions/control/NAKAJIMA_MULTIPLEXING_COMPARISON.md) | 完整仿真复现（含推断设置，作者未确认）。图 3B 三种 V 的记忆容量严格随阶数上升，V=1、V=5 各阶在 10–15% 内吻合原文，V=25 全部五阶偏高约 25–30%。图 5 的 NARMA 5/10/15/20 在全部 V 下随阶数下降，NARMA15 V=25 与 NARMA20 V=1 几乎逐点吻合；记忆函数形状与附录 B ESN 参照吻合。保留差异：V=25 记忆容量超差、NARMA2 高 V 略升、NARMA5 V=25 改进约 32 倍强于原文约 6–10 倍。附录 A 其余 τΔ 与图 6–11 未算。经 codex astra 评审修正下标、时序、数值秩与读数后确认。 [判据](../directions/control/NAKAJIMA_MULTIPLEXING_PROTOCOL.md) · [结果](../directions/control/results/nakajima-multiplexing-20261227/metrics.json) · [复跑](../directions/control/results/nakajima-multiplexing-20261227/run.json) |

## 部分复现（52 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [Miao 等，冗余校验与神经解码](../directions/qec/MIAO_BP4_COMPARISON.md) | 图 6–10 支持增加校验和利用简并性。码距 10、噪声 4.5% 时，三次 18 轮训练的 FER 为 0.197%–0.207%，原图约 0.092%，并高于优化基线。64 轮降至 0.0457%，接近原图 0.0435%。 |
| [Chongder，置信度与转交解码](../directions/qec/CONFIDENCE_GATE_COMPARISON.md) | 按正文条件，阈值 0.95 下主种子的转交量为 13.732%，独立测试准确率为 99.154%。表 2 为 6.19% 和 99.812%。五个种子均支持转交有效，但未同时达到两项数值。作者代码与正文的噪声、标签和评估范围存在差异。 |
| [Arlt 等，自动设计非局域光子门](../directions/control/NONLOCAL_GATES_COMPARISON.md) | 图 1–4 共 13 张图，在每路一个光子的条件下，714 个矩阵元素与目标的最大差为 0。逐路移位后可延后筛选。若只限制总数，图 3d 两门串联的扩展算例多出 01→00 和 11→10。一般串接未决。 |
| [Schuld、Sweke 与 Meyer，数据编码及变分量子模型频谱](../directions/control/SCHULD_ENCODING_COMPARISON.md) | 图 3 的失配对照和图 5 五种电路的非零频率均符合。图 4 串行五次的 RMSE 中位数 0.15978，高于原图约 0.02221。五阶可达，训练停步与取例未确认。[逐种子结果](../directions/control/results/schuld-encoding-20261227/training.csv) [Schuld 等图 4 的串行编码](../directions/control/ENCODING_ORDER_COMPARISON.md)。按图中目标构造五次串行电路，RMSE 为 9.32×10⁻¹⁶。按字面图注，最低为 0.16577。 |
| [Adesso、Serafini 与 Illuminati 的连续变量极值纠缠](../directions/control/ADESSO_EXTREMAL_ENTANGLEMENT_COMPARISON.md) | 部分复现。图 9 的 421 个顶点全部吻合。两族在 p=3、4 换序，但 p=4 的内部态比两端高 0.000031355 nat。图 2 仅 26/106 通过。 [反例矩阵](../directions/control/results/entropy-inversion-20261226/counterexample.json) · [复跑](../directions/control/results/entropy-inversion-20261226/run.json) |
| [Verstraete 等的四比特九族与混合三缠结](../directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md) | 部分复现。九个显式映射及四个代表态的 40 个偏迹指标均符合。按印刷式，九族 Jordan 块符合 8/9，G 的零三缠结分解通过 0/12。按超行列式求根后通过 12/12。 [偏迹](../directions/control/results/verstraete-jordan-20261226/reductions.csv) · [复跑](../directions/control/results/verstraete-jordan-20261226/run.json) |
| [Douglas 等的光子晶体冷原子多体模型](../directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md) | 部分复现。图 2 的 11,175 个折点和图 3 主图的 380 个归一化形状点吻合。图 3 绝对值按 5、4.56 MHz 只通过 47、61 点。由原图重建 60 个修正后的 FDTD 点。 [逐点对照](../directions/control/results/induced-cavity-20261226/curves.csv) · [复跑](../directions/control/results/induced-cavity-20261226/run.json) [Douglas 等图 3b 的耦合幅值](../directions/control/CAVITY_SCALE_COMPARISON.md)。固定参数通过 61/380 点，最小二乘通过 371 点。共同乘数区间约为 [1.2324134, 1.2379640]，中点通过 380 点。 |
| [Dür 等的量子中继器、纯化资源与等待时间](../directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md) | 图 4、7、8 的 229 点均通过。按图注图 12 通过 83/200，取 p₂²=0.95 后通过 200/200。第 12 页 A、B 四个时间及 C 两个额外槽数符合。 含推断设置，作者未确认。图 14 有 28 个点计入容差后仍低于整步消耗下限。方案 B 的 20,301 组初态均未复现资源量，方案 C 的 Werner 初态首层未达 0.96。 [结果](../directions/control/results/dur-loops-20261226/metrics.json) · [复跑](../directions/control/results/dur-loops-20261226/run.json) |
| [Murao 等的多粒子纠缠纯化](../directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md) | 部分复现。表 I 的 5 个门槛按首个达标格重现，图 2 两路通过 20/20、19/20。三粒子 f=0.51 时直接效率 0.032696，低于间接的 0.034006。四至六粒子 60 点归一化效率均为直接较高。 [逐点对照](../directions/control/results/ghz-survival-20261226/curves.csv) · [复跑](../directions/control/results/ghz-survival-20261226/run.json) [Murao 等表 I 与无配对分量的阈值](../directions/control/GHZ_THRESHOLD_COMPARISON.md)。表 I B 列 5/5 符合。无配对分量的四、五粒子门槛为 4/11、8/23，比第 3 页小数高 0.005176、0.018914。 |
| [Vedral 与 Plenio，相对熵纠缠与 Bures 度量](../directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md) | 部分复现。例 1–4 的十个原输入在全部双量子比特可分态上优化，相对熵最大差 1.46×10⁻⁹ nat。图 2 的 482 个折点均吻合。最大纠缠态按定义得到 0.585786，式 (42) 给 1。 [逐例结果](../directions/control/results/vedral-ppt-20261226/examples.csv) · [复跑](../directions/control/results/vedral-ppt-20261226/run.json) |
| [Gutiérrez 等的逐门噪声与 Steane 码伪阈值](../directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md) | 表 VI 相干 Z 的三次、四次标度符合。系数原文 558、7870，本次 168、4067.125。表 XII 的失真、距离阈值原文 7.92、39.8 毫弧度，本次 11.016、60.673。 含推断设置，作者未确认。六个校验的 120 类次序均未解释非对角系数。原始门表、重试规则及其他轴的逐门仿真仍缺。 [结果](../directions/qec/results/gutierrez-cat-20261226/metrics.json) · [复跑](../directions/qec/results/gutierrez-cat-20261226/run.json) |
| [Adesso 与 Illuminati，最优传态](../directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md) | 部分复现。图 1 九条曲线的 304 个顶点在横纵各 5 单位内。三模混态 n₁=1、n₂=2、r=0.25 有真正三方纠缠，论文网络的最优保真度为 0.498671，未超过 0.5。 [九条曲线](../directions/control/results/adesso-teleportation-20261226/figure.csv) · [复跑](../directions/control/results/adesso-teleportation-20261226/run.json) [Adesso 与 Illuminati 的混态传态](../directions/control/ADESSO_WINDOW_COMPARISON.md)。热噪声 (1,2) 下，平均压缩 r 在 (ln(2)/4, ln(11/4)/4] 时有真正三方纠缠而最优 F≤1/2。r=0.25 时 F=0.498671，差 −0.001329。 |
| [Eisert 等的机械链开关与远端纠缠](../directions/control/EISERT_SWITCH_COMPARISON.md) | 图 1 无损曲线通过 2,695/2,700 点，按共同纵轴比例推断可通过全部。图 2 取第一个局部峰通过 0/100。c=0.1 的无限链在 n=504 仍有 0.000002091 的正峰。含推断设置，作者未确认。原始开关与选峰程序、有限热库的模式数、截止频率和耦合标定仍缺。 |
| [Parker、Bose 与 Plenio，连续变量纠缠量化与纯化](../directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md) | 部分复现。图 1、2、4 的 856 个点吻合。图 5 按门定义积分，正增益从原图 32 个格点变为 26 个。去掉相位里的 h 能重现图线，但该改法与测量定义不一致。 [图 5 逐点表](../directions/control/results/parker-surfaces-20261226/fig5.csv) · [复跑](../directions/control/results/parker-surfaces-20261226/run.json) [Parker 等图 5 的读数坐标](../directions/control/PARKER_PHASE_COMPARISON.md)。图 4 通过 121/121 点。图 5 按波包中心通过 11/121 点，正增益 26 个，比原图少 6 个。按相位重标记通过 121/121 点。 |
| [Browne 等，高斯化与蒸馏](../directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md) | 部分复现。两版图 2、3 和 v5 图 4 吻合，含推断设置，作者未确认。v1 增益峰位置 λ=0.411760，高度超差。归一化态收敛有反例。 [两版对照](../directions/control/results/browne-iterations-20261226/curves.csv) · [复跑](../directions/control/results/browne-iterations-20261226/run.json) [Browne 等命题 4 的收敛条件](../directions/control/BROWNE_LIMIT_COMPARISON.md)。临界振幅约 3.088277。第 15 轮截断至 32,768 光子时保真度接近 1，算全后仅约 0.000606，极限为 0。 |
| [Volya 与 Zelevinsky 的开放多体系统超辐射相变](../directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md) | 部分复现。图 5 两种间距都分出 35 个快态和 35 个慢态。图 6 重现有效占据数越界。图 7 间距 50 时原图升高 84.18 个百分点，32 个样本只升高 39.48–62.35 个百分点。 [三档曲线](../directions/control/results/volya-occupancies-20261226/fractions.csv) · [复跑](../directions/control/results/volya-occupancies-20261226/run.json) |
| [Schier 等，离子搬运](../directions/compilation/RLIONS_QV_COMPARISON.md#50-比特的限时实测) | [表 II 同题限时](../directions/compilation/RLIONS_DEADLINE_COMPARISON.md)下，6 比特 1,839/5,000 次按时且更短，加一秒下限后为 5,000/5,000。图 4–6 的 84 个均值和表 III 的 5 个上限吻合。50 比特的 100 题上，本地学习组和固定组都按时完成，分别比原文启发式少 13.226% 和 11.875%。作者 RLIonS 最终方案少 36.286%，逐题截止时的结果仍未知。[逐题结果](../directions/compilation/results/rlions-50-20261221/comparison.csv) · [复跑](../directions/compilation/results/rlions-50-20261221/protocol.md) |
| [Sivak 等，强化学习纠错](../directions/qec/SIVAK_TRANSFER_COMPARISON.md) | 图 S8 中档的累计收益和曲线误差达标。图 5c 的规模效应与训练条件仍有差异。 [早期](https://zenodo.org/records/17566522)和[新版](https://zenodo.org/records/18896801)的公开归档以 Willow 实测数据为主。从两版压缩包的文件目录未找到图 5c 大码距的完整训练配置。 [图 5c 三档学习速度](../directions/qec/SIVAK_SENSITIVITY_COMPARISON.md)中，12 组新训练均未达到速度要求。先导组每门 1、10 个参数时分别比原图红线低 29.85%、29.75%，沿用的 30 参数组低 1.28%。 [原始设置核对](../directions/qec/SIVAK_FIG5C_SETTINGS.md)显示，40 和 50 个候选分别见于处理器实验和图 5a，图 5c 的实际批量仍未知。 [逐距重算](../directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md)发现排序随训练设置反转。[联合扫描](../directions/qec/SIVAK_JOINT_SWEEP_COMPARISON.md)的五种设置均低于红线，仍未确认七个码距的收敛规律。 |
| [Kuzmanović 等，失谐鲁棒门](../directions/control/ROBUST_QUTRIT_COMPARISON.md) | 续训后零失谐转移率 94.19%，六段达标点均不含零。原报 45.4 MHz 已撤回。图 5 训练区 748 个数值均在原图笔画内，图 6 不保真度 59/179 点吻合。[修正结果](../directions/control/results/robust-qutrit-20261216/reviewed.json) |
| [Schuld 等，量子干涉分类器](../directions/control/SCHULD_IRIS_COMPARISON.md) | 表 I 两条电路类别正确。表 II 两组简单 Iris 全对，同心圆误判显著减少。第 2、3 类先映射后多错 379/20,000 次。[固定特征的全部划分](../directions/control/SCHULD_POPULATION_COMPARISON.md)中，平均误判率约从 7.42% 升到 9.45%。直接复制态时接受概率至少为 0.5452，论文为 0.50。作者的映射顺序和划分未确认。 |
| [Fujii 与 Nakajima，量子储备池](../directions/control/FUJII_RESERVOIR_COMPARISON.md) | [图 4c 时间曲线](../directions/control/FUJII_LAG_COMPARISON.md)给出的两个误差下界超过表 II。延迟 16 的目标框与案例 1 错开一步重合。延迟 17 无需投影的例 1 没有达到[原图覆盖程度](../directions/control/FUJII_PHASE_COMPARISON.md)。 [核心结论复核](AI_REVIEW_20261221.md)　表 I 五项随虚拟节点增多而改善。表 II 六组末 200 步误差都高于前 200 步。 [表 II 自主预测](../directions/control/FUJII_MG_COMPARISON.md)六组均超差，四组有输入越界。图 5 左栏三条曲线达标。图 8 短时记忆整线通过 29/48，正文奇偶校验整线未通过。 [图 8 误差棒](../directions/control/FUJII_SPREAD_COMPARISON.md)有 548 个可读点，其中 534 个仿真标准差比原图大。即使 28 个缺失点全部吻合，仍有 55/96 条均值曲线超出误差上限。原文没有给标准差容差。 <br> [图 8 误差棒的两种读法](../directions/control/FUJII_ERROR_BARS_COMPARISON.md)显示，按标准差读图，短时记忆通过 29/48 条，奇偶校验为 0/48。假设图中为标准误，分别为 37/48 和 0/48。沿用原 20 系统样本。另一个读法只作诊断，未改变均值及整线均方根误差。 <br> [图 5、8 共用五自旋实例](../directions/control/FUJII_SHARED_SETTINGS_COMPARISON.md)。 <br> [原表 I 的五项线性回归基线和信号起点](../directions/control/FUJII_NARMA_LR_COMPARISON.md)　Fujii 表 I 线性基线从 0 或 1 起算，一步预测均通过 4/5，同步均为 0/5。N5 原值 0.003，从 1 起算得 0.00294178，差 −0.00005822，从 0 起算差 −0.00006202。 <br> [图 8 中虚拟节点数对两种容量的影响](../directions/control/FUJII_VIRTUAL_GAIN_COMPARISON.md)　图 8 的短时记忆增益在 48 组中原图平均 3.35636、本地 4.52059，差 +1.16423。奇偶校验 27 个完整组原图平均 3.43565、本地 2.95272，差 −0.48293。 <br> [图 12 五自旋随机输入的五个 NARMA 任务](../directions/control/FUJII_RANDOM_NARMA_COMPARISON.md)　量子系统 178/240 点符合，线性回归 0/5、回声网络 2/18。NARMA5 在 τΔ=128、V=50 时，原图 0.00011096，本次 0.00010179，差 −0.00000917。 |
| [Braunstein 与 Kimble，连续变量传态](../directions/control/BRAUNSTEIN_KIMBLE_COMPARISON.md) | [网格和光子数对照](../directions/control/BK_MESH_COMPARISON.md)。式 (12) 两项保真度 0.628458、0.248745 均符合。图 2a 推断每轴 60 格，按整列比较，输入、量子输出各有 1、974 个距离超过 12 像素。图 2b 中心约 −0.270，原条件为 −0.220533，差 +0.049467。原图谷底在第 892 行，放宽投影后的行号上界为 857.54。含推断设置，作者未确认。仅改显示可解释图 2b 的轮廓，不能当作归一化分布。未取得作者数组、绘图代码或显示约定。 [复跑](../directions/control/results/bk-mesh-20261219/run.json) <br> [位移核重算](../directions/control/BK_KERNEL_COMPARISON.md)中，图 2b 的归一化中心高 0.04947。改用等向坐标换元，中心接近原图，仍有 804 个双向距离超出 12 像素。 |
| [Cirac 等，腔间态传输](../directions/control/CIRAC_TRANSFER_COMPARISON.md) | 补偿后接收振幅与 1 的差约 2.22×10⁻¹⁶。图 2 三条布居曲线未达标。 补充对照见[Cirac 等的腔间传输](../directions/control/CIRAC_PULSES_COMPARISON.md)。首谷的横纵坐标量化与插值合计至多 0.000459，无法解释 0.01029 的偏差。图 3 重跑通过 3/150 点。 |
| [Birnbaum 等，光子阻塞](../directions/control/BIRNBAUM_BLOCKADE_COMPARISON.md) | 表 I 的 36 组简并度相符。补图 1 黑虚线的关联通过 386/386，透射通过 317/344。 [峰区图上线宽](../directions/control/BIRNBAUM_NORMAL_COMPARISON.md)中，两组折线在图上均覆盖 72/72，纵差仍为 45/72、46/72。 <br> [补图 1 的失谐标定](../directions/control/BIRNBAUM_CALIBRATION_COMPARISON.md)显示，72 点各自都有允许的横坐标，共 137 段。左右峰各取三个点就能排除共同的线性缩放加平移。限于已算稳态折线的支撑范围。原图透射仍为 317/344，关联为 386/386。 <br> [补图 1 峰区横移](../directions/control/BIRNBAUM_QUANTIZATION_COMPARISON.md)。 <br> [补图 1 黑虚线的左右峰共同约束](../directions/control/BIRNBAUM_SYMMETRY_COMPARISON.md)　原坐标透射 317/344，关联 386/386，变化均为 0。若要求共用严格递增的镜像节点，72 个透射峰区顶点最多配成 8 对，386 个关联顶点最多配成 157 对。 <br> [补图 1 双峰的峰高、位置与半高宽](../directions/control/BIRNBAUM_WIDTH_COMPARISON.md)　补图 1 左峰高读图 0.05891418、稳态 0.05956424，差 +0.00065006，超过半线宽 0.00039409。两峰位置差均为 0，半高宽差 −0.00046063、−0.00017844 均能用半线宽内的纵移单独重现。 <br> [理论稿图 6 的反聚束与聚束时段](../directions/control/BIRNBAUM_DELAY_AREA_COMPARISON.md)　图 6 正文约 80 ns，原图上穿 79.9792 ns，本地 79.9934 ns，较原图晚 0.0142 ns。首段负面积绝对值为 39.0520 和 39.2256 ns，差 +0.1736 ns。 |
| [Zhang 等，连续变量传态](../directions/control/ZHANG_TELEPORT_COMPARISON.md) | 输出保真度 0.68618 和噪声 2.82094 dB，按原文精度为 0.69 和 2.82 dB。[图 19 的两类输入](../directions/control/ZHANG_TRANSFER_COMPARISON.md)中，给定图 10 的谱，图 19 方块及三角通过 14/14。按图 8 前推只通过真空，7、12 mW 缺增益。 [补充对照](../directions/control/ZHANG_PUMP_MODEL_COMPARISON.md)。图 10 允许每档分别选损耗后，按图注 0.019/W 和正文半高半宽 5.4 MHz，仍有 6/8 档无法同时解释两支谱。 |
| [Takeno 等，压缩光谱](../directions/control/TAKENO_OPO_COMPARISON.md) | 改用角频率后图 3 全部 588 点和图 4 色带边界 5,367 点通过。按印刷式直接代入普通频率只通过 78 点。[周期驱动与被引文献](../directions/control/TAKENO_DYNAMICS_COMPARISON.md)均支持角频率。图 4 黑线沿泵浦路径通过 200/200 点。3.9° 理想极限和八档方块仍未解决。 [补充对照](../directions/control/TAKENO_IDEAL_COMPARISON.md)。3.9° 时，即使取相同均方根下最不利的分布，无损极限也只有 −8.673703 dB，较正文 −8.66 dB 低 0.013703 dB。1.5° 时差 −0.001998 dB。 <br> 图 3 的方块为理论计算，所用[八档实测标定](../directions/control/TAKENO_IDEAL_COMPARISON.md)未取得。 |
| [Duan 与 Kimble，多原子纠缠](../directions/control/DUAN_COMPARISON.md) | 两腔 36 种读出和十原子例达标。五原子概率按原式为 0.00017442，原文 0.00019，差 −0.00001558。 [等待时间分布](../directions/control/DUAN_DURATION_COMPARISON.md)中，按原公式，在正文的平均次数内至少成功一次的概率分别为 63.23% 和 61.01%，属本地推算。 [GHZ 点击记录](../directions/control/DUAN_GHZ_COUNTS_COMPARISON.md)中，N=2 至 12 的非等幅端点目标都只接受全 h，条件概率与推导差不超过 2.78×10⁻¹⁷。 [脉冲数反演](../directions/control/DUAN_PULSES_COMPARISON.md)中，两种模型下十原子均仅 M=50、51 同时符合概率和平均轮数。五原子没有可行整数。 [可分端点误纳](../directions/control/DUAN_ENDPOINTS_COMPARISON.md)中，两算例若要同时吻合，印刷式需误纳两类可分端点各约 90.99% 才能达到下限，直接计数需约 82.67%。原文排除可分态，反推不改变五原子判定。 <br> [复叠加态条件点击概率](../directions/control/DUAN_COMPLEX_CLICKS_COMPARISON.md)显示，九组复目标共 2,044 条偏振记录，校正相位后各有一条达标。保真度与 1 的最大差为 4.44×10⁻¹⁶，十原子全 h 条件概率为 0.00039822。这九组是本地输入，论文未列出对应概率。该结果以各脉冲发出一个光子为条件，不能解决五原子绝对成功率的差异。 <br> [偏振点击、原子条件态和纯度](../directions/control/DUAN_CONDITIONAL_COMPARISON.md)　两至十原子的 4079 条前缀中，条件态保真度与 1 最大相差 4.45×10⁻¹⁶ 以下。五原子末步全 h 的正文二项参照为 1/32，逐步集体产生条件下为 1/6，差 +13/96。 <br> [单腔两组成功率能否由偏振不平衡同时解释](../directions/control/DUAN_POLARIZATION_BIAS_COMPARISON.md)　五原子正文为 0.00019、5400 次，印刷式为 0.00017442、5733.29 次。直接占用模型在均匀偏振处取得最高 0.00018，差 −0.00001，平均次数高 155.56。十原子两项仍符合。 |
| [Duan、Wang 与 Kimble，中性原子门](../directions/control/NEUTRAL_GATES_COMPARISON.md) | 图 3 的五条波形按峰值归一后，4,790 个顶点均吻合。八个保真度数值均偏低。 <br> [离散光场与波形高度](../directions/control/NEUTRAL_BATH_COMPARISON.md)　按输入波形推断的 1,024 点平方和归一，图 3A 四条反射的绝对高度符合 3,833/3,833 点。离散外场下，正文的耦合敏感性达标，图 3B 的八个保真度仍偏低。1,024 点是推断设置。正文衰减约定下静态损失 0/52，引文约定下 52/52。时变部分沿用旧记录，原相位样本未公开。 |
| [Lougovski 等，W 态边界](../directions/control/W_STATE_COMPARISON.md) | 图 2 三个极值、图 3–10 抽取的边界点相符。图 12 在 R=0.5 时下界 0.3523 比容差上缘高 0.00033228。 [图 11、12 的 2+2 边界](../directions/control/W_REFLECTIVITY_COMPARISON.md)中，输出端模型在原反射率下只过 2/12。取 η≥0.5 时，同图六点分别需要 0.527173 至 0.549671、0.579208 至 0.601358。 [共同角度](../directions/control/W_COMMON_ANGLE_COMPARISON.md)中，同一角度偏移可覆盖 12 点，印刷值只通过 2/12。 <br> [两类边界的共同角度](../directions/control/W_SHARED_WITNESS_COMPARISON.md)显示，图 12 的 R=0.1、0.3 两点在整个候选角度区间内均被排除，上界分别低于原图容差下沿 0.01938、0.00388。仅限式 (30) 的输出端损耗假设。R=0.2、0.6 缺该组归档输入，其余未排除点不能判为相容。 <br> [图 11、12 混态上界](../directions/control/W_PRODUCT_POINTS_COMPARISON.md)。 <br> [前次汇总的图 11、12 损耗虚线最小值区间](../directions/control/W_JOINT_BOUNDS_COMPARISON.md)　37 点中 12 点的最小值区间全部落在容差内，21 点可排除，4 点在当时未决。图 12 完全可分态 R=0.5 原图 0.33196772，下界 0.35230000，至少高 0.02033228。 <br> [图 11 完全可分混态剩余四点](../directions/control/W_HIGH_R_COMPARISON.md)　R=0.2 原图 0.58279015，全局最小值 0.60123193，差 +0.01844178，达标。R=0.7 至 0.9 均超差。图 11、12 的 37 点合计 13 点在容差内，24 点排除，未决 0 点。 [图 10–12 的相位对照](../directions/control/W_PHASES_COMPARISON.md)中，限制同相能对上 116/116 个虚线点。开放相位后，图 12 的完全可分态可比原图容差下沿低 0.04894。 |
| [Duan、Kuzmich 与 Kimble，热囚禁原子单光子源](../directions/control/DUAN_HOT_COMPARISON.md) | 精确积分式 (20)–(23)。图 2、3、5、7、8 的理想虚线各 256 点在推断 Ω_m/g=3,20,2,5,5 与显示比例 √（T/255）下均落在 1 EPS 点内。图 4 的 ḡ/κ=2,…,6 五个圆圈差值不超过 0.00019；图 2 的 P_spon=4.0277%、P_tran=0.03966% 符合。图 3 短脉冲 P_spon=33.71%（原文 36%）、P_tran=6.76%（原文 3.2%），图 6 第三组失配 0.0048%（原文 6.9%），图 7、8 运动原子噪声未吻合。含推断设置，作者未确认。 [判据](../directions/control/results/duan-hot-2003-20261219/protocol.md) · [逐项差值](../directions/control/results/duan-hot-2003-20261219/comparison.csv) · [复跑](../directions/control/results/duan-hot-2003-20261219/run.json) |
| [Duan 与 Kimble，腔辅助光子门](../directions/control/PHOTONIC_CPF_COMPARISON.md) | 式 (1) 的四组相位与复位、图 2a 的三项时间达标。图 2b、2c 分别通过 1/5 和 0/5。 [离散外场及连续场下界](../directions/control/CPF_RESERVOIR_COMPARISON.md)显示，按本次输入、归一和损失定义，加密网格无法消除 10 项超差。 |
| [Kimble 等，量子无损干涉仪](../directions/control/QND_OPTICS_COMPARISON.md) | 表 II 四行及图 10、12–14 所比曲线通过。图 4 虚线的 PDF 抽样通过 14/101 点，[EPS 全部顶点](../directions/control/QND_DASHED_COMPARISON.md)通过 16/117 点，其余五线通过 197/197 点。允许源图顶点取整后，85 对同频点给出的共同压缩因子范围仍与虚线不相容。 [期刊图 4](../directions/control/QND_JOURNAL_COMPARISON.md)的虚线仍有 84/152 个位置在读图误差外超差。其余五线中心值通过 118/128，计入读图误差后没有明确超差点。 [图 4 的坐标缩放](../directions/control/QND_SCALES_COMPARISON.md)中，相邻两段的斜率比排除了此前未覆盖的极小和极大倍率。 |
| [Boozer 等，单原子激光](../directions/control/BOOZER_LASER_COMPARISON.md) | 图 7、8 四能级布居吻合。图 13c、14c 的蓝线各有 1,995 个可读位置，分别通过 638、506 个。 [两窗交集](../directions/control/BOOZER_OVERLAP_COMPARISON.md)中，图 13、14 双模预测在各 201 个重叠时刻均未同时命中两窗。 <br> [图 12c、d 偏振权重](../directions/control/BOOZER_POLARIZATION_COMPARISON.md)显示，原双偏振平均只通过 2/99。两面板共用非负权重时，最小最大绝对误差约 0.00120958，达到原容差的 10.25 倍。限于归档常相位模型，不含偏振相干项。未确认原作者场参数和失谐设置。 <br> [图 12 双偏振相干项的可行性](../directions/control/BOOZER_COHERENCE_COMPARISON.md)　原双偏振平均通过 2/99。等权时两面板最难点需要的归一相干幅度分别为 0.74177 和 0.80428。逐点允许任意相干项时，共同权重可在 0.21175 至 0.80521 之间。 <br> [图 12 两偏振稳态的相干项与对称性](../directions/control/BOOZER_MODE_SYMMETRY_COMPARISON.md)　图 12c、d 原模型通过 2/99。即使逐点选择无损偏振投影，97 个非零点仍超差。两面板最大偏差处的理论最低光子数为 0.01545628、0.02157247，比原图高 0.01112501、0.01706211。 |
| [Winklmann 等，原子检测](../directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md) | 图 4、5 按推断背景得到的 72 个方差和 48 个误差率均通过。图 6–11 仍有偏差。 |
| [Anteneh，光学参数估计](../directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md) | [图 5 新八次选模](../directions/imaging-readout/ENSEMBLE_SEEDS_COMPARISON.md)中，七次完成，四次集成在多数点更准，七次平均误差都更高。一次失败。含推断设置，作者未确认。 [图 5 新测试集](../directions/imaging-readout/ENSEMBLE_HOLDOUT_COMPARISON.md)上，作者集成在 33/40 档更准，重训只在 17、17、13 档更准。 [原测试集复核](AI_REVIEW_20261221.md)　图 5 三个种子分别有 40、40、37 档低于标签噪声，胜过单网的只有 16、16、12 档。 v4 图 9 用作者模型和代码取样通过 40/40。图 10 两面板为 38/39、36/38。独立重训图 5 三次均未重现集成的平均优势。图 11 统一误差后也未重现边界优势。 [图 5a 胜出档数](../directions/imaging-readout/ENSEMBLE_MAJORITY_COMPARISON.md)的留出结果为作者 33/40、三组重训 17/40、17/40、13/40。第三组的 95% 同时区间上界为 13 档。 |
| [Bausch 等，AlphaQubit](../directions/qec/ALPHA_READOUT_COMPARISON.md) | 扩展数据图 2a 的三态密度 183/183。按图注先验，后验读数 833/1,035。原解码器训练仍缺。 |
| [Yan 等，神经解码基准](../directions/qec/NEURAL_DECODERS_COMPARISON.md) | [码距 5 两档训练](../directions/qec/YAN_MLP_SCALE_D5_COMPARISON.md)。码距 5 的 Large MLP 从十万条扩到五十万条，选模错误率均值从 8.86933% 降到 3.24400%，分别比原图高 1.35265、0.67611 个百分点。独立测试从 9.24200% 降至 3.38533%，仍高于匹配的 1.46800%。<br> [码距 3 整批训练](../directions/qec/YAN_MLP_SCALE_COMPARISON.md)。码距 3 从 10 万条扩到 50 万条，三次选模错误率均值由 1.83000% 降到 1.55267%，匹配为 1.67000%。独立测试由 1.78667% 降到 1.52867%，匹配为 1.59000%。按全信道加权，平均错误率由 1.82384% 降至 1.61314%，匹配为 1.71751%。结构化网络在千万级数据下的饱和和低位宽联合优势仍未决。<br> [历史 CPU 分段模型](../directions/qec/YAN_LOOKUP_COMPARISON.md)在未见输入上的错误贡献比匹配多 0.13941 个百分点。<br> [早期核心结论复核](AI_REVIEW_20261221.md)中，九个模型纠正的错误都少于新增错误。 图 3a 码距 3 大网络 MLP 均值 1.8200%，原图约 1.6767%，差 +0.1433 个百分点，在容差内。码距 5 均值 8.92800%，原图 7.51669%，差 +1.41131 个百分点。 [训练输入覆盖率](../directions/qec/YAN_COVERAGE_COMPARISON.md)在码距 3 和 5 分别为 94.92% 和 8.714%。 [表 2 双平台周期](../directions/qec/YAN_JOINT_CYCLES_COMPARISON.md)中，按表 6 的网格，码距 3、5、7 各有一组剪枝分配符合两平台周期和乘加数。码距 9 按表 6 多出 14,728,128 次乘加。只有放宽到 720 个位置才能同时吻合，无法组成完整时间层。 <br> [图 3a 的样本覆盖率](../directions/qec/YAN_COVERAGE_SHIFT_COMPARISON.md)显示，固定组内错率，码距 3、5 分别至少需再有 421、6,560 个已见输入，才使两项均值及三次 MLP 的范围约束同时成立。原选模集未改变。覆盖率反演只要求三次预测都落入原图范围，不能确认端点或作者的样本构成。 <br> [图 3a 逐轮选模](../directions/qec/YAN_SELECTION_BOUND_COMPARISON.md)。 <br> [表 18 拆分错误后的经典基线](../directions/qec/YAN_BP_EDGES_COMPARISON.md)　码距 3、5 的 BP 加 OSD 原文为 2.05%、1.59%，本次 1.73267%、1.35067%，差 −0.31733、−0.23933 个百分点。BP 也超差。 <br> [图 3a 大网络选模与测试两套样本的联合约束](../directions/qec/YAN_SHARED_COVERAGE_COMPARISON.md)　图 3a 码距 5 大网络选模均值 8.928%，比原文 7.516686% 高 1.411314 个百分点。固定组内错误率时，码距 3 和 5 的选模数据都找不到满足均值、两端和 MWPM 的共同已见比例。 <br> [表 2 的实际逐层剪枝与两种并行度的周期数](../directions/qec/YAN_LAYER_CLOCKS_COMPARISON.md)　表 2 码距 5 的周期数为 75 和 35，按表 6 的尺寸逐层算得 78.1 和 31.9，差 +3.1 和 −3.1。四个码距均无同时命中乘加数及两个周期数的位置数。 <br> [图 3a、3b 四个码距的 MWPM 基线](../directions/qec/YAN_FIGURE3_MWPM_COMPARISON.md)　图 3a 匹配基线 4/4 符合。码距 7、9 的原图约为 0.9300%、0.6400%，本次为 1.0480%、0.6400%，差 +0.1180、约 0 个百分点。 |
| [Liu–Poulin，神经置信传播解码器](../directions/qec/NBP_DECODERS_COMPARISON.md) | [Liu–Poulin 图 2 的双侧解码](../directions/qec/NBP_SECTORS_COMPARISON.md)。图 2a 的 BP 约 6.958%，双侧实算 7.06619%，差 +0.108 个百分点。旧 NBP 双侧有标记失败已达 0.64571%，原图约 0.00528%。旧逻辑检查漏掉一个方向。原始残差缺失，旧权重与脚本不匹配，未按修正版重训，图 4、5 未算。 |
| [Hu 等，GraphQEC](../directions/qec/GRAPHQEC_BB144_COMPARISON.md) | [核心结论复核](AI_REVIEW_20261221.md)　BB144 基线错误率为网络的 19.60 倍。BB 阈值排序与原文相反，逐档移除 14 次仍相反。 [图 S1 码距 7 网络](../directions/qec/GRAPHQEC_D7_ENDPOINT_COMPARISON.md)覆盖 2/14 点，新端点与首发计数相容。图 S1 码距 3 的网络和匹配基线通过 28/28。BB144 解码 40 万次，表 1 为 0.0000955，本次 0.0000949776，差 −0.0000005224，与首发计数相容。采用发布权重，未重训或还原动态停机。 <br> [表 1 标准误](../directions/qec/GRAPHQEC_TABLE_ERRORS_COMPARISON.md)显示，表 1 的 19 个发布标准误均与独立逻辑位公式相符。BB144 网络印数为 1.30×10⁻⁶，按整次解码的下界为 2.69×10⁻⁶。四个 BB 项的印数均低于按整次计算的最小标准误。首发直方图未知，原有解码比较仍按整次统计。 <br> [表 1 累计样本和 12 组倍率](../directions/qec/GRAPHQEC_TABLE_JOINT_COMPARISON.md)中，19/19 个错误率与首发计数相容。 <br> [图 S1 纳入全部追加样本后的匹配阈值](../directions/qec/GRAPHQEC_POOLED_FIT_COMPARISON.md)　正文阈值为 0.005299，首发计数重算 0.005298725，差 −0.000000275。本地合并后为 0.005274648，差 −0.000024352，仍超差。 <br> [图 S1 四十点计数波动与共同阈值](../directions/qec/GRAPHQEC_JOINT_FIT_COMPARISON.md)　图 S1 原文阈值 0.005299，合并追加计数后为 0.005274648，差 −0.000024352。首批与合并批对首发计数的双侧抽样尾概率为 0.4953、0.4303。 <br> [表 1 颜色码基线排序与逐次配对约束](../directions/qec/GRAPHQEC_RANKING_COMPARISON.md)　表 1 的 d=7 印数 0.0192 并列，首发 BP 多错 2 次，本地少错 203 次，每轮差 −0.00045873。两批分别校正五个码距后均仅 d=3、9、11 对任意配对稳健。 <br> [表 1 两种 BB 码的错块概率和每次失败错位数](../directions/qec/GRAPHQEC_BB_FAILURES_COMPARISON.md)　BB144 网络原印数 0.0000955，本地 0.0000949776，差 −0.0000005224。基线相对网络的 S11 倍率从首发 18.1911 到本地 19.5958，主要来自错块率的 14.9021 倍。 <br> [第 7 页 BB 两种解码器的阈值与共同选点条件](../directions/qec/GRAPHQEC_BB_THRESHOLDS_COMPARISON.md)　BP-OSD 和网络阈值原文为 0.007582、0.007619，首发筛选差 +0.000293737、−0.000289693。原规则 72 个窗口和补回正计数后 77 个窗口均无共同命中。 <br> [正文两种 BB 阈值对拟合权重的敏感性](../directions/qec/GRAPHQEC_BB_WEIGHTS_COMPARISON.md)　BP-OSD 与网络正文阈值为 0.007582、0.007619。等权差 +0.000293737、−0.000289693，独立位逆方差加权差 +0.000120420、+0.000207126。四种权重均未命中。 <br> [BB 正文两阈值能否通过共同删点解释](../directions/qec/GRAPHQEC_BB_SUBSETS_COMPARISON.md)　BP-OSD 和网络阈值原文为 0.007582 和 0.007619，等权差 +0.000293737 和 −0.000289693。15,848 种共同选点各有 21 和 28 种单独符合，未能同时符合。 [作者正式版归档](https://zenodo.org/records/24387907)的 03 包中，full_acc_results.csv 的 BB144 神经解码行在物理错误率 0.005 下为 1,568,000 次、5,095 个错块、22,009 个错位。保留原先对首发版本的比较，不把两批合并。 |
| [Colmenarez 等，表面码编码](../directions/qec/COLMENAREZ_COMPARISON.md) | 表 1 的 30 种设计相符，补图 S4 通过 361/362。旋转 ME 码距 11 每百万次多 1.55 个错误。 [加态计数](../directions/qec/COLMENAREZ_RESIDUES_COMPARISON.md)中，候选 4000 万次下，仅 105/362 个区间强制错误数为 4 的倍数。 <br> [图 5 与补图 S4 相邻码距的抑制比](../directions/qec/COLMENAREZ_DISTANCE_COMPARISON.md)显示，两版各 272 组中 271 组方向相同。旋转 ME 码距 9 到 11 的抑制比，正式版约 11.9296，固定双批为 5.5926，差 −6.3370。固定双批通过 360/362 点，加入四处追样后为 361/362。比值比较未加入追样，也未另设容差。 <br> [补图 S4 原图与分解图配对解码](../directions/qec/COLMENAREZ_DEM_COMPARISON.md)　索引 5 原图每百万次 1.4000 个错误，原方法 2.9500，差 +1.5500。改权重为 2.8333，差 +1.4334，均超出 1.2151 的容差。相邻两点仍通过。 <br> [图 5 加态和补图 S4 的布局对照](../directions/qec/COLMENAREZ_LAYOUT_COMPARISON.md)　加态 225 组中 178 组两布局均有图值，两版各 174 同向、3 反向、1 并列，布局差均在两侧原容差之和内。 <br> [图 5 和 S4 加态三种编码的共同最优选择](../directions/qec/COLMENAREZ_BEST_COMPARISON.md)　150 组中有 109 组读数齐全，两版均为 UE 错误率最低，本地一致 109/109。最差的 S4 最低率读数 0.14666052，本地 0.14725750，差 +0.00059698。 <br> [图 5 与 S4 加态编码的相邻码距交点](../directions/qec/COLMENAREZ_CROSSINGS_COMPARISON.md)　两个版本各 24 组原图和固定双批曲线均有交点。非旋转 UE 码距 9 至 11 的交点从图上约 0.0717286 移到 0.0720148，差 +0.0002862。 <br> [图 5 和补图 S4 加态曲线随物理噪声的局部斜率](../directions/qec/COLMENAREZ_P_SLOPES_COMPARISON.md)　正式版 S4 的 332 个可比区间与仿真全部同向。斜率最大差在旋转 ME 码距 11，原图 7.695453、双批 5.575638，差 −2.119815。预印本同处差 −2.120182。 <br> [图 5a 旋转 UEA 额外翻转的有效概率](../directions/qec/COLMENAREZ_BRIDGE_RATE_COMPARISON.md)　67 个可读点中，原电路符合 4 点，末端等概率逻辑翻转仅符合 3 点，额外桥接 X 仿真符合 67 点。码距 11、p=0.0719686 时原图 0.409249，逻辑翻转预测 0.385596，差 −0.023654。 [补充对照](../directions/qec/COLMENAREZ_COMPARISON.md)。取得此前未能下载的作者第二版归档。960 对电路去掉绘图坐标后逐行相同，900 对检测器错误模型带坐标也相同。第二版没有增加桥接位噪声。 |
| [Lahiri 与 Marquardt，容错电路](../directions/qec/LAHIRI_STATE_PREPARATION_COMPARISON.md) | [图 3a 同代配对](../directions/qec/LAHIRI_TOOLS_COMPARISON.md)中，末代工具组 12 对全胜，9 对在三项代价全零时更浅。表 I 原生制备、表 II 两辅助位逻辑 H 及表 III 双向转换的指定电路吻合。未重现语言模型搜索，未覆盖码距增长。 |
| [Zen 等，容错态制备](../directions/qec/ZEN_FIVE_VERIFICATION_COMPARISON.md) | [核心结论复核](AI_REVIEW_20261221.md)　图 6 两种码共 194 个可读值均符合。探索时 2 个智能体找到 7 条达标电路，最终选取为 0/10。 图 6、13b、21 的指定曲线达标。图 9b 印刷门序只通过 13/20 个点，替代门序未确认为作者方案。 [图 9b 全部共同恢复表](../directions/qec/ZEN_RECOVERY_SPACE_COMPARISON.md)中，固定两条印刷电路，65,536 张共同恢复表中仅原最低重量表达到 33/40，换表无法提高覆盖数。 [联合搜索前用[图 9 基线筛选恢复表](../directions/qec/ZEN_JOINT_RECOVERY_COMPARISON.md)，65,536 张表里有 60 张符合基线条件。联合搜索找到 384 个符合图示条件的组合，涉及 48 类门序和 16 张表。印刷门序仍无合格表，不能据替代组合确定作者设置。 <br> [图 9 条件错误率曲线](../directions/qec/ZEN_CURVE_CLASSES_COMPARISON.md)显示，384 个兼容组合给出 73 组不同的曲线对。印刷组合不属于其中任何一组，flag 仍为 13/20，基线 20/20。每个电路族内的接受率都相同。实际门序与恢复表仍未知。 <br> [图 9b 共同拟合权重](../directions/qec/ZEN_COEFFICIENTS_COMPARISON.md)。 <br> [图 9b 和图 21 九位网格共同电路的联合拟合](../directions/qec/ZEN_SHARED_FIT_COMPARISON.md)　原图系数 8.22 和 2.98，三个固定电路均不能共同解释。384 组候选中有 148 组可行。门序类 4 配 0xbb5e 恢复表时，两项差值均为 0。 <br> [图 9b 稳定子基线在连续噪声区间的拟合上界](../directions/qec/ZEN_ALL_P_COMPARISON.md)　原图为 15.1，印刷基线低噪极限 13.155556，差 −1.944444。印刷基线和 73 类候选在连续噪声区间内均低于舍入下沿 15.05。 <br> [图 21 其余五条线路接受率与错误率系数的共同权重](../directions/qec/ZEN_LAYOUT_HULLS_COMPARISON.md)　九比特全连接在接受指数 3.42 的舍入窗内，原尺度错误系数最大 3.915788，比图例 3.97 低 0.054212。五条线路中，原尺度 3 条、对数尺度 4 条可同时解释两个系数。 |
| [Deutsch 等，DEJMPS](../directions/qec/DEJMPS_COMPARISON.md) | 图 1、2 的 132 点均达标。[十轮留存比较](../directions/qec/DEJMPS_BASELINES_COMPARISON.md)中，初值 0.55 时与勘误版的比值为 3.103513，与固定双边旋转的比值为 1。[停止条件对照](../directions/qec/DEJMPS_STOPPING_COMPARISON.md)把正文约千倍收紧为：固定十轮上界 3.273340 排除紧邻读法，首达 F≈0.90 在 A=0.55 得 1049.24 是唯一接近 0.5 的自洽解释；1998 勘误全文仅补出处引文，PRL 正文不可得，比较口径只剩作者确认。 |
| [Meier、Eastin 与 Knill，魔态蒸馏](../directions/qec/MEK_COMPARISON.md) | 图 5、6 共 1,638 个点和图 7 成本相符。表 I 仅 7/10 行全符，图 8b 的印刷电路与正文公式仍有差异。 [修订端点的单轮曲线](../directions/qec/MEK_REPAIRED_COMPARISON.md)中，把 CZ 端点改到第 2 线后，单轮幂基系数与第 III 节最大差 1.14×10⁻¹²。此修订为本地诊断。 [图 8b 单端点穷举](../directions/qec/MEK_WIRING_COMPARISON.md)中，52 种合法改线中只有把 CZ(0,3) 改成 CZ(0,2) 可恢复等式，最大误差从 1.41421 降到 1.11×10⁻¹⁶。 <br> [图 4 和图 8b 的蒸馏阈值](../directions/qec/MEK_FIXED_POINTS_COMPARISON.md)显示，图 4 单输出阈值为 0.0891682612，比正文 0.089 高 0.0001682612，在 ±0.0005 内。按印刷第三电路替代后，整个 0<p<1/2 均不能降低单输出错误率。只限已有独立 Y 错误枚举恢复出的有理系数。表 I 仍有三行超差，未知作者作图门序。 <br> [表 I 初始条件与图 7 可行范围的联合检验](../directions/qec/MEK_PREFIX_COST_COMPARISON.md)　图 7 两种菜单的 13 个可见切换点都容许 p=0.01。表 I 的 AA 误差要求 p≤0.009881408，成本要求 p≥0.009955853，至少相差 0.000074445。 <br> [第 IV 节分块独立性的两轮联合仿真](../directions/qec/MEK_SIBLINGS_COMPARISON.md)　表 I 为 7×10⁻⁶，原分块按自身接受计算为 7.873909×10⁻⁶，差 +0.873909×10⁻⁶。两块同时接受概率 0.9865922。同一块内重接线 945 种均未进舍入窗。 <br> [表 I 两轮中任意数量同源输入的影响](../directions/qec/MEK_PARTIAL_PAIRS_COMPARISON.md)　表 I AA 原分块输出误差为 7.87391×10⁻⁶，比印数高 0.87391×10⁻⁶。9496 种配对中 72 种满足误差窗，三项同时满足为 0。 <br> [图 8b 原文等式与单个受控相位门的所有端点](../directions/qec/MEK_CZ_LOCATION_COMPARISON.md)　图 8b 印刷等式目标残差为 0，第三块全矩阵残差 1.414214。19 条线路中仅第 4 列改接 (0,2) 后六种比较均通过，最大残差约 1.11×10⁻¹⁶。 <br> [表 I 的前缀成本和错误率联合约束](../directions/qec/MEK_JOINT_BOUND_COMPARISON.md)　两列都四舍五入时表 I 相邻四格逐对相容 8/8。成本统一截断在两处各差至少 0.1，错误率统一截断在 BB 到 BBA 至少差 6×10⁻²⁴。 <br> [第 V 节 A 和 B 两个渐近指数及成本](../directions/qec/MEK_EXPONENTS_COMPARISON.md)　原文 A、B 指数约 0.43、0.4，本次 0.43067656、0.40568387，差 +0.00067656、+0.00568387，均达标。 补充对照见[MEK 表 I](../directions/qec/MEK_TABLE_CHAIN_COMPARISON.md)。四对互不重复的单元表明，单改共同初始错误率仍至少有四格超差。 <br> [正式刊版](../directions/qec/MEK_JOURNAL_COMPARISON.md)　图 6 的 AA、AAAA 与表 1 的舍入区间不相交，图 A.1b 的争议连线仍跨三行。 |
| [Bennett 等，纠缠提纯与纠错](../directions/qec/BDSW_HASHING_COMPARISON.md) | 图 7–9 共 731 点相符。五对纠错可同时满足 11 步与 6 个双边异或，作者搜索所得 11 步电路的门序未公布。[图 18 的固定印刷列](../directions/qec/BDSW_LOGICAL_COMPARISON.md)对应辅助串 0000。 [递推切换位置](../directions/qec/BDSW_SWITCHES_COMPARISON.md)中，DR、DM 分别找到 20、11 个切换点，图 8、9 通过 182/182。与旧表净率按未舍入值比较通过 84/100，保留同样位数后全部一致。 [图 18 双侧振幅](../directions/qec/BDSW_ALICE_COMPARISON.md)中，预共享四位串后，表 1 恢复 256/256 组，4,096 个读出分支没有非预期泄漏，纠缠保真度与 1 最大相差 4.44×10⁻¹⁶。式 (73) 的顺序只恢复 96/256 组。辅助串 0000 的印刷码字振幅仍差 0.25。 <br> [五位码的约化矩阵](../directions/qec/BDSW_SUBSYSTEMS_COMPARISON.md)显示，两套列各 256 对单错内积的两项最大残差均为 0。任取一位或两位都读不出逻辑信息，10 个三位子集均能分辨，码距为 3。印刷逻辑列与电路固定列的最大振幅差仍为 0.25。 <br> [图 18 共同换基](../directions/qec/BDSW_CONVENTIONS_COMPARISON.md)。 <br> [图 10 和 11 的实际奇偶测量与剩余态](../directions/qec/BDSW_PARITY_COMPARISON.md)　图 10 按原掩码测量 256 串，结果与正文点积相符 256/256。图 11 复原 256/256，最大保真度差 6.66×10⁻¹⁶。图注称 00,11,00,00 测得 1 后可保留，实算为 0。 <br> [图 14 至 16 五对逻辑通道](../directions/qec/BDSW_FIVE_LINK_COMPARISON.md)　图 14 至 16 按表 1 和表 3 恢复的 48 项纠缠保真度均达到目标 1，最大差 4.44×10⁻¹⁶。按式 (73) 每路只有 6/16 达到 1。 <br> [非 Bell 对角态的单步提纯与反例](../directions/qec/BDSW_DIRECT_COMPARISON.md)　BDSW 原态 p=1/2 的 11 概率 1/8、条件保真度 1、每输入对产率 1/16，与原文差均为 0。全区间产率 p²/4，17 点全符。 <br> [五对逐门随机搜索的短电路](../directions/qec/BDSW_SEQUENTIAL_COMPARISON.md)　论文最短为 11 步含 6 个 BXOR。无上限批 262144 次选出 14/6，差 +3/0。16 步截断批 2³¹ 次有 60 次恰为 11/6，选出 9/6，差 −2/0。73 个代表按表 1 均恢复 16/16。 <br> [散列协议多轮中剩余串仍不同的概率上界](../directions/qec/BDSW_COLLISIONS_COMPARISON.md)　式 (46) 的 9996 组差串与条件均未超界。五对四轮原界 0.0625，空掩码丢首对的最大值 0.05246196，差 −0.01003804，空时重抽为 0.04692082。 <br> [图 18 所有综合征下两套恢复与最优保真度](../directions/qec/BDSW_OPTIMAL_RECOVERY_COMPARISON.md)　无错与单错应恢复 16 种。表 1 恢复 16 种，式 (73) 仅 6 种，差 −10。固定测量、独立 Werner 输入且 1/2 ≤ F < 1 时，表 1 达到逐综合征最优，式 (73) 严格较低。 <br> [逐门搜索的首次成功与最终选取](../directions/qec/BDSW_FIRST_HIT_COMPARISON.md)　第 6.3 节最短电路为 11 步、6 个 BXOR。长批预计出现 53.73 次该成本，已有记录中出现 60 次，最终选中 9 步、6 个 BXOR，差 −2 步、0 个 BXOR。 |
| [DiVincenzo 等，猫码](../directions/qec/CAT_CAPACITY_COMPARISON.md) | [勘误与新对照](../directions/qec/CAT_ERRATUM_COMPARISON.md)。表 I 的 15 行和图 9 的 43 项达标。图 8 用同一采样网格、限幅样条和方端帽，1,259 个位置均在半线宽内（含推断设置，作者未确认）。内 3 外 5 的阈值为 0.809747905，原文 0.81112，差 −0.001372095。原连续曲线通过 1,014/1,259，仅加样条通过 1,256/1,259。勘误未改注 [36]，3×5 与直接散列的优劣次序仍和原注相反。 [复跑](../directions/qec/results/cat-erratum-20261219/run.json) <br> 早期尝试如下。 <br> [图 8 最优码长切换](../directions/qec/CAT_ENVELOPE_COMPARISON.md)显示，图 8 的最高产率码长从 5 变为 3 再到 1。两处交点与原图相差 +1.05×10⁻⁶、−1.76×10⁻⁶，均在半线宽内。七条线仍通过 1,014/1,259 个点。注 [36] 内 3 外 5 的阈值低 0.001372095。 <br> [注 36 的外层综合征缺位对照](../directions/qec/CAT_OUTER_FLAG_COMPARISON.md)　原文 3×5 阈值为 0.81112，按重量排序后删末位得到 0.811125707864，差 +0.000005707864，略超 0.000005。三种码长的两种漏位规则均超差。 <br> [注 36 丢失一个外层奇偶信息的全部线性方式](../directions/qec/CAT_OUTER_PARITY_COMPARISON.md)　3×5 原文 0.81112，最接近的重量排序合并为 0.811125707864，差 +0.000005707864。两种顺序下 66 项均超出 ±0.000005。 <br> [注 36 各子块独立换轴的全体阈值](../directions/qec/CAT_BLOCK_AXES_COMPARISON.md)　注 [36] 的 3×5 原值 0.81112，最近根 0.810918641420，差 −0.000201358580。7,776 种固定轴在印数窗口内均有严格正率。5×3、5×5 各有一类符合。 |
| [Fern 与 Whaley，信道容量下界](../directions/qec/FERN_WHALEY_COMPARISON.md) | 表 III 达标 27/30。表 I 原码序通过 4/6，另有 16 种轴排列相容。独立 X、Z 九层下界已达标，退极化十层阈值也已达标，两轮结果见本行末尾。 [散列界增益](../directions/qec/FERN_GAIN_COMPARISON.md)中，用正文中心值算，超过散列界的阈值增量之比为 6.081，物理熵增量之比为 6.592。双 Pauli 多层下界的外码长仅有近似值。 [第 4 页两例](../directions/qec/FERN_SYNDROME_COMPARISON.md)中，合成恢复 IIIXIY 和加权熵 8p−16p² 均与原文相同。两种解码在 4,096 个误差串上一致。 [表 VI 外码长度扩展](../directions/qec/FERN_OUTER_TAIL_COMPARISON.md)中，外码长扩至 512，八行最优长度与印数仍吻合，5 in 77 的阈值为 11.274584341976%，差 +1.98×10⁻⁹ 个百分点。 [表 VII 双 Pauli 长度扩展](../directions/qec/FERN_TWO_TAIL_COMPARISON.md)中，双 Pauli 的两层码在 1 至 512 中仍以 5 in 74 阈值最高。表 VII 印数为 11.39425214%，实算 11.394252141218%，差 +1.22×10⁻⁹ 个百分点。本项只检查两层码，不补足多层下界所需的外码长。 <br> [表 VI 外码长度上界](../directions/qec/FERN_INDEPENDENT_TAIL_COMPARISON.md)显示，结合已有 1 至 512 扫描，八行都未发现更优外码长。5 in 77 的阈值为 11.274584341976%，比表 VI 高 1.98×10⁻⁹ 个百分点。只适用于表 VI 八行。解析界的起点与有限段按双精度核算，未全程定向舍入。 <br> [图 3 放大图五条边界](../directions/qec/FERN_INSET_GRID_COMPARISON.md)。 <br> [正文 5 in 84 追加九层的独立 X、Z 下界](../directions/qec/FERN_XZ_DEPTH_COMPARISON.md)　原文 11.28061%，追加批算得 11.28051347%，差 −0.00009653 个百分点。标准误 0.00002956、插值变化 0.00000088 个百分点，均达到正文精度。 <br> [第 6 页退极化十层下界](../directions/qec/FERN_DEPOL_DEPTH_COMPARISON.md)　第 6 页退极化下界为 6.376753%，本次 6.37671328%，差 −0.00003972 个百分点。标准误为 0.00002054 个百分点，较前次缩小约 10.9 倍。 <br> [双 Pauli 固定外码长 84 再接八级的阈值](../directions/qec/FERN_TWO_RESAMPLED_COMPARISON.md)　双 Pauli 八级原文为 11.40030%，固定外码长 84 得 11.40036280%，差 +0.00006280 个百分点。标准误为 0.00004224 个百分点，按合并误差及插值判据通过。 <br> [表 III 三列共同有限码长和命题 3 的极限](../directions/qec/FERN_LIMIT_COMPARISON.md)　表 III 无限长三列中 1/3 通过。独立翻转和双 Pauli 分别低 7.87×10⁻⁹ 和 6.21×10⁻⁹ 个百分点。160 亿至 240 亿之间任一整数码长可同时在三个印数窗口内夹根。 <br> [第 6 页 5 in 56 再接十层的退极化阈值](../directions/qec/FERN_DEPOL_RESAMPLED_COMPARISON.md)　原文为 6.376753%，扩大批得到 6.37675807%，差 +0.00000507 个百分点。标准误 0.00000490 达到要求，插值变化 0.00001184 仍超过 0.000006 个百分点。 <br> [第 6 页退极化阈值配对抽样](../directions/qec/FERN_DEPOL_PAIRED_COMPARISON.md)　原文 6.376753%，本次 6.37675846%，差 +0.00000546 个百分点。标准误 0.00000540、插值变化 0.00000089 均低于 0.000006 个百分点，此项达标。 |
| [Jesse Fern，自适应级联](../directions/qec/FERN_ADAPTIVE_COMPARISON.md) | 表 III、IV 的第一和第二级共 8 格达标。表 IV 七比特码第 0–5 级通过，第 6、7 级超差。五位码高层[独立复算](../directions/qec/FERN_FIVE_CELLS_COMPARISON.md)完成 9/9 格，其中 5 格达标。最后一格为表 IV 第 7 级，原文 10.950(8)%，本次 10.95074790%，差 +0.00074790 个百分点，三倍标准误 0.00043863 个百分点。未通过的有表 III 第 7 级、表 IV 第 4 级、表 IV 第 6 级、表 IV 第 7 级。 [纯相位与独立翻转](../directions/qec/FERN_PHASE_COMPARISON.md)中，独立枚举的表 IV 前两级均达标。10.963% 可同时解释 0.4988 和 0.9976 比特，极限未独立求出。 [双 Pauli 五比特码](../directions/qec/FERN_FIVE_TWO_COMPARISON.md)中，二级临界物理熵为 0.993115 比特，较原文 0.993 高 0.000115 比特，极限尚未确定。 [第一版特殊码](../directions/qec/FERN_SPECIAL_V1_COMPARISON.md)中，第一版特殊码 6/8 格通过。表 IV 第三级为 11.25155076919%，原文 11.25155077%，差 −8.09×10⁻¹⁰ 个百分点。后两版删除了该列。 <br> [表 III 和 IV 的高层括号读法](../directions/qec/FERN_BRACKET_DIGITS_COMPARISON.md)显示，按原判据五比特码通过 5/9 格，Steane 码通过 2/4 格。若把括号解释成下一位，13 格的三倍标准误区间都与舍入区间相交，但只有 5 个点估计落在其中。括号含义未获作者确认，原判据合计仍为 7/13。 <br> [表 III 七位码第 3 至 7 级](../directions/qec/FERN_STEANE_JOINT_COMPARISON.md)中，第 5 至 7 级通过，第 3、4 级点值超差。 <br> [第 IX 节五位双 Pauli 高层阈值](../directions/qec/FERN_TWO_DEPTHS_COMPARISON.md)　4,063,232 棵树得到 0.99319848 至 0.99335431 比特，比原文约 0.993 高 0.00019848 至 0.00035431。五级的差值及三倍标准误均小于 0.0005 比特。 <br> [表 III、IV 两码各级的共同印数和精度](../directions/qec/FERN_TABLE_JOINT_COMPARISON.md)　表 III、IV 的 32 个有限级单元按原容差通过 21 格，分别为 10/16、11/16。18 个抽样括号格按原判据为 10/18。 <br> [表 III、IV 全部印数和非自适应行](../directions/qec/FERN_TABLE_PRINT_COMPARISON.md)　表 III、IV 的 40 格中 36 格有可比值，24 格符合原判据。其中有限级 21/32，非自适应 3/4。补录 Steane 第三级的 10.960(0)% 后，有限级括号格为 11/19。 <br> [表 III、IV 有限级两码阈值差和相对非自适应的增益](../directions/qec/FERN_CODE_GAP_COMPARISON.md)　表 III、IV 两码优劣方向符合 14/14，有限级减非自适应阈值方向符合 28/28。表 IV 第 2 级五比特减 Steane 原差 −0.00955199，本地 −0.0095519933，偏差 −3.31×10⁻⁹ 个百分点。 |
| [AtomFlow，原子搬运](../directions/rearrangement/ATOMFLOW_EDGES_COMPARISON.md) | 图 7 中心 320 格相同。按作者序列，外围 27 格不同，保留原子数比原图多 5。 [图 8 读包间隔](../directions/rearrangement/ATOMFLOW_PACING_COMPARISON.md)中，固定间隔通过 107/109 个边界。两处超差同属第 11 次搬运的同一时刻，差 +1.025 像素。用作者的实际到达记录回放通过 109/109。 [到达时刻反演](../directions/rearrangement/ATOMFLOW_ARRIVALS_COMPARISON.md)中，第 11 包的时间戳 14 只需提前 1.900217 μs，全部 109 个边界就落入原图容差。这是反演的最小改动。 <br> [图 8 共用读包周期](../directions/rearrangement/ATOMFLOW_CLOCK_COMPARISON.md)显示，图 8 允许 0.773658 至 0.774342 ms。作者注释 0.7745 ms 通过 107/109，记录首尾估计 0.773963 ms 通过 109/109，扣除两个生成锚点仍为 108/108。限于图 8 一条轨迹。反演周期不能替代表 I 的十次平均或说明作者真实时钟。 <br> [图 7 固定动作下的缺位](../directions/rearrangement/ATOMFLOW_ROUTING_COMPARISON.md)。 <br> [图 7 逐行移除门槛与两侧暂存](../directions/rearrangement/ATOMFLOW_DECISIONS_COMPARISON.md)　图 7 作者程序 38 条动作全部复核，中心 320/320，全板比图 7b 多 5 个原子。固定逐行暂存数量时至少差 5 格，来自第 6、10、13 行。 <br> [图 7b 外围暂存位置与共用的填充顺序](../directions/rearrangement/ATOMFLOW_STORAGE_COMPARISON.md)　保持各自逐行占据数时，40320 种共用顺序中，原图最少差 4 格，作者输出可零差重建。全板原图 247 个，作者输出 252 个，差 +5，位置差 27 格。 <br> [表 I 五次已有记录与十次印数的联合约束](../directions/rearrangement/ATOMFLOW_TABLE_BOUNDS_COMPARISON.md)　表 I 为 25.3±0.2 ms。公开五次均值 25.44 ms，高 0.14 ms。假设五次属于表 I，精确中心不可行，按末位窗口和 0.1 ms 刻度，总体及样本标准差各有 82 和 36 组非降补全。 <br> [表 I 每步、重排和总时延的联合约束](../directions/rearrangement/ATOMFLOW_TABLE_STEPS_COMPARISON.md)　原表每步 1.01 ms，五次按固定接口换算为 1.02 ms，差 +0.01 ms。按总体和样本标准差，先除后舍入时分别有 41、15 种可能，先舍入再除时有 82、36 种。 |
| [AtomMovr，双物种重排](../directions/rearrangement/ATOMMOVR_FIG5C_COMPARISON.md) | 图 5c 的六种规模中 InsideOut 均为 1,000/1,000，与作者一致。并行匈牙利基线最多差 3.2 个百分点。[重算损耗分界](../directions/rearrangement/ATOMMOVR_PAPER_COMPARISON.md)中，图 4 的平滑分界平均相差 2.54 秒。图 3 下界的目标规模仍有冲突，图 5d 仍有原料足够却重排失败的初态。 |
| [Wise 等，LSTM 噪声谱提取](../directions/control/WISE_SPECTROSCOPY_COMPARISON.md) | 1/f 与 Lorentzian 两类的 δ 近似误差 9.11%、27.34% 对原文 10.2%、28.4% 一致，NN 远低于 δ 近似且 Lorentzian 最难的排序成立，误差分布结构一致。拉伸指数类 δ 近似 67.45% 对原文 17.6% 矛盾，反演谱随频率上升与原文图 3c/d 方向相反，该类谱生成方式未解决；NN 绝对误差高 3–7 倍，超参与预算为推断设置。图 4 的 CPMG-32 跨序列泛化未算。经 codex astra 评审登记。 [判据](../directions/control/WISE_SPECTROSCOPY_PROTOCOL.md) · [结果](../directions/control/results/wise-spectrum-20261227/metrics.json) · [复跑](../directions/control/results/wise-spectrum-20261227/run.json) [Wise 等表 I 的拉伸指数谱](../directions/control/WISE_ECHO_COMPARISON.md)。T₂ 越界从 1,748 条降至 0 条。δ 平均误差仍为 67.455%，原文 17.6%，差 +49.855 个百分点。 |
| [Reinschmidt 等的磁光阱控制](../directions/control/MOT_PAIRED_COMPARISON.md) | 图 4b 补偿 82.90%，原图约 93.98%，提前一步转冷。[图 5a](../directions/control/MOT_FIG5A_COMPARISON.md)两种偏移解释各七档全部完成。[四个慢档](../directions/control/MOT_SLOW_COMPARISON.md)均未保持原图最低水平。[末段期望比上界](../directions/control/MOT_EXPECTATION_COMPARISON.md)仍低于原图高度比。[快漂移末点](../directions/control/MOT_LIMITS_COMPARISON.md)未恢复，[冻结末态策略](../directions/control/MOT_ADAPTATION_COMPARISON.md)均优于初训。[参考动作](../directions/control/MOT_REFERENCE_COMPARISON.md)的选法可改变相对高低，作者设置未确认。[原图计数](../directions/control/MOT_TIMING_COMPARISON.md)支持每 210 回合一个记录位置，作者未确认。图 5b 缺扩展生成器。 |

## 正在运行（0 篇）

Yan 图 3a 码距 5 两档共六次训练已完成，仍列部分复现。

## 缺少条件（24 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [Mills 等，自适应编译](../directions/compilation/ADAPTIVE_REPLAY_COMPARISON.md) | 已跑本地短训练。原版训练器、网络和权重不全，尚未按公开电路集与原预算重训。 [作者数据清单](https://zenodo.org/records/18786469)可访问，列有按种子保存的测试结果和电路，未列完整的 GINE 与 PPO 训练程序。 |
| [里德堡门最优控制](../directions/control/RYDBERG_CONTROL_COMPARISON.md) | 短训练与原文 25,000 轮预算不同，初始化、动作边界和占据计分未对齐。 |
| [静磁场回归](https://arxiv.org/abs/2305.18822) | 缺线圈单位电流、地磁场的空间响应或标注数组，以及两层网络与优化设置。 |
| [冷原子实验优化算法基准](https://arxiv.org/abs/2312.13397) | 已做带噪与无噪合成基线。缺对应目标函数或原始逐次记录和完整优化器配置。 |
| [资源受限量子控制](https://doi.org/10.1002/qute.70483) | 目前只有摘要，缺哈密顿量、噪声、资源约束、主指标和训练预算。 |
| [Nie 等，测量反馈控制](../directions/control/GHZ_RETRY_COMPARISON.md) | GHZ 训练未达到原文 99.79%。作者训练超参数与权重选取规则未对齐。 [循环策略](../directions/control/GHZ_POLICY_COMPARISON.md)原批 49.6288%，动作互换 49.5000%，[固定方案](../directions/control/GHZ_HISTORY_COMPARISON.md)保留全部读数为 56.1100%。 |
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
| [光镊一维重排 PPO](../directions/rearrangement/PPO_LONG_COMPARISON.md) | 已测试多种装载与动作选择。原 A* 规则、初态和奖励细节仍缺。 [四支最终策略](../directions/rearrangement/PPO_POLICY_COMPARISON.md)按最大概率选动作共 0/4,000 成功，改成抽样也未达到论文 72±26 次。 |
| [卷积网络单原子分配](../directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md) | 已复算匈牙利标签。训练集、并列解处理、通道数与训练预算不明。 |
| [Wang 等，Tetris](../directions/rearrangement/TETRIS_COMPARISON.md) | 图 2a 活动行列相符，整帧为 9/10。图 3 位移仍有系统偏差，缺原配对、重抽与分母规则。 |
| [FPGA 原子重排 QRM](../directions/rearrangement/QRM_CYCLES_COMPARISON.md) | 部分可见位吻合，全板与时序仍不符。缺四轮使能调度和原测试向量。 |
| [Li 等，并行重排 PPM](../directions/rearrangement/PPM_MARKERS_COMPARISON.md) | 原图 40 个均值仅 1 个相容。缺约简匹配、轨迹修正和批次计分规则。 |

## 另列背景或综述（2 篇）

| 论文与来源 | 已有结果与剩余问题 |
|---|---|
| [光镊深度学习综述](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013) | 提供方法与文献索引，没有单一仿真任务。 |
| [可重构原子阵列逻辑处理器](https://www.nature.com/articles/s41586-023-06927-3) | 2023 年实验架构背景，未确定独立仿真目标。与扩展图 8a 的论文分别登记。 |

## 本次变更

2026-12-29 20:38（北京时间），[Anteneh 图 5](../directions/imaging-readout/ENSEMBLE_SEEDS_COMPARISON.md)新增 1 条仿真记录。新增登记、完整复现、首次部分达标、已完整复现论文新增图表和公开实验数据重算均为 0。整篇仍为部分复现。

作者权重在 40 档中有 33 档更准，28 档方差更小，平均 RMSE 比单网低 0.013469。八次新搜索中，七次完成配对，精度和方差分别有四次在多数点占优，其中三次两项各自过半。平均 RMSE 却七次都更高。另一次集成首个成员训练失败。含推断设置，作者未确认。[逐档比较](../directions/imaging-readout/results/ensemble-seeds-20261229/comparison.csv) · [失败成员回放](../directions/imaging-readout/results/ensemble-seeds-20261229/failure.json)

## 12 月 29 日的四元神经解码

2026-12-29 17:18（北京时间），新增一篇神经解码论文、一条运行。新增部分复现 1 篇，新增完整复现 0 篇。其余论文分类不变。

[Miao 等的四元神经解码](../directions/qec/MIAO_BP4_COMPARISON.md)按[期刊版](https://arxiv.org/pdf/2308.08208v2)表 3 重训 9 个模型，另做两次换种子对照。四种 GB 码与四种环面码都支持冗余校验有效。图 10 的简并成功比例上升，但图 9 的部分排序反转。含推断设置，作者未确认。[逐点表](../directions/qec/results/miao-20261229/comparison.csv) · [运行记录](../directions/qec/results/miao-20261229/run.json)

## 12 月 29 日的置信度转交解码

2026-12-29 02:44（北京时间），新增一篇神经解码论文、一条运行。首次部分复现 1 篇，新增完整复现 0 篇。其余论文分类不变。

[Chongder 的置信度转交解码](../directions/qec/CONFIDENCE_GATE_COMPARISON.md)用作者训练器训练 43 个模型，分开比较[预印本 v2](https://arxiv.org/pdf/2607.05814v2)和作者脚本。按正文条件，固定原表转交量后五万条独立测试错 552–1,022 条，原表为 94 条。原脚本计算与匹配教师的一致率，不能据此直接认定逻辑正确。含推断设置，作者未确认。[逐项对照](../directions/qec/results/confidence-gate-20261229/comparison.csv) · [运行记录](../directions/qec/results/confidence-gate-20261229/run.json)

## 12 月 29 日的重复码

2026-12-29 00:16（北京时间），新增一篇神经解码论文、一条运行。新增完整复现 1 篇，首次部分达标 0 篇。既有论文分类不变。

[Jarapla 与 Gundu 的五组实验](../directions/qec/REPETITION_NEURAL_COMPARISON.md)按[原文表 3–11、图 4–9](https://ijsrcse.isroset.org/index.php/j/article/download/914/677/1747)比较，整篇仿真完整复现。含推断设置，作者未确认。实训 157 个模型，另核对 d=3 的全部 4,096 种检测模式。按轮输入比逐位无位置输入有效。样本增至五万条时两种按轮模型仍未追平匹配。低噪声漂移时匹配错 3/30,000，原文为 0。单条调用时匹配最快，d=5 同批一千条的排序在追加测试中反转。[172 行对照](../directions/qec/results/repetition-neural-20261229/comparison.csv) · [运行记录](../directions/qec/results/repetition-neural-20261229/run.json)

## 12 月 28 日的非局域光子门

2026-12-28 23:30（北京时间），新增 1 篇自动实验设计论文、1 条运行，新增完整复现 0 篇，部分复现 1 篇。原有篇目状态不变。

[Arlt、Krenn 与 Gu 的光子门](../directions/control/NONLOCAL_GATES_COMPARISON.md)按[原文图 1–4](https://arxiv.org/pdf/2511.04648v1)枚举全部 311 个完美匹配。含推断设置，作者未确认。每张图取一个共同非零振幅后，传态、交换、受控加法、Toffoli、Fredkin 的 90 个基输入全部符合，三维受控加法和三种三光子门的辅助光子均为 4 个，与原文差 0。只固定输出总数时 8 张图有非零错误占据。后续逐路保光子数时可以延后判断，通用串接尚缺条件。未重跑 AI 搜图。[逐图数值与串接例子](../directions/control/results/nonlocal-gates-20261228/metrics.json) · [复跑记录](../directions/control/results/nonlocal-gates-20261228/run.json)

## 12 月 28 日晚的五篇核对

2026-12-28 21:56（北京时间），从部分复现篇目中优先核对了 5 篇 AI 论文。1 篇具备补算条件，另 4 篇只补查原始资料。新增 1 条仿真复算记录，累计 920 条。新增完整复现 0 篇，首次部分达标 0 篇。未新增训练、测试轨迹或实验数据重算。Codex Astra 已通过图 5a 对照的复审。不同 NumPy 版本复算的最大数值差约为 3.16×10⁻¹⁴，胜出档数和判定一致。

### Anteneh 图 5a 的集成模型能否在多数失谐点胜过单网

[原文第 6 页](https://arxiv.org/pdf/2509.10756v4#page=6)说集成在多数失谐点更准。按同一批轨迹逐档比较 RMSE，40 档至少要赢 21 档。原文给曲线，作者栏是用发布权重复算的结果。两批各有 40 万条模拟轨迹。[方法与整篇判定](../directions/imaging-readout/ENSEMBLE_MAJORITY_COMPARISON.md) · [逐档结果](../directions/imaging-readout/results/ensemble-majority-20261228/metrics.json) · [复跑](../directions/imaging-readout/results/ensemble-majority-20261228/run.json)

| 固定模型 | 原测试胜出档数 | 留出胜出档数 | 留出相对作者少赢 | 留出平均 RMSE 差（集成减单网） | 胜出档数的近似 95% 同时区间 |
|---|---:|---:|---:|---:|---:|
| 作者发布 | 33 | 33 | — | −0.013765 | 32–34 |
| 重训 260121 | 16 | 17 | 16 | +0.004733 | 12–21 |
| 重训 260122 | 16 | 17 | 16 | +0.009571 | 16–21 |
| 重训 260123 | 12 | 13 | 20 | +0.034817 | 12–13 |

**整篇仍为部分复现。** 作者模型支持多数档更准。第三组重训即使取区间上界也未过半，单靠测试抽样难以解释它和作者模型的差距。另两组上界恰为 21 档，能否过半仍未决。这些区间只反映固定模型的测试抽样误差。三次重训共用训练数据，尚不能推断重新采集训练数据后的胜率。

### 其余四篇仍缺哪些原始材料

| 论文与原对照 | 原文与既有结果 | 缺口 |
|---|---|---|
| [Schuld 等图 4](../directions/control/ENCODING_ORDER_COMPARISON.md) | 对同一解析目标，原线 RMSE 0.03087，串行五次训练末步中位数 0.15978，差 +0.12891。原线对圆点为 0.02221。 | [作者教程](https://github.com/XanaduAI/expressive_power_of_quantum_models)和源包未给五阶面板初权重、批次随机流、实际停止步数及选图记录。 |
| [Schier 等图 4](../directions/compilation/RLIONS_DEADLINE_COMPARISON.md) | 50 比特最终动作节省 36.286%，原文 36.3%，差 −0.014 个百分点。100 题整次编译都超过时限。 | [公开版本](https://github.com/m-schier/rlions/tree/v1.0)的逐批日志只覆盖 6 比特。缺 50 比特逐批时间及当时最优步数，或重放所需的策略权重与设置。 |
| [Fujii 与 Nakajima 表 II](../directions/control/FUJII_MG_COMPARISON.md) | 延迟 17 的第 2 例 NMSE 为 0.348965，表中 0.025，差 +0.323965。六例都超差。 | [原文附录 A3](https://arxiv.org/pdf/1602.08159v2#page=16)未提供六个实例的耦合、虚拟节点数、初始历史与选例记录。还缺可核对图表对应关系的全段轨迹。 |
| [Wise 等表 I](../directions/control/WISE_ECHO_COMPARISON.md) | 拉伸指数谱的 δ 近似误差 67.455%，原文 17.6%，差 +49.855 个百分点。 | [作者方法说明第 136、140–142 页](https://discovery.ucl.ac.uk/id/eprint/10135276/1/Thesis_corrected_DFW_15081722-1.pdf#page=148)确认生成顺序和 T₂ 范围，仍缺指数与 T₂ 的联合分布、积分与评分频点及插值约定。 |

最接近按原条件补齐的是 Schier 等的限时对照。若取得该批 100 题的逐批完成时间和当时最优步数，即可按每题截止时刻重新统计降幅，无须重训。

## 12 月 28 日凌晨的八篇对照

2026-12-28 00:45（北京时间），8 篇分别新增 1 项对照，登记从 911 条增至 919 条。新增完整复现 0 篇，首次部分达标 0 篇。既有的 8 篇仍归部分复现。未新增实验数据重算。

| 论文与对照 | 原文、本次计算及差异 | 尚未解决 |
|---|---|---|
| [Schuld 等图 4 的串行编码](../directions/control/ENCODING_ORDER_COMPARISON.md) | 按图中目标构造五次串行电路，RMSE 为 9.32×10⁻¹⁶。按字面图注，最低为 0.16577。 | 原图约 0.02221，原预算串行训练中位数 0.15978，差 +0.13757。作者各格的停止与选择规则未知。 |
| [Wise 等表 I 的拉伸指数谱](../directions/control/WISE_ECHO_COMPARISON.md) | T₂ 越界从 1,748 条降至 0 条。δ 平均误差仍为 67.455%，原文 17.6%，差 +49.855 个百分点。 | 仅用旧推断分布，未重训 LSTM。图 3 谱方向仍相反，图 4 未算。 |
| [Liu–Poulin 图 2 的双侧解码](../directions/qec/NBP_SECTORS_COMPARISON.md) | 图 2a 的 BP 约 6.958%，双侧实算 7.06619%，差 +0.108 个百分点。旧 NBP 双侧有标记失败已达 0.64571%，原图约 0.00528%。 | 旧逻辑检查漏掉一个方向。原始残差缺失，旧权重与脚本不匹配，未按修正版重训，图 4、5 未算。 |
| [Parker 等图 5 的读数坐标](../directions/control/PARKER_PHASE_COMPARISON.md) | 图 4 通过 121/121 点。图 5 按波包中心通过 11/121 点，正增益 26 个，比原图少 6 个。按相位重标记通过 121/121 点。 | 相位比例 32/41 来自推导，作者未确认原图采用这种坐标。读出概率只适用于本地滤波实现。 |
| [Murao 等表 I 与无配对分量的阈值](../directions/control/GHZ_THRESHOLD_COMPARISON.md) | 表 I B 列 5/5 符合。无配对分量的四、五粒子门槛为 4/11、8/23，比第 3 页小数高 0.005176、0.018914。 | 表 I A 列按各行末位向上取格为 5/5，原判据 4/5，作者未确认取格方式。图 2 的 f=0.51 反例仍在。 |
| [Douglas 等图 3b 的耦合幅值](../directions/control/CAVITY_SCALE_COMPARISON.md) | 固定参数通过 61/380 点，最小二乘通过 371 点。共同乘数区间约为 [1.2324134, 1.2379640]，中点通过 380 点。 | 乘数由原图反推，不能解释绝对耦合偏差的来源。独立 MPB 和 FDTD 仍缺。 |
| [Browne 等命题 4 的收敛条件](../directions/control/BROWNE_LIMIT_COMPARISON.md) | 临界振幅约 3.088277。第 15 轮截断至 32,768 光子时保真度接近 1，算全后仅约 0.000606，极限为 0。 | 初版预期趋于 1，极限差 −1。v5 只要求固定项收敛。沿用初版登记，图 4 峰高差异保留。 |
| [Adesso 与 Illuminati 的混态传态](../directions/control/ADESSO_WINDOW_COMPARISON.md) | 热噪声 (1,2) 下，平均压缩 r 在 (ln(2)/4, ln(11/4)/4] 时有真正三方纠缠而最优 F≤1/2。r=0.25 时 F=0.498671，差 −0.001329。 | 反例限于该态族及规定的辅助测量。一般混态的充分方向与期刊版表述未决。 |

最接近补齐的是 Schuld 等的图 4。五阶目标已有可实现的电路，但缺少原图五格的初始化、停止和选取记录，不能从构造结果推断 Adam 训练的稳定性。

本批 8 篇经 Codex Astra 逐篇通过，涉及修改的 Douglas 与 Liu–Poulin 已复审通过。保留每篇原来的成功、超差与未算项。

## 12 月 27 日的变更

2026-12-27 16:40，新增完整复现 0 篇、首次部分达标 0 篇，新增 0 条运行记录；推进 DEJMPS 正文约千倍的口径排查并总结经验。取得 1998 勘误全文（仅补协议出处引文）、确认 PRL 正文无开放副本、在 arXiv 源 TeX 定位主张紧跟图 2 固定十轮效率定义；结合已有首达网格，约千倍唯一自洽读法为首达 F≈0.90、A=0.55（1049.24），与该紧邻语境冲突，比较口径只剩作者确认，见[停止条件对照](../directions/qec/DEJMPS_STOPPING_COMPARISON.md)。经验已写入[复现经验](REPRODUCTION_DIAGNOSIS.md)与[技能](../../skills/quantum-paper-reader/SKILL.md)。

2026-12-27 15:52，新增完整复现 0 篇、首次部分达标 0 篇，新增 0 条运行记录；经 codex astra 协助排查三篇最接近论文的缺口。Schuld 干涉分类器表 II 穷搜作者材料（arXiv 源包、EPL 附件、合著者本科论文仓库 QML_Thesis、Medium 教程、数据归档平台）均未找到生成程序，并新增与 Iris 数值无关的 Gram 秩下界：固定四维单位向量做 u⊗u 后普通随机划分的平均接受概率至少 0.621212，数学上排除原表 0.50，见[表 2 全部划分](directions/control/SCHULD_POPULATION_COMPARISON.md)。Schuld 频谱图 4 核对作者仓库 figures 与 notebook checkpoint，无可追溯的原图训练记录。astra 对 47 篇部分复现独立复核确认仍无"只差一次本地计算"的候选，推进顺序建议为 Schuld 频谱图 4、DEJMPS 正文约千倍、Schuld 表 II。

更正见[图 2 的双侧计数](../directions/qec/NBP_SECTORS_COMPARISON.md)。以下保留旧口径。

2026-12-27 15:52，新登记 3 篇，新增完整复现 1 篇、首次部分达标 2 篇，新增 3 条运行记录，均为接手今日早些时候的未提交成果复核后登记。[Nakajima 等的空间复用量子储备池](../directions/control/NAKAJIMA_MULTIPLEXING_COMPARISON.md)完整复现：图 3B 三种 V 的记忆容量严格随阶数上升，V=1、V=5 各阶在 10–15% 内吻合原文，图 5 的 NARMA 5/10/15/20 全部 V 下随阶数下降，记忆函数与 ESN 参照吻合；保留 V=25 记忆容量偏高约 25–30% 等差异，含推断设置，作者未确认。[Wise 等的 LSTM 噪声谱提取](../directions/control/WISE_SPECTROSCOPY_COMPARISON.md)首次部分达标：1/f 与 Lorentzian 两类的 δ 近似误差 9.11%、27.34% 对原文 10.2%、28.4% 一致，拉伸指数类的谱生成方式未解决。[Liu–Poulin 的神经置信传播解码器](../directions/qec/NBP_DECODERS_COMPARISON.md)首次部分达标：自检 7.04% 对原文约 7%，训练后总失败率降两个数量级但终值差约 60 倍。三篇均经 codex astra 评审，修正后重送确认。

2026-12-27 07:25，新登记 1 篇，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行记录。[Tacchino 等 v1 的量子感知机与二值图案识别](../directions/control/TACCHINO_PERCEPTRON_COMPARISON.md)。预印本核心仿真完整复现。图 4 的八个样本和全部 65,536 个输入的分类都符合，十字和反色共有 274 个正例。图 3d 柱高只通过 216/256，128 个概率恰为 0.25，反驳正文的严格小于。附加采样解释含推断设置，作者未确认。期刊版的训练另列。图 4 各测 8,192 次，本次与原文采样概率最大绝对差 0.009077 以内。

## 12 月 27 日 06:53 的量子模型频谱

2026-12-27 06:53，新登记 1 篇量子机器学习论文，新增完整复现 0 篇、首次部分达标 1 篇，新增 1 条运行记录。[Schuld 等的量子模型数据编码与频谱](../directions/control/SCHULD_ENCODING_COMPARISON.md)。新增部分复现。单次编码只拟合匹配的一阶目标。重复五次后，串行和并行都有五阶频率。原图两条曲线的均方根误差约为 0.02221、0.02682，固定末步的五次训练中位数为 0.15978、0.02241。另取 100 个种子，串行 22 次、并行 73 次达到 0.05 以内。图 4 按图注的字面公式无法与圆点对齐，按作者笔记本的目标能对齐。图 5 更换电路模板对系数分布的影响大于加深电路。

## 12 月 27 日 02:32 的码距 5 扩样

2026-12-27 02:32，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条仿真记录。Yan 训练结束，仍列部分复现。[Yan 图 3a 的两个码距与两档训练规模](../directions/qec/YAN_MLP_SCALE_D5_COMPARISON.md)。码距 3 的两档均值跨过了匹配，码距 5 的两档都未跨过。码距 5 的 Large MLP 从十万条扩到五十万条，选模错误率均值从 8.86933% 降到 3.24400%，分别比原图高 1.35265、0.67611 个百分点。独立测试从 9.24200% 降至 3.38533%，仍高于匹配的 1.46800%。原图相应两档约为 7.51669%、2.56789%。按码距 3 的全信道计算，两档均未见的输入贡献总降幅的 43.57%。

先查 AI 再查全池，未找到只差一项核心对照且材料齐全的论文。最接近的 [Schuld 表 II](../directions/control/SCHULD_POPULATION_COMPARISON.md) 仍缺特征映射和标准化的顺序、标准化范围及千次划分细节。新核对的[两份示例](../directions/qec/results/yan-mlp-scale-d5-20261227/protocol.md)未补齐。Lahiri 的[预印本](https://arxiv.org/abs/2611.18504)和[研究组书目](https://mpl.mpg.de/divisions/marquardt-division/publications)未见完整搜索配置。按编号查询 Zenodo、DataCite 也未命中。是否有未关联论文编号的发布仍未知。

## 12 月 27 日 00:20 的码距 3 扩样

2026-12-27 00:20，新增完整复现 0 篇、首次部分达标 0 篇，新增 4 条记录。Yan 等仍列部分复现。[图 3a 同架构扩样](../directions/qec/YAN_MLP_SCALE_COMPARISON.md)。码距 3 从 10 万条扩到 50 万条，三次选模错误率均值由 1.83000% 降到 1.55267%，匹配为 1.67000%。独立测试由 1.78667% 降到 1.52867%，匹配为 1.59000%。原图相应两档约为 1.67667%、1.48401%，差 +0.15333、+0.06866 个百分点。按全信道加权，平均错误率由 1.82384% 降至 1.61314%，匹配为 1.71751%。另有[历史网络和查表对照](../directions/qec/YAN_LOOKUP_COMPARISON.md)。先从 AI 再从全部部分复现篇目筛查，尚无只差一项且条件齐全的候选。最接近的 Schuld 表 II 仍缺原始划分与特征处理顺序。

## 12 月 26 日 21:49 的磁光阱奖励归一化

2026-12-26 21:49，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条参考动作对照。[磁光阱图 5a 的参考动作与奖励归一化](../directions/control/MOT_REFERENCE_COMPARISON.md)。替换模式 +0.82 的冻结末态奖励比为 0.22836，参考动作补偿漂移后为 0.99377，原图为 0.95752。−0.82 同一规则下为 0.58521，原图为 1.02565。分母的选法仍待确认。 先从 AI 再从全部部分复现论文筛查，尚无只差一项且条件齐全的候选。最接近的 Schuld 表 II 仍缺原始划分与特征处理。

## 12 月 26 日 21:26 的末端期望奖励

2026-12-26 21:26，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条期望上界分析。[磁光阱末段奖励的期望上界](../directions/control/MOT_EXPECTATION_COMPARISON.md)。图 5a 慢档同时覆盖图例 0.33 Γ 与推断的 2 MHz 两种速率。相对本地无漂移末态，四个期望奖励比上界为 0.231 至 0.552，原图末点高度比约 0.941 至 0.944。期望之比限于本地参照及假设的偏移分布，不能判定单次样本比值。 先查 AI 再查全部部分复现篇目，尚无只缺一项且资料齐全的候选。最接近的 Schuld 表 II 仍缺原始划分和预处理。

## 12 月 26 日 21:16 的磁光阱慢漂移

2026-12-26 21:16，新增完整复现 0 篇、首次部分达标 0 篇，新增两条完整部署和一条分析记录。[磁光阱图 5a 慢漂移与末步冷却](../directions/control/MOT_SLOW_COMPARISON.md)。慢漂移替换模式 +0.33 和 −0.33 的最低奖励比为 0.02075、0.05245，原图约 0.82186、0.72276。负向第 88,000 回合窗口仅恢复末步冷却，奖励由 0.525 升至 8.223。四个慢档均未达到原图最低水平。末步干预仅解释 32 个回合。 旧叠加组的连续零奖励修正到总回合 63,969–65,999，两处零分母读数留空。AI 方向及其余部分复现篇目仍无只缺一项且条件齐全的候选，最接近的 Schuld 表 II 仍缺原始划分和预处理。

## 12 月 26 日 19:29 的冻结策略配对评估

2026-12-26 19:29，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条配对评估。[磁光阱快漂移下初训与末态策略的配对评估](../directions/control/MOT_ADAPTATION_COMPARISON.md)。八组末态策略均优于初训，奖励为无漂移组的 1.82% 至 24.36%。与知道漂移终值的固定动作相比，胜两组、负五组，另一组逐回合相同。补充评估限于种子 42 的冻结策略。 先查 AI 再查全部部分复现篇目，仍无只差一项且条件齐全的候选。最接近的 Schuld 表 II 缺原始划分及预处理。

## 12 月 26 日 19:15 的量子储备池预测

2026-12-26 19:15，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条原图重算。[Fujii 与 Nakajima 图 4c 的时间曲线与表 II](../directions/control/FUJII_LAG_COMPARISON.md)。延迟 17 的案例 2 和 4，仅用前半段时间曲线得到的全段 NMSE 下界为 0.03351 和 0.02557，超过表 II 的 0.025 和 0.017。原图重算，假定各坐标误差不超过 0.002。图表取例和计分是否一致仍未决。 先查 AI 再查全部部分复现论文，仍无只缺一项、资料齐全的候选。最接近的 Schuld 表 II 还缺原始划分和预处理。

## 12 月 26 日 19:02 的磁光阱时间轴

2026-12-26 19:02，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条原图与初训对照。AI 方向最接近的 Schuld 表 II 仍缺预处理和原始划分，全池未找到只缺一项且资料齐全的候选。续查[磁光阱图 5a 的回合计数和漂移单位](../directions/control/MOT_TIMING_COMPARISON.md)。图 5a 的 4,226 个奖励路径端点全部与从第 1,200 回合起每 210 回合一个位置相容。按图例给出的漂移速率通过 587/973 点，按整数 MHz 推断通过 971/973 点。原图推断，作者未确认。只对照时间轴、输入和原有初训形状，未按新推断重训。

## 12 月 26 日 18:51 的机械链与远端纠缠

2026-12-26 18:51，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 表 II 缺原始特征处理和样本划分，全池未找到只差一项且资料齐全的候选。续算[Eisert 等的机械链开关与远端纠缠](../directions/control/EISERT_SWITCH_COMPARISON.md)。图 1 无损曲线通过 2,695/2,700 点，按共同纵轴比例推断可通过全部。图 2 取第一个局部峰通过 0/100。c=0.1 的无限链在 n=504 仍有 0.000002091 的正峰。含推断设置，作者未确认。原始开关与选峰程序、有限热库的模式数、截止频率和耦合标定仍缺。磁光阱的两组训练继续运行。

## 12 月 26 日 18:33 的磁光阱快漂移

2026-12-26 18:33，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条末窗重放记录。AI 方向最接近的 Schuld 表 II 仍缺预处理和原始划分，[同期教程](https://medium.com/qiskit/building-the-worlds-smallest-quantum-classifier-7da7cd845b84)只演示三个样本。全池未找到只差一项且资料齐全的候选。续算[磁光阱快漂移后的装载和冷却限制](../directions/control/MOT_LIMITS_COMPARISON.md)。图 5a 快漂移停止后，末点高度比原图 0.958–1.026，实算奖励比 0.018–0.261。固定末窗偏移和装载噪声，八组上界 0.036–0.310。两档在途训练未计入已完成记录。

## 12 月 26 日 18:12 的 Steane 码阈值

2026-12-26 18:12，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池未找到只差一项且资料齐全的候选，续算 [Gutiérrez 等的逐门噪声与 Steane 码伪阈值](../directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)。部分复现。表 VI 相干 Z 的三次、四次标度符合。系数原文 558、7870，本次 168、4067.125。表 XII 的失真、距离阈值原文 7.92、39.8 毫弧度，本次 11.016、60.673。含推断设置，作者未确认。六个校验的 120 类次序均未解释非对角系数。原始门表、重试规则及其他轴的逐门仿真仍缺。

## 12 月 26 日 17:55 的量子中继器

2026-12-26 17:55，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池未找到只差一项且资料齐全的候选，续算 [Dür 等的量子中继器、纯化资源与等待时间](../directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md)。部分复现。图 4、7、8 的 229 点均通过。按图注图 12 通过 83/200，取 p₂²=0.95 后通过 200/200。第 12 页 A、B 四个时间及 C 两个额外槽数符合。含推断设置，作者未确认。图 14 有 28 个点计入容差后仍低于整步消耗下限。方案 B 的 20,301 组初态均未复现资源量，方案 C 的 Werner 初态首层未达 0.96。

## 12 月 26 日 17:37 的四比特九族

2026-12-26 17:37，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [Verstraete 等](../directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md) 补算第 3–4 页。部分复现。九个显式映射及四个代表态的 40 个偏迹指标均符合。按印刷式，九族 Jordan 块符合 8/9，G 的零三缠结分解通过 0/12。按超行列式求根后通过 12/12。

## 12 月 26 日 17:25 的纠缠见证优化

2026-12-26 17:25，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [Lewenstein 等](../directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md) 补算图 1、2 的见证及正映射。完整复现（横坐标网格为推断设置，作者未确认）。50 档各有 8 个独立零积态。图 1、2 的 200 个值全过 1 pt 和 0.15 pt，最大差 0.09856 pt 以内。两种容噪量同时在 b=0.27 取网格峰值 0.00346374 和 0.00357692。 一般随机秩三投影未算。

## 12 月 26 日 17:14 的拓扑量子存储

2026-12-26 17:14，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [Dennis 等](../directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md) 补算时空纠错、存储界与有限尺寸对照。完整复现，限 v1 自身数值。按原连通常数支持 1.14% 充分条件。五个尺寸各 6000 次，时空最短链失败 64、12、2、0、0 次。约 11% 来自引文，熵零点在所引误差范围外。

## 12 月 26 日 16:58 的多体超辐射相变

2026-12-26 16:58，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [Volya 与 Zelevinsky](../directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md) 增加原二体模型的分离比例对照。部分复现。图 5 两种间距都分出 35 个快态和 35 个慢态。图 6 重现有效占据数越界。图 7 间距 50 时原图升高 84.18 个百分点，32 个样本只升高 39.48–62.35 个百分点。

## 12 月 26 日 16:46 的 AGP 故障对计数

2026-12-26 16:46，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [AGP](../directions/qec/AGP_THRESHOLD_COMPARISON.md) 补齐对抗性噪声与退极化噪声的原电路位置对照。完整仿真复现（含推断设置，作者未确认）。三张矩阵 84 格按印刷精度吻合。CNOT 和辅助态分别为 35235、2330 对，定理 3 的下界成立。式 (35) 的倒数比式 (36) 低 5.71×10⁻¹⁰，旧临界率容差 1/4。

## 12 月 26 日 16:34 的 KLZ 级联阈值

2026-12-26 16:34，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [KLZ](../directions/qec/KLZ_THRESHOLDS_COMPARISON.md) 补齐表 II 分歧对阈值的影响，复算 508 组开销。完整仿真复现。17 个计数和 4 个保守阈值按显示精度相符。32 种误差共轭保持封闭。表 II 严格相等 7/9，允许相位 8/9，图 1 下半 8/16 列符合。

## 12 月 26 日 16:22 的 Bell 态收敛

2026-12-26 16:22，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [Macchiavello](../directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md) 补齐图 1 两条轨迹，并覆盖原抽样遗漏的等号边界。完整复现。6,160 个过半初态全部收敛。图 1 按原初值 0/22，事后推断初值 22/22，作者未确认。式 (7) 存在取等边，式 (9) 驻点为鞍点。

## 12 月 26 日 16:15 的魔态蒸馏

2026-12-26 16:15，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺表 II 原始划分和预处理。全池中 [HHPW](../directions/qec/HHPW_COMPARISON.md) 补齐图 5.1 电路和均匀角度对照。完整复现（含推断设置，作者未确认）。图 5.1 九种电路的 27 项资源和阶数、9 项首项系数均与附表相符，曲线 53/54 点通过。协议 23 的最高噪声点 4.2710×10⁻⁹ 对原图 2.7939×10⁻⁹，重复十批仍超差。

## 12 月 26 日 15:53 的原子诱导腔

2026-12-26 15:53，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 尚缺多组训练对照。全池中 [Douglas 等](../directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md) 补齐四档失谐与原图 FDTD 散点的对照。原单位下的绝对幅值超差，仍列部分。保留旧结果并纠正腔长及布居计算。

## 12 月 26 日 15:44 的准一维光传播

2026-12-26 15:44，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [准一维光传播](../directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md) 补上反射与三能级透明谱，并复算激发交换和窄腔双峰，部分转为完整。含推断设置，作者未确认。保留随机反射峰值和图 6 点线偏差。

## 12 月 26 日 15:31 的多粒子纯化

2026-12-26 15:31，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 尚缺多组训练对照。全池中 [Murao 等](../directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md) 补齐归一化效率对照。原图高保真 16 点全部支持直接路线，但 f=0.51 处排序相反，仍列部分复现。

## 12 月 26 日 15:21 的减光子传态

2026-12-26 15:21，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [双臂减光子传态](../directions/control/OPATRNY_PHOTON_SUBTRACTION_COMPARISON.md) 补上奇猫态整组对照，部分转为完整。含推断设置，作者未确认。保留正文绝对数值与图 7 的偏差。

## 12 月 26 日 15:09 的热运动离子门

2026-12-26 15:09，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [热运动离子门](../directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md) 补齐保真度对照，部分转为完整。含推断设置，作者未确认。保留积分实线的逐点偏差和初态截断诊断。

## 12 月 26 日 14:54 的噪声信道分布式相位估计

2026-12-26 14:54，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [Cirac 等](../directions/control/CIRAC_DISTRIBUTED_QC_COMPARISON.md) 补齐图 3 对照，部分转为完整。含推断设置，作者未确认。按原文修正成本公式，保留固定成本拟合失败和未确定的实际纯化参数。

## 12 月 26 日 14:41 的广义熵与极值纠缠

2026-12-26 14:41，新增完整复现 0 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 尚缺多组训练对照。全池中 [Adesso、Serafini 与 Illuminati](../directions/control/ADESSO_EXTREMAL_ENTANGLEMENT_COMPARISON.md) 补齐广义熵反转与平均误差对照。图 9 曲线全部吻合，但在 p=4 的两端等高处，一般态的对数负性仍能高出 0.000032919 nat，保留部分复现。

## 12 月 26 日 14:26 的高斯排序

2026-12-26 14:26，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [Adesso 与 Illuminati](../directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md) 补齐最优值、排序反转和图 3–4 的对照，部分转为完整。含推断设置，作者未确认。百万组抽样未发现上界反例，原文凸性论证有反例。修正旧网格把相等误计为反转的一点。

## 12 月 26 日 14:06 的高斯形成纠缠

2026-12-26 14:06，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [Wolf 等](../directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md) 补齐混态可加性与图 2–4，由部分转为完整。含推断设置，作者未确认。按原纯态的 60 组排序均符合。保留图 2 的 30 个超差点，不采纳更改纯度后的数值。

## 12 月 26 日 13:41 的高斯蒸馏

2026-12-26 13:41，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [Fiurášek](../directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md) 从对称分束器算例扩至一般固定输入反馈及三模分解，完整复现。原文没有数值曲线，非对称输入的可达上界另列为本地推导。

## 12 月 26 日 13:31 的量子相变

2026-12-26 13:31，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向中 Schuld 缺划分与预处理，Rethink 还有多项训练对照。全池中 [Osborne 与 Nielsen](../directions/control/OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md) 补齐 XY 基态与 Ising 热曲面，由部分转为完整。含推断设置，作者未确认。保留温标偏差和 γ=0、λ=2 时 r=3 无纠缠的反例。

## 12 月 26 日 13:09 的高斯化

2026-12-26 13:09，新增完整和首次部分达标均为 0 篇，新增 1 条运行。AI 主题 31 篇已有实验的未完整论文仍未找到资料齐备且只差一项的候选。全池中[Browne 等](../directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md)补齐两版图 4。初版最优点符合，但高度仍有偏差，且归一化态收敛有反例。后版蒸馏的两条曲线都通过，含推断设置，作者未确认。仍计部分。

## 12 月 26 日 12:55 的非高斯传态

2026-12-26 12:55，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺特征预处理和划分，Rethink 仍有多项训练对照待补。全池中[Dell’Anno 等](../directions/control/DELLANNO_NONGAUSSIAN_TELEPORTATION_COMPARISON.md)补齐非高斯资源性质和第五种输入，从部分转为完整。图 1–11 的 63 条二维路径均吻合，各面板内部去重后 62 条，跨图去重后 59 条，保留固定等权态、压缩数态熵排序及图注与正文的差异。

## 12 月 26 日 12:43 的条件传态

2026-12-26 12:43，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向最接近的 Schuld 仍缺特征预处理和划分，Rethink 仍有多项训练对照待补。全池中[Cochrane 等](../directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md)补齐条件传态扫描，从部分转为完整，**含推断设置，作者未确认**。图 4–8 与原图相符，成功率、图 2、奇猫态和图 3、9 的偏差保留。

## 12 月 26 日 12:32 的最优传态

2026-12-26 12:32，新增完整和首次部分达标均为 0 篇，新增 1 条运行。AI 主题 31 篇已有实验的未完整论文仍未找到资料齐备且只差一项的候选。全池中[Adesso 与 Illuminati 的最优传态](../directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md)补齐插图两种非最优制备。三模混态有真正三方纠缠却未在指定网络中超过经典阈值，整篇保留部分复现。

## 12 月 26 日 12:17 的多模纠缠标度

2026-12-26 12:17，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。AI 方向暂未发现资料齐全且仅差一项的论文，继续从其他部分复现篇目中补齐原图比较。[Adesso 等的多模纠缠标度](../directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)从部分转为完整。两图全部可读点通过，190 组大压缩结果符合极限公式。

## 12 月 26 日 12:04 的双模猫态交换

2026-12-26 12:04，新增完整及首次部分达标均为 0 篇，新增 1 条运行。AI 书目已登记且有实验的未完整篇目中仍未找到资料齐全且只差一项的候选，转查全池。[Parker、Bose 与 Plenio](../directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md)补齐双模猫态测量曲面。图 4 全部对上。图 5 六个点改变了是否能纯化的判断，保留部分复现。

## 12 月 26 日 11:45 的密集编码

2026-12-26 11:45，新增完整复现 1 篇、首次部分达标 0 篇，新增 1 条运行。[Ralph 与 Huntington](../directions/control/RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md)从部分转为完整，**含推断设置，作者未确认**。图 2 读出的两个交点按两位小数与正文一致，两个方差也都是该精度下的最后可行档。连续上界按原判据仍为 0/2。AI 方向仍缺 Schuld 表 II 的原特征处理与划分、Lahiri 的搜索预算等条件。

## 12 月 26 日 11:31 的双比特纠缠度量

2026-12-26 11:31，新增完整及首次部分达标均为 0 篇。[Vedral 与 Plenio](../directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md)补齐一般 PPT 优化和图 2。式 (42) 与定义不符，式 (46) 在四个纯态中有三个违反，例 2、3 的印刷公式给出负值。仍计部分，累计 34 篇完整、64 篇部分，新增运行 1 条。AI 方向上轮记录的关键条件仍缺。

## 12 月 26 日 11:07 的量子线

2026-12-26 11:07，新增完整复现 1 篇，首次部分达标 0 篇。AI 方向仍缺决定性设置，例如 [Schuld 表 II](../directions/control/SCHULD_POPULATION_COMPARISON.md)的特征处理与划分、[Lahiri 与 Marquardt](../directions/qec/LAHIRI_TOOLS_COMPARISON.md)的原搜索预算。转查全池后，[Kitaev 量子线](../directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md)补齐式 (15) 的衰减长度对照，由部分转完整。长链 64 个预测点的最大相对误差为 5.30×10⁻¹⁴。8、9 站的短链外推超出长链容差，原失败保留。新增 1 条运行，共 862 条。

## 12 月 26 日 10:45 的两项对照

2026-12-26 新增完整复现 1 篇，首次部分达标 0 篇。AI 方向未找到资料齐全且只差一项核心对照的候选。[Lahiri 与 Marquardt](../directions/qec/LAHIRI_TOOLS_COMPARISON.md)仍缺自主搜索的提示、工具预算和调度。转查全部部分复现论文后，补齐了 [Wootters 的最优分解](../directions/control/WOOTTERS_EOF_COMPARISON.md)，由部分转完整。保留旧优化器输出，只换闭式计算，最大差降至 6.16×10⁻¹³ bit。

[Sivak 图 5c](../directions/qec/SIVAK_JOINT_SWEEP_COMPARISON.md)接续上次 15 组训练，P=1、10 最高合并斜率分别比原图红线低 54.19%、72.44%，仍为部分复现。运行目录此前已有 859 项，旧页漏计延长训练、灵敏度和底噪扫描。加上本次两项为 861 项。

2026-12-25 [Horodecki–Horodecki–Horodecki 一般传态信道与单态份额](../directions/control/HORODECKI_TELEPORTATION_SINGLET_FRACTION_COMPARISON.md)由部分转**完整复现**（32/66）。补齐最后一项：第 VI–VII 节混态准蒸馏与阈值。要点：(1) d=3 准蒸馏态 σ_F 按原文滤波 A_n⊗B_n 的闭式 F/(F+(1−F)/n²)→1、p→0 精确成立——原文中间表达式系数有一处不一致（按算符直算应为 F/n²·P₊ + (1−F)/n⁴·|01><01|，原文写作 (1/n)[FP₊ + (1−F)/n|01><01|]），极限结论相同，按直算归档；(2) 同一滤波使阈值态 ρ_F 的 F→0；(3) 多种子局域滤波优化（对角 log + 配对近奇异初值 + 一般复矩阵；评审构造的 A=diag(ε,1,0)、B=diag(1,ε,0) 给出 4F/(3[2F+(1−F)ε²])→2/3，作为覆盖性回归锚点）下 ρ_F（F=0.3/0.6/0.9）搜索最佳值 0.667/0.667/0.900、满秩各向同性态（d=3）0.6444，全部严格 <0.99；为可达份额下界 F_best≤S，结合原文阈值定理 F_best≤S≤C<1（搜索不独立证明 S<1）；(4) 式 (29)–(30) 超出各向同性族，在 8 组种子 Bell 对角信道上验证（单边旋转到最大 Bell 系数；可分态取确定性 LQCC 最优 max(1/2, p_max) 与经典策略分支，模拟与预测最大差 6×10⁻⁴；Φ₊ 在 U⊗U* 下不变，旋转须单边 U⊗I）；(5) 式 (2)–(9) 的 U⊗U* twirl 不变性数值验证（F 不变 <10⁻¹²）。5 项单测全过。沿用原登记运行，不新增计数。

2026-12-25 [Eisert NEMS 纠缠](../directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)图 3（有限温度与品质因数）评估为**缺条件**，维持部分复现。从 arXiv 源文件解码四个 MATLAB 矢量图：正式发表图为填充面积图：每族从零基线填到 E_N(t)，下边缘恒为零；折线段按 MP 宏的栈语义（LIFO）解析——文本顺序会让周期链 E_N 在 t=0.1 非零、违反因果，据此定序。每族取最长折线上边缘为 E_N：图 3 峰 0.2113/0.1482/0.0367（周期）与 0.2080/0.1378/0.0428（开链）。定量结论：5 GHz、10 mK 下 n̄=3.8×10⁻¹¹，图的“非零温度”物理上可忽略。马尔可夫零温参考（κ=1/Q，q/p 同阻尼、真空稳态）峰 0.1811/0.1377/0.0649 与 0.1811/0.1328/0.0675，对图 3 峰逐一比较差 −14.3%/−7.1%/+76.8% 与 −12.9%/−3.6%/+57.5%，量级一致但非逐点吻合。补齐需要原文未给出的热库参数（M、Λ、ζ(Q) 标定与实现；内部注记是另一配置），图注另声明时间轴可重标。提取曲线与参考值存 results/eisert-nems-entanglement-20261220/。下一篇最接近候选：Horodecki 传态信道（只差满秩/阈值混态优化，公式齐全）、Adesso 极值纠缠（只差图 6–9 可对源图重算）。

2026-12-25 [Cavalcanti–Jones–Wiseman–Reid EPR 导引实验判据](../directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md)由部分转**完整复现**（31/67）。补齐最后一项对照：图 2 三条边界曲线按 arXiv 源文件 2-CV_mu.eps（GIMP 栅格 EPS，704×561 纯四色）解码后逐点数字化，刻度定标（x 六刻度 n̄∈[0,5]、y 十一刻度 μ∈[0,1]，线性拟合最大残差不足 1 像素）后逐列色段与实算解析式（式 71/74/77）比较：加性导引 603/603、纠缠边界 455/455、EPR-Reid 导引 381/381 段全部落在 x±3 像素窗口的解析行值带 ±4 像素内。普通导引理论界 μ=1/2 为原文引用 Wiseman 2007 的值，未独立推导，不影响复算范围。沿用原登记运行，不新增计数。[这批经验](REPRODUCTION_DIAGNOSIS.md#栅格eps怎么数字化)

2026-12-25 [Raussendorf–Browne–Briegel 簇态单向量子计算](../directions/control/RAUSSENDORF_CLUSTER_QC_COMPARISON.md)由部分转**完整复现**（30/68）。补齐最后一项：Procedure 3 的 π/2 相位门（基 X₁X₂Y₃X₄、副产物式 (31)）在 16 组测量结果 × 4 输入态下保真度 = 1，且穷举证明四比特链上 3 次固定 Clifford 赤道基测量（64 角度组合 × 8 结果 × Pauli 副产物 × 3 输入态）无一能在 Pauli 副产物意义下实现 U_z(π/2)，论文“无需自适应、可同时测量”的 4 次测量在该类别内最少。论文无纠缠持久性主张（该概念出自 RB 2001），从缺项移除并注明。沿用原登记运行，不新增计数。

2026-12-25 [Olivares 等非结论性光子减除传态](../directions/control/OLIVARES_IPS_TELEPORTATION_COMPARISON.md)由部分转**完整复现**（29/69），补齐最后一项对照：图 4 全部曲线从 arXiv 源 EPS（fidelity.eps，SHA 校验）直接解析——四条 IPS 折线按末端保真度对应 τ_eff=1/0.9/0.8/0.5，TWB 虚线为短折线集合（框线碎片按距线 2 单位剔除），坐标由刻度线校准（x 1513 单位/单位、F 1962.5 单位/单位），逐点对式 (22)/(23) 全部通过（3 设备单位容差）；曲线 (a) 首点被绘图工具锚在坐标框角（偏差 0.0032）按机制单列。选择规则已写入 AGENTS.md（先 AI 后全池）。新增图 4 运行记录沿用原登记，不重复计数。[这批经验](REPRODUCTION_DIAGNOSIS.md#矢量图多值性怎么变成判据)

2026-12-25 [Bose 未调制自旋链](../directions/control/BOSE_SPIN_CHAIN_COMPARISON.md)由部分转**完整复现**（28/70）。补齐最后一项对照：图 3 全部 79 个最优时间柱从 arXiv 源 EPS 直接解析（柱高整数单位，α = H×4/1783），按论文正文口径（|f| 三位小数舍入的任意等价时刻，合格集合为连续区间并集，容差 1 个量化单位）比较，**79/79 全部通过**；次口径（F 舍入）74/79，其余 5 个为论文显示末位差（F 差约 3×10⁻⁴）。评审史：初版曾误判 5 点为论文图内矛盾，codex astra 发现区间合并、口径、容差三处错误，已撤回修正。AI 论文方面核对：最接近的 Lahiri 工具搜索仍缺作者原始搜索实现（其 2026-11 跟进论文 arXiv:2611.18504 亦未公开代码），AlphaQubit 缺整段原预算训练，均不满足“只差一项”。新增图 3 运行记录 1 条。[这批经验](REPRODUCTION_DIAGNOSIS.md#矢量图多值性怎么变成判据)

2026-12-24 登记 2026-12-20 已实算但未登记的四篇控制方向论文，逐篇复核代码、结果与报告。[KLM 初版](../directions/control/results/klm-linear-optics-20261220/protocol.md)有三处错误（复数 permanent 被截断、傅里叶移位比较方向错、BMₙ 未显式仿真），修正后重跑，原结果作废；其余三篇按原结果登记。四篇均补 protocol.md、run.json、对照报告、测试和目录登记。

新增整篇 4 篇：完整复现 3 篇（[Bennett 纠缠浓缩](../directions/control/BENNETT_ENTANGLEMENT_CONCENTRATION_COMPARISON.md)、[Huelga 频率标准](../directions/control/HUELGA_RAMSEY_ENTANGLEMENT_COMPARISON.md)、[KLM 线性光学](../directions/control/KLM_LINEAR_OPTICS_COMPARISON.md)），部分复现 1 篇（[Bowen–Bose 传送信道](../directions/control/BOWEN_TELEPORTATION_DEPOLARIZING_COMPARISON.md)，式 (25) 在 p₀ < 1/2 有反例）。公开实验数据离线重算为 0。[这批经验](REPRODUCTION_DIAGNOSIS.md#复数计算被静默截断时怎么发现)

## 12 月 24 日的持续学习对照

2026-12-24 [Reinschmidt 磁光阱控制的图 5a 持续学习](../directions/control/MOT_FIG5A_COMPARISON.md)完成对照，论文维持部分复现。初始训练 30,000 回合（发布配置减半、种子 42，评估奖励 4.08）+ 叠加模式 7 档漂移部署期各 110,000 回合，replace 模式 4 档（±1.6、±0.82）加同模式无漂移参照（已完成，漂移恒零、奖励约 7.3）。结构部分一致（−1.6 最深，其余速率完整排序与原文不完全相同），但**满恢复主张两种解释下都未复现**：非零速率末段对无漂移参照的比值只有 0.02–0.52（原文 ~1.0），慢速档 ±0.33 在部署后 77–103 千回合（总回合 107–133 千）后段持续下垂（0.076/0.119）。补偿边界核算（装载 LUT 有效窗 [−29,−8] MHz 离散 >1% 界、动作余量向共振 38 MHz/远红 12 MHz）表明远红侧 −5Γ 满恢复按构造不可能、向共振侧理论上可恢复但本地学习远慢于原文。7 条叠加批轨迹在部署后 4–6 千回合（总回合 34–37 千）共同出现 critic 发散失稳（无漂移组 2,031 回合零奖励后自行恢复）。漂移叠加 vs 替换为推断设置，作者未确认。codex astra 评审修正了替换批次归一化错误（恢复比值曾虚高 4.49 倍）、慢速档错误归因、续跑重复日志 1,555 行；叠加批次日志已去重、比较脚本已修正。新增运行登记 13 条（初始 1 + 叠加 7 + 替换 4 + 同模式无漂移参照 1），整篇与累计篇数不变，图 5b 仍缺第三输入生成器。[这批经验](REPRODUCTION_DIAGNOSIS.md#漂移实验先算补偿边界)

## 12 月 24 日 11:30 的 codex astra 评审与重判

按用户要求请 codex astra（gpt-6.3-astra）评审四篇登记。评审独立复算全部通过，但发现 Bowen 式 (25) 的检验口径错误：论文式 (20) 的 F 是对纯输入的 Haar 平均，正确对照是平均后的 F̄ ≤ C̄，而非单输入不等式。固定反例资源做 Bloch 球积分 F̄ − C̄ = −0.053 < 0，不等式成立；评审给出单输入恒等式 C_ψ − F_ψ = h(r)Σtᵢ(1−tᵢ)xᵢ² 与平均非负性的解析论证。本地独立数值验证（3000 资源 × 400 输入）无一违背。据此[Bowen–Bose](../directions/control/BOWEN_TELEPORTATION_DEPOLARIZING_COMPARISON.md)由部分复现改判**完整复现**，累计完整 26→27、部分 72→71。论文逐输入推理前提不成立保留为辅助发现。第二轮 astra 复审确认修正到位，另发现 Bowen 式 (22) 初版检查用逐元素对数产生 NaN 被 `max(0, nan)` 静默吞掉，已改为谱分解矩阵对数（最大差 1.07×10⁻¹⁴），并统一式 (25) 通过阈值（< 10⁻⁶）；KLM 报告两处误差数字按 metrics 更正（条件态 ≤ 4.97×10⁻¹⁶、成功率 ≤ 5.6×10⁻¹⁶）。评审另发现三处实现问题并已修正：KLM 移位检查初版只测残留的单个 k（现已对每个 k 测试）、BMₙ 误差逐 n 记录且成功率改实测值；Bennett 交点检测补零值压缩（可识别切触）并把 n=32 纳入通过条件；Huelga 补式 (21) 最优参数回代残差检查；Bowen 补式 (22)–(23) 独立检查。四篇脚本重跑、测试更新（17 项通过）、run.json 与目录登记同步。[评审经验](REPRODUCTION_DIAGNOSIS.md#不等式主张先看是单点还是平均)

## 12 月 23 日 11:45 的 Schuld 量子干涉分类器

[Schuld 等的量子干涉分类器](../directions/control/SCHULD_POPULATION_COMPARISON.md)仍为部分复现。固定全体标准化，等概率抽取测试集，先做二阶映射使平均错误率提高约 2.01–2.05 个百分点。

部分复现的 1 篇新增 1 条总体计数记录。原批六项任务和两条电路重跑结果一致，不重复计数。新增整篇、首次部分复现、已完整复现论文新增图表和公开实验数据重算均为 0。[接受概率与随机划分](REPRODUCTION_DIAGNOSIS.md#随机划分能否解释分类收益反转)

## 12 月 23 日 05:15 的 Sanders 位宽比较

[Sanders 等的微波 SNAP 控制](../directions/control/SNAP_SEEDS_COMPARISON.md)维持初版完整仿真复现。固定五个训练种子后，4–8 位的 20 次相邻比较都降低了门误差。4 位均值为 0.008267，仍有一次高于 0.01。位宽与保真度定义含推断，作者未确认。

已完整复现的 1 篇增加图表。补训 31 组、沿用 9 组，合计新增 1 条运行记录。新增整篇、首次部分复现和公开实验数据重算均为 0。原首轮 7/8 档符合分界，表 1 和表 2 最大误差仍超差。若改用未平方的迹模计分，3 位平均门误差降到 0.009311。[位宽与随机种子](REPRODUCTION_DIAGNOSIS.md#位宽和随机种子一起变时怎么办)

## 12 月 23 日 04:38 的 Lahiri 容错电路

[Lahiri 与 Marquardt 的容错电路](../directions/qec/LAHIRI_TOOLS_COMPARISON.md)仍为部分复现。作者七次搜索的末代，三项容错代价都为零时，工具组电路浅 4–18 层。独立仿真确认其中一条 20 层电路通过 670 种单故障检查，未独立重跑智能体搜索。

增加 1 条归档分析，四份电路仿真重跑不重复计数。新增完整复现、首次部分复现、已达标论文新增图表和公开实验数据重算均为 0。[怎样分开比较搜索评分与深度](REPRODUCTION_DIAGNOSIS.md#有工具的搜索何时更好)

## 12 月 23 日 04:17 的 Schuld 量子干涉分类器

[Schuld 等的量子干涉分类器](../directions/control/SCHULD_IRIS_COMPARISON.md)补登记为部分复现。Iris 第 2、3 类按相同划分比较，二阶映射使错误率从 7.140% 升至 9.035%，原文为 7% 降至零。只用训练集拟合标准化参数，错误率仍从 7.250% 升至 8.915%。

补入已有成果 1 篇，新增 1 条仿真记录。原表 I 和表 II 已在旧版完成对照，重跑未重复计数。新增整篇达标、首次取得部分成果、已达标论文新增图表和公开实验数据重算均为 0。[零错误的判断](REPRODUCTION_DIAGNOSIS.md#零错误和显示为零)

## 12 月 23 日 01:40 的 Schier 逐题限时对照

[Schier 等的离子搬运](../directions/compilation/RLIONS_DEADLINE_COMPARISON.md)仍为部分复现。表 II 的 100 道 6 比特电路中，有 60 道连最快的搜索批次也赶不上同题启发式。给每题至少 1 秒后，5,000 次重排都能按时交出更短方案。50 比特的限时降幅仍未知。新增 1 项基线动作回放与限时对照。新增完整复现、首次部分复现、完整复现论文新增图表及公开实验数据重算均为 0。[限时比较经验](REPRODUCTION_DIAGNOSIS.md#编译时间相同是指平均值还是每道题)

## 12 月 23 日 01:00 的 Anteneh 图 5

[Anteneh 的量子参数估计](../directions/imaging-readout/ENSEMBLE_HOLDOUT_COMPARISON.md)仍为部分复现。用 40 万条新轨迹测试，作者集成在 40 个失谐点中有 33 个更准。三组重训均能在多数点抵抗标签噪声，胜过单网的却只有 17、17、13 个点。新增一项图 5 仿真，沿用已有模型。新增完整复现、首次部分复现、已完整复现论文新增图表及公开实验数据重算均为 0。累计篇数不变。[复算经验](REPRODUCTION_DIAGNOSIS.md#抗噪和胜过单网如何分开判断)

## 12 月 22 日 14:16 的 Fujii 与 Nakajima 图 4c

[Fujii 与 Nakajima 的量子储备池](../directions/control/FUJII_PHASE_COMPARISON.md)仍为部分复现。图 4c 的混沌案例中，未越界的六量子位模型画出了外轮廓，但漏掉目标经过的部分区域。 新增一条既有仿真轨迹的相图对照记录。无新训练、整篇达标、首次部分达标或公开实验数据重算，累计篇数不变。[重算经验](REPRODUCTION_DIAGNOSIS.md#错相后怎样判断吸引子是否保留)

## 12 月 22 日 11:03 的三篇 AI 论文

[Nie 等的 GHZ4](../directions/control/GHZ_POLICY_COMPARISON.md)在互换整条动作后，五批保真度差的区间都含零。[Lee 与 Chae 的光镊重排](../directions/rearrangement/PPO_POLICY_COMPARISON.md)按最大概率选动作时四支都未成功，改为抽样后，均匀随机也能完成 973/1,000 例。两篇仍缺原训练设置。[Sivak 等的纠错训练](../directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md)在先导组逐码距保持参数越多学习越慢，固定灵敏度组出现反向结果，仍为部分复现。

新增四条运行记录，其中三项仿真对照、一项既有仿真数据重算。无新训练和公开实验数据重算，新增整篇及首次部分达标均为 0。累计篇数不变。[这批经验](REPRODUCTION_DIAGNOSIS.md#训练过的策略是否用好了反馈)

## 12 月 21 日 13:41 的控制论文

[Sanders 初版](../directions/control/SNAP_STUDENT_COMPARISON.md)按核心仿真结论计入完整复现，**含推断设置，作者未确认**。4 位首轮 0.010273，五次均值 0.008267。[Reinschmidt 磁光阱控制](../directions/control/MOT_PAIRED_COMPARISON.md)列为部分复现。固定噪声分别比较反馈和转冷时机，仍缺持续学习对照。两篇原列缺少条件。已有成果增加 2 篇，完整和部分各增 1 篇。新增两项运行，未新增登记论文。[本批经验](REPRODUCTION_DIAGNOSIS.md#两篇控制论文怎样沿用上次的经验)

## 12 月 21 日 12:47 的五篇复核

[五篇量子计算与 AI 论文](AI_REVIEW_20261221.md)均保留部分复现。按原种子重跑 Zen 图 6 的两种固定电路任务和 Fujii 的表 I、II，重算 Hu 的计数与阈值、Yan 的配对错数、Anteneh 的九组训练结果。十项既有计算的重跑没有增加独立样本。新增完整复现、首次部分复现、独立运行登记和实验数据重算均为 0。

## 12 月 21 日 12:20 的 Kuzmanović 重判

[Kuzmanović 等的抗失谐神经脉冲](../directions/control/ROBUST_QUTRIT_COMPARISON.md)按核心结论重判，仍为部分复现。用已有曲线重新计算图 4 的连续区间，论文开区间中超过 99% 的点从续训前 304/384 降至续训后 51/384。已修正把分离区段拼成连续频带的算法，原始结果保留。没有追加训练，新增完整复现、首次部分达标、运行和实验数据重算均为 0。

## 12 月 21 日 10:24 的 Schier 限时对照

[Schier 等的 50 比特限时对照](../directions/compilation/RLIONS_QV_COMPARISON.md#50-比特的限时实测)新增 1 项运行。回放 100 条启发式与 100 条作者最终方案，另生成并回放 1,000 条本地候选。两组各搜索五轮，学习组比固定组再少 21,451 步，87 题更短、2 题持平、11 题更长。未取得原策略或逐批时间记录，仍为部分复现。本次新增完整复现、首次部分达标与实验数据重算均为 0。

## 12 月 21 日 09:48 的 Schier 重判

[Schier 等，强化学习离子搬运](../directions/compilation/RLIONS_QV_COMPARISON.md#核心结论复核)重判后仍为部分复现。图 4 的 1,200 题都能按归档动作节省搬运步数。6 比特两份归档中有 84 道同初态题，时限内单批结果都优于启发式。50 比特缺少时限内的候选记录。沿用已有仿真，未追加训练或策略搜索。新增完整复现、首次部分达标、新增运行和实验数据重算均为 0。

## 12 月 21 日 07:38 的 Peters 初版重判

[Peters 等，单原子冷却初版](../directions/control/PETERS_V1_COMPARISON.md#初版核心结论复核)按核心结论从部分转完整 1 篇。复用既有 76.8 万回合，重新拟合和计分。仿真网络冷却更快，保留了与原图相近的留存水平和约两倍的峰值阻尼。光子数扫描中网络在 16/21 档的留存率低于微分器，作者为 17/21。实验训练的冻结网络在 +65 MHz 的冷却次序反转。原单项判定保留。登记、首次部分达标、仿真运行和离线实验重算均无新增。

## 12 月 21 日 05:25 的 Anteneh 选模与校准

新增 1 条 [Anteneh 选模与校准](../directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md)记录。新增登记、首次部分达标、新增完整复现均为 0。图 3–5 完成 9 个单网和 8 套十成员集成的测试。时间抖动下 1 组训练失败。标签噪声下 3 次都是单网平均 RMSE 较低。用作者权重重算，图 6 在标记范围内为 579/595，加入本地三倍标准误后为 595/595。图 7 通过 566/566，图 9 通过 40/40。图 10 有 3 个超差点和 1 个缺读点。

## 12 月 21 日 02:16 的 Peters 初版对照

新增 1 条 [Peters 初版仿真](../directions/control/PETERS_V1_COMPARISON.md)记录。新增登记、首次部分达标和新增整篇均为 0。两种扫描 68.8 万回合，摩擦统计 8 万回合。仿真网络和微分器的两侧峰值比分别为 1.94 和 1.93。综合排名和原文一致。表 I 作者数据复算符合 36/36，新仿真符合 4/36。图 7 沿用原独立训练，首达回合比正文约值晚 500。

## 12 月 20 日 23:32 的两篇 AI 论文

新增加两条 AI 方向运行记录。新增登记、首次部分达标、新增整篇均为 0。两篇原有成果均保留。

- [Hu 等，GraphQEC](../directions/qec/GRAPHQEC_D7_ENDPOINT_COMPARISON.md) 在 p=0.0075 完成 8 万次网络推理。首发 0.03420106，本地 0.03423384，差 +0.00003279，判为相容。合并表 1 已有点，图 S1 码距 7 网络实际覆盖 2/14。
- [Fujii 与 Nakajima，量子储备池](../directions/control/FUJII_MG_COMPARISON.md) 表 II 完成六组，各训练 10000 步、自主预测 2000 步，达标 0/6。延迟 17 例 1 的 NMSE 为 0.275474，论文为 0.16，差 +0.115474。另列逐步纠正与 20 对随机系统的对照。

## 12 月 20 日 22:56 的复核

以 12 月 20 日 18:38 的登记为起点，逐篇复核原先列为完整的 58 篇。新增登记、首次部分达标、新增整篇均为 0。37 篇改列部分，已有成果总数不变。没有因缺少硬件调低评级。

- 最近 45 篇重跑后保留 10 篇完整，35 篇改列部分。补算项目包括三顶点路径积演化、GKP 图 2 奇偶峰、Glancy–Knill 无错概率、非对称热损耗、GHZ/W 局域变换及 Hofmann 相干态求积。保留超差、漏项和旧判据，具体数值见各篇。
- 先前 13 篇复核原报告、实现与归档，保留 11 篇。HHPW 重跑后仅首项系数等项目达标。Peters 保留修订图 3–5 的仿真，图 7 有偏差，沿用原训练并复测分块计算。BBPSSW、Fern、Smith–Smolin、密集编码、宽带传态和 Shor–Smolin 的取点、舍入或版本选择含推断设置，作者未确认。
- 归档仍按原实验入口计数。本次未新增实验数据的离线重算。Peters 图 3c、d 的实测数据和图 7 的作者日志另列，均不计入新增仿真。
