# 论文复现经验、已知错误与差距定位

[知识库](KNOWLEDGE_BASE.md) · [跨专题方法选择](METHOD_SELECTION.md) · [Agent 指南](AGENT_GUIDE.md) · [实现问题记录](IMPLEMENTATION_ISSUES.md) · [GHZ 停滞知识页](MEASUREMENT_FEEDBACK_GHZ.md)

论文的公式和网络结构通常还不足以确定一次可重复的训练。版本、数值近似、输入信息、动作分布、训练预算和结果选取，都可能改变实际问题。公开源码的价值是把这些约定变得具体；前提是认清它究竟是本文作者实现、通用框架，还是只用于分析的 Notebook。

截至 2026-12-26，本页按具体图和结论整理仿真经验。每个案例都链接到论文对照或运行记录。主题 ID 为 `reproduction-methods`。

![论文与本地指标差得很远时，先查哪里？ 物理模型与可见信息，逐项比较动力学、噪声和策略输入 → 方法及预算，核对原训练、基线、初值和停止规则 → 同口径计分，按原文主指标与选模规则重读结果 → 回到具体运行，用配置、轨迹和失败例定位仍未解释的差异。](assets/guide-reproduction-diagnosis.svg)

## 先按定义优化，再看闭式和不等式

[Vedral 与 Plenio](../directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md#为什么-bures-结果不同)的旧协议漏掉了保真度外的平方根，程序直接取式 (42)，还把式 (46) 的自然对数换成了以 2 为底的对数。最大纠缠态便从 1≤ln 2 变成 1≤1。按第 17 页定义在所有可分态上求最小值，得到 2−√2。已在新运行分开判定定义、多项式和熵上界，原文差异仍在。只有纯态输入才可在这里把保真度直接写成线性期望。

[十组输入](../directions/control/results/vedral-ppt-20261226/examples.csv)还给出一个独立检查。保持两矩阵不变，分别用印刷公式、直接谱分解和一般可分态优化。例 2 在 λ=0.3 时印刷式给出 −0.146427 nat，另外两种算法均为 +0.057358 nat。比较一般可分态时，PPT 等价仅适用于 2×2、2×3 及其交换。换基后仍要保留求解器的失败状态。

复审时发现，例 4 只列了矩阵，初次导出却把本地算出的 0.014335、0.037901 nat 填进印刷式列，与自身相减就会出现两个假的零差。已清空两行印刷式与对应差值，单独检查表格与数值文件中的缺项。

## 有振荡的能量差怎样量衰减长度

[Kitaev 量子线](../directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md#为什么七点拟合会偏高)的第 10 站能差只有包络的 1.51%，第 11 站却恢复到 90.26%。直接对七个点取对数拟合，长度偏高 7.95%。保持相同链长，用 16–32 站估出的参数回算，去掉振荡时拟合长度为 0.910239，加回振荡就回到 0.982604。只有边界条件支持共轭根时才用这一形式。拟合不用解析长度，保留所有低谷，另用 33–96 站逐点检验。[短链外推](../directions/control/results/kitaev-splitting-20261226/metrics.json)在 8、9 站仍超出长链容差。

[逐点表](../directions/control/results/kitaev-splitting-20261226/splitting.csv)还有第二个问题。96 站普通双精度直接求得 1.59×10⁻¹⁷，80 位精度得到 1.91×10⁻⁴⁶。矩阵可精确整数化，且只有一个奇异值极小时，用精确行列式的绝对值除以其余奇异值的积，可以恢复它。若有多个小奇异值、输入不能精确缩放，或乘积可能溢出，应直接以高精度谱核对。

## 先固定优化输出，再核对比较基准

[Wootters 第 7 态](../directions/control/WOOTTERS_EOF_COMPARISON.md#为什么原来超差)的秩为 2。非厄米乘积的两个零本征值在浮点运算中出现约 10⁻¹⁷ 的正实部，开方后成了约 10⁻⁸ 的假贡献。固定优化器的结果，改用等价因子的奇异值后，该态差值从 1.25×10⁻⁸ 降到 2.27×10⁻¹⁴ bit。仅当已知因子分解、输入为归一化半正定矩阵时才能这样换算。不能把所有小正值都当作零。

旧主函数只调用 BFGS，未调用的构造函数又漏了相位和零并发度分支。第 3 态的四个分量全部有纠缠，尽管目标为零。按原文分别实现两个分支后，用每列约化熵和原态重建同时检查。[反例测试](../directions/control/tests/test_wootters_optimal.py)中等权 Bell 分解和乘积态分解都能给出 I/4，平均熵却分别是 1 和 0 bit。

## 两项改动的效果要在同一批输入上合测

[Sivak 图 5c](../directions/qec/SIVAK_JOINT_SWEEP_COMPARISON.md)中，P=1 时只改底噪，2 倍升到 4 倍使斜率从 0.476 升到 1.036。Ω 均值改为 0.008 后，同一改动却使三个码距的合并值从 3.674 降到 3.149。保持训练键、评估次数、计数门槛和纳入的码距相同，才能直接看出这种反转。结果只适用于这些设置。

分析草稿漏录 P=10 的四倍底噪参照，且把无量纲插值因子当成斜率。改从原始记录重算，P=1 插值行的预测为 10.546×0.683≈7.203，实算 2.762。[测试](../directions/qec/tests/test_sivak_joint_sweep.py)同时覆盖五种预测、缺少有效点及超过双侧上限的情况。

## 局域滤波优化要覆盖配对近奇异方向

[Horodecki 第 VII 节阈值优化](../directions/control/HORODECKI_TELEPORTATION_SINGLET_FRACTION_COMPARISON.md)的多种子搜索初版只有"单点压制"初值，漏掉了评审构造的配对滤波 $A=\mathrm{diag}(\epsilon,1,0)$、$B=\mathrm{diag}(1,\epsilon,0)$（把 $P_+$ 的两个成分留下、把噪声 $|20\rangle$ 整支杀掉），使阈值态 ρ_F 的搜索最佳值停在 0.658 而构造性极限是 $4F/(3[2F+(1-F)\epsilon^2])\to2/3$。教训：滤波优化（允许成功概率→0 的结论性蒸馏）必须包含**成对近奇异**初值与循环置换，并用一个可构造的解析滤波做回归锚点；"优化没找到 1"只有在搜索覆盖性有锚定时才能作为阈值存在的旁证。表述上，优化值是可达份额的下界 $F_{\rm best}\le S$，阈值结论 $S\le C<1$ 只能引用原文定理，不能由有限搜索单独建立。

## 单态份额最优值分局域幺正与保迹 LQCC 两档

同一个 $F_{\max}$ 在论文里随操作集合不同而不同：局域幺正（或局部过滤）最优对 Bell 对角态是最大 Bell 系数 $p_{\max}$；但**确定性保迹 LQCC 可以丢弃资源另备 $|00\rangle$**，对可分态恒有 $F_{\max}=1/2$、$f_{\max}=2/3$。把 $(2p_{\max}+1)/3$ 当成普适最优会在可分区给出低于经典基线的"最优保真度"（Horodecki 式 (30) 验证初版 8 组样本中 5 组可分，全错方向）。检验式 (30) 时必须取 $F_{\max}^{\rm LQCC}=\max(1/2,\ldots)$ 并在可分分支显式走经典策略。另外滤波作用在密度矩阵上是**振幅平方**：论文准蒸馏中间表达式 $\frac1n[FP_+ +\frac{1-F}{n}|01\rangle\langle01|]$ 与算符直算 $\frac{F}{n^2}P_+ +\frac{1-F}{n^4}|01\rangle\langle01|$ 差一个平方关系，核对系数时先把滤波振幅写成矩阵直算一遍再下结论。

## MATLAB 填充面积图的折线段要按栈语义解析

[Eisert 四图](../directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)的 MATLAB EPS 用 MathWorks 宏 `/MP {3 1 roll moveto 1 sub {rlineto} repeat}` 画折线：**rlineto 从操作数栈顶取 dy/dx，即每块的位移对按后列先画（LIFO）消费**。按文本顺序解析会得到另一组曲线，且不自洽——本例中文本顺序让周期链的 E_N 在 t=0.1 就非零，违反因果（纠缠传播时间 t₀>0），开链中 c=0.2 族比 c=0.3 族更早升起也违反单调性；LIFO 顺序同时满足因果、耦合单调性和渲染图的起升位置。判据：拿到矢量图先找宏定义确认消费顺序，再用一条物理硬约束（因果零窗、守恒量）定序，别默认文本顺序。另一个坑：这类图常是**填充面积图**，每族是一条带（上下两条边缘），一族里混有 Chunk 重绘和描边短线段——按颜色分组后只取最长折线，并先看一眼渲染后的 PDF 确认图元语义（sips 渲染不了 Level-2 MathWorks EPS，用 pdftoppm 从论文 PDF 裁图）。

## 阻尼协方差方程要检查真空稳态

[Eisert 图 3 马尔可夫参考](../directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)初版把阻尼只写进动量块（A 的 p-p 块 −κ/2），真空协方差立即发热（dΓ_qq/dt=+κ），是评审抓出的实现错误。零温振幅阻尼（能量衰减率 κ）在 (q,p) 坐标里要**两块同阻尼**：A=[[−κ/2, I], [−K, −κ/2]]、D=κI，真空 Γ=I 才是稳态。检验方法不用跑长时演化：直接代入 dΓ/dt = A+Aᵀ+D 看真空是否不动，再验无耦合热态超额能量按 e^{−κt} 衰减。κ=0 与精确传播一致这个测试覆盖不了阻尼项的错误。

## 栅格 EPS 怎么数字化

[Cavalcanti 图 2](../directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md)的 arXiv 源文件不是矢量图，而是 GIMP 导出的栅格 EPS：704×561 RGB，全图只有纯黑/红/绿/蓝四色（无抗锯齿），图像数据是每扫描行每通道一个 ASCII85 串，串内 RLE 以 EOD 标记（128）结尾，且 ASCII85 会跨行折叠。解码要点：去掉空白后按 `~>` 切段逐段 a85 解码；RLE 按"读到 EOD 为止"切流，不要按固定长度切（否则 EOD 会被当成下一段的数据头）。纯四色让颜色分类变成精确等值比较，不需要阈值。

定标用框内向内刻度线（标签在框外会混进刻度检测），本图 x 六刻度、y 十一刻度线性拟合残差不足 1 像素，与图框基本一致；缓存路径每次从刻度像素重拟合再判定，保证收紧判据时不会沿用旧的通过结论。曲线对照的坑在近竖直笔画：原点附近 n̄ 每像素 0.008，一条陡线段在一列里盖住几十个像素，逐列取中值会把不同分支的平均当成曲线点。做法：每列按 ≤2px 间隙把色段聚成 run，run 中心与"解析式在 x±3 像素窗口内的行值带 ±4 像素"比较（带 clamp 到图框，处理红线顶端被框裁剪的发散段；触顶的 run 整体跳过）。这个判据对三条曲线（实线/点线/虚线）全部段通过，且保留了线型差异的覆盖数下限（实线每列都有，点线虚线只有 60% 左右列有像素）。

教训：拿到源文件先确认是矢量还是栅格（看是否有 moveto/lineto）；栅格图逐点对照时，陡区用"窗口带"而不是"逐点最近"，否则 1px 的 x 量化在斜率大的地方被放大成几十个像素的假偏差。

## 矢量图多值性怎么变成判据

[Bose 图 3](../directions/control/BOSE_SPIN_CHAIN_COMPARISON.md)的 t₀ 原文明说“可为多个等价时刻中的任意一个”，判据必须写成集合包含：所有使 |f| 按显示精度舍入等于最大值的时刻构成合格集合，完美传输链有上千个复活峰，集合是大量**不相交区间**。实现上若只取首末索引就会把峰间不合格时刻合并进区间，并掩盖空集（本地值达不到显示精度时必须判不通过，不能回退到最大值时刻）。MATLAB EPS 里这类图常是一根根独立矩形，柱高是**整数文件单位**，1 单位 = 4/1783 dex 就是绘图的量化粒度：容差小于一个单位会把量化当成偏差；老 MATLAB EPS 的 y 轴在文件里是显示翻转的，矩形从文件 y=底向上长。本例的教训链：初版把 5 个偏离精确峰不足 1 个单位的柱值判成“论文图内矛盾”，评审发现是区间合并、口径（论文用 |f| 舍入、初版用了 F 舍入）、容差三处错误叠加——**把出版方矛盾当结论之前，先排除自己判据的三个自由度（集合构造、口径、量化容差），撤回记录保留在报告里**。

## 漂移实验先算补偿边界

[MOT 图 5a](../directions/control/MOT_FIG5A_COMPARISON.md)的漂移恢复主张复现前，先算清动作空间对漂移的补偿边界再解释曲线：装载 LUT 离散有效窗（>1% 峰值）[−29,−8] MHz（三次插值在窗缘外仍有约 3% 峰值装载，不能当严格零界），策略设定 det∈[−50,0] MHz，向共振侧漂移最多可补偿约 38 MHz，远红侧只有约 12 MHz 余量。这预言了不对称性：向共振侧深跌后理论上可恢复，远红侧 −5Γ 处叠加 U(−5,10) 偏移后只有 58% 回合可入窗、0% 可达峰值，替换模式下 0% 入窗。两种漂移-偏移叠加解释（叠加 vs 替换）各跑一遍并补同模式无漂移参照后，向共振侧末段也只恢复到无漂移参照的 0.23，远红侧 0.02–0.03——满恢复主张整体未复现，差距归于学习管线数值行为（PyTorch 移植 vs 作者 TF1 coach）或未公开的部署期细节。教训：连续学习/漂移类实验先用可达集分析定出哪些轨迹“按构造可恢复”，再判断实算差距归因于学习速度还是条件差异；解释空间（叠加 vs 替换）要各跑一遍而不是只挑合理解释；跨批次比较时参照不能单独归一化（本会虚高 4.49 倍），同模式参照要同模式补跑。

## 不等式主张先看是单点还是平均

[Bowen–Bose 式 (25)](../directions/control/BOWEN_TELEPORTATION_DEPOLARIZING_COMPARISON.md)声称传送成功度 F 不超过平均经典容量 C̄。初版按单输入口径采样，发现 p₀ < 1/2 的单点反例（F_ψ = 0.9654 > C_ψ = 0.6641）就判为矛盾；codex astra 评审指出论文式 (20) 的 F 本身是对纯输入的 Haar 平均，正确对照是平均后的 F̄ ≤ C̄。固定该资源做 Bloch 球积分 F̄ − C̄ = −0.053 < 0，不等式成立。评审给出单输入恒等式 C_ψ − F_ψ = h(r)Σtᵢ(1−tᵢ)xᵢ²（tᵢ = 2(p₀+pᵢ)−1，h(r) = atanh r/r ≥ 0），于是 C̄ − F̄ = Σtᵢ(1−tᵢ)wᵢ（wᵢ = E[xᵢ²h(r)] ≥ 0），p₀ 最大时恒非负；本地 3000 资源 × 400 输入独立采样无一违背。

教训：检验论文的不等式主张时，先确认两边是单点量还是平均量——单点反例只反驳论证的前提，不一定反驳平均后的结论。论文的逐输入推理“更差传送蕴含更大相对熵”确实有反例（换成权重更小的主分量时 F 反而变小，因为 F 依赖整个权重分布），但该前提只是中间步骤，平均主张成立。采样检验按会改变结论的区域变量分组记录最大违背，反例连同参数写进 metrics。该论文早于五年，按约定不发邮件；式 (25) 按平均口径判为支持，整篇完整复现。

## 交点与切触怎样计数

[Bennett 图 1](../directions/control/BENNETT_ENTANGLEMENT_CONCENTRATION_COMPARISON.md)的结构主张（n=2,4 曲线处处不优于 Procrustean，n≥8 相交）要靠曲线差的符号变化计数。网格点恰好落在零点时，直接对相邻符号乘积计数会把 [-,0,+] 穿过和 [-,0,-] 切触都漏掉或误判。做法：先把 |diff| 小于阈值的点置零，压缩掉零后再数符号变化——[-,0,+] 计 1 次穿过，[-,0,-] 计 0 次切触。c²→0/1 端点处的 denormal 下溢（diff ~1e-300）也要按同一阈值清零。通过条件需对每个相关规模（n=8 与 n=32）各写交点数与上下关系，不能只查一个规模。

## 复数计算被静默截断时怎么发现

[KLM 初版](../directions/control/results/klm-linear-optics-20261220/protocol.md)的 Fock 变换用 `float(...)` 求 permanent，NumPy 发出 ComplexWarning 但程序继续：实数正交矩阵（NS 门、c-sign、BM₁）完全正确，复数傅里叶矩阵（BMₙ）的相位却被丢掉。教训一：警告即信号，跑完要清点 ComplexWarning、RuntimeWarning 等非常规输出。教训二：`paper_reproduced` 的通过条件必须覆盖 metrics 里记录的每一项指标；初版把 `fourier_shift_err`（0.85–1.0）写进了文件却没纳入 passed，失败被掩盖。教训三：验证“X 等价于移位/置换”类主张时，行列两个方向、作用在前在后都要试；论文的移位恒等式是 `P_k F_{n+1} = F_{n+1} S_k`（先移位模式再加傅里叶），初版按行移位比较当然不过。更正后见 [KLM 对照](../directions/control/KLM_LINEAR_OPTICS_COMPARISON.md)，BMₙ 显式仿真（成功率 n/(n+1)、记录相位 ω^{m(r)}、副产品模式占据）全部达到机器精度。

还有一个检查指标本身的坑：判定两个二分量的条件态“相差一个全局相位”时，`min(|a−b|, |a+b|)` 不充分，会把相位差 4π/3 的态误判为不等；要用 `exp(iφ) = Σ a_i b_i*/|Σ a_i b_i*|` 做最优相位对齐后再比分量差。

## 全局相位等价要用最优相位对齐

还有一个检查指标本身的坑：判定两个二分量的条件态“相差一个全局相位”时，`min(|a−b|, |a+b|)` 不充分，会把相位差 4π/3 的态误判为不等；要用 `exp(iφ) = Σ a_i b_i*/|Σ a_i b_i*|` 做最优相位对齐后再比分量差。该错误曾让 KLM 的 BM₂/BM₃ 显式仿真被误报失败。

## 随机划分能否解释分类收益反转

[Schuld 等的表 2](../directions/control/SCHULD_POPULATION_COMPARISON.md)中，旧方法给出的映射后误判率下界是 6.177%，足以质疑零错，仍低于 7% 的原基线。要判断映射本身是否有益，基线和映射都需要上下界。逐点统计其他 19 个测试样本带走的投票，把可能因舍入而变号的情况全计入不确定范围。两种表示的均值界分开，映射使平均错误率增加约 2.01–2.05 个百分点。[逐点结果](../directions/control/results/schuld-population-20261223/queries.csv)显示，原表第 127 行被测试时，误判概率从约 1.7% 升到约 94.8%。这种计数适用于固定特征、投票可相加的模型。

还能用同一张表的接受概率检查“复制两份态”的解释。仅从内积平方非负得到的 0.5 下界无法区分两种做法。允许每个测试点自由挑接受权重最低的 80 个训练点，再挑均值最低的 20 点，仍得到至少 0.5452。即使更换划分也达不到 0.50 的显示区间。这个推论只排除了指定实现，原作者预处理仍未知。图 4 的近似坐标上，分层随机 1,000 次无错和所有分层划分的平均错误率略大于零同时成立。

## 位宽和随机种子一起变时怎么办

[Sanders 旧批](../directions/control/results/snap-student-20261221/comparison.csv)中，7 位到 8 位的门误差从 0.001486 降至 0.001411。但[训练代码](../directions/control/scripts/snap_student_qat.py)把种子设为基数加位宽再加重复编号，两档首轮用了不同种子。原比较能描述这两次的结果，不能单独说明提高一位的收益。按实际种子排成表，复用九组、补训 31 组，在同一档先核对直接量化时的逐角输出，再按相同种子比较。现在 7→8 位五次都降低，平均降幅为 0.000228。[完整配对](../directions/control/results/snap-seeds-20261223/scores.csv)保留了 4 位未过线的那一次。

对共用初始模型和测试集的训练，按种子分别报告均值和过线次数。五次训练各测同一千个角，仍只有一千个测试角。若论文没有写明迹保真度是否平方，保留原先的定义，另用逐角记录换算后再平均。[本例](../directions/control/SNAP_SEEDS_COMPARISON.md)中，3 位均值由 0.018495 变成 0.009311，落到分界另一侧。单改计分能发现阈值对定义敏感，无法代替更换训练目标后的重训。

## 有工具的搜索何时更好

[Lahiri 图 3a](../directions/qec/LAHIRI_TOOLS_COMPARISON.md)第 3 代，有工具 1 的电路为 115 层，无工具 3 为 124 层。若先比深度，就会判前者胜。按论文式（3）先比不可解码代价，1.07 高于 0，胜负翻转。逐项比较同一代、同一程序的得分，遇到首个差异就能确定胜负。若此前必需的一项缺失，保留为未知。本次[504 个配对](../directions/qec/results/lahiri-tools-20261223/pairs.csv)里有 9 个因此无法比较。

要单独问电路短了多少，先把代价相同的方案放到一起。末代工具组 12 对全胜，其中 3 对胜在不可解码代价。若把无工具组这条 82 层的电路也算进来，最大层数差就会从 18 层放大到 62 层。中途第 8–10 代还有 3 对工具组更深。重复保留的方案可以描述搜索轨迹，不增加独立试验次数。

## 零错误和显示为零

[Schuld 表 II](../directions/control/SCHULD_IRIS_COMPARISON.md)的正文明确写 100% 成功。把打印的 0.00 当作没有错过，会把[同心圆普通随机划分的 25 次误判](comparisons/quantum-interference-classifier/results.json)漏掉。25/20,000 = 0.00125，保留两位确实为 0.00。报告同时列错误次数和表中精度。原文只给约数时，仍按原精度比较。

同一章的式（1）按字面计算，和电路对每个训练点的权重差一个常数。只测平衡训练集会把这个差异抵消。改看[未分层的 1,000 组旧划分](comparisons/quantum-interference-classifier/iris_rules.json)，先映射时有 8,917 个判决不同。仿真按电路计算，保留原式结果。作者表 II 用哪种程序仍未知。

要判断零误判能否用种子解释，可以先找各类名额固定时一定会判错的输入。Iris 每类留出 10 朵时，有 6 朵即使分别配上最有利的训练集也会判错。用[全部 21 种构成](../directions/control/results/schuld-iris-20261223/bounds.csv)加权，可得普通随机的期望错误率下界约 6.18%。这要求输入固定且分类得分按样本累加。仅用训练集做标准化时，换划分也会改变特征，故另做[同划分配对](../directions/control/results/schuld-iris-20261223/splits.csv)，不套用该界。

## 编译时间相同是指平均值还是每道题

[Schier 表 II](../directions/compilation/RLIONS_DEADLINE_COMPARISON.md)把两边时间都列作 0.1 秒。启发式实际中位数只有 71.14 毫秒。对同一批顺序，仅取消作者首批必计规则就有 6/5,000 次无法交付。再改用同题实际时限，未交付增至 3,161 次。逐题比较最快首批与时限，能把本批怎么重排都做不到的 60 题，和可能只是抽到慢批次的题分开。各题批数不同时，先按题算首批按时概率，再等权平均。

此前 50 比特回放发现基线动作不能直接按策略区号解释。本次在[两种基线的 200 条动作](../directions/compilation/results/rlions-deadline-20261223/metrics.json)上复查，未转换时 0 条通过，枚举 24 种统一区号排列，唯一可行的仍是 [1,3,2,0]，转换后全过。这个修正只影响动作解释，原步数和计时不变，作者未确认编号。另保留[每题未交付数](../directions/compilation/results/rlions-deadline-20261223/comparison.csv)，避免把有解子集较小的 SAT 最优步数误读为收紧预算带来的进步。

## 抗噪和胜过单网如何分开判断

[Anteneh 图 5](../directions/imaging-readout/ENSEMBLE_HOLDOUT_COMPARISON.md)中，重训 260122 的集成在全部 40 档都低于噪声门槛，平均 RMSE 还比作者集成低 0.003254。换成同组单网作基线，集成只赢 17 档，平均 RMSE 反而高 0.009571。比较方法优劣要保留各自的配对基线。权重和选模已固定时，给各组同时换一批独立测试轨迹能检查分歧是否依赖原样本。两批结果方向相同，仍不能判断是哪一步训练造成了差异。

为解释方差下降而误差升高，按档分解均方误差。第一次写测试时，把原始残差块当作一阶和二阶矩传给分解函数。直接逐条计算的结果与分解之和不同，暴露了这个错误。已纠正测试输入，让计分和分解共用维度与矩检查，并保留[错误输入测试](../directions/imaging-readout/tests/test_ensemble_holdout.py)。仿真使用的分块统计正确，修正前后[结果文件](../directions/imaging-readout/results/ensemble-holdout-20261223/metrics.json)一致。260122 的方差差为 −0.001751，偏差平方差为 +0.007896，合计 MSE 差 +0.006145。逐档 RMSE 的平均值不能直接做这个分解。

## 错相后怎样判断吸引子是否保留

[Fujii 图 4c 的六组相图](../directions/control/FUJII_PHASE_COMPARISON.md)用固定时间差组成点对，分别从预测找目标、从目标找预测。延迟 17 例 1 的两个方向为 0.02161 和 0.06080，只查预测是否贴近目标会漏看覆盖不足。目标曲线自身也有差异，不能把差距全部归因于训练。论文矢量图拆成多段，折点数超过本地时间对数，因此只比较点集，未把制图路径拼成时序。

初版误把目标与预测直接传给要求“残差、目标”的 NMSE 函数，第一行和表 II 存档不一致，运行随即停止。改为传入预测减目标、目标后，[六组原指标](../directions/control/results/fujii-phase-20261222/metrics.json)与旧值的差均小于 10⁻¹²。初版图的固定上限 1.1 还会截去越界读出，已按全部曲线的极值统一放宽。

## 训练过的策略是否用好了反馈

- [GHZ4 循环策略](../directions/control/GHZ_POLICY_COMPARISON.md)把读数置零后保真度下降 31.2414 个百分点，置零同时改变了输入分布。先原样重放，再两两互换完整动作序列。交换保留了动作分布，五次评估都没有检出可靠的反馈收益。互换的双方共用一对数据，计算区间要按对分组。[固定测量](../directions/control/GHZ_HISTORY_COMPARISON.md)的末四条和全历史有 19,996 条选择相同，正态区间刚好不含零，但仅四条有差异，双侧符号检验为 0.125。
- [光镊表 3](../directions/rearrangement/PPO_POLICY_COMPARISON.md)把原来 100 例的随机诊断扩至 1,000 例。先逐例对回全部确定性回合，再比较均匀抽样。抽样成功率约 97% 也可由均匀策略取得，旧报告据此推断网络学到有效移动，依据不足。改比双方都完成的相同初态，发现两组平均省约 5 次，一步价值目标组反而多搬 7.555 次。只有状态、策略和动作概率在无效尝试后不变，才能用几何等待跳过无效动作，并且要扣掉这些步数。
- [Sivak 图 5c](../directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md)初稿误把同一组原图斜率填入两个坐标系，并且漏筛拟合区间。用旧逐点表独立复核时发现差异。按完整时序转换后再差分和筛选，P=1 的原图斜率从两列同为 9.18523 修正为 9.23573 和 8.66273。逐一去掉整条码距曲线后，先导组的排序稳定，但换训练设置会反转。

## 两篇控制论文怎样沿用上次的经验

1. **把“过线”和“胜过同宽基线”分开。** [Sanders 的表 2、3](../directions/control/SNAP_STUDENT_COMPARISON.md)先按各层参数和偏置检查结构，再固定教师、学生宽度、训练预算与评价角。原来 6,368 参数学生搭配小教师时蒸馏更差，不能外推到原文结构。换回五专家大教师后，514 参数仍更差，1,608 和 4,308 参数更好。保留旧结果，不能把变化只归给教师。
2. **函数名称要用实际数值核对。** 旧量化代码把隐层也写成 `quantized_bits`。输入 −0.5 时得到 −0.5，已改用 `quantized_relu`，并用[测试](../directions/control/tests/test_qudit_snap_quantize.py)覆盖负值及单独计符号位。4 位首轮为 0.010273。固定同一学生追加四个连续种子，五次有四次低于 0.01。[全部分数](../directions/control/results/snap-student-20261221/comparison.csv)同时保留总位宽和另加符号位的结果。不能为过线临时多算一位。
3. **配对样本能定位控制器的损失。** [磁光阱图 4b](../directions/control/MOT_PAIRED_COMPARISON.md)中，两条平均曲线不能直接给出提前转冷的代价。用同一随机数流逐回合还原原轨迹，确认最大差为零后，只替换第 24 步。突变条件下 [200 对奖励](../directions/control/results/mot-paired-20261221/paired.csv)都提高，平均增加 0.26751。这个做法适用于可还原状态和噪声的模拟器。改变动作会改变后续观测，要说明之后的动作是否重新决策。冻结动作只回答这项干预的效果。

## 五篇 AI 论文里，哪些差异会改变结论

[五篇的原文、数据和复跑方法](AI_REVIEW_20261221.md) · [逐项结果](assets/ai-review-20261221.json)

| 先问什么 | 从这次仿真学到的做法 | 何时会误判 |
|---|---|---|
| 模型达到任务要求了吗，和基线比又如何？ | [Anteneh 图 5](../directions/imaging-readout/results/ensemble-selection-20261221/estimates.csv)分开算低于标签噪声标准差和优于单网的点数。260122 的集成在 40 档都低于 0.52，只有 16 档胜过单网。用每档偏差平方与方差之和还原 MSE，能看出方差下降被偏差增加抵消。 | 只报多数点、方差或平均 RMSE 中的一项，容易把相对退步误解成完全失去抗噪能力。 |
| 谁选出了候选？ | [Zen 表 I](../directions/qec/ZEN_TABLE1_COMPARISON.md)分别数候选、来源智能体和最终入选策略。7 条合格电路来自 2 个智能体，按最终规则选出的为 0 个。 | 直接从训练日志拿最好电路，会改变作者的选择规则。 |
| 领先的是一个噪声点还是整个阈值？ | [Hu 的两尺寸交点](../directions/qec/GRAPHQEC_BB_THRESHOLDS_COMPARISON.md)在两种方法中同步去掉同一档并重拟合，14 次都未恢复原排序。比较倍率要写清样本范围，已在 [BB72](../directions/qec/GRAPHQEC_BB72_COMPARISON.md)区分首批 4.700 倍和合并后 4.580 倍。 | 重复计入先导样本会高估精度。逐档移除只能排查单点影响，不能代替独立训练或置信区间。 |
| 结构和样本数是否同时在变？ | [Yan 图 3a](../directions/qec/results/yan-mlp-large-d3-100k-20261217/records.json)同批分别数新增和纠正的错误，再到独立测试集看方向是否保持。 | 改码距也改变了任务难度。固定 10 万条的多个码距无法单独说明扩大训练集的收益。 |
| 预测期间模型收到什么？ | [Fujii 表 II](../directions/control/FUJII_MG_COMPARISON.md)全段计分，再比较首尾相同长度的窗口，记录首次越界。延迟 17 例 1 从未越界，末段 NMSE 仍由开头的 0.00636 升到 0.51914。 | 逐步注入真值会遮住反馈误差。对混沌系统还要看相图，轨迹错相不足以判定动力学错误。 |

本次发现 [Fujii 表 I](../directions/control/FUJII_NARMA_COMPARISON.md)的链接定位到第 14 页。逐页核对 v2 后改到实际表格所在的第 15 页。原始 25 格读数和计分保留。

## Anteneh 的模型选择与有限网格

- [新版图 3–5](../directions/imaging-readout/ENSEMBLE_SELECTION_COMPARISON.md)从 20 个候选开始，按训练中实际发生的早停、剪枝和末轮验证误差选模。旧固定配置重放能算清历史预算，不能代替自适应搜索。三次标签噪声重训均未重现原集成的平均优势，沿用旧回放的 40/40 抗噪结论会漏掉第三次集成的 3 个超差点。已分别列出[所有候选和成员](../directions/imaging-readout/results/ensemble-selection-20261221/search.json)。
- 训练初期的加速核梯度误差很小，末轮未必如此。失稳成员在 240 条抽查上的前向最大差为 16,188.56，已对这个成员改用原生前向做全测试。用[相同初始种子重放原生层](../directions/imaging-readout/results/ensemble-selection-20261221/native-training.json)也出现误差骤增。另一个集成的第十个成员[两次出现非数值](../directions/imaging-readout/results/ensemble-selection-20261221/failure.log)，保留缺项。已处理推理差异，训练失稳的根因仍未确定。
- [新版图 9](../directions/imaging-readout/results/ensemble-selection-20261221/posteriors.csv)用 Notebook 的每档前 100 条通过 40/40，另行随机抽样只通过 13/40。复现论文图形时固定轨迹编号有效。若直接在有限网格上把混合密度重新归一，可能掩盖网格外的成员。核对每个分量的 CDF 后发现失稳集成只保留 90% 的质量，重叠度由归一后的 0.971756 降为直接积分的 0.921889。已把[保留质量](../directions/imaging-readout/results/ensemble-selection-20261221/grid-mass.json)与原指标分列。图 10 的孤立同色像素会改变遮挡点的判定，保留原规则和邻域诊断，缺读不计通过。

## Peters 初版的策略缓存与计分

- [初版核心结论复核](../directions/control/PETERS_V1_COMPARISON.md#初版核心结论复核)时，一次独立复算把表 I 的留存评分当成平均留存率，又把 22 档失谐都算成冷却时间可比点。表 I 实际综合了归一化峰值和宽度。改读[图 4 原始概率](../directions/control/results/peters-v1-20261220/points.csv)，光子数扫描中仿真网络与微分器的平均留存率为 88.03% 和 88.93%，未舍入差为 −0.907 个百分点。作者差为 −1.311 个百分点。评估“相近”时要和原图的差距及最差点比较，不能要求网络逐档胜出。冷却时间按原图和本地双方均可见的点取交集，失谐只有 11 档，光子数有 19 档。[复算测试](../directions/control/tests/test_peters_v1_claims.py)同时保留实验训练网络在 +65 MHz 的反例。
- [18 组配对检查](../directions/control/results/peters-v1-20261220/paired.json)发现，复用确定性策略仍可能改变轨迹。原入口先构造环境，再加载 SAC 并重置 NumPy 随机种子。初次缓存漏掉重置，还会叠加推理包装。改为只缓存预测函数，在原位置恢复对应种子，另固定热初态和随机增量。修正后 18 组逐点相同，故意漏掉重置时 9 组网络扫描全部改变。微分器和摩擦轨迹没有这种变化。
- [图 3 的六次负值](../directions/control/results/peters-v1-20261220/sampling.json)说明高斯扰动可能越过物理下界。第一次开平方产生非有限值时，作者入口仍报告回合结束，适配器中断。修正后记录具体抽样，保留失败在分母，按原种子续跑。若论文另有截断或重抽规则，应遵循该规则。
- [图 4 与表 I](../directions/control/PETERS_V1_COMPARISON.md)用的是同一批数据。拟合筛选后还有 104 个时间、129 个能量，作图只显示 100 和 123 个。把绘图条件也应用到计分会让原表从 36/36 降到 29/36。把显示范围和计分范围分开后，作者脚本与独立程序对新仿真评分最大差 1.33×10⁻⁹。冷却时间的拟合误差没有考虑同一条轨迹内的相关性，保留逐块删组结果作诊断，未改原容差。
- 图 6 的旧入口曾固定写入修订仓库版本。两个版本的标定程序、输入数据和配置子段相同，整个配置文件不同。已按实际文件识别，未知组合不再标成指定快照。重跑后[读数](../directions/control/results/peters-v1-20261220/calibration.json)不变。

## 自主预测和网络推理的计分范围

[Fujii 表 II](../directions/control/FUJII_MG_COMPARISON.md)六组都用了 10000 步训练、2000 步评估。切换时保留量子态和最后读出，闭环函数不接收测试真值。V=10 时，逐步用真值纠正的 NMSE 中位数为 0.00003354，连续反馈为 0.312220。后者才对应表 II 的任务。四组的原始读出曾超出纯态输入范围，因此保留首次越界和未经截断的输出，只对注入值作处理。即使剔除这类解释，另两组仍然超差。原文没有给出虚拟节点数、耦合或越界规则，差异尚未解决。

[GraphQEC 图 S1](../directions/qec/GRAPHQEC_D7_ENDPOINT_COMPARISON.md)先用标记形状和颜色锁定面板，再按发布表的码距、解码器和噪声率对照计数。14 个网络标记均可从原图读取，本地只推理了两个点。相同输入按块分给多个进程时，分母只计互不重叠的编号，改变批量的复核也不增加独立样本。此前目录仍把 [BB72 网络](../directions/qec/GRAPHQEC_BB72_COMPARISON.md)笼统写成小样本，回查表 1 确认 p=0.005 已有 8 万次，现已按噪声点修正。

## 按偏差找案例

[12 月 17 日这批 19 篇的四类进度和代码版本](REPRODUCTION_20261217.md)

先固定论文版本、图表、方法、预算和容差。保留第一次失败的结果，再改动一个条件。下表列出这批仿真中最有区分力的检查，末栏说明能得出什么结论。

| 遇到的现象 | 先做什么 | 已知结果和判断范围 |
|---|---|---|
| 已有结果的论文从部分复现移到正在运行 | 按论文 ID 对比[累计清单](SIMULATION_PROGRESS.md)，再核对续跑前后达标图表与样本量 | GraphQEC 续算 BB144 时保留图 S1 的 28 项。[40 万次解码](../directions/qec/GRAPHQEC_BB144_COMPARISON.md)包含前期样本，不能再加一次。 |
| 运行成功，数字却不合常理 | 用两个预期不同的输入检查数据列、单位、分母和端点 | [MEK](../directions/qec/MEK_FIXED_POINTS_COMPARISON.md)的原电路和替代电路误取同一列，导致漏根。[Fujii](../directions/control/FUJII_ERROR_BARS_COMPARISON.md)的标准误初稿被重复缩小。两处已修正。 |
| 均值符合，误差棒不同 | [查每个种子的网络参数、选中轮次和独立测试](#模型与选模规则) | [Yan 图 3a](../directions/qec/results/yan-mlp-large-d3-100k-20261217/comparison.csv)的 Large MLP 均值高 0.143334 个百分点，在容差内。三次结果的范围仍与图示不同。小网络另存。 |
| 临界值只差最后一位 | 写出输入量的单位、映射顺序，再代入印数两侧 | [Fern 的广义 Shor 码](../directions/qec/FERN_GENERALIZED_COMPARISON.md)在截断解释下四轴都相容，沿用半个末位判据时两轴通过。只凭印数无法确认作者怎样舍入。 |
| 公式正确，峰位或折点仍偏离 | [分开看图上坐标、求解节点和画线规则](#仿真网格与原图读数) | [Birnbaum 补图 1](../directions/control/BIRNBAUM_GRID_COMPARISON.md)另算 75 个失谐，细网格只多通过一个透射点。[Shor–Smolin 图 3](../directions/qec/SHOR_SPLINE_COMPARISON.md)的样条能解释折点，不能改变原横坐标下的产率差。 |
| 根区间很窄，换样本却有变化 | [分开估计数值精度和独立批次误差](#抽样精度和比较次数) | [Fern 五比特码首轮](../directions/qec/FERN_FIVE_MC_COMPARISON.md)九格的三倍标准误都超限。[扩大预算后](../directions/qec/FERN_FIVE_CELLS_COMPARISON.md)九格抽样精度均达标，五格同时符合印数。 |
| 多个实现符合一张图 | 去掉相同预测，核对试验次数、接受分母和双侧尾概率 | [Zen 图 9b](../directions/qec/ZEN_DISTINGUISH_COMPARISON.md)印刷门序已经包含在候选中。比较 20 点或 280 处，曲线 2 的判断不同。将[384 个兼容组合](../directions/qec/ZEN_CURVE_CLASSES_COMPARISON.md)按全曲线去重，仍有 73 种，不能确定作者采用哪一种。 |
| 高层组合太多，或需要覆盖连续输入 | [先证明归并不改变所求量，再查总权重或边界](#如何缩小枚举规模和证明边界) | [Steane 表 IV](../directions/qec/FERN_STEANE_BITS_COMPARISON.md)按后验和置换对称归并后覆盖 28⁷ 个组合。[Fern 等 VI.A.1](../directions/qec/FERN_DISK_COMPARISON.md)用有理区间逐箱覆盖圆盘内的目标区域，边界另用失败点限制。 |
| 换一种约定就能命中印数 | [固定层级，先用对称性排查标签错误](#模型与选模规则) | [Fern 与 Whaley 表 I](../directions/qec/FERN_FRAMES_COMPARISON.md)在 648 个候选里有 16 种相容排列。多解只能缩小范围，保留原码序的判定。 |
| 一个参数能解释单独一列 | [让同一参数同时满足全部约束](#同时核对多个约束) | [Duan–Kimble](../directions/control/DUAN_EFFICIENCY_COMPARISON.md)的概率和平均次数分别舍入。[AtomFlow 图 7](../directions/rearrangement/ATOMFLOW_EDGES_COMPARISON.md)还要满足逐行原子数守恒。 |

各项结果按[论文复现进度分类](AGENT_GUIDE.md#论文复现进度分类)汇总。遇到新偏差时，在下方对应主题记录原始条件、第一次错误、发现依据、修正后的结果和仍待确认的假设，链接到原图对照和运行数据。

## 从原图和已有样本找出配置差异

**先看版本改动是否改变仿真。** [Colmenarez 两版电路](../directions/qec/COLMENAREZ_COMPARISON.md#两版电路是否相同)有 470 个文件不同，去掉量子位绘图坐标后 960 对指令相同。保留坐标再算，900 对检测器错误模型也相同。新版脚本换了默认输入态，按图显式选态时不受影响。原低计数偏差和桥接位噪声次数问题都应保留。

- [中性原子图 8a](../directions/qec/ED8A_CORRELATED_COMPARISON.md)在同样的 1,600 万个样本上比较普通与关联匹配。关联匹配降低了大码距的错误数，抑制比却偏高。直接用原文约 17% 代替各曲线的降幅会错过 3/5 的上升。现按矢量标记给出三条线全部 60 点，保留正文和原有窗口。未知量仍包括初始时序和解码图。
- [AtomMovr 图 5c](../directions/rearrangement/ATOMMOVR_TRANSPORT_COMPARISON.md)的目标按物种嵌套。扩大目标后瓶颈距离不会下降，这是集合关系。每个规模都能找到瓶颈距离相同却成败相反的试次，足以排除单一距离判定。[Tetris 图 3](../directions/rearrangement/TETRIS_LOADING_COMPARISON.md)要先去掉共用的 L=10 初态，再反解 27 组不足率的共同装载区间。用超过 51.6% 的装载率追平印刷期望会与已有计数冲突。
- [Kimble 表 II](../directions/control/QND_LOSS_COMPARISON.md)同时约束功率和最小振幅，才把三个候选损失缩到 0.01。只看图 14 的标称振幅无法区分 0.0096 与 0.01。[宽带传态](../directions/control/BROADBAND_THRESHOLD_COMPARISON.md)的连续阈值无共同解，步长 0.1 时才可解释十个印刷数，步长仍未获原文确认。
- [AlphaQubit 图 2a](../directions/qec/ALPHA_SIMPLEX_COMPARISON.md)同时约束堆叠后验的两条边界和中间宽度，即使允许前两态不等权，也排除图注 0.5%。[单原子成像图 11](../directions/imaging-readout/DETECTION_MIXTURE_COMPARISON.md)用同一排序下误报和漏报的联合凸包，避免给两类错误各挑一个阈值。任意与类别无关的阈值混合也只能解释 29/72 组。

## 公式吻合后怎样查原图差距

**取双对数图的刻度，避免用外框代替。** Kimble 等期刊图 4 的横轴两端有留白。初稿按框线定位报错，改读标注刻度后，十个中间刻度与内插相差不到 0.6 像素。用笔画和坐标误差包住读数，固定角虚线两侧仍有 59 和 25 个位置超差。逐频压缩输入的 10 处中心偏差则都可能受读数影响。 [原文对照](../directions/control/QND_JOURNAL_COMPARISON.md) · [逐项差值](../directions/control/results/qnd-journal-20261219/comparison.csv)

**离散外场收敛后，用连续极限判断继续加密是否有用。** Duan 与 Kimble 的光子门用 129 模逐步演化比对消元法，再以激发态损失积分检查范数。加密网格时保真度最多变 3.72×10⁻⁷。按归一截断高斯和逐支重叠，连续场下界已排除图 2b 四点、2c 五点和正文泄漏。初测把长脉冲空腔的负重叠用于 T=4，实际短脉冲为正。已改用 T=12 查符号，短脉冲按复振幅逐模比较。不能把振幅损失当成概率。 [原文对照](../directions/control/CPF_RESERVOIR_COMPARISON.md) · [逐项差值](../directions/control/results/cpf-reservoir-20261219/comparison.csv)

**Braunstein 与 Kimble 图 2b 的中心不能区别高度缩放和坐标换元。** 两种处理都给 −0.26921，接近原图 −0.270。只乘高度会把积分改成 1.22072，带面积因子的换元维持积分为 1，却有 804 个双向距离超差。把两者当作同一种修正会误判。按式 (8) 保留归一化，量子和经典保真度通过，中心和轮廓仍未通过。 [原文对照](../directions/control/BK_KERNEL_COMPARISON.md) · [逐项差值](../directions/control/results/bk-kernel-20261219/comparison.csv)

**把插图驱动作为独立输入。** Cirac 图 2 的插图符合耦合模值，但直接用模值驱动会遗漏负号对应的相位。补回理论符号后末态接近 1，三条布居仍未通过。用振幅斜率约束布居过零点的插值误差，连同横纵量化仍不足 0.000459，无法解释 0.01029 的偏差。该结论不排除未知相位或积分误差。 [原文对照](../directions/control/CIRAC_PULSES_COMPARISON.md) · [逐项差值](../directions/control/results/cirac-pulses-20261218/comparison.csv)

- [Kimble 图 4](../directions/control/QND_SOURCE_COMPARISON.md)中，原程序按每条曲线最多 101 点抽样，部分文字误称全部顶点。回查源包发现虚线有 117 个顶点，已修正四份报告的措辞，保留原取点统计。GWINC 与解析式对六条路径的最大相对差小于 5×10⁻¹³，固定角的两个频带边界仍偏向中心。把振幅平方变成 K 的二次式，四个顶点就能排除任意常系数组合。去掉图框外末点也不能过 3%。
- [猫码图 8](../directions/qec/CAT_REGISTRATION_COMPARISON.md)保留 74 个无法反推的点，只允许全图共享一个偏移。方端帽模型下 1,259 点均可进入线宽，但原连续公式仍有 245 点超差。[传态图 2](../directions/control/BK_SCALE_COMPARISON.md)先用两面板的投影点夹住共同标尺，再检查谷底能否到达原图，仍差至少 29.07 像素。手抄中心值曾写错末位，现用独立闭式测试。
- [Takeno 图 3](../directions/control/TAKENO_JOINT_COMPARISON.md)先从 588 个顶点约束频率换算，再利用两支线性噪声之和与混合相位无关的性质，排除 65 和 100 mW。检查导数时发现脚本把随损耗增加而上升的压缩方差标作下降，已改正字段名和测试。推导和求根方向正确，两个功率下界不变。
- [Fujii 图 14](../directions/control/FUJII_BACKGROUND_COMPARISON.md)逐个样本还原扣背景前的和，随扣除次数同步更新均值与方差。去除 PC 零延迟项后，任何共同扣除次数都至少剩 33 个方标超差。若只移动均值，误差棒和判据都会不一致。
- [光子相位门图 2b](../directions/control/CPF_CONDITIONAL_COMPARISON.md)先对每个输入按存活率归一，再对共同分布取平均。分子、分母各自平均后相除会改变存活率低的输入所占的权重。两种顺序分别算过，均未补齐五点。[量子态传输图 3](../directions/control/CIRAC_BRANCHES_COMPARISON.md)先核对三类损耗的总概率，再用两个点对同一输入分布的必要条件排除分支返回率的解释。

## 曲线吻合后还需核对什么

**先核对整组，再判断一个约数会不会改变整篇结论。** [密集编码](../directions/control/DENSE_CODING_COMPARISON.md)的压缩量、分贝和光子数来自同一个交点。把正文压缩量回代可解释光子数的末位，不能由此认定作者采用了该算法。12 月 19 日只对这一处派生约数接受差异，保留原始 5/6。对照[MEK 表 I](../directions/qec/results/mek-precision-20261215/comparison.csv)，将错误率截到一位有效数字能解释三行，却让 B、BB 失配。只看原先未通过的行会漏掉这个反例。[逐篇复核](TOLERANCE_REVIEW.md)同时列出计算误差、采样误差与仍缺的条件。

**把截断误差和显示精度分开。** 密集编码中重新优化有限光子数分布能给出可达熵，再用无限空间的熵上界夹住交点。初稿有一处注释颠倒了交点上下界，并把旧根值直接写进输出。复查差函数单调性和替换求解区间后，两处均已修正。直接舍入与二次舍入差一位，原协议仍比较未舍入区间。 [原文对照](../directions/control/DENSE_FOCK_COMPARISON.md) · [逐项差值](../directions/control/results/dense-fock-20261219/comparison.csv)

**Shor 与 Smolin 图 3 的对数轴上不能直接外推零产率。** 先从源图辨认正率节点，在物理产率轴上外推，四条实线均落在表 II 的精度内。若将图外起点强行截零，只有两条符合。k=6 归零所需步长至少 1.011×10⁻⁵，k=7 已画出小于 5.66×10⁻⁶ 的正率，排除了图表统一量化这项解释。 [原文对照](../directions/qec/SHOR_NODES_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-nodes-20261219/comparison.csv)

**先分清总线宽与单个端口的线宽。** 从腔极点推导式 (62) 后，总功率全宽包含内损耗。用 β 反向换算可使归一化频率显示成 0.56，但方差和保真度都超差。这一推测已排除。用 Airy 半高条件反推衰减率也只改变约 0.000013。结合全部观测量求交集，才能判断某一种解释是否够用。 [原文对照](../directions/control/BROADBAND_SCALING_COMPARISON.md) · [逐项差值](../directions/control/results/broadband-scaling-20261218/comparison.csv)

**用引用文献的中间量判断频率单位。** Aoki 式 (4) 报告 0.028，用它自己的腔参数算出 0.027858。直接把 Hz 当角频率只得 0.004434。回到 Takeno 后，角频率下的原式和高斯平均在图 3 均通过 588 点，但 3.9° 理想极限都超差。初算表的线性方差与分贝值不一致，回代两种等价表达后已修正，并把对应关系加入测试。 [原文对照](../directions/control/TAKENO_DYNAMICS_COMPARISON.md) · [逐项差值](../directions/control/results/takeno-dynamics-20261218/comparison.csv)

- [Kimble 干涉仪图 4](../directions/control/QND_LAYER_COMPARISON.md)的固定角曲线与坐标轴分组不同。允许单独缩放后，各子集反推的 R 都接近 1。取此值并用五点定纵坐标，其余 112 点吻合。但把两轴变换用于另外五条线，197 个原先吻合的点只剩 3 个。不能把虚线的拟合当成全图坐标修正。
- [RLIonS 图 6](../directions/compilation/RLIONS_SOURCE_COMPARISON.md)先在源包搜索作者脚本输出的文件名，再读取原始 PDF 绘图指令。此前把 SVG 中缺少顶点当成原文件缺点，这一判断已修正。作图入口传入 1,000 次重抽，不能套用底层函数默认的 10,000 次。
- [QRM 图 4](../directions/rearrangement/QRM_INVERSE_COMPARISON.md)先用守恒给出两帧至少错两格，再按中间阵列合并相同状态并回放求得的命令。达到该下限仍有很多解。使能不同时也可能产生相同移动，不能据命令数推断不同路径数。
- [连续变量传态图 2](../directions/control/BK_VIEW_COMPARISON.md)单看谷底会推断输出面板放大了 23%。重新读取两边各六条刻度，标尺比只有 0.999575。按离散列判定时还应将物理点限制到实际比较的整数列。修正后标尺比上限从 1.291535 变为 1.291501，不能解释图形的结论不变。
- [双腔传输图 3](../directions/control/CIRAC_FLUX_COMPARISON.md)有两组改法与 150 点都吻合。原来的附加计算没有复核这两组的概率流。由每个生成元重建相应损耗后能守恒，但两组都需要秩二自发损耗，无法用原有单通道换相解释。
- [多原子 GHZ 制备](../directions/control/DUAN_CLICKS_COMPARISON.md)先保留集体激发的未归一权重，再对全部偏振记录一起归一。单条记录和汇总成功概率相差最多 32 倍。若逐次硬乘二分之一，就丢失了集体增强的权重。这里以给定脉冲各发一个光子为条件。
- [W 态图 12](../directions/control/W_HULL_COMPARISON.md)保留已有支撑线，在切换点附近增加两条。实际下界改善来自这两条新增标量支撑，方向矩阵界加上覆盖余量后没有进一步改进。四处未决的分类没有改变。

## 分清配对数据、图上读数和可达范围

**同概率的物理翻转和逻辑翻转可能给出相反的偏差。** Colmenarez 图 5a 的额外桥接位 X 发生在纠错前，不能把它直接换成解码输出的一次反转。码距 11 的两个读数分别要求逻辑翻转倍率不超过 0.000720 和至少 2.10727。图上缺读的 8 个点仍能比较两个仿真值，保留了全部 75 点的差值。 [原文对照](../directions/qec/COLMENAREZ_BRIDGE_RATE_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-bridge-rate-20261218/comparison.csv)

**改变比较方向后要重新计算分母。** Colmenarez 前作比较相邻码距，五种码距只有四对。初稿沿物理错误率比较却仍取四种码距，漏了码距 11。恢复全部五种后每版 420 段中有 332 段可比，最大偏差恰在漏掉的码距。已测试覆盖全部 30 条系列和重复 ME 标记。 [原文对照](../directions/qec/COLMENAREZ_P_SLOPES_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-p-slopes-20261218/comparison.csv)

**反向的单点可能只改变交点所在区间。** Colmenarez 非旋转 UE 的第 13 号点符号相反，但差值均小于两码距容差和，相邻两侧仍有稳定的相反符号。仅用两码距都有正值的相邻网格段插值，并用合成例子修正了共享端点被计两次的问题。 [原文对照](../directions/qec/COLMENAREZ_CROSSINGS_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-crossings-20261218/comparison.csv)

**比较多种编码时，先从完整输入网格确定分母。** Colmenarez 的草稿只数至少有一种编码读数的组，漏掉了三者皆缺的 22 组。按 150 组原网格复查后，完整 109 组，缺一种 16 组、缺两种 3 组，另 22 组全缺，合计读数 362 个。保留三者完整组中的 UEA 超差点。 [原文对照](../directions/qec/COLMENAREZ_BEST_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-best-20261218/comparison.csv)

**Colmenarez 的布局差要按完整网格找缺项。** 只查旋转侧读数会漏掉 41 组两侧都无图值的条件。改用 225 组网格后，另有 6 组缺非旋转。旧容差已含读图余量，以归档原容差相加核对，3 个反向点均未超限，额外余量只作敏感性分析。 [原文对照](../directions/qec/COLMENAREZ_LAYOUT_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-layout-20261218/comparison.csv)

**判定两种解码器是否等价时，逐次配对并交叉替换边权与顺序。** S4 两图端点和逻辑标记相同，161 条边中有 22 条权重改变。换顺序没有翻转预测，码距 11 索引 5 改权重后净少 7 个错误，实际有 13 次改对、6 次改错。总数之差会漏掉这两类相反的变化。 [原文对照](../directions/qec/COLMENAREZ_DEM_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-dem-20261218/comparison.csv)

**同一基线重复出现在几个面板时，先核对读数再去重。** 初稿按条件写入字典会覆盖旧值。补图 S4 的 487 个标记有 125 个重复，逐项核对后保留 362 个条件。若按偏差追加过采样，另用固定预算算码距比，避免混合分母。 [原文对照](../directions/qec/COLMENAREZ_DISTANCE_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-distance-20261218/comparison.csv)

- [Peters 图 4](../directions/control/PETERS_ENERGY_COMPARISON.md)补跑 30,000 回合时，先核对原来已有的 180 个数组。按每回合从起点到终点作梯形积分，再用 100 个曲线均值独立核对。两个算法对同一批输入的 678 项吻合，仅说明统计实现一致。重训高温仿射曲线仍有三个时点超出原容限。
- [Sivak 图 5c](../directions/qec/SIVAK_NONLINEAR_COMPARISON.md)让两种估计和两组场共用同一批随机计数，避免把共用的参照误差重复计算。10,000 次重拟合中场间差值仍跨零。测量重抽不能覆盖训练种子和物理模型的不确定性。
- [鲁棒门图 5、6](../directions/control/ROBUST_COMPATIBILITY_COMPARISON.md)分别保留正负号和分离的笔画区间。每个可读点都存在满足两图的向量，但直接传播原图输入仍只有 59/179 点通过。[中性原子门图 3D](../directions/control/NEUTRAL_EXCHANGEABLE_COMPARISON.md)用共同相位分布的边际同时比较四点，不能把六节点上的排除结论外推到连续相位。
- [猫码注 36](../directions/qec/CAT_FLAGS_LOSS_COMPARISON.md)先对同组概率求和再算条件熵，不能直接平均熵。[光子门图 2](../directions/control/CPF_DELAY_COMPARISON.md)只在损失允许的共同衰减区间比较，加入旁路延迟仍然超差。[Fujii 图 14](../directions/control/FUJII_JOINT_COMPARISON.md)即使同时允许两处配置变化，仍有 22 个点无法覆盖。
- [GHZ 中途重试](../directions/control/GHZ_RETRY_COMPARISON.md)只给控制器历史读数，按全部轨迹报告。均值从旧反馈的 56.11% 降至 54.26%，没有保留表现好的子集。[单原子激光](../directions/control/BOOZER_DARK_COMPARISON.md)的源文件也重复了式（15）的坐标标签，式（16）连接两组基态。按正文同 F 跃迁另算，并用自旋二阶矩核对角度依赖。原文作图时的实现仍未知。

## 同一组参数能否解释整张图表

**Zhang 图 19 的两组输入需要分别追溯。** 先前把监测损耗同时从实测点和理论线撤去，导致至少一列不符。按 §IV D 将实测方差相对真空的增量反推至 EPR 面，直接代入图 10 理论谱，在同一个 Victor 面通过 14/14。已修正这一步的比较。只用图 8 增益前推，60 mW 仍高 0.03476，不能从这 14 点反证泵浦模型正确。 [原文对照](../directions/control/ZHANG_TRANSFER_COMPARISON.md) · [逐项差值](../directions/control/results/zhang-transfer-20261219/comparison.csv)

**同一输入的矛盾可以计数。** MEK 表 I 的成本和错误率随共同输入非减。找出四组互不重用单元的冲突，再由原输入 0.01 达到四格超差，得到确切最小值。若只检验逐对相容性就无法给出这个数。归档数值丢失了 9.0 和 3.0 的尾零，已按原表恢复 ±0.05，测试防止回退到 ±0.5。 [原文对照](../directions/qec/MEK_TABLE_CHAIN_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-table-chain-20261218/comparison.csv)

- [Zen 图 21](../directions/qec/ZEN_SURFACE_LAYOUTS_COMPARISON.md)按附录 M 的小标题和各量子线门序确认全连接电路，40 点全部吻合。图 8e 的网格在图 21b 有 4 点超差，移动一个像素就可能改变判断。保留中心读数和遮挡位置，另列图 9 选出的两条电路各自的 28 个可辨点。按出错门数累计整数路径后可判定，图 8e 的网格与全连接的条件错误率只在 p 约为 0.28494 处相交。
- [AtomMovr 图 3](../directions/rearrangement/ATOMMOVR_AXIS_COMPARISON.md)的下界代码将储备边长用作目标边长。在横轴 441 处，实际比较了 900 和 441 个目标。12 个读数只有前一套全部落在同时区间内。初版检查缺少逐次数据时仍可用汇总量继续，无法检验配对，已改成检查归档和逐次记录，损坏时停止。
- [RLIonS 图 4、5](../directions/compilation/RLIONS_RANKS_COMPARISON.md)固定已有的 100 道题。用无限重抽分位点代替有限重抽端点会漏掉波动。六比特 X 型下界的前者超差，按作者流程重抽 1,000 次仍有 13.50% 的概率吻合。五项都因先前超差才入选，不将各项概率相乘。
- [Bluvstein 扩展数据图 8a](../directions/qec/ED8A_SHAPE_COMPARISON.md)按三个解码器的累计失败概率混合，固定一组权重比较全部 60 个抑制比。计数中心至少有一项差 17.04 个误差棒半长。图形半长不能当标准误，保守的同时区间仍无法排除共同解。
- [Yan 表 2、5、9](../directions/qec/YAN_CNN_COMPARISON.md)先按公开模型计算每层权重，再让同一组保留数同时满足乘加次数、容量和周期。四行均有办法对齐乘加次数和周期，加入容量只剩码距 3 有解。改层宽并用名义剪枝率估算容量可以对齐显示值，但混合了单位，还把受保护的输出层也按比例削减了。
- [Winklmann 图 11](../directions/imaging-readout/DETECTION_COUNTS_COMPARISON.md)先由原文的帧数和每帧位点数确定分母总和，再按对数轴半线宽求可行整数。按原有仿真的空位和占据数，35 和 40 ms 的 11 个点即使更换阈值也不可达。若八档共用空位数，共同区间为 79,169 至 81,169。取得作图帧后应先核实分母，再重算误报与漏报。

## 结果看起来相同，哪里还可能有差异

- [MEK 图 8](../directions/qec/MEK_IDENTITIES_COMPARISON.md)按 PDF 和 TeX 都读到第三电路的 CZ 接在共同目标位。两条测量分支的最大矩阵元差各为 0.707107。改接到两个控制位之间后恢复等式，原图的失败结果仍保留。可先对照复振幅，再找一个让差异出现在条件输出态上的编码输入。
- [Deutsch 式（11）](../directions/qec/DEJMPS_CHSH_COMPARISON.md)对最大纠缠纯态取最大值。局域旋转后固定 Bell 基下的四个布居都为 0.25，完全纠缠分数仍为 0.75。先按谱给出的局域变换校正，再走原门序，十轮结果与旧档相同。保留两条测量分支有助于查出被求和隐藏的差异。
- [Boozer 双偏振模型](../directions/control/BOOZER_MODES_COMPARISON.md)初版把迹约束放在无瞬时跳跃的基态真空上，求解器显示收敛，迹却只有 0.5，代回原方程残差约 1.14。改用有跃迁率的激发态真空后，最大残差降到 5.58×10⁻¹³。零泵浦测试也修正为检查真空子空间的均匀混合态，单个磁子能级仍有磁进动。两档跳跃均值与稳态相差不到 1.12 个标准误，图 12 的非零点仍全部超差。零延迟关联对整体强度缩放不敏感，单一增益不能解释两类差距。
- [QRM 的同批初态](../directions/rearrangement/QRM_SUPPLY_COMPARISON.md)显示，100 块板均有完整的单向匹配，固定调度四轮后仍缺 1,167 个位置。重新抽一万块都能配对，也不能说明原先失败的那批一定可配对。用原初态重算后才能排除这项必要条件不足，四轮可达性仍待解决。

## 按原表核对原子读出、投影谱和误差分布

- [Winklmann 图 5–11](../directions/imaging-readout/DETECTION_HALF_COMPARISON.md)原先只看到“各算法表现最好的版本”，把多种 RL 轮数都与同一条线比较。读到源表的列名后，已将两轮作为图 11 的正式对照，三、四轮与各自的源表列另比。按线宽，50% 装载能容纳 80 个整数错分读数。按表格末位精度，35 和 40 ms 均不能固定为 80,000 个占据位。给定原表方差可独立求出图 5 的 48 个误差率，实际相机模型仍有差距。
- [Kimble 图 5–9](../directions/control/QND_ELLIPSES_COMPARISON.md)在对称协方差的两个特征值相差很大时，改用行列式除以大特征值求小特征值。与 70 位精度结果及单位圆投影对照，五组读出谱均达到约定精度。图 7 和图 8 说明读出谱相同仍可能有不同主轴。固定读出角不能代替逐频旋转。
- [两层猫码](../directions/qec/CAT_CONCATENATED_COMPARISON.md)逐门传播物理 Pauli 错误后，独立位点的概率可用整数 Walsh 变换合并。小码振幅穷举和 15 位整数卷积支持这一计算。内 3 外 5 仍与原注不符，单纯改变分组或提高概率精度未消除差异。
- [中性原子门图 3D](../directions/control/NEUTRAL_SAMPLING_COMPARISON.md)先枚举离散相位下的最小、最大损失。若原图落在范围外，无须反复增加抽样次数。单元测试初用奇偶事件，嵌套和独立两种抽样恰有相同的联合概率，无法辨别实现。改用全零前缀，分别得到 1/32 和 2⁻¹⁴。六节点假设仍须与作者实际相位分布区分。

## 相机理论界的固定背景和时间换算

在[图 4、5 的四种组合](../directions/imaging-readout/DETECTION_BACKGROUND_COMPARISON.md)中，以前直接把公开成像器的暗电流速率代进理论背景，5 ms、无邻位且中心为空时，方差只有 6.81，原表 24.91。将 0.016 作为每帧固定量后得到 24.9123，图 5 的 48 个错误率也全部通过。按标称时间仍只有 11/72 个方差与表值相差不超过 0.005。看过随曝光增长的偏差后，改以原表横轴除以理论收集速率，72/72 个方差均达到这个精度。原相机程序确实按速率计算暗电流，不能把理论上的相容解移植进成像器后宣称复现原图。原结果保留，图像生成规则未改。

## 哪些变化能解释原图，哪些只改变总数

[原子检测图 10、11](../directions/imaging-readout/DETECTION_APERTURE_COMPARISON.md)的窗口配置藏在计算耗时段落中。41×41 加速版曾被用作默认值。用图像摘要锁定同一批输入后，81×81 少错 1,026 次。误报、漏报仍须分开检查，不能按总错数宣称曲线吻合。

[有限输入的纠缠纯化](../directions/qec/DEJMPS_FINITE_COMPARISON.md)先用每轮最多丢一个未配对输入计算期望范围，四组分母下界为零。改用生成函数的奇偶分解后可以数值求解。用半径 0.8 的圆反演概率时，高次系数被舍入误差污染，残差达 0.000158。对次数已知的有限多项式，改用点数多于次数的单位根反演，最大残差低于 10⁻¹⁰。

[宽带传态图 5、6](../directions/control/BROADBAND_MODES_COMPARISON.md)的十个宽度能由整数模式的两端跨度得到。单侧连续截止频率截到一位小数再翻倍也给出相同结果。回到源图检查顶点间距，才能判断绘图是否直接用了这套网格。原图的最小间距小于该网格间隔。

[矩形阵列重排](../directions/rearrangement/PPM_SHORTAGE_COMPARISON.md)的步数若按每个缺原子多搬一次估计，边长 32 时均值只差 0.346 步。再查边长 28 的误差棒，独立额外步数模型按均值反推的方差至少 16.745，图中约 8.646。原始分布未知，保留抽样误差的敏感性分析。

[AtomFlow 图 8](../directions/rearrangement/ATOMFLOW_QUEUE_COMPARISON.md)按平均间隔推断快速模型只需提速 5.68 倍。逐条检查后发现第 7 条仍造成等待。固定首条到达时间，生成间隔同比压缩，实际要提速到 6.46 倍。笔记本两个版本的输出相同，同版两组各五次的动作数量又不同，不能拼成表 I 的十次。

[Sivak 图 5c](../directions/qec/SIVAK_CUTOFF_COMPARISON.md)以前为不同控制量分别举出可行的筛点例子。把全部不同的横坐标排序，逐个检验同一上限后发现，原定精度下有 76 种共同选法。每门 10 个控制量时，码距从 13 到 15 的速度变化可正可负。每门 30 个时均下降，不能由此推断新训练一定下降。

## 保持物理条件，检查汇总数字掩盖的差异

**用相同的边缘错误率检验级联码。** Fern 等给出的等轴比较允许同一位上的位翻转与相位翻转相关。固定 x=z=0.86，取 y=0.72 或 1，15 位码首轮恒等概率从 0.86 升到 0.89081 或从 0.93 降到 0.89039，两者最终都趋于 1。旧算法把总错误率当作能单独递推的量，漏掉了相关性。现在保留三个轴，逐块枚举与首轮递推在 232 组初值上相差不超过 5.06×10⁻¹⁵。 [原文对照](../directions/qec/FERN_EQUAL_AXES_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-equal-axes-20261219/comparison.csv)

**用同一观测逐步比对训练策略和导出策略。** Peters 修订图 4 的高温仿射组有 481,274 个动作，导出前后逐字节相同。图上 0 ms 是七步强制满阱深结束时，起点差来自最终幸存者集合。图 4a 柱按策略等权，不能直接用图 4c 按人数池化的同一时刻替代。初稿依赖本地图文件，核对公开副本时发现缺失，现已补充作者固定版本的矢量坐标、阴影和重新取数入口。未发现能修正三个超差点的选模或导出错误。 [原文对照](../directions/control/PETERS_SELECTION_COMPARISON.md) · [逐项差值](../directions/control/results/peters-selection-20261219/comparison.csv)

**用原文引用的操作重建分母。** 同跑十轮，固定双边旋转与 Deutsch 恰好相差一次 Bell 标签置换，留存比始终是 1。按勘误随机旋转后，初值 0.55 处的比值变为 3.103513。把四项等权误作完整随机化会抹掉三重态间的差异。已按原操作保留四分量，另用有理数枚举验证了变长分组的单源边缘，不能用保留数量代替输出质量。 [原文对照](../directions/qec/DEJMPS_BASELINES_COMPARISON.md) · [逐项差值](../directions/qec/results/dejmps-baselines-20261218/comparison.csv)

**Fern、Kempe 等的单分支不能再次乘总恢复权重。** [第 VII 节](https://arxiv.org/pdf/quant-ph/0409084v2#page=11)按每个恢复 R 展开。[总信道代码](../directions/qec/scripts/fern_css_rotation.py)的权重 d(P) 已是 64 个反对易符号的平均。单支路只应使用本支路的符号和 1/64，重复乘 d(P) 会使总和含 d(P)²。零阻尼时，非恒等稳定子至少有一个掩码重为 4，平均权重为零。于是错误草稿把各分支概率都算成 1/64，正确结果应为零综合征概率 1、其余全零。总和两者都是 1。已确认推导错误，失败草稿没有接入。下一次须逐分支核对独立 Kraus 投影和物理输入，沿用[已通过的 X 旋转](../directions/qec/FERN_CSS_BRANCHES_COMPARISON.md)只能作为对照，振幅阻尼仍未完成。

[GraphQEC 表 1](../directions/qec/GRAPHQEC_VERSIONS_COMPARISON.md)先前把选择 Z 检查视为单纯减少解码器输入。查每层门的实际编号后发现它还会漏掉三个物理位的空闲噪声。补齐三轮共 33 次噪声，逐层对照完整电路后，BP-OSD 与首发数据相容的点从 7/14 增到 14/14。旧结果仍解释后来公开的 12 个点。保留两版代码路径和各自对照。

[Duan–Kimble 图 2](../directions/control/DUAN_SPLIT_COMPARISON.md)的等分光路有不同的偏振碰撞概率。逐光子递推全部点击数后，从条件分布反推先验。五原子和十原子的权重之和都大于 1。总成功率吻合仍不足以推出选中样本的偏振比例。

[Tetris 图 3](../directions/rearrangement/TETRIS_RESERVOIR_COMPARISON.md)保持每格一半的装载概率，改变格子间的相关性就能接近正文的不足率。给每个尺寸增加 22 格也可以。两种假设与此前同一批 28 点的计数均不相容，不能根据单个均值确定装载程序。

[Lahiri 表 I](../directions/qec/LAHIRI_COMMUTANT_COMPARISON.md)的标签映射有 4,096 个线性解，但没有可逆解。用同一个平移多项式作用于两个标签，只有原文标签变为零。这一步可在枚举前排除保持这组平移作用的可逆换基。

## 浮点输入变了，预测也变了吗

**先在印数区间上约束派生量。** Fern 等的轴根和导数都只印了六位小数。在轴根窗口右端计算真正的导数，最小值仍超出导数窗口。只在精确不动点成立的化简式，代入印数会给出不同结果。本次把两端间距纳入测试，并分开保存印数与精确根的迭代结果。 [原文对照](../directions/qec/FERN_PRECISION_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-precision-20261218/comparison.csv)

[GraphQEC 图 S1](../directions/qec/GRAPHQEC_D5_COMPARISON.md#复查唯一超差点的输入精度)的超差点恰好在作者说明提到的浮点等分网格上。配置文件只写起止值和点数，需找到生成网格的函数，逐项比较真实传入值与表中小数。两种输入生成了不同的探测器错误模型文本。相同随机流下 80 万对样本的输入、真值与预测全都相同，因而保留原来的超差点。用这个方法时需固定模拟器版本和平台，配对样本不能重复计入独立预算。

## 用第二个码距和另一种算法检验解释

[GraphQEC 表 1 与图 S1](../directions/qec/GRAPHQEC_D5_COMPARISON.md)把码距 3 发现的空闲噪声问题带到码距 5。补回 135 次单比特退极化后，电路比较起初仍失败。按层查靶点发现只是集合顺序不同。仅对同层独立、同概率的同类噪声排序，三项预测都通过。另从作者默认分支的复跑说明找到旧版阈值拟合范围，首发数据可重算两个颜色码印数。新采样的匹配曲线仍有一个点和阈值超差，BB 两项从首发数据也未能还原。

[宽带传态图 5、6](../directions/control/BROADBAND_WINDOW_COMPARISON.md)先投影噪声再换算保真度。将白噪声部分解析积分，仅对剩余频谱做数值积分。最初截到 80，零频误差约 2.64×10⁻⁸，超出预定 2×10⁻⁸。扩到 160 后最大误差为 3.321×10⁻⁹，有限矩形窗仍无法解释十项带宽。[受控相位门图 2](../directions/control/CPF_LINEWIDTH_COMPARISON.md)将时间和所有速率一起换单位，峰间隔和保真度恢复原值。只改腔线宽会改变物理比值，三个候选都无法同时符合损失和形状约束。

[干涉仪图 4](../directions/control/QND_ROTATION_COMPARISON.md)与[光子阻塞图 6](../directions/control/BIRNBAUM_TIMING_COMPARISON.md)都要从读图容差反求输入。保留每个点所有不连续的可行区间，再问是否存在一组共同参数。逐点允许某个角度仍无法用一个无损滤波腔解释虚线，公共时间平移和缩放也未能使阻塞曲线全部达标。

[鲁棒量子门图 5、6](../directions/control/ROBUST_DOPRI_COMPARISON.md)把反读波形固定，用自适应积分复核中点法。两个 Python 版本的自适应步数略有差异，归档表格统一从 3.11.15 的输出生成。收紧容差后图 6 仍只有 59/179，不能把系数全部吻合推及带符号的保真度。

## 先检查输入、计分和可选约定

- [Lahiri 表 I 的环面平移与逻辑标签](../directions/qec/LAHIRI_NORMALIZER_COMPARISON.md)可逆换基必须保留所有群元素作用后张成空间的维数。直接比较两个轨道的秩就能排除全部 384 个生成元选择。只看一个生成元的特征不能排除重命名。
- [Zhang 图 19 的两轴增益](../directions/control/ZHANG_AXES_COMPARISON.md)先按图例区分实测、理论与两条正交轴。固定噪声后，零泵浦点限制增益的搜索范围，保真度区间可转成两个正二次式的乘积区间。排除共同增益只适用于同一对噪声和真空输入。
- [RLIonS 表 II 的五项联合重放](../directions/compilation/RLIONS_JOINT_COMPARISON.md)逐题保留四档份额与总步数的关联。四档合为一，删去一档后再计算协方差。按显示精度枚举总步数的整数范围。单项尾概率 0.3547% 不能代表整行，本次联合尾概率为 7.67%。作者后来修正了搜索提前退出的条件，归档计时没有变化。必须区分重新编译和重排旧记录。
- [Zen 图 21 的有限区间拟合](../directions/qec/ZEN_FITS_COMPARISON.md)归档表缺少五比特接受率的图例。由源包的图名定位到独立 PDF，按摘要确认版本，再读出 11.1 和 16.1。低噪声极限会和有限区间拟合混淆。两种拟合各试 171 个区间后仍然无解，不能按最接近的区间补写原参数。
- [MEK 图 8b 的实际筛选与图 4 的接受率](../directions/qec/MEK_POSTSELECTION_COMPARISON.md)先计算每个分支的未归一化概率，再比较接受后的状态。第三幅电路理想输出的条件保真度为 1，但接受率只有 1/4。初版把小端数组的索引当作物理线号，导致单错没有被拒绝。按原线号修正后，图 4 的全部错误模式重算符合正文。
- [BDSW 图 18 的逻辑列与相干恢复](../directions/qec/BDSW_LOGICAL_COMPARISON.md)两列码字张成相同空间仍可能交换逻辑标签。逐个检查错误与测量分支，保留复相位，再对相干交叉项检查同一个固定纠正。本例补一次 X 可以恢复量子态，印刷的列序差异仍为 0.25。

## 参数组合与不同状态的数量

- [Deutsch 图 2 与十轮提纯效率的全域界](../directions/qec/DEJMPS_BELL_COMPARISON.md)把前两轮接受率相乘再求界，比单轮界连乘少一半。复核时发现，对数导数多项式的系数写错，重新展开后仍严格为负。另有 595 组分配在 A=1 时只对应一个纯态。修正分类后 60,095 次网格计算对应 59,501 个不同初态，倍率极值及原图判定不变。
- [CNN 原子分配表 1 的四项准确率](../directions/rearrangement/CNN_CONSISTENCY_COMPARISON.md)用 DOI 定位可读的全文，再核对直方图横轴和相邻整表。旧报告只比较原子位置，漏了两档比例。加入 ≥98% 和 ≥99% 后，10×10 与 13×13 都排除了这个分母。全网格计分有解，但还不足以复现原文训练。

## 颜色码的两种经典基线

[BP-OSD 与匹配解码](../directions/qec/GRAPHQEC_BP_COMPARISON.md)复用完整的物理电路，分别验证 Z 读出和 ZX 读出。两列经典基线共通过 10/10 项。新增的三个 BP-OSD 错误率依次为 0.019011、0.017303、0.016022。最初用两样本检验的 N−1 分母复算作者表内标准误，15 项的比例随样本量呈完全相同的规律。对比平方根比值后，确认作者表内使用 N。现在分别重算两种标准误，仍按原先的三倍合并标准误判断。

## 从原图和公开实现确定共同的比较条件

**AtomMovr 图 4 要先取比再平滑，图 5e 要区分切片和有效均时。** 按作者程序用 σ=1 平滑成功率比，20 档各有一个交点。直接在图 4d 的散点之间插值却各有三个，不能任选其一。图 5e 把横轴范围当成实际画出的点会多算两处零成功的条件，剔除这两处后，成功次数门槛与程序的差异为作者 6 处、本地 7 处。 [原文对照](../directions/rearrangement/ATOMMOVR_PAPER_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atommovr-paper-20261219/comparison.csv)

- [Sivak 图 5c 的筛选阈值与规模效应](../directions/qec/SIVAK_TRANSFER_COMPARISON.md)先检查上次实际读取的文件，发现只对原图做了筛选。把未舍入区间应用到三次训练的倒数横轴后，部分阈值只剩 3 到 4 个同轮中心，不能拿来拟合。中段可用区间内，式 (8) 的降幅差仍有 1.509 至 4.412 个百分点。
- [AtomMovr 图 3 与表 1 的三种算法排序](../directions/rearrangement/ATOMMOVR_ORDER_COMPARISON.md)从生成脚本追到同一初态池。跨算法、跨规模用同一个试次编号重抽，每一批都用新均时重算权重。2,000 批的指数排序相同。另查逐个去掉规模后的结果，指数本身受最小规模影响。
- [Winklmann 图 6、7、10 的成像方差](../directions/imaging-readout/DETECTION_EXCESS_COMPARISON.md)看原文时在耗时讨论里找到窗口长度，再顺着模拟器依赖找到集成配置。先对照空位，再用占据减空位消去常数项。即使在 81×81 窗口下允许占据多出曝光的一次项和二次项，差分仍需两条曲线容差之和的 1.405 倍。

## 哪些未公开条件已经可以排除

- [Deutsch 图 2 与近边界的提纯倍率](../directions/qec/DEJMPS_POOLS_COMPARISON.md)从十轮后留下的一对反推各轮必须同时成功的配对数，再用每轮接受概率比逐层给出上界。原先五个保真度的数值检验不足以排除中间解。改用单调的未归一化权重和向外取整，80 个子区间完整覆盖 [0.50,0.55]，对全部整数池给出 793.425 的上界。原文未说明双方的停止规则。
- [Duan、Wang 与 Kimble 图 3D 的相位与损失](../directions/control/NEUTRAL_CONTINUUM_COMPARISON.md)先分出双原子中只激发一个原子的两个分支，发现仅这部分损失就足以超过图值。双精度网格加固定余量不足以证明严格下界。再用输入归一化和能量耗散，按活跃原子数给出不依赖初相位的解析下界。正文衰减下，静态与时变共 8 点均超差，可停止搜索相位分布。

## 用公开记录恢复图注规定的计算

- [Zhou 等图 3 的单光子贝叶斯读出](../directions/imaging-readout/ZHOU_EM_COMPARISON.md)用论文题名中的独特词组在 DataCite 搜索，找到 Harvard Dataverse 的五张图 3 源表。先用逐轮参数复算后验，再从初值独立迭代，定位第一轮方差小于均值的问题。起初按表格八点和正文七点平均都偏离了报道值。重读图 3b 的图注后按 t ≤ 40 µs 取六点，三项均相符。图 3a 的 21 µs 布居与图 3c–e 仍差 0.004299。
- [Peters 修订图 4d 的控制器运算量](../directions/control/PETERS_OPERATIONS_COMPARISON.md)先从作图脚本找到运算估算表，再与控制器实际调用逐项对照。初算把两个噪声矩阵当常量，检查 predict 后发现它们要逐步更新。补入后与图值的差距由 88 次缩至 70 次。粒子积分也须区分漂移与扩散调用。

## 大码距网络的完整采样

[表 1 的全部颜色码](../directions/qec/GRAPHQEC_NETWORKS_COMPARISON.md)沿用发布权重。网络列通过 5/5 个码距，三种解码器共通过 15/15 项。网络错误率在 5 个码距上低于两个基线。默认分支与首发标签相隔多个提交。改用同一压缩包内的参数，并检查图关联矩阵、模型全部键及不同批量的预测。独立复算时最初直接沿用首发表分母 N，标准化差值的末位与程序不一致。查到两批比较用的是 N−1，按该约定重算后全部相同。保留 N 的结果作对照，两种分母均通过 15 项。累计样本量只计实际新增的 44 万次，复用的 96 万次仅用于同表对照。仍未完成原预算重训。

## 原始记录里哪些信息会影响结果

- [Zhou 等图 4 的三组 Ramsey 干涉曲线](../directions/imaging-readout/ZHOU_RAMSEY_COMPARISON.md)用题名片段在 DataCite 找到 Harvard Dataverse 数据包。解压后按面板看列名，发现同一张 CSV 同时有测量点和拟合参数。只让测量点进入求解器，改写参数行后重拟合，结果不变。跨区域标准差不能直接当均值标准误。用它加权，三组相干时间都超差，等权六项均通过。
- [猫码两层之间的综合征信息](../directions/qec/CAT_SYNDROMES_COMPARISON.md)先保留每块的重量，再比较是否合并互补重量。不调整逻辑标签就合并会改变条件分布，先按最小重量恢复翻转标签就能重现未合并的阈值。再用小码物理错误穷举检查压缩。3×5 在原阈值处的熵差远大于整个舍入区间内的变化上界。
- [Duan 与 Kimble 图 2 的偏振选择和总成功率](../directions/control/DUAN_DETECTOR_COMPARISON.md)从相同总成功率下的偏振计数差异，追到同一脉冲的两个通道能否同时计数。初版对补充规则直接代入成功率公式，自洽不能验证其构造。改成逐脉冲递推，并用小例子逐条枚举，才独立确认替代规则的 17 项联合概率。它需要额外数分辨信息。

## 同一物理配置能否解释不同的测量点

- [鲁棒量子门图 6 的驱动相位与波形误差](../directions/control/ROBUST_AREA_COMPARISON.md)从同一脉冲在不同失谐下的共同约束入手。反演允许相位时，直接用 (1−0.9)/0.1 会把圆周端点推开。改为先比较极值再相减，保留十进制端点回归测试，另用逐点代入检查 178,463 次。相位常量仍不能消除差异。
- [Kimble 图 4 虚线与两只滤波腔](../directions/control/QND_PAIR_COMPARISON.md)原文的两只腔能实现指定角度，不能推及任意曲线。把合成旋角的余切写成二次式除以一次式，检查区间端点时直接代入原振幅的平方。再枚举分母符号和角度分支，避免把某次拟合失败当作全域排除。
- [Sivak 图 5c 的码距效应](../directions/qec/SIVAK_DISTANCES_COMPARISON.md)先从图 5b 和 5c 的同轮散点找出更符合原图的倒数坐标，再从原图总斜率允许的所有共同阈值中逐一去掉一个码距。三个参数量下的整体趋势都没翻转，但 P=10 的末两档差值随筛点变号。对照同轮本地结果后，还需分开报告中段和近优阶段，不能把倒数坐标斜率当作图注的收敛系数。

## 首发配置会不会在表中预算之前停止

[GraphQEC 的两种 BB 码](../directions/qec/GRAPHQEC_BB72_COMPARISON.md)的两版电路在本机逐组一致。把后续版本的错块停止规则直接用于首发数据，会误读原来的错位目标。回到首发标签后，BB72 基线按配置八流各取 1,250 次即停止，合计比表中少 70,000 次。本次将停止规则实验与固定预算分开，不推定作者实际配置。BB72 网络的每位每周期错误率为 0.0015098，论文为 0.00153，按首发计数判为相容。BB144 基线的每位每周期错误率为 0.0018612，论文为 0.00174，按首发计数判为相容。BB72 基线仍超差。

## 从评估程序和作图数据找回缺失信息

- [Peters 图 4c 的幸存者与测试误差](../directions/control/PETERS_SURVIVAL_COMPARISON.md)从评估归档的种子追到作者的 compact_record、冻结权重和模拟器。归档只有一个时点的逐回合能量，直接套方差上界会让开头两点的区间都跨零。原种子重放并逐项比对十份归档后，按测试种子聚合五对策略，两点的区间都不含零。正式训练容限保持不变。
- [Zen 图 21 两个面板的拟合权重](../directions/qec/ZEN_WEIGHTS_COMPARISON.md)沿图名找到作者源包里的矢量图例。权重未知时，把最小二乘斜率落在末位区间的条件改写为线性约束。用同一权重检查两个面板，再跨布局检验。各自能拟合的五比特电路也不能共用权重。
- [Zhou 图 3a 的 Rabi 频率和振幅](../directions/imaging-readout/ZHOU_RABI_COMPARISON.md)从 Dataverse 的图号追到同一 CSV 的 data_point 和 fit_parameter 两类行。先隐藏参数独立拟合，再用周期倒数核对 sin² 的倍频。公开表多一个 49 μs 时点，删去它会让基线频率移高约 0.586 kHz。正文和数据表须分开比较。
- [GraphQEC 表 1 的 BB144 网络首批解码](../directions/qec/GRAPHQEC_BB144_COMPARISON.md)从论文表格反查首发计数行和权重压缩包，再核对新版示例的错误率定义。图结构和模型参数一致仍不保证统计口径一致。试算中 Metal 需同时迁移图并允许算子回退，600 位判定相同但概率最大差 0.0161，正式样本只用 CPU。每条随机流先一次抽足，再分块推理。

## 边界态与逐次记录对判定的影响

- [Lougovski 图 12 的完全可分混态](../directions/control/W_COHORTS_COMPARISON.md)旧搜索把局域激发写成有限赔率，容易漏掉某一位确定激发的边界态。由原文的真空、单激发和多激发三个分量直接分配各项质量，把定位态单列。找到更低的合法值后，结合已有全局下界再判定，不能把最佳样本称为最小值。
- [AtomMovr 图 5c 的规模效应](../directions/rearrangement/ATOMMOVR_SCALE_COMPARISON.md)从旧运行的来源网址和文件摘要找回 NetCDF。外层表只有 12 个填充率单元格，每个单元格实际是 1,000 个数的文本列表。先复算所有边际计数，再看跨档转移。即使初态矩阵没保存，首档全成功也足以唯一确定首末表。逐档与首末检验回答不同的问题。

## 哪些差异有了解释

- [AtomFlow 图 7](../directions/rearrangement/ATOMFLOW_GRID_COMPARISON.md)从论文原图恢复了 24×24 输入，避开了另一个测试用例。排序器两版的 38 条指令和终态一致。中心 320 格零差，外围仍错 27 格，换用这两版代码不能解决。先前的 16×16 时序仍单列。
- [BDSW 五对码](../directions/qec/BDSW_FRAMES_COMPARISON.md)先前固定坐标时有 360 项纠正结果不同。在五个位置分别交换 X 和 Z 并保留 Y 的负号后，1,024 项全对。第 5、6 号单元提供了独立的带符号码字检查。表 3 与印刷矩阵的两处冲突仍在。
- [Takeno 图 3](../directions/control/TAKENO_THRESHOLD_COMPARISON.md)中，逐档没有共同阈值，整体拟合却能得到原文范围。最先找到的增益又不能满足损耗直线。用损耗总和与一阶矩约束筛查后，另一组解同时满足三项。反推八档数据没有恢复作者的原始读数。
- [QRM 图 7a](../directions/rearrangement/QRM_CYCLES_COMPARISON.md)由 TeX 中实际启用的折线图读取坐标，先在对数轴上扩展半线宽再相除。90×90 的加速比区间下限为 138.60 倍，正文约 134 倍。按两种候选单行时延计算，三个规模仅移位所需时间就已超出图示总时延。
- [MMH 表 1](../directions/rearrangement/MMH_LOADING_COMPARISON.md)在拒绝原子不足的样本后，利用截断二项分布的单调性反求装载率。中、大规模均排除了 75% 的本地设置。[Deutsch 协议](../directions/qec/DEJMPS_TOLERANCE_COMPARISON.md)在首达轮数改变处分别算左右极限，避免把跨越跳变的数值误作连续区间。
- [扩展数据图 8a](../directions/qec/ED8A_ENVELOPE_COMPARISON.md)先对原始失败率混合再求抑制比。五种机制的计数中心无法同时达到六个窗口，考虑抽样区间仍未决。[Zhang 图 19](../directions/control/ZHANG_GAIN_COMPARISON.md)用二次式区间排除了中心读数的共同解，允许输入读数浮动时又有解。这两例都必须保留输入精度。
- [W 态图 11、12](../directions/control/W_PATHS_COMPARISON.md)先检查单个矩阵元衰减能否由被动网络实现。未改动的单位列与另一列不再正交，需要额外整体衰减。即使把整体衰减归一掉，两个归一方案的 16 个位置也都能构造出低于原图下限的态，继续增加最小化预算无法补回差距。

## 先判断差距能否通过增加预算解决

- [AtomMovr 图 5c](../directions/rearrangement/ATOMMOVR_ROUNDS_COMPARISON.md)的 2,076 次失败中，只有 19 次多给 30 轮就成功。遇到其他迭代规划器，也可以存每轮的整张阵列，分开统计配对、路径和实际移动。只看填充率不变，无法排除阵列还在变化。
- [MMH 表 1](../directions/rearrangement/MMH_SUPPLY_COMPARISON.md)用中心目标的可达邻域给出最低供给要求，再把单次距离与帧数的下界卷积到 20 次。中、大规模在本地装载模型下仅换初态很难接近原表。多层邻域共享源位点，不能把它们的概率当独立事件相乘。
- [Deutsch 十轮提纯](../directions/qec/DEJMPS_MATCHED_COMPARISON.md)最初用归一化概率逐项算区间，50,000 个区间后仍有三段没分清。换用错误概率与目标概率之比，并在分界点除去共同的初始偏移，用 2,159 个区间就分离了 11 个切换点。先确认整个边界盒内只可能有相邻两个轮数，再核对端点和导数。约千倍的比较规则仍不明。
- [双偏振光子阻塞](../directions/control/BIRNBAUM_DELAY_COMPARISON.md)沿馆藏文件追到同组理论稿的图注。原图 500 段包含 125 个填充多边形，漏读后会丢掉快速上升段。初版测试误以为奇偶子空间各 60 态，现按磁量子数和光子数得到 62 和 58 态，并与全空间 QuTiP 演化核对。首次穿越达标，仍有 51 个点超差。
- [宽带传态图 6](../directions/control/BROADBAND_NETWORK_COMPARISON.md)从腔场散射传播四路真空噪声，逐频求最优增益，全部 423 个点吻合。带宽需要另查取样步长，不能用曲线吻合推出正文阈值位置也吻合。
- [Lahiri 表 I](../directions/qec/LAHIRI_STANDARD_COMPARISON.md)从函数名追到 qLDPC 的标准形，核对公开版本和每个逻辑算符。即使全部一致，固定顺序读数仍比原文差 5 位，不能按目标重排后计为达标。
- [中性原子门图 3D](../directions/control/NEUTRAL_QUADRATURE_COMPARISON.md)利用交换对称性，把重复相位合并成亮态并按排列数加权。相位与时间网格分别加密，独立均匀相位下四点仍超差。早先 32 组抽样中一个点进入容差，不能外推到整体。

## 重跑前先确认原图输入

- [Li 等图 5](../directions/rearrangement/PPM_MARKERS_COMPARISON.md)给出的误差棒是 1,000 次模拟的标准差。论文拟合式不能代替标记。按十个原图规模补跑后，矩形源的平均步数差为 4.607 步。若把图中标准差当作均值容差，会高估一致程度。比较均值时另算标准误，比较分散程度时直接列两边的标准差。
- [QRM 图 4](../directions/rearrangement/QRM_SCHEDULE_COMPARISON.md)先按圆心灰度复核 320 个格子，再按象限统计。翻转前后三十五个黑点不变，第一次移动却变成三十六个。即使调整扫描顺序，封闭系统也不能逐格生成该帧。核对目标区填满只看到了 16 格，仍需查全板。
- [磁光阱图 4b](../directions/control/MOT_MIXTURE_COMPARISON.md)把两个条件的每个种子保留为一对。先看各步最小值和最大值，再看两个坐标的联合范围。突变组第 24 步的 200 条轨迹都比原图高至少 5.32045Γ，改成非均匀种子权重也无法对齐。结论不能外推到其他训练策略。

## 找回发布数据后怎样复现原图

- [GraphQEC 图 S1](../directions/qec/GRAPHQEC_COLOR_COMPARISON.md)从仓库历次发布附件找回颜色码权重与新版 414 行表。首发计数与原图 28 个标记的最大位置差为 0.00193 PDF 点以内。用 41,903 种综合征复用 292 万次神经网络预测，保留每次抽样的真值。两条曲线共 28 点达标。BP-OSD 在 Z 检查全部 4,096 种输入上穷举后，本地与 GitHub v2 的计数均在预期范围，首发仅 4/14 点满足。改 ZX 的单点比原配置偏差更大。初次多进程穷举遇到共享内存限制，重复安装 CPU 适配也报错，改为单进程只装一次后，14 点预测摘要与抽样一致。
- [Takeno 图 3](../directions/control/TAKENO_PHASE_COMPARISON.md)先撤销 dB 变换与电噪，再对两支求和。相位重分配不改变总量，角频率下仍有两档无法同时成立。[Zhang 图 19](../directions/control/ZHANG_CALIBRATION_COMPARISON.md)逐点允许误差后存在可行输入，要求整张图共享一个校准因子却无解。应先区分读图误差与整图标定。
- [Duan–Kimble 图 2b](../directions/control/CPF_ENSEMBLE_COMPARISON.md)按存活事件汇总时要先分别求分子与分母的均值，再相除。分子二次、分母一次时，整个输入分布只需两个矩。测试初版把半平面常数项的符号写反，定位后修正测试，保留了过切点和窄区间的检查。[相关运动图 3D](../directions/control/NEUTRAL_BINARY_COMPARISON.md)按同相和反相原子数分组，借相位对称性减少积分次数，校对完整原子方程后再给出全区间约束。
- [Fujii 图 14](../directions/control/FUJII_ORDER_COMPARISON.md)没有逐点标签。把两轴同时相容的点连边，用一对一最大匹配给任意重排的上界。即使每组分别重排也只有 62/640，不能将重排成绩当原顺序达标。[Lahiri 表 I](../directions/qec/LAHIRI_LOGICAL_COMPARISON.md)只按校验矩阵构造基，验证商空间双向映射后再读目标位。16 种规范都未命中，不能据此推断论文标签错误。

## 从量子态与光路直接计算

- [宽带传态图 4、5、7](../directions/control/BROADBAND_CAVITY_COMPARISON.md)把入射和损耗真空分别传播，临界点只解有定义的压缩通道。原频率下得到 0.815239，按正文 MHz 数值换算后得到 0.825205。确认曲线通过后还要独立检查单位与参数来源。
- [猫码图 7](../directions/qec/CAT_NETWORK_COMPARISON.md)对每种 Pauli 错误只演化一次。先用复振幅投影保留 Y 的相位，再按错误重量累积概率系数。换信道保真度时只需重算权重。图 7 的五比特线路通过，不能用它推断两层码的差异已解决。
- [BDSW 图 12](../directions/qec/BDSW_SHARING_COMPARISON.md)固定一半和逐次独立分配有相同的单对边缘，联合分布却不同。两对时初稿把一类事件的概率差 9/64 当成总变差。列出全部 16 个结果后发现还漏了其他事件，已将测试期望改为 9/32，并直接与独立分布的乘积比较。

## 用独立输出检查控制方案，用共同输入解释差异

- [Kuzmanović 图 5–6](../directions/control/ROBUST_WAVEFORMS_COMPARISON.md)直接从正式版附录得到控制脉冲。若把同一竖线上最外两端之间全部算作曲线，会把五处窄缝填平。读图程序逐段保存交集，另用凹多边形测试。4096 段加密到 8192 段，训练区判断不变。四个平方系数全部命中，迹不保真度仍有 120 点超差。旧网络在同一网格只命中 553/748 个平方系数，不能用图中脉冲的结果替它报成绩。
- [Zhang 图 19](../directions/control/ZHANG_INTERVALS_COMPARISON.md)检查时发现初稿先把 dB 偏差截到容差内，再检查是否超差，这会漏掉错误。已保留原始偏差，直接比较输入方差与边界。区间统计也排除了不需要读图的零泵浦行。固定输入无共同解，计入图 10 的读图误差后能构造满足物理条件的输入，无法据此推断作者实际用了哪组值。
- [Sivak 图 5c](../directions/qec/SIVAK_FIELDS_COMPARISON.md)先按原始计数合并共用的理想参照和相邻差分端点，再用两种步长逐维核对导数。两种读法的结果高度相关，忽略协方差会把 A 组方法差的标准误从 1.38 夸大到 10.27 个百分点。训练种子的波动另算。
- [一维原子重排表 3](../directions/rearrangement/PPO_LOADING_COMPARISON.md)要同时看均值与标准差。按左右两边的粒子数分组，可以复用相同最短路代价分别计算两种装载分布。10 和 20 位点全状态搜索核对通过。固定六成装载让八档均值都更低，标准差也明显偏小。

## Birnbaum 等补充图 1 的同偏振频谱

切换驱动后重新推导宇称，逐项检查跃迁算符，再在小截断下与全空间结果比较。虚线按路径取点，接缝去重后关联仍达标，透射仍有 27 点超差。峰顶最大误差超过两个半线宽，增加截断时数值变化远小于偏差，峰形的差异仍待解释。[原文对照](../directions/control/BIRNBAUM_ZZ_COMPARISON.md) · [逐项结果](../directions/control/results/birnbaum-zz-20261215/comparison.csv)

## Fujii 与 Nakajima 表 I 的六比特储备池

NARMA 目标用原信号递推，只对注入的量子态另作缩放。按式 (A1) 印刷上下限代入正文长度会得到空区间，本次按文字取最后 1000 步。N5 线性基线用标量递推和中心化回归仍超差，量子分块传播与完整密度矩阵在短序列上一致。误差排序吻合仍不能说明找到了原表所用实例。[原文对照](../directions/control/FUJII_NARMA_COMPARISON.md) · [逐项结果](../directions/control/results/fujii-narma-20261215/comparison.csv)

## Hu 等 BB72 解码的相邻噪声点

首次采样停在第一流，日志显示 OpenMP 无法建立共享内存。换到支持共享内存的环境后，同配置八流跑完。按流重抽，分别计算同种子配对和独立抽样的斜率区间。两个区间都覆盖作者斜率，但相邻两点都偏高。作差会抵消部分共同偏移，应同时列出逐点偏差。[原文对照](../directions/qec/GRAPHQEC_NEIGHBOR_COMPARISON.md) · [逐项结果](../directions/qec/results/graphqec-neighbor-20261215/comparison.csv)

## Fujii 与 Nakajima 图 11 的计时任务

先在每条评估轨迹内计算相关系数平方，再对试次和系统分层平均。只看 301 项的和，会漏掉短延迟低估和后段高估相互抵消的问题。PDF 折线合并了部分共线顶点，须沿原折线恢复整数延迟位置。[原文对照](../directions/control/FUJII_TIMER_COMPARISON.md) · [逐项结果](../directions/control/results/fujii-timer-20261215/comparison.csv)

## Hu 等 BB72 的九个噪声点

在流内按一次试验中出错的逻辑位数计算方差。新三点的计数均高于作者值，只有一个差值小于较窄的三倍合并标准误。重算时将输入目录映射为固定的归档名称，避免临时路径改变结果。[原文对照](../directions/qec/GRAPHQEC_TAIL_COMPARISON.md) · [逐项结果](../directions/qec/results/graphqec-tail-20261215/comparison.csv)

## Lougovski 等图 11、12 的纯态下界

对 1+3 纯态同时使用单路振幅的三角上界和下界。只用旧下界时，图 11 的 R=0.2 仍可落入误差范围。细分输出概率后纯态可以排除，混态需独立使用按单激发概率加权的界。[原文对照](../directions/control/W_SEPARABLE_COMPARISON.md) · [逐项结果](../directions/control/results/w-separable-20261215/comparison.csv)

## Boozer 等图 12 的四能级激光模型

正文与图注对衰减通道的下标相反，需按始末能级列出两个模型。两个截断得到相同的光子数，仍未重现曲线。不可只凭稳态残差小认定模型参数正确。[原文对照](../directions/control/BOOZER_RECYCLING_COMPARISON.md) · [逐项结果](../directions/control/results/boozer-recycling-20261215/comparison.csv)

## Schier 等图 4 的编译时限

[50 比特实测](../directions/compilation/RLIONS_QV_COMPARISON.md#50-比特的限时实测)发现，两种方法用相同的 0 到 11 表示动作，寄存器顺序却不同。直接解码，100 条启发式轨迹全错，第 0 题在第 4 步就违反容量或空栈约束。对[原始动作](../directions/compilation/references/rlions-qv50-heuristic.json.gz)试遍 24 种寄存器排列，只有 [1,3,2,0] 能使整组在最后一步完成。回放已按此映射修正。它未经作者确认，不改变论文采用的动作数。

若要区分搜索和学习的收益，可以固定候选数、初始权重、种子和时间上限，单独关闭学习。两组[首轮动作](../directions/compilation/results/rlions-50-20261221/trials.jsonl.gz)全部相同，固定权重就能省 11.875%，学习后省 13.226%。将全部降幅归功于学习会高估贡献。[逐题数据](../directions/compilation/results/rlions-50-20261221/comparison.csv)还保留了 11 道学习后反而更长的题目。

[逐题核对](../directions/compilation/RLIONS_QV_COMPARISON.md#核心结论复核)时，先区分找到方案所花的秒数和方案本身的搬运步数。作者程序在一批结束后才检查时间，整次编译耗时不能说明最终方案最早何时可用。50 比特每题配置 78 秒，98 题的正文时限更短。只记录最终方案时，能复核其搬运收益，无法恢复截止时的最优值。

尝试用表 II 的单批日志补图 4 时，发现同名同电路仍可能有不同的离子初态。以 `qv6_10` 为例，两份输入暂存栈的第一个离子分别为 3 和 5。[复算脚本](../directions/compilation/scripts/rlions_budget.py)已按门序与四个寄存器的完整顺序配对，排除 16 题，只在 84 题内比较。即使各取时限内搬运步数最多的一批，合计仍少 15.72%。保留全部 100 题的原图判定，不能把这组结果外推到 50 比特。

## Schier 等表 II 的 0.1 秒重排

先检查每题最快三条时间之和，再按无放回的有序对计数。本地初版程序把累计概率越过分位点后的下一格当成了端点，导致区间偏大一格。用集中在单点的概率分布发现并修正，逐次卷积与按题卷积的五组区间现已一致。[原文对照](../directions/compilation/RLIONS_SHORT_COMPARISON.md) · [逐项结果](../directions/compilation/results/rlions-short-20261215/comparison.csv)

## Li 等图 5 每个尺寸 1,000 次的重排

增加试次前，先按形状、尺寸、种子和试次逐个恢复旧输入。对全部输入单列供给不足，保留成功数作为均值的分母。正文单点、回归预测和本地试次均值分别对照，不能把拟合曲线当作逐点真值。[原文对照](../directions/rearrangement/PPM_BUDGET_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/ppm-budget-20261215/comparison.csv)

## Moon 等图 5 的随机搜索基线

动态门限启用依据是是否已有调查，分位数只使用其中过峰的分数。初版等到有过峰历史才启用，错过了四轮中各一个候选。按上游判断顺序修正后，五轮合计从 159 变成 163。用首点过峰和先失败再过峰两种序列分别测试。[原文对照](../directions/control/MOON_RANDOM_COMPARISON.md) · [逐项结果](../directions/control/results/moon-random-20261215/comparison.csv)

## Winklmann 等图 11 的误报和漏报

用图中的曝光标定核对所有横坐标，再从空位和占据位两种分母还原纵坐标。相同帧上重复运行的算法只用于确认两次统计相同。复现配置不同会增加对照项数，不会增加论文原图的折点数。[原文对照](../directions/imaging-readout/DETECTION_FIG11_COMPARISON.md) · [逐项结果](../directions/imaging-readout/results/detection-fig11-20261215/comparison.csv)

## 里德堡 CNOT 表 1 的关断时刻

先确认目标函数与论文评分是否一致。早期汇报突出 Haar 门指标，改用原文四基态平均后还需同时报告最佳时刻。逐段重算发现，本地在论文时刻仍有超过三成的占据泄漏。各自最高分会掩盖这个差别。[原文对照](../directions/control/RYDBERG_CUTOFF_COMPARISON.md) · [逐项结果](../directions/control/results/rydberg-cutoff-20261215/comparison.csv)

## Fujii 与 Nakajima 图 6 的开链储备池

初稿按虚节点数分组，检查图例发现每条线固定的是输入间隔。改正分组后再判整线，保留被裁掉的点为空。逐点允许偏差取决于样本方差，全部通过仍可能超过整条线的均方根误差上限。[原文对照](../directions/control/FUJII_CHAIN_COMPARISON.md) · [逐项结果](../directions/control/results/fujii-chain-20261215/comparison.csv)

## Varma 等表 1 的五种噪声漂移

初稿切换噪声模式时漏掉了返回名义状态的路径。检查转移集合后修正，增加了热身结束后四种模式均可达的测试。比较固定权重和真实权重时逐块重放同一批输入，先核对全部固定权重错误数，再计算改用真实权重少错的次数。[原文对照](../directions/qec/CMDA_DRIFT_COMPARISON.md) · [逐项结果](../directions/qec/results/cmda-drift-20261215/comparison.csv)

## Lougovski 等图 11、12 的完全可分混态

先对投影概率偏离均匀分布的向量取范数，再按单激发条件权重混合，可以保留强于直接平均方差的下界。初次随机混合的 R 全大于 2，检验不到图内的非零下界。改为先固定每个分量的多激发与单激发概率比，再用真空调整单激发质量，覆盖原图全部横坐标。[原文对照](../directions/control/W_MIXTURE_COMPARISON.md) · [逐项结果](../directions/control/results/w-mixture-20261215/comparison.csv)

## SNAP 表 1 两档参数量的微调

即使限定两层隐藏层，4308 参数仍有两种宽度组合。事先确定选取规则并在训练后清点实际权重。监督损失要还原到标签单位，另看包含泄漏的平均和最坏失真度。此例的大模型平均误差较小，最差角度却偏高。[原文对照](../directions/control/SNAP_TABLE_COMPARISON.md) · [逐项结果](../directions/control/results/snap-table-20261215/comparison.csv)

## Birnbaum 等补充图 2 的同偏振光谱

对每个不同失谐只求解一次，再按原图的重复顶点分别计分。两个物理观测量都要查截断收敛，并保留同一横坐标的差值。附加单模截断没有改变通过点数，仍不能说明峰位相符。[原文对照](../directions/control/BIRNBAUM_FORT_COMPARISON.md) · [逐项结果](../directions/control/results/birnbaum-fort-20261215/comparison.csv)

## Yan 等表 18 的两种经典解码基线

本地 ldpc 接口要求先验为列表，数组直接传入时报错。改用列表后以非零综合征和紧随其后的零综合征测试，避免复用上次的收敛状态。单独记录不收敛、纠错后综合征非零和逻辑判断错误，保留全部样本。[原文对照](../directions/qec/YAN_BP_COMPARISON.md) · [逐项结果](../directions/qec/results/yan-bp-20261215/comparison.csv)

## Colmenarez 等的逻辑加态图 5

先复算原本超差的整个噪声档，再按相同种子规则扩到其余档。原两处超差消失，另有两处出现。保留全部原判定，先加计数再重算合并容差。逻辑错误次数很少时还要核对排序，不能只看达标点数。[原文对照](../directions/qec/COLMENAREZ_SLICE_COMPARISON.md) · [逐项结果](../directions/qec/results/colmenarez-slice-20261215/full/comparison.csv)

## 鲁棒门图 16 下半图的转移概率

同页上下两图的频率刻度不同。下图沿填充轮廓求垂直截面，首次把四段 9 MHz、五段 19 MHz 两处重描的边判成多条线。检查交点坐标后只合并完全重合的交点，恢复两处读数。上下图相容，独立仿真仍有 91 个读数超差。[原文对照](../directions/control/ROBUST_LOWER_COMPARISON.md) · [逐项结果](../directions/control/results/robust-lower-20261215/comparison.csv)

## Hu 等的 BB72 解码基线

切换模拟器版本后，逐流比较综合征和逻辑观测的有序数组。五个物理错误率上都能看到相同的四个流逆序对应，其余流未找到完全相同的输入。逐种子差异不能单独归因于解码器。[原文对照](../directions/qec/GRAPHQEC_LOCKED_COMPARISON.md) · [逐项结果](../directions/qec/results/graphqec-locked-20261215/comparison.csv)

## Winklmann 等图 6–10 的原子检测方差

先按原图图例区分空位、占据与算法分支，核对折线顶点和独立标记中心。不要给每个曝光点挑选最接近的增益。把各点允许的比例区间求交，即使改成每条线各用一个任意固定倍数，18 条曲线也都不满足原线宽要求。[原文对照](../directions/imaging-readout/DETECTION_VARIANCE_COMPARISON.md) · [逐项结果](../directions/imaging-readout/results/detection-variance-20261215/comparison.csv)

## Fujii 与 Nakajima 图 8 的储备池规模效应

原图折线会省去共线顶点，用方形标记的中心配对竖直误差棒，跳过图例的重复路径。共享模型、样本和时间间隔时可直接复用旧读出。与开链模型一样，去掉当前输入项能减小奇偶校验的偏差，仍不能替代正文定义。[原文对照](../directions/control/FUJII_SIZE_COMPARISON.md) · [逐项结果](../directions/control/results/fujii-size-20261215/comparison.csv)

## Hu 等的 BB72 解码基线

固定总样本数时，连续从同一采样器取块。给每个随机流多留一批就能比较所有均衡分配。五点共 143 种分配都在预定范围内，仍不能推断作者的同步停止时间。重启后重建输入核对摘要，复用了 640 块已有解码。[原文对照](../directions/qec/GRAPHQEC_MULTICHUNK_COMPARISON.md) · [逐项结果](../directions/qec/results/graphqec-multichunk-20261215/comparison.csv)

## Fujii 与 Nakajima 图 10 的读出噪声

按颜色区分噪声档后，在两轴容差内求一一配对的最大数量。不要把一条仿真记录同时用于多个观测。把噪声尺度和延迟起点分别改变，配对数从 40 变为 53 和 52，同时改变则为 106。不能据此改写图注条件。[原文对照](../directions/control/FUJII_NOISE_COMPARISON.md) · [逐项结果](../directions/control/results/fujii-noise-20261215/comparison.csv)

## Lougovski 等图 11 的 1+3 混态

三路内部的干涉向量与跨块向量各自成组正交，两组之间用三角不等式。按单激发概率重加权后，再用凹性控制混合。256 个可达态的直接展开都达到解析界。这一步依赖等幅正交网络。[原文对照](../directions/control/W_SINGLETON_COMPARISON.md) · [逐项结果](../directions/control/results/w-singleton-20261215/comparison.csv)

## Sivak 等图 5c 的解码次数

把每条轨迹对共享理想值的导数相加，再求平方。相邻差分共用的时刻也只计一份噪声。固定现有轨迹时，若追加 10% 次数，两个指标都优先补码距 13 的共享理想参照。条件方差不包含重新筛点和训练随机性。[原文对照](../directions/qec/SIVAK_ALLOCATION_COMPARISON.md) · [逐项结果](../directions/qec/results/sivak-allocation-20261215/comparison.csv)

## Birnbaum 等补充图 2 的双偏振频谱

对不同偏振使用同一对符号，保留原失谐横坐标。反转光阱位移可改变黑线最高点所在的一侧，却破坏原有红线透射的一致性。只核对峰在哪侧会漏掉这项矛盾。[原文对照](../directions/control/BIRNBAUM_SIGNS_COMPARISON.md) · [逐项结果](../directions/control/results/birnbaum-signs-20261215/comparison.csv)

## 快速原子组装图 3 的搬运下界

初稿把空格到最近原子的距离当作到目标外的距离，算回了旧结果。中心空格可有一步之遥的邻居，但它到方阵外仍有 51 步。改用不依赖装载的边界距离，对不同起点的势求和，再以小阵列实际匹配及条件抽样核对。[原文对照](../directions/rearrangement/FAST_IMPORTS_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/fast-imports-20261215/comparison.csv)

## 表 I 高精度复算

相邻有效数字的间隔在十进制整次幂处改变。初稿把一位有效数字 1 的舍入下界写成 0.5，检查前一个可表示数 0.9 后改为 0.95。用有理数核算 AA 的成本和误差，在输入错误率 0.0099 处两项分别偏低和偏高。利用单调性，可排除不作中间舍入时同一个输入错误率同时满足两项的可能。[原文对照](../directions/qec/MEK_PRECISION_COMPARISON.md) · [逐项结果](../directions/qec/results/mek-precision-20261215/comparison.csv)

## 两层猫码的逻辑轴

等价综合征可合并计算，但要按发生概率和重数加权各自的条件熵。用表 I 的 15 行复核后，比较 6 种统一轴置换和 20 个逐块等价类。已有轴约定能重现两组阈值，却不能解释内长 3、外长 5 的结果。结论限于固定操作。[原文对照](../directions/qec/CAT_AXES_COMPARISON.md) · [逐项结果](../directions/qec/results/cat-axes-20261215/comparison.csv)

## 反射波包的时间模式

探测不分辨到达时间时，对所有分支的时间模式取偏迹，保留波包之间的复内积。先把每支归一会丢失不同损耗造成的权重变化。分别计算后，图 2b 达标点由逐支归一的 1 个变为条件存活的 2 个。两种处理都不改变图 2c 的损失概率。[原文对照](../directions/control/CPF_MODES_COMPARISON.md) · [逐项结果](../directions/control/results/cpf-modes-20261215/comparison.csv)

## 传态增益与噪声的共同损耗

从增益和噪声曲线的线宽分别反演损耗。增益触顶时只保留单侧约束。两组原文转换系数都无法让两幅图共用同一损耗。放开转换系数后的 701 个网格点没有找到共同带宽，网格间仍需检验。图 19 的实测点重算与理论预测分别记录。[原文对照](../directions/control/ZHANG_LOSS_COMPARISON.md) · [逐项结果](../directions/control/results/zhang-loss-20261215/comparison.csv)

## 腔长效应和发射谱

按守恒量分块时，稳态用相同激发荷的矩阵元，发射谱的回归初态需要相差一的分块。单独增加光子截断，检查各观测量是否收敛。诊断值 4.0 MHz 下图 5 在有限截断时 172 点全过，收敛后只有 161 点。保留正文的 4.2 MHz 和收敛解，避免用截断去配图。[原文对照](../directions/control/BOOZER_SCALING_COMPARISON.md) · [逐项结果](../directions/control/results/boozer-scaling-20261215/comparison.csv)

## 固定压缩角的物理约束

有限角度网格不能证明所有固定压缩态都失败。将两个频率的读出向量叠成矩阵 M，对投影方差使用 det(MVMᵀ) ≤ 两个对角元之积。用原图线宽以外另行约定的 3% 振幅容差，5,050 对频率给出的最紧 det V 上界为 0.685832，低于物理下界 1。这个判据要求输入功率与归一化固定。[原文对照](../directions/control/QND_FIXED_COMPARISON.md) · [逐项结果](../directions/control/results/qnd-fixed-20261215/comparison.csv)

## 有损测量的可行态

寻找最小值时，每个可行态只给出上界。先逐项检查单激发态归一化，发现原候选筛选和相位选择使用了未归一的振幅。总点击归一会消掉公因子，逐投影归一仍受影响。统一使用单位向量并加回归测试后，低于容差下限的项由 160 增至 176。其余 4 组还需要全局下界。[原文对照](../directions/control/W_LOSS_BOUNDS_COMPARISON.md) · [逐项结果](../directions/control/results/w-loss-bounds-20261215/comparison.csv)

## 纠缠提纯的停止条件

固定轮数与相同保真度会给出不同的留存比。将十轮比值改写为非负参数的两个正系数多项式之比，用系数比上界覆盖连续初值。初版留存率初始化混入浮点数，影响与精确分数的核对。修正后有理数回归测试通过，另与独立门操作的 11 点比较，最大差为 4.98×10⁻¹⁵。极高保真度处应直接比较剩余错误率，避免相减丢失有效位。[原文对照](../directions/qec/DEJMPS_STOPPING_COMPARISON.md) · [逐项结果](../directions/qec/results/dejmps-stopping-20261215/comparison.csv)

## 图 1 的采样网格与对数裁切

仅用舍入后的间隔中位数做有理近似会得到 47/2302。联合 19 个内点的舍入区间，在纯态端锚定后得到 49/2400。保留不规则细化，原 DM 左端与裁切值只差 −0.00000327。D₀ 的左邻净率非正，不能在对数轴跨越缺口画线，也不能合并两种方法各自通过的点。[原文对照](../directions/qec/BBPSSW_GRID_COMPARISON.md) · [逐项结果](../directions/qec/results/bbpssw-grid-20261215/comparison.csv)

## 猫态传态的噪声与图心

同一支的保真度和图心只依赖同一个合成噪声。先限制反演区间再判断单调性，不能将局部性质推广到全域。最初误取较远端点，比较两端后改用最近端点。与图心相容所需的最小容差为 0.049379537，此值只用于诊断。[原文对照](../directions/control/BK_NOISE_COMPARISON.md) · [逐项结果](../directions/control/results/bk-noise-20261215/comparison.csv)

## 腔间传输的输入态分布

把任意纯态分布的平均投影写成两个矩的函数，利用二阶矩介于均值平方与均值之间，逐点约束均值。只用两点就得到互斥区间。这个结论要求三条曲线使用同一输入分布和演化约定，逐点换输入会破坏这一前提。[原文对照](../directions/control/CIRAC_INPUTS_COMPARISON.md) · [逐项结果](../directions/control/results/cirac-inputs-20261215/comparison.csv)

## 中性原子门的共同波包

探测不分辨时间时，利用带符号的分支波包和求保真度。由柯西不等式求出所有共同目标波包的上界，避免只试几个高斯脉宽。有限时间窗口内还可能残留激发，因此要积分反射强度，不能直接用一减自发损失代替存活率。[原文对照](../directions/control/NEUTRAL_MODES_COMPARISON.md) · [逐项结果](../directions/control/results/neutral-modes-20261215/comparison.csv)

## 多原子纠缠的概率上界

正文统计纠缠事件，需剔除两个全同偏振的可分端点。五原子例若保留端点，总成功率会舍入到正文值。只证明精确相等不可能，还不能说明是否超差。用 Newton 不等式同时约束端点及相邻点，得到两例最大绝对误差均至少为 2×10⁻⁶。[原文对照](../directions/control/DUAN_PATHS_COMPARISON.md) · [逐项结果](../directions/control/results/duan-paths-20261215/comparison.csv)

## 宽带传态的采样与频率换算

**2026 年 12 月 19 日，完整复现（含推断设置，作者未确认）。** 最初直接把正文近似全宽的一位小数当成连续根四舍五入的结果，忽略了先取单侧截止再乘二的可能。这里的 ±0.05 是项目原标准。十个约数都是 0.2 的整数倍，并且都比连续全宽小不到 0.2。按归一化步长 0.1 从零扫描，用未舍入保真度取最后一个合格点再翻倍，[十组都吻合](../directions/control/results/broadband-20261214/grid.csv)。直接截去单侧根一位小数后的部分也给出同样结果，作者实际如何取点仍未知。[单篇报告](../directions/control/BROADBAND_COMPARISON.md)并列扫描与连续结果，连续全宽保留 1/10，式 (62) 的换算差异单列。

以后遇到类似的约数，按[同一原则](AGENT_GUIDE.md#近似数和推断设置)在整组数据上检查统一规则。只要满足原文实质条件并对齐主要结果，就可据此判断达标，同时保留原判据和推断说明。

读阈值带宽须先检查两个交点是否都落在图域内，三项超出图域，保留为空。以最后达标采样为规则，求各读数允许的步长区间并取交集。初次测试把限制下端的泵浦写为图 5 的 0.1，代回边界发现实际为 1，已修正测试，区间不变。[原文对照](../directions/control/BROADBAND_GRID_COMPARISON.md) · [逐项结果](../directions/control/results/broadband-grid-20261215/comparison.csv)

## 五对纠错的交换关系

矩阵可逆、测量可区分与保持 Pauli 交换关系是三个条件。原矩阵可逆却违反六对交换关系。初表误写其余 64 个只恢复测量的双格候选均涉及第 8 行第 2 列。保存候选坐标后找到例外 (4,2) 与 (8,1)，已改表并加入测试。对角全零只能说明交错性，非退化性另由矩阵可逆性保证。[原文对照](../directions/qec/BDSW_SYMPLECTIC_COMPARISON.md) · [逐项结果](../directions/qec/results/bdsw-symplectic-20261215/comparison.csv)

## 压缩光谱的频率单位

相位混合使压缩支不一定单调。对上、下容差边界各求全部非负实根，逐段代回，保留孤立切点再求交。无电噪时，原图第 1566 与 1602 行的两个点已给出不相交区间。含电噪时，两端都可用独立二分复核。[原文对照](../directions/control/TAKENO_FREQUENCY_COMPARISON.md) · [逐项结果](../directions/control/results/takeno-frequency-20261215/comparison.csv)

## 密集编码的容量交点

**用第二个交点检验第一处的近似换算。** 以压缩量求根，计数光子数仍比印数下界低 0.000014238171。将两处压缩量都先保留四位小数，能解释第一处的 1.884，却把第二处的精确光子数 1 变成 0.999981567。两处回代的容量差分别为 +0.00006675 和 −0.00000614 nat/次，均超出 10⁻⁹。计算使用未舍入根，显示结果与物理结果分列。 [原文对照](../directions/control/DENSE_CROSSINGS_COMPARISON.md) · [逐项差值](../directions/control/results/dense-crossings-20261218/comparison.csv)

先用导数符号证明正根唯一，再用有余项上界的对数区间判根。将光子数、压缩参数和 dB 的舍入区间都映回同一个未舍入的光子数。共同区间从 1.8835 开始，严格高于真根。零拍交点 n=1 仍按原 10⁻⁹ 容差核对，并且满足精确等式。[原文对照](../directions/control/DENSE_BOUNDS_COMPARISON.md) · [逐项结果](../directions/control/results/dense-bounds-20261215/comparison.csv)

## 图 9b 的故障阶数

删去全部三门及以上失败只能使 7 个超差点中的 3 个达标。此前据此排除了高阶贡献，漏掉了过度修正的可能。固定接受率并反解所有保留比例，发现保留约 79% 至 83% 时 20 个点可同时达标。这个比例没有对应的已知物理实现。另将报告中的恢复操作改为根据 Z 综合征进行 X 恢复，与实际查表一致。[原文对照](../directions/qec/ZEN_FAULT_ORDERS_COMPARISON.md) · [逐项结果](../directions/qec/results/zen-fault-orders-20261215/comparison.csv)

## 表面码图 5a 的桥接位噪声

原容差用的是图中错误率，故改变试验混合比例时可保持同一容差。逐点核对原始计数和误差棒后再对各码距求交。混合的是整次试验，并且沿用各自解码器，不能推成每个桥接门的额外错误概率。[原文对照](../directions/qec/COLMENAREZ_BRIDGE_COMPARISON.md) · [逐项结果](../directions/qec/results/colmenarez-bridge-20261215/comparison.csv)

## 储备池容量的零延迟项

逐实例扣除当步项，再按权重加回。均值为一次式，配对均值的方差为含协方差的二次式。逐点判据平方后，须用原不等式复核根和各区间。STM 的 V=5 要求权重至少约 0.813，PC 的 V=2 则至多约 0.119，两个条件无法同时满足。[原文对照](../directions/control/FUJII_DELAY_COMPARISON.md) · [逐项结果](../directions/control/results/fujii-delay-20261215/comparison.csv)

## 强耦合下的交叉偏振频谱

弱信号处即使主方程残差很小，也要单独检查密度矩阵。四阶截断的三个点厄米性误差超过 10⁻⁹。保留初始结果，用原方程残差再解一次带迹约束的方程，三处误差均降到 6×10⁻¹² 以下。归一化关联的分母是平均光子数的平方，透射吻合不能保证关联吻合。[原文对照](../directions/control/BIRNBAUM_IDEAL_COMPARISON.md) · [逐项结果](../directions/control/results/birnbaum-ideal-20261215/comparison.csv)

## Yan 等表 20 的匹配解码

同一项噪声可能对应不同电路时刻。先记录作者入口中每个噪声参数的作用位置，再固定论文给出的倍率。按两种码距复算时，表 20 的八个均值都在预定范围内。空闲噪声的具体插入时刻仍需原电路确认，不能用八个均值反推唯一实现。[原文对照](../directions/qec/YAN_SI1000_COMPARISON.md) · [逐项结果](../directions/qec/results/yan-si1000-20261215/comparison.csv)

## Sivak 等图 5c 的配对训练

同编号的两套灵敏度场共享训练随机流，必须把它们连同两种码距一起重抽。枚举 256 种抽法后，式（8）速度变化的中央 95% 范围跨零。36 个重叠窗口中有 8 个变化为正，应保留预定主窗口，不能把窗口数算作独立训练次数。[原文对照](../directions/qec/SIVAK_PAIRS_COMPARISON.md) · [逐项结果](../directions/qec/results/sivak-pairs-20261215/comparison.csv)

## Lahiri 与 Marquardt 表 I 的逻辑位串

起初把翻转支撑和读出算符一起移动，得到不变的读数，却遗漏了固定逻辑基的情形。补做固定基对照，逐个确认稳定子行集合不变后，72 个偏移产生了 36 种读数。允许重排时用等重条件找候选，再输出明确的重排作验证。原位序的差异仍保留。[原文对照](../directions/qec/LAHIRI_GROSS_BASIS_COMPARISON.md) · [逐项结果](../directions/qec/results/lahiri-gross-basis-20261215/comparison.csv)

## AtomMovr 图 5d 的装载与重排

两个物种在同一位点互斥，不能相乘两个独立尾概率。先按总装载数做条件求和，再用三项分布独立复算。保留全部尝试作分母，另列数量足够时的失败。这样才能看见分区布局 339 次足量却只有 338 次成功的例外。[原文对照](../directions/rearrangement/ATOMMOVR_SUPPLY_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/atommovr-supply-20261215/comparison.csv)

## Peters 等修订图 4c 的仿射策略

每个策略先按幸存人数池化，再让两侧使用同一组训练种子索引。五个种子可枚举全部 3,125 种有放回抽法，避免把有限抽样波动误认作曲线差异。独立随机流的临界值不能直接归到原脚本，另取原归档逐点容限对照。[原文对照](../directions/control/PETERS_AFFINE_COMPARISON.md) · [逐项结果](../directions/control/results/peters-affine-20261215/comparison.csv)

## Anteneh 等图 10 的边界误差

两幅热图采用不同的 RMSE 分母，原色阶不能直接比较。先分别换算上下界，再传播到均值差。两侧读数误差都放宽到 0.0125 时，高失谐边有 16 种累积厚度无法区分；去重边带的全部 20 种厚度仍支持贝叶斯误差较低。[原文对照](../directions/imaging-readout/ENSEMBLE_EDGES_COMPARISON.md) · [逐项结果](../directions/imaging-readout/results/ensemble-edges-20261215/comparison.csv)

## Hu 等表 1 的 BB72 解码

一个采样块中多个逻辑位可能一起出错。先按每次采样的错位数求方差。作者只有出错块数和错误位总数时，可在整数约束下求平方和的上下界。另一次排查发现，切换版本后四条流的失败计数刚好逆序。重新生成输入并逐流核对两组矩阵的摘要，确认四条流共用相同输入，因而没有合并样本。[原文对照](../directions/qec/GRAPHQEC_BAND_COMPARISON.md) · [逐项结果](../directions/qec/results/graphqec-band-20261215/comparison.csv)

## DiVincenzo 等猫码图 8 的插值

根据离散采样点作图时，先将数据换到原图坐标，再以统一规则比较折线和保形插值。图 8 仍有 89 点超差，其中 67 个集中在首段。未确认作者插值设置前，保留连续理论曲线的原始判定。[原文对照](../directions/qec/CAT_INTERPOLATION_COMPARISON.md) · [逐项结果](../directions/qec/results/cat-interpolation-20261215/comparison.csv)

## Yan 等表 1 的原子重排瓶颈

先在整数平方距离上查最小可匹配半径，再按每一步允许的最大位移换算步数。六行印刷均值均能由一组整数半径同时满足，故仅凭两个均值无法确定原初态或端点计数规则。[原文对照](../directions/rearrangement/MMH_LATTICE_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/mmh-lattice-20261215/comparison.csv)

## Li 等图 5 的矩形阵列重排

同一个种子交给不同的随机数库可能得到不同初态。初稿沿用了同分布重采样的结果，整合时改为逐格读取旧归档，并拒绝缺失或重复的试次。把供给不足与调度失败分开后，才看出 459 个曾经卡住的输入都有可行路径。[原文对照](../directions/rearrangement/PPM_RECTANGULAR_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/ppm-rectangular-20261215/comparison.csv)

## Nie 等图 3a 的四比特 GHZ 态

先按重置、动作、测量、评分的先后关系数非零测量次数。十步只包含九次有效测量。两端本征值相同可以保留已有相干，却不能放大它。无旋转时二阶矩相减曾产生伪波动，已用恒定保真度的解析极限处理。[原文对照](../directions/control/GHZ_CONDITIONAL_COMPARISON.md) · [逐项结果](../directions/control/results/ghz-conditional-20261215/comparison.csv)

## 磁光阱图 4b 的转冷时刻

比较突变响应时，按共同种子整条抽取两组轨迹。第 24 步的设定接近指令下限，原稿误写为精确到达，逐回合核对后改用事先约定的阈值。分开保存指令和带偏移的实际失谐，避免把终点接近当成全程一致。[原文对照](../directions/control/MOT_TRAJECTORIES_COMPARISON.md) · [逐项结果](../directions/control/results/mot-trajectories-20261215/comparison.csv)

## QRM 图 4 的四轮重排

仅凭原子数不能判定重排是否可行。若每次有效移动都严格增加位掩码，可倒序枚举全部状态，并用小规模独立搜索复核。该模型有 3,595 个失败初态能靠改调度填满，另有 154 个初态供给充足却不可达。[原文对照](../directions/rearrangement/QRM_REACHABLE_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/qrm-reachable-20261215/comparison.csv)

## Mills 等第 4 节的自适应编译

分别计算每个种子的均值，再注明中位数是否合并了各个种子的样本。去重以后才查重复种子会漏检，已改为检查原列表并逐组排除重叠。规则只从验证集的输入门数确定，测试集有 4 个低 Rz 数电路，外推集没有，因而外推没有收益。[原文对照](../directions/compilation/ADAPTIVE_REPLAY_COMPARISON.md) · [逐项结果](../directions/compilation/results/adaptive-replay-20261215/comparison.csv)

## 自适应解码表 1 的平稳噪声

初稿把一行错误指令中用 ^ 分隔的分量独立采样，导致理论下界高于实测错误率。改为整行一次触发、重复位异或，分解前后的全分布解一致。再从电路生成同一批窗口，逐种子核对已有摘要和 MWPM 错误计数。[原文对照](../directions/qec/CMDA_FAULTS_COMPARISON.md) · [逐项结果](../directions/qec/results/cmda-faults-20261215/comparison.csv)

## 一维原子重排表 3 的最短步数

同一条初态的最短路径才给出该条初态的下界。初稿用总体与样本之差推测调度漏解，逐条核对 8,000 个初态后发现可达性和最短步数全部一致，已撤回该归因。小规模穷举所有状态，独立检查组合计数。[原文对照](../directions/rearrangement/PPO_EXACT_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/ppo-exact-20261215/comparison.csv)

## Tetris 图 3 的三条虚线

先分开读散点和拟合线，再检验拟合一阶条件。三参数偏置幂律的残差至少需变号三次才能在正权重下形成非零残差的内点驻点。满足条件不能确定作者权重，读图误差也应加入变号敏感性分析。[原文对照](../directions/rearrangement/TETRIS_FIT_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/tetris-fit-20261215/comparison.csv)

## 原子分配表 1 的最优标签

先固定首解，再将整数代价乘以位置数加一，另加与首解相同的标签数作为次级目标。穷举小阵列验证后，再用于大阵列。即使总代价一样，两个解的单位置准确率也可能相差很大。[原文对照](../directions/rearrangement/CNN_LABEL_TIES_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/cnn-label-ties-20261215/comparison.csv)

## 图像重建亮度的归一化偏差

比较相对误差的平方之前，要统一分母，并核对归一化系数实际采用的精度。缩放接近一时，单靠两次误差很难恢复平行分量。用原始向量点积复查后，确认 16×16 组的残差几乎全在正交方向。[原文对照](../directions/imaging-readout/PROJECTION_ROUNDING_COMPARISON.md) · [逐项结果](../directions/imaging-readout/results/projection-rounding-20261215/comparison.csv)

## SNAP 脉冲蒸馏与同宽微调

此前用未微调的同宽基线判断论文中的微调比较，漏掉了决定排名的一步。先核对 1,000 个角度和 32,000 个脉冲系数，确认模型重建无漂移。补上 10 轮物理微调后排序反转，旧报告已更正。[原文对照](../directions/control/SNAP_MATCHED_COMPARISON.md) · [逐项结果](../directions/control/results/snap-matched-20261215/comparison.csv)

## Bluvstein 等 ED8a 的解码设置

新采样先逐电路检查哈希，再把同一批检测事件同时交给两种解码器。d3/d5 的端点趋势随构图改变。选用更接近原图的一支会掩盖配置的不确定性，应保留预定主结果，同时报告每种解码器单独出错的样本数。[原文对照](../directions/qec/ED8A_ROUNDS_COMPARISON.md) · [逐项结果](../directions/qec/results/ed8a-rounds-20261215/comparison.csv)

## RLIonS 表 II 的最优步数差距

对重复重排的结果，先按每题的抽取次数恢复整数事件。10 秒档没有超过两步的事件，仍不能保证永不超过两步。在固定归档和独立重排的条件下，以各题零事件概率的乘积求平均事件率上界，无须假定各题同分布。[原文对照](../directions/compilation/RLIONS_GAPS_COMPARISON.md) · [逐项结果](../directions/compilation/results/rlions-gaps-20261215/comparison.csv)

## 全息光镊图 3 的相位误差

同一输入有三路预测时，抽样必须保留完整的三元组。相位投影带来的平均变化区间跨零，教师相对 CNN 的差距却覆盖所有样本。按样本分别求包裹相位差的标准差再平均，避免把光镊合池改变权重。[原文对照](../directions/rearrangement/HOLOGRAM_PHASE_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/hologram-phase-20261215/comparison.csv)

## Colmenarez 等的表面码逻辑加态

换到逻辑加态后，末轮 X 基读出在三种方案中都出现。改查编码阶段的 Z 基测量后，30 种设计都与表 1 一致。原图一条折线省略了中间点，按独立标记和误差棒读数，再把跨面板重复的测量编码基线合并，避免多算。[原文对照](../directions/qec/COLMENAREZ_PLUS_COMPARISON.md) · [逐项结果](../directions/qec/results/colmenarez-plus-20261215/comparison.csv)

## Bennett 等的四态制备成本

继续增加优化次数前，先给平均成本求解析下界，并构造能达到下界的系综。若所有成员都在印刷区间内，均值也应在区间内。本例下界已超过上端，排除了搜索预算不足这一解释。不能由平均下界推出每一个成员的下界。[原文对照](../directions/qec/BDSW_FORMATION_COMPARISON.md) · [逐项结果](../directions/qec/results/bdsw-formation-20261215/comparison.csv)

## Deutsch 等的纯化收敛边界

直接计算四个概率时，即使保留 220 位精度，13 个边界输入中仍有 8 个错误越界达标。将到分界面的距离作为独立变量，按精确恒等式更新，边界不再漂移。内点用直接高精度迭代核对首次达标轮次。[原文对照](../directions/qec/DEJMPS_BOUNDARY_COMPARISON.md) · [逐项结果](../directions/qec/results/dejmps-boundary-20261215/comparison.csv)

## Winklmann 等的原子检测阈值

重算高斯分类阈值时，方差不同时可能有两个交点。先在两个交点及恒判类别中按先验选出总误差最小者，再分别比较误报和漏报。重算吻合已有代码，低剂量下的方差仍与论文拟合相差较大。[原文对照](../directions/imaging-readout/FISHER_CURVES_COMPARISON.md) · [逐项结果](../directions/imaging-readout/results/fisher-curves-20261215/comparison.csv)

## AtomMovr 图 5e 的重排时间

找两种方法的时间交叉点时，先限制在共同有成功试次的区间。某一方零成功时，均时无定义，补零或跨缺口连线都可能造出交叉。水平条纹两次交叉中，只有第二次换了采样区间。[原文对照](../directions/rearrangement/ATOMMOVR_TIME_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/atommovr-time-20261215/comparison.csv)

## Kimble 等图 4 的固定角压缩

数值优化只给出一个可行上界。先选择支撑点，再用有理权重给出所有固定协方差都必须满足的下界，同时逐点检查达到上界的矩阵。本例把两界的间隔缩小到 2.49×10⁻²⁴ 以内，排除了搜索精度不足的解释。[原文对照](../directions/control/QND_MINIMAX_COMPARISON.md) · [逐项结果](../directions/control/results/qnd-minimax-20261215/comparison.csv)

## 鲁棒量子门图 16 的脉冲响应

原图路径含三次贝塞尔段。按目标横坐标反解参数后再读纵坐标，避免把控制点当样本。零失谐 7/8 点吻合，但整段只有 209/808 点吻合。翻转纵向分量符号能减小部分差异，未消除误差，原公式下的判定保持不变。[原文对照](../directions/control/ROBUST_RESPONSE_COMPARISON.md) · [逐项结果](../directions/control/results/robust-response-20261215/comparison.csv)

## Meier 等四比特码的蒸馏成本

只在原曲线顶点自身的误差目标上找最优，会漏掉两个顶点之间更便宜的方案。对固定输入，按未舍入错误率拆分连续目标范围，再用成本下界剪枝。原方案库不可行的区间单独计数，避免给不存在的基线计算节省率。[原文对照](../directions/qec/MEK_ENVELOPE_COMPARISON.md) · [逐项结果](../directions/qec/results/mek-envelope-20261215/comparison.csv)

## Birnbaum 等光子阻塞谱的外翼

在反聚束区，叠加独立泊松背景只能把二阶关联从下方推近 1。先判断变化方向，再求背景强度与透射允许区间的交集。背景有限时无法达到或穿过 1，这个边界已加入测试。[原文对照](../directions/control/BIRNBAUM_WINGS_COMPARISON.md) · [逐项结果](../directions/control/results/birnbaum-wings-20261215/comparison.csv)

## Zhang 等图 8 与图 10 的共同参数

此前只扫了 701 个离散取值，无法排除网格之间的解。这次先消去带宽约束，保留转换系数的整个必要区间，再把各点增益的半线宽向外传播。两个功率点的带宽允许区间已经分开，无需再细分。[原文对照](../directions/control/ZHANG_CONTINUOUS_COMPARISON.md) · [逐项结果](../directions/control/results/zhang-continuous-20261215/comparison.csv)

## Wang 等 Tetris 图 3 的初始装载

先按每个阵列的格数与目标数计算初始不足率，再分辨统计单位。允许重抽一次时，原先沿用各规模相同的权重，忽略了较难规模的额外尝试。改为按期望尝试数加权，得到 1.3775%，按最终任务数则为 0.0296%。卷积转到对数域，避免将极小概率误作零，另用整数计数与 50 位十进制复核。[原文对照](../directions/rearrangement/TETRIS_SUPPLY_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/tetris-supply-20261215/comparison.csv)

## Nie 等四比特 GHZ 态的无反馈上界

有限条预定动作的结果无法给出全局上界。将完整测量记录积分掉后，集体退相干等价于带共同随机相位的局域酉混合，乘积初态保持可分。用 Schmidt 系数给出界，再给出等号成立的序列。反馈和后选择都要单独处理。[原文对照](../directions/control/GHZ_OPEN_LOOP_COMPARISON.md) · [逐项结果](../directions/control/results/ghz-open-loop-20261215/comparison.csv)

## QRM 的并行搬运顺序

调度可达性取决于一次指令能选择哪些线。同一槽位对全部行或列生效时，单象限有 63,805 个可达状态。若允许单条线单独运作，上限再增 880 个。独立调度时才能把单象限概率直接取四次方。[原文对照](../directions/rearrangement/QRM_PARALLEL_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/qrm-parallel-20261215/comparison.csv)

## 一维光镊重排表 3 的 A* 基线

先用反向广度优先搜索核对十位点全部 1,024 个状态，再用精确剩余代价引导搜索。总代价相同时优先展开深层节点，逐条回放动作。分开记录无解、超预算和已到达的回合，避免把无解当作零成本成功。[原文对照](../directions/rearrangement/PPO_ASTAR_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/ppo-astar-20261215/comparison.csv)

## Duan 与 Kimble 光子门图 2 的共同衰减率

损耗随衰减率只在有限区间严格递增，不能把二分法外推到全部正值。先用两个耦合强度的带内能量和大衰减尾界排除其余范围，再把损耗允许区间向外取整，用带外最坏相位给出保真度下界。[原文对照](../directions/control/CPF_JOINT_COMPARISON.md) · [逐项结果](../directions/control/results/cpf-joint-20261215/comparison.csv)

## Duan、Wang 与 Kimble 图 3D 的四组相位

各点分开达标不意味着同一组相位可以解释整条曲线。把四个结果作为一个向量，用分离不等式排除任意共同混合。首次浮点解归一后略微越界，改为向内搜索并按原容差用有理数核对。[原文对照](../directions/control/NEUTRAL_PHASES_COMPARISON.md) · [逐项结果](../directions/control/results/neutral-phases-20261215/comparison.csv)

## DiVincenzo 等猫码图 8 的作图坐标

先对齐源图作图整数，再分开检查占位与正率。占位对应的图坐标从 19087.4 取整为 19087，反算物理率出现微小差别。沿用未取整首个正率划分首段，避免改变分组。[原文对照](../directions/qec/CAT_STROKES_COMPARISON.md) · [逐项结果](../directions/qec/results/cat-strokes-20261215/comparison.csv)

## Bennett 等纠缠纯化图 1 的对数边界

对数轴的零坐标对应有限产率。首版把零净率当作图框底边，按纵轴反变换查出应求净率 0.001 的根。修正后横坐标误差为 0.000563，保留连续模型和独立网格的失败点。[原文对照](../directions/qec/BBPSSW_SEGMENTS_COMPARISON.md) · [逐项结果](../directions/qec/results/bbpssw-segments-20261215/comparison.csv)

## Yan 等 MMH 表 1 的两阶段分配

先证明瓶颈半径最小，再检查每条允许边的对偶不等式、分配边取等和未用源的势为零。检验中故意破坏最后一项就会出现对偶间隙。最优费用相同仍可能对应不同的搬运路径。[原文对照](../directions/rearrangement/MMH_COST_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/mmh-cost-20261215/comparison.csv)

## 快速组装图 3 的装载条件

把平均供给等于需求误当成单例门槛，会遗漏低装载率下仍可成功的少数样本。用二项尾保留稀有事件，再按供给充足重算空邻域概率。50% 装载时最大距离的下界从无条件局部统计的 1.92 降至 1.50。已撤去用局部距离方差排除匹配结果的判断。[原文对照](../directions/rearrangement/FAST_LOADING_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/fast-loading-20261215/comparison.csv)

## Meier、Eastin 与 Knill 图 6 的连续输入

用旧离散结果提出候选，再按向外舍入区间逐一证明原库方案不可行或更贵。测试曾误用 A 的接受率公式，有理数对照发现后改按 10 输入的模式权重计数。每个输入存在可改进目标，不能推断所有目标都有改进。[原文对照](../directions/qec/MEK_CONTINUUM_COMPARISON.md) · [逐项结果](../directions/qec/results/mek-continuum-20261215/comparison.csv)

## 鲁棒量子门图 16 的 Ramsey 频带

图 4 与图 16 的门槛不同。按图注分别记录，直接用灰线中心与半宽核对含零连通区间。用四种相位的复矩阵乘法核对双脉冲最大转移率，另报 1 MHz 稀网格的反推结果，避免把上图线宽传播当作下图独立观测。[原文对照](../directions/control/ROBUST_RAMSEY_COMPARISON.md) · [逐项结果](../directions/control/results/robust-ramsey-20261215/comparison.csv)

## Deutsch 等纠缠纯化式 (10) 的收敛条件

沿用 Macchiavello 后续证明的二次函数，检查单步取等时第二步是否严格增大。测试初稿误将分界面纳入严格增加的范围，已按恒等式分开。用 2A−1 单独递推，防止反复相减使边界误判为达标。旧版诊断中把最小增长因子初始化为 1 会截去大于 1 的结果，改用正无穷并保留更多位数。[原文对照](../directions/qec/DEJMPS_CONVERGENCE_COMPARISON.md) · [逐项结果](../directions/qec/results/dejmps-convergence-20261215/comparison.csv)

## W 态图 11、12 的输出端损耗与方差下界

纯态搜索得到的可行上界高于原图时，不能据此排除模型。按单激发概率重加权混合分量，先给出每个投影的凹上界，再用完整乘积态达到它。四条路径在归一后等价，不能把 10 个独立偏差算成 40 个。[原文对照](../directions/control/W_OUTPUT_COMPARISON.md) · [逐项结果](../directions/control/results/w-output-20261215/comparison.csv)

## Li 等图 5 的方形源重排

把旧调度失败的原始占据逐个交给保序构造，并独立回放整步和半步。该例全部 464 个旧死锁或超时输入都有可行路径。比较性能时须注明成功子集已改变。[原文对照](../directions/rearrangement/PPM_SQUARE_COMPARISON.md) · [逐项结果](../directions/rearrangement/results/ppm-square-20261215/comparison.csv)

## Winklmann 等图 5 的方差与阈值联合对照

式 (10) 排印的误差函数分子未扣除占据均值，照式计算的漏报率会超过 1/2。按正文的高斯模型扣除均值后，拟合与 8 个漏报标记吻合。把两个近似拟合联立，先用函数极小值查无解区，再枚举两支并比较交点与端点。初稿误以为只替换占据方差能缩小差距，逐点重算发现高剂量下恰好相反。[原文对照](../directions/imaging-readout/FISHER_JOINT_COMPARISON.md) · [逐项结果](../directions/imaging-readout/results/fisher-joint-20261215/comparison.csv)

## 只有一条噪声曲线偏离时，怎样查公式

[干涉仪图 4](../directions/control/QND_OPTICS_COMPARISON.md)的纵轴是相对于固定参考频率的振幅。把当地 SQL 换算为 γ 处的 SQL 后，五条实线 195 点全部达标。固定角虚线在最低点附近接近原图，在两侧却系统偏高。将式 (52) 的双曲函数改写为压缩和反压缩两个方向上的方差投影，101 点结果一致，仍有 87 点超差。应保留这条差异。计算滤波参数时，初稿注释混淆了失谐的单位，已按式中各腔自身半宽更正。用两个边带的相位还原角度，按模 π 计算的最大差小于 10⁻¹⁵ rad。[分曲线结果](../directions/control/results/qnd-optics-20261215/metrics.json)

## 共振强度能否同时解释失谐扫描

[单原子激光图 8d](../directions/control/BOOZER_LASER_COMPARISON.md)的 100 是纵轴中间刻度。按 90 到 110 的刻度读出 R≈98.46，用短腔极限反推标准腔长的 κ/(2π)≈4.0 MHz。只改衰减率便能对齐图 7、8，但[图 10](../directions/control/results/boozer-laser-20261215/detuning.png)仍缺双峰。检查旋转系中两耦合态的能量后，给腔和原子同时加泵浦失谐，双峰才出现。保留原文 4.2 MHz，并把两种速率和两种失谐写法交叉比较，就能看出哪些差距来自速率，哪些来自失谐。原图半经典曲线终止的地方停止比较，保留其后的仿真值和空白参照栏。[逐点差值](../directions/control/results/boozer-laser-20261215/comparison.csv)

## 一条损失曲线能否确定衰减率

[光子门图 2c](../directions/control/PHOTONIC_CPF_COMPARISON.md)在 g/κ=3 处读出 0.05409。按激发态振幅以 γₛ/2 衰减计算，反射振幅减少 0.05407，而损失概率是 0.10522。反射概率与损失通道的积分之和才是 1。把衰减系数改为 γₛ/4 后，损失概率也能对上图 2c 的五点，但[同一设定下的图 2b](../directions/control/results/photonic-cpf-20261214/comparison.csv)仍只有一点达标。两种解释都保留为事后分析。

时间分箱初稿在截断时刻把驱动末值带入了尾部的第一个梯形。按左右极限分段后，细网格上的保真度与损失概率变化均小于 4×10⁻¹⁰。再用频域传递函数独立计算，确认截断误差解释不了原图差距。[各分支的尾部与能量收支](../directions/control/results/photonic-cpf-20261214/branches.csv)

## 为什么有些边界偏差无法靠增加搜索次数解决

[W 态图 11](../directions/control/W_STATE_COMPARISON.md)在 R=0.4 时读出 0.15449。把两块张量积直接展开，得到满足 q 与 R 的态，方差只有 0.10319。这一可行值已低于原图的容差下限。保持同一光路再优化，只能让最小值相同或更低。改查[衰减器位置与归一方式](../directions/control/results/w-state-20261214/loss.csv)，输入端损耗能解释图 11 的全部点，在图 12 仍有 8 个点超差。

另一处易错点是混合后筛选单激发。初版抽样用目标 q 做归一，无法独立检验构造出的 q。现改用实际概率，以 wᵢqᵢ 加权合并投影，另用密度矩阵复算。图 5、6 的低方差混态集中在纯态曲线第一个零点之后。求出相同投影对应的两个根并混合，两根之间也能得到零方差。原图采样止于第一个零点之前，故这些混态不推翻图上读数。[分支和可行态](../directions/control/results/w-state-20261214/metrics.json)

## 波形吻合时，怎样查门保真度和光子损失

[中性原子门图 3](../directions/control/NEUTRAL_GATES_COMPARISON.md)的五条波形按峰值归一后均吻合，但原图输入的平方积分约为 0.2054，不能从归一波形读出透过率。我们保留原振幅，用全零分支的有符号重叠和其余分支的理想值算出[保真度上界](../directions/control/results/neutral-gates-20261214/curves.csv)。图 3B 的八个值都超过这一约定下的上界。全零分支与原子无耦合，所以继续调 g 无法补上差距。从图 3A 的两条绝对值曲线积分也能估计差距，但相位未知，不能把估计当成精确值。

初次用步长 0.05 和 0.025 时，半衰减率下的 11 分支在 κt≈1.775 处相差 1.061×10⁻⁶。将两套模型都改用 0.025 和 0.0125，最大变化降到 3.24×10⁻⁷ 以下，仍按原定 10⁻⁶ 判断。[数值误差](../directions/control/results/neutral-gates-20261214/metrics.json)已不足以解释损失的系统偏差。把振幅衰减 a 换算成布居衰减 2a，发现正文和所引方法文献的写法相差一倍。后者能对齐图 3C 的 48 个损失点，仍无法确认作者实际采用哪种定义。

## 为什么总成功率对了，每种偏振的概率却不同

[Duan 和 Kimble 的两组算例](../directions/control/DUAN_COMPARISON.md)要先保留恰好 N 次点击的事件。阈值探测器在同一路径只记一次，筛选后每条路径只能用一次。用 2 个原子、1 个脉冲就能看出差别。只要两个探测器都点击，必为一横一竖。把[分组计数](../directions/control/results/duan-20261214/paths.csv)分别与固定偏振数的组合公式及含损失的穷举比较，三者一致。原文的二项分布仍给两端非零概率。遇到类似筛选时，应先按类别算联合概率，再检查哪些类别能计入目标。5 个原子的总成功率舍入后符合正文的纠缠概率，但总数含可分态，不能据此判为达标。

初次整理第 4 页时，我们把光子旋转 R 和激发算符 P 的非对角项符号同时抄反，相当于两者的相位都加了 π，内部比较仍然通过。逐项回看正式版和预印本后已修正，加入[矩阵元素和混合读出测试](../directions/control/tests/test_duan_dicke.py)。修正后仍有一处约定差异。按 P 设计复系数目标，将同一相位用于 R 会得到共轭系数。给 R 取反相位才能恢复目标。[结果表](../directions/control/results/duan-20261214/states.csv)保留两套设定。

## 为什么传态曲线只有一列突然偏离

[连续变量传态与贝尔不等式](../directions/control/DOMAINS_COMPARISON.md)的预印本只有图 1–4。对照正式版发现附录还有图 5。图 4 的横坐标接近饱和时，按横坐标反解会放大误差。按同一压缩量配对保真度和 CHSH 关联量，换回图面单位后投影到相邻线段，把网格从 4,001 点减半，距离变化仍小于 0.033 个绘图单位。数值二分得到的最优位移与独立驻点公式也一致。

图 5b 首次取点时，x=714 的距离达到 19.92 像素。回看位图，y=657–663 是连着边框的短刻度，真正的曲线在 y=682–685。对整幅子图从 y=665 开始读取，并处理图 5c 的下缘刻度和图 5b 的单像素断笔。保留原采样列和 3 像素容差，[648 次比较](../directions/control/results/domains-20261214/curves.csv)的最大距离降至 2.195 像素。上下两支有 126 列无法分开，共能分辨 522 个线心。[回归测试](../directions/control/tests/test_domains.py)覆盖了刻度、断笔、重合线条和超差判定。

## 连续变量光路的阈值为何与正文末位不同

[密集编码](../directions/control/DENSE_CODING_COMPARISON.md)中，相位和测量端口必须配套。在 r=1、位移方差为 1 时，只换一处会把互信息从 2.126928 降到 0.126928。用[九组积分和端口对照](../directions/control/results/dense-coding-20261214/integrals.csv)确认符号后再求交点。50 位精度二分也给出 n=1.883486。先舍入 r 再回代，才会把 n 的第三位小数从 3 变成 4。正文没有写舍入顺序，保留[直接求根的差值](../directions/control/results/dense-coding-20261214/metrics.json)。

[宽带传态](../directions/control/BROADBAND_COMPARISON.md)的直接通道最初只计算了最终闭式，无法独立发现噪声项遗漏。改为先约去临界点的公共因子，再累加独立真空模的方差。交换通道另从四路振幅数值优化增益。图 5–7 的 974 个量子曲线点都吻合，但[连续带宽](../directions/control/results/broadband-20261214/text.csv)有 9 个超差。取双边全宽时，单边步长 0.1 会使带宽按 0.2 递增。[阈值两侧的数值](../directions/control/results/broadband-20261214/grid.csv)说明这一规则能重现正文全部带宽，原文是否采用此规则仍不清楚。

## 公式、电路与原图给出不同结果时该信哪一个？

**先用能暴露差异的输入。** [Bennett 等的递推](../directions/qec/BDSW_HASHING_COMPARISON.md)初版把 Bell 分量配错了。各向同性输入下有两项相等，只核对第一轮保真度看不出错误。改用非对称分布逐项与密度矩阵计算比较，修正配对并保留各轮的完整分布。每轮两对输入至多产生一对输出，存留比例是成功概率的一半，累计存留比例后再比较切换到 hashing 的净产率。图 7–9 的 731 个有效点全部吻合。

**从电路独立读出矩阵。** [同篇图 18](../directions/qec/BDSW_FIVE_COMPARISON.md)是二元仿射变换。输入全零得到偏移，逐个置位再消去偏移，发现式 (77) 第二列有两处与电路不同。初版程序遇到同一测量有多种恢复操作就中断。现在保留所有候选，分别统计表 3 的末态吻合数和无歧义恢复数。原矩阵的两项计数为 14 和 12，电路均为 16。移动一位贡献可以解释所有差异，尚无作者勘误，原矩阵仍保留。

**把计算误差和读图误差分开。** [猫码表 I 和注 36](../directions/qec/CAT_CAPACITY_COMPARISON.md)用综合征分组求和，再用有序枚举复算内 3 外 5 的阈值。两种计算都得到约 0.809748，和原文 0.81112 仍有差异。图 8 在零率附近几乎竖直，同一横坐标下的纵差会放大横向读数误差。按原图两轴的缩放计算点到理论曲线的最近距离，仍有 245 个点超出半线宽。此方法只度量图形吻合程度，不能改变表格数字的精度要求。

**按论文的量词验收。** [四态制备](../directions/qec/BDSW_HASHING_COMPARISON.md)要求每个纯态都约为 0.117 ebit。初版只比较均值，还在预定优化后多做了一次细化。现已去掉额外步骤，按原预算重跑并逐态报告。四个态与解析最低均值都很接近，却都超出正文的预设区间。若解析下界已高于区间上限，就无法让每个态同时达标。此时先核实数字精度和约束，增加迭代无助于消除差值。

**码空间相同还要查逻辑标签。** [五比特码](../directions/qec/BDSW_FIVE_COMPARISON.md)的两列在共同相位下与原文相差 0.25，而投影矩阵只差约 6×10⁻¹⁷。查两组基矢的重叠矩阵，发现逻辑 0 和 1 互换。分别保留标签、子空间和纠错条件的结果。再用复矩阵逐错传递两个逻辑振幅，发现表 1 与式 (73) 的 X、Z 顺序会改变实际恢复数。仅查二元测量能否区分输入，发现不了这个差异。

**先固定门的计数方式。** [五对电路搜索](../directions/qec/results/bdsw-search-20261214/metrics.json)把一次抽到的复合操作计作一步。精确搜索所得 9 步电路若拆开两个复合操作就有 11 步。没有原门序，不能仅凭计数相等认定两条电路一致。精确搜索也不能替代同一预算下随机抽样得到的 31 步结果。

**随机搜索要说明可能漏掉什么。** [短码搜索](../directions/qec/results/cat-search-20261214/profiles.csv)命中了 56 组中的 55 组，恰好漏了阈值最低的一组。按实际抽样的稳定子空间数计算，五比特抽 4,096 次漏掉局部旋转猫码族的概率仍有 28.03%。保留原预算下的结果，把穷举单列。跨码长比较时，条件熵最低和每比特传输率最高还会给出不同的答案。

**先确认哪些标签可以交换。** 初版测试把交换 X 和 Z 后的逻辑陪集按原顺序比较，误报计数变化。逐项检查发现只是参考错误和逻辑基改变。现已在[测试](../directions/qec/tests/test_cat_monte_carlo.py)中先对每个综合征内的四条重量多项式排序，再对综合征排序。此法适用于条件熵，比较具体逻辑门时仍要保留标签。另用[物理 Pauli 计数](../directions/qec/results/cat-search-20261214/metrics.json)逐重量核对两个 15 比特码，阈值与分层法一致，内 3 外 5 仍与原文不符。

**先找采样位置，再判断连线的影响。** [猫码图 8](../directions/qec/CAT_CAPACITY_COMPARISON.md)的实线同时包含分段端点和段内顶点。用一条实线推测保真度每隔 0.0001 采样，四条实线共 202 个正传输率端点都落在预测位置的半线宽内。原先超差的 245 个点中，196 个低于各自曲线的首个正传输率样本。改用对数轴上的折线后，199 个点回到半线宽内，另有 89 个点由吻合变为超差。[逐点对照](../directions/qec/results/cat-capacity-20261214/sampling.csv)说明连线能解释部分差异。原始工作簿缺失，保留连续曲线的判定。

**先确定映射适用的输入，再统计误差。** [Bennett 等表 4 和附录](../directions/qec/BDSW_HASHING_COMPARISON.md)中，表 1 省略的相位会影响非对角元。保留复振幅后，用矩阵单位逐个比较旋转平均。初版把非对角输入的最大误差 1/3 混进了只适用于对角输入的式 (102)、(103)。核对四个对角投影与汇总误差发现矛盾，已将额外 12 个输入分列在[逐项结果](../directions/qec/results/bdsw-hashing-20261214/tables.json)。同篇 5/8 算例的产率只比下界高约 5.49×10⁻⁸，用整数权重和高精度熵复核不等式，制备成本的约数则仍按原定末位容差计为超差。

**检验一个未舍入参数能否同时解释正文和整条曲线。** [Takeno 等图 3](../directions/control/TAKENO_OPO_COMPARISON.md)的标称角 3.9° 算出的无损极限低了 0.013703 dB。在角频率约定下，逐点反解两条曲线允许的角度区间，再与正文数值和角度的取整范围求交，得到 3.907872°–3.916805°。小角近似也能单独解释正文。两种解释尚不能区分，保留标称值的原始偏差。见[各角度的区间和独立极小值](../directions/control/results/takeno-opo-20261214/metrics.json)。

**同一组曲线共用同一套物理约定。** [Takeno 等图 3](../directions/control/TAKENO_OPO_COMPARISON.md)按印刷式代入普通频率只有 78/588 点通过，统一换成角频率后全部通过。图 4 的黑线还取决于寻优时是否同时改变损耗，沿实际泵浦扫描路径优化后从 126/200 提高到 200/200。这里保留了印刷式和追加解释。[Zhang 等图 15](../directions/control/ZHANG_TELEPORT_COMPARISON.md)用探测后增益时只有 11/189 点通过，改用探测前增益后 189 点全部通过。图 19 的方块和三角各自能吻合，但需要不同的参考面或可见度，不能拼成整图达标。

## 怎样上网找复现材料

**一次查一行表或一条曲线。** 先写下“谁生成了什么输入，谁用什么规则把它算成图里的数”。一篇论文可能同时引用别人的数字、借别人的方案重新评分、从头运行自己的算法。三者对应的原件往往在不同地方。把已存论文、代码版本、输入和旧结果放回这条计算过程，只为缺失或不符的环节补查。

### 从缺的那一步决定查什么

| 遇到的情况 | 下一次搜索换什么线索 | 找到后先看什么 |
| --- | --- | --- |
| 只有图，想找原值 | 对照正式版与预印本的图号和图注，查期刊附件、论文源包、数据和代码声明。用 `pdfinfo -url paper.pdf` 读出藏在“here”或项目名下的链接。 | 找画这条线的语句，往回追到加载的文件、筛选条件和单位。原图有数据点和拟合线时分别对照。 |
| 方法名相同，基线对不上 | 先看表头、来源列和脚注。顺着引文查原论文的数据声明、仓库和版本 DOI。若本文重新计分，同时查本文附录和评分函数。 | 明确哪些是照引的数字，哪些是原方案在新模型下算出的数。引用方可能换了噪声、时间单位、门集或分母。 |
| 按标题只搜到论文清单 | 在 GitHub 仓库搜索中依次试 `"论文全名" in:name,description,readme`、`"不带 v2 的 arXiv 号" in:readme`、`"论文 DOI" in:readme`。再查作者主页、实验室项目和组织仓库。网页或代码搜索用方法名搭配附录里的独特函数、文件名。 | 打开发行版和实际目录。找产生该图的命令、输入和配置。书目、演示、通用算法库各自能帮到哪一步就写到哪一步。 |
| 论文没链到数据 | 查 DataCite 论文记录的 `relatedIdentifiers`，再反查哪些数据集引用了这篇论文的 DOI。换题名关键词和作者搜索，检查机构库与期刊补充。 | 区分指向整个项目的 DOI 和某次发布的 DOI。按本文所用版本找输入，保留原始路径与许可。 |
| 数据页返回 403，链接 404，或仓库少了文件 | 403 只说明本次访问受限。404 先查新地址。对曾公开的材料，按记录页 URL 前缀查公共存档，把记录页和文件快照分别找出。仓库缺文件就翻标签、历史路径、发布附件和生成脚本。 | 用记录页核对文件名、字节数和发布的摘要值。只有页面时不能当作已拿到文件。近名文件先列为候选，检查内容再决定用途。 |
| 已有实现，仍有几项偏差 | 把第一个分歧变成查词，例如“输入文件名 + 版本”“评分函数名 + 单位”。查该领域常见做法及另一份可运行实现，找出两种解释预测不同的情况。 | 固定输入，只换一个约定，重算原指标和能区分两者的中间量。常用做法可以提出假设，采用哪一种要看论文、原件和实际结果。 |

把下面的题名、编号和 DOI 换成目标论文的信息即可。遇到方法名不统一，把论文中的术语换成领域常用说法，再配上能区分实现的细节。例如，查“反馈是否占一层”时，可分别搜 `"Pauli frame" "circuit depth"` 和 `"feedforward" "measurement latency"`。把找到的计时规则用到同一条线路上，挑一处必须等待读数的操作来比较。[三种计时在同一电路上的结果](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#图-5-如何区分三种计时)

| 要找的东西 | 可照着改的检索式 |
| --- | --- |
| 题名出现在仓库说明里 | [`"Agentic AI for Discovering Fault-Tolerant Quantum Circuits" in:name,description,readme`](https://github.com/search?q=%22Agentic+AI+for+Discovering+Fault-Tolerant+Quantum+Circuits%22+in%3Aname%2Cdescription%2Creadme&type=repositories)，再换 `"2611.18504" in:readme` 或 `"test_build_circuit" "Steane"` |
| 数据集反向指向论文 | [DataCite 按关联 DOI 反查](https://api.datacite.org/dois?query=relatedIdentifiers.relatedIdentifier%3A%2210.48550%2FarXiv.2611.18504%22)，正式版 DOI 和预印本 DOI 分开查 |
| 已知数据记录下有哪些公开快照 | [按记录路径查存档](https://web.archive.org/cdx/search/cdx?url=zenodo.org%2Frecords%2F18014961&matchType=prefix&output=json&filter=statuscode%3A200)。取回[记录页](https://web.archive.org/web/20261208172152/https://zenodo.org/records/18014961)和[文件](https://web.archive.org/web/20261208172153id_/https://zenodo.org/records/18014961/files/surface_code_encodings.zip)后比对。 |

查存档时把前缀限定在目标记录，覆盖其文件子路径。上例中，`/preview/` 和 `/files/` 下的地址都以 `.zip` 结尾，都返回 HTTP 200。前者是 HTML 预览页，后者才是压缩包。先看内容类型，确认压缩包能打开，再把解包前的字节数和摘要与发布页核对。这里存档索引的 `length` 是 1,081,497，下载的[原包](../directions/qec/THIRD_PARTY.md#表面码编码电路)是 2,293,864 字节。用前者比大小会误排除正确文件。

### 怎样从公开实现找到能改变下一次仿真的材料

一次检索应能回答一个具体问题。例如“能否拿到同一策略的初始权重和测试种子”或“换掉相位损失后，振幅还准吗”。记录首次找到它的查词、文件、版本和决定采用或排除的那一步。下面四种查法在 2026 年 12 月 15 日实际用过。

1. **有作者仓库，就比较新旧版本的文件清单。** 先记下上次固定的提交，用 `git ls-remote <仓库地址> HEAD 'refs/heads/*'` 看远端分支，再读两版之间的差异。先查清单、数据、评估脚本和测试，别只看发布页。Peters 的[版本差异](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/compare/ad938ca8c7643891f7e21e0e93caba17471b89c9...af8563734883c9922476a176fb42d72713aafc60)里同时出现了 `actors.npz`、`reward_noise.npz` 和 `evaluate_reward_noise.py`，正好有策略、参照和重新仿真的入口。比较归档内部数组，旧版策略的 170 项和评估的 270 项在新版均原样保留。新版图 4c 改为摩擦曲线，旧版同号面板是冷却曲线。把版本、坐标轴和控制器放在一起辨认，才能分清哪些旧结果能复用、哪些要新算。[散粒噪声和摩擦曲线](../directions/control/PETERS_UPDATE_COMPARISON.md)
2. **搜不到题名，就换成方法和对象，再用编号交叉查。** Lin 的预印本用 Rapid，期刊改成 Parallel。GitHub 查 [`"atom" "rearrangement" neutral in:readme`](https://github.com/search?q=%22atom%22+%22rearrangement%22+neutral+in%3Areadme&type=repositories) 找到第三方实现，再查 [`"2412.14647" in:readme`](https://github.com/search?q=%222412.14647%22+in%3Areadme&type=repositories) 确认对应的论文。沿训练入口找到[实际损失函数](https://github.com/ahouharuka/ai-hologram-rearrangement/blob/b8344d0678df520e3eb45677b5177522d35ed7a0/AI/AI_10.py#L34-L55)。固定训练集、网络、初始化、批次和预算，只换这一个公式。五组相位误差都下降，三组振幅误差反而上升。单项变好时还要看代价，保留每个种子的结果。[配对训练](../directions/rearrangement/LIN_COMPLEX_COMPARISON.md)
3. **看到同名参数，核对生成它的计算。** 搜 [DEJMPS](https://github.com/search?q=DEJMPS&type=repositories) 后在第三方目录找到逐次试验，能用成功和失败两组输入反查链接参数的含义。配置写 0.5，实际输入保真度约 0.625。只看端点 1，两种定义完全一样。先试能区分解释的一行，再检查全部输入值。[六档对照](../directions/qec/DEJMPS_NETQASM_COMPARISON.md) 同样，搜索 [AlphaQubit](https://github.com/search?q=AlphaQubit&type=repositories) 后追到生成训练标签的两个采样器。固定种子后，逐条核对逻辑标签和探测事件，再用不同种子做反例。终轮一致只支持已测版本和终轮。[轨迹对照](../directions/qec/ALPHA_TRAJECTORY_COMPARISON.md)
4. **把引用和原始材料分开。** 用 [DataCite 反查 Lin 的正式 DOI](https://api.datacite.org/dois?query=relatedIdentifiers.relatedIdentifier:10.1103%2F2ym8-vs82)，四条 DinHot 记录标的是 `Cites`，不能当作作者训练集。用 `"atom" "assembly" "WGS" in:readme` 另找到[一份补充材料解读](https://github.com/gaorong77/ai-neutral-atom-rearrangement/blob/729a3ed5805c4b73eb2fe4f0550db42dc41a945d/evidence/supplement.md#L420-L495)。其中给出了通道数和损失项的线索，需回到期刊附件核实。此次附件请求返回 401，文件内容是 HTML。先检查状态码、文件头和实际页数，再把具体页码和待核公式留下。

当材料只能支持一个局部试验时，先做该试验并保留原判据。若还缺配置，把问题缩成一个图号、一个参数和一个可选的示例文件，按下文处理。后续检索从上次的提交差异、尚未确认的文件和排除理由继续。

### 用能区分假设的输入检查实现

- **沿比较项目的平级目录找另一套实验。** 搜 DEJMPS 找到的第三方仓库里还有 BBPSSW 的程序和逐次记录。对 Werner 输入，两协议单轮的成功率与保真度公式重合，靠这两个数分不清协议。应读实际门序，再换一个能区分轮次的输入。λ=0.5 时单轮预测 0.650000，再次随机化并提纯为 0.679066，归档为 0.649997。汇总数能复算均值，逐次文件另外保留配置与字段缺失情况。[单轮协议对照](../directions/qec/BBPSSW_NETQASM_COMPARISON.md)
- **查权重每次推理被用了几次。** 在解码器的例子中，表 9 的参数数目吻合，表 2 的乘加数仍偏高。沿映射函数追到时间坐标，再在卷积和线性层读输出形状，发现程序的时间层比测量轮数多一层。所有可剪层的位置数相同时，全局保留权重总数就能确定乘加量。逐层取整只影响时钟周期。按表 6 改算后前三行对上，第四行仍有差距。若不同层的复用次数不同，必须取得逐层掩码或分布，不能直接套用。[原表与计算](../directions/qec/YAN_RESOURCES_COMPARISON.md)
- **固定最优费用后，直接优化要比较的量。** 最小平方和相同的匹配，最长边可能不同。保留原地原子与多余源，在整数平方半径上二分，查前一档是否仍可达到原费用。原子在 (0,0)、(0,1)、(0,2)，目标在 (0,0)、(1,0) 时，固定已占据目标会把最长边平方从 1 提到 2，而平方和都为 2。60 个初态中有 39 个可以缩短最长边，仍不足以解释中、大尺度的差距。[逐例结果](../directions/rearrangement/MMH_TIES_COMPARISON.md)
- **用可直接代入的状态检查解析界。** 图 11 的等幅结论若照搬到图 12，R=0.1 会给出 0.189793。按实际不等幅矩阵构造的态只有 0.133592，已构成反例。重新按实际行向量构造 16 个振幅，再从概率重算方差。下界和可达上界都落入容差时，可以判断最小值在带内，仍应保留区间。[图 12 的三个例子](../directions/control/W_ASYMMETRIC_COMPARISON.md)

### 从残差定位缺失的输入或规则

- **先判断哪些量独立算出。** [AtomFlow](../directions/rearrangement/ATOMFLOW_TIMELINE_COMPARISON.md)从保存的输出恢复了论文所用规模的单次输入。22 个生成时刻用于核对输入，另算 88 个执行边界。保留文件版本、两个源文件摘要和衍生输入。检索过程见[研究方法](RESEARCH_PRACTICE.md#网上找到的实现怎样判断能不能用)。
- **放大冲突所在的接线，再从上一帧前推。** [QRM 图 6](../directions/rearrangement/QRM_PIPELINE_COMPARISON.md)初次把物理移位与消费一个槽位合并，九种解释最少都错七位。沿反相器和列缓存的两根输入线分别追到低两位，分开更新后 19 个新增位全部吻合。两帧无法确定全阵列的使能时序。
- **绘图规则要跨曲线验证。** [猫码](../directions/qec/CAT_BEZIER_COMPARISON.md)从源文件标题发现表格绘图的线索。[Bennett 图 1](../directions/qec/BBPSSW_ADAPTIVE_COMPARISON.md)从 Mathematica 文件头追查自适应连线，收紧弦误差后仍有一处端点超差。分别保留物理曲线、绘图假设、主预算与敏感性结果。
- **把解释表格的近似放回原图。** 从 [MEK 第 III 节](../directions/qec/MEK_LEADING_COMPARISON.md)的低阶展开看到 9p²。统一保留首项可解释十个印刷误差，却只通过图 5 的 313/1,085 点。初稿沿用对数图过滤条件，在这张线性图上漏了 27 个零值。按轴类型补回，精确模型 1,085 点全过。表 I 的 9.0 也须按一位小数判断。
- **同一配置要同时解释所有观测。** [Takeno 图 3](../directions/control/TAKENO_SQUARES_COMPARISON.md)从 EPS 的矩形中心读取双支，逐档求损耗区间交集。角频率下 65 和 100 mW 仍为空。[光子门图 2b](../directions/control/CPF_INPUTS_COMPARISON.md)用保真度关于原子概率的二次式求五点交集，首末两点已互斥。[单原子激光图 12](../directions/control/BOOZER_BRANCHING_COMPARISON.md)将分支与强度分开改变，24 组均只通过两个零泵浦点。
- **先核对哪些样本独立。** [Tetris](../directions/rearrangement/TETRIS_PAIRED_COMPARISON.md)在种子生成函数中查到两个布局共用初态。原计数不变，但独立假设给出的方差和尾概率需修正。[一维重排](../directions/rearrangement/PPO_SAMPLING_COMPARISON.md)分别对失败记零和固定可达样本数求概率上界。上界大时只能说未排除抽样波动。
- **下界提高不等于越过原图容差。** [W 态图 12](../directions/control/W_ORTHOGONAL_COMPARISON.md)改用同一网络的正交关系联合限制对角项和相干项。九点下界都更紧，仍无一点能排除整个读图区间。

### 从端点、分母和同一初态找差异

- [Bennett 图 1](../directions/qec/BBPSSW_DOMAIN_COMPARISON.md)的 D₀ 曾从首个正样本开始，漏画低端。源图底边为 0.001。先求可见交点再取对数，统一采样下四比特仿真通过 114/114 个顶点。12 次二分的 x=0.704948443 与 55 次的 0.704944291 需分列。复查还发现初稿在函数开头就读取顶点，虽未用来生成折线，现已移到主曲线生成后。直接连续解的旧结论和四个超差中点都保留。
- [Deutsch 图 2](../directions/qec/DEJMPS_BREEDING_COMPARISON.md)的十轮存留率不能直接和参考文献的纯对净率相除。分别算两种量，用不对称分布验证固定标签置换，才看出完整递推与 Dᴹ 的关系。共同终段只供诊断。
- [Meier 图 7](../directions/qec/MEK_SWITCHES_COMPARISON.md)把每条水平段的成本和相邻切换点反算成区间。首项能解释表格误差列，但只符合 2/13 个切换点的细坐标。初稿的横坐标差忽略了横轴递减，已按原坐标方向修正，绝对偏差和计数不变。
- [Kimble 图 4](../directions/control/QND_PHASE_COMPARISON.md)用三种写法核对压缩角和读出角。初稿两种计算没有传递非默认压缩量，固定 0.1 的对照未受影响。补了三档非默认量的测试并修正。臂腔相位与其补角给出同一条线，不能算两种独立解释。
- [Li 等图 5](../directions/rearrangement/PPM_COLUMNS_COMPARISON.md)用初态指纹确认百例包含在千例预算内，逐例重放旧调度后再算配对差。列内动态规划把静止原子也纳入次序约束，在无损矩形源上减少批次。供给不足保留在分母中。实现改变了调度，只报告本地改进。

### 先判断一项改动最多能解释多少偏差

- [Winklmann 图 10 和 11](../directions/imaging-readout/DETECTION_THRESHOLD_COMPARISON.md)。从模拟器包名查到集成示例，再由分数文件和原图的两种分母重建所有可达误报、漏报对。72 组里 56 组在这批分数上无解，单调重标分数也不会改变结果。式 (13) 后的耗时段落提示另一种 PSF 尺寸。固定图像换到 81²，光电子率靠近正文，方差只吻合 2/24 项。随后按模拟器源码、配置哈希和平台种子恢复全部图像。[全量重跑](../directions/imaging-readout/DETECTION_REPLAY_COMPARISON.md)的 1,440 张图与旧哈希逐张一致，图 10 提高到 7/24，空位占 6 项。图 6 的七个方形标记没有覆盖完整路径。查看原页才发现图例遮挡和图框裁切，已分别报告路径和可见点。表 I 的 Wiener 10 重跑后，24 个误报和漏报计数完全恢复，提供了新增参数的同输入参照。
- [Takeno 图 3](../directions/control/TAKENO_GAIN_COMPARISON.md)。100 mW 的实测增益能同时解释两支，但不能替代其余八档。将同一损耗下的两支同时放入容差带，用谱值范围排除整块不可行输入，再把剩余泵浦比投影到阈值。65 与 130 mW 已能显示角频率下的矛盾。
- [猫码图 8](../directions/qec/CAT_FLATTEN_COMPARISON.md)。实线定细分规则，虚线查端点。初版把多项式导数的最低次项错放到一次项，匀速直线的部分弧长就会算错。已用解析弧长测试修正，并让跨拐角的短划沿原折线行进。原先的 301/836 作废。即使把所有间隙填满仍有 17 点超差。
- [Lougovski 图 12](../directions/control/W_DIRECTION_COMPARISON.md)。同一方向上的对角项和相干项要一起约束。初始构造中单激发概率太低，加真空只会继续降低它。更换起点后逐态还原 16 个振幅检查概率，得到九个可行上界。下界和可达值之间的差距仍须保留。
- [Cirac 图 3](../directions/control/CIRAC_CHANNEL_COMPARISON.md)。从单激发概率与等权投影还原接收振幅实部，把接收端约化态与无跳跃投影分开算。假设丢失后接收原子都在基态时，任意相同输入分布也不够。换用其他自发辐射分支前必须确定其物理去向。

### 从局部偏差追到整张图

- [Peters 的摩擦曲线](../directions/control/PETERS_KERNELS_COMPARISON.md)。从作者入口追到共同的 FrozenActor。换 Python 和 Torch 版本仍有三例穿越对数不同，大网络的第二层按 16 行分块便恢复了三个回合。固定分块重跑 40 组，原有 83 个不同数组全部吻合。只改计算顺序适用于权重、输入和仿真环境相同的对照。仿射策略的从头训练没有这项前提。
- [五对纠错](../directions/qec/BDSW_RANDOM_COMPARISON.md)。每个随机拓扑穷举 81 种读出，再用复振幅独立回放全部单错。初版把“不超过 11 步”写成步数相同，和事先约定不符。已改为精确相等，分开报告复合 9 步、拆分 11 步。表 1 恢复 16/16，反序约定 10/16。固定保留第一对时不能只按五对任意置换去掉候选，重标记仅用于统计。
- [FAST 间距](../directions/rearrangement/FAST_SPACING_COMPARISON.md)和[实际分配](../directions/rearrangement/FAST_MATCHING_COMPARISON.md)。图 3b 的图例与图注颜色不一致，按名称和数值配对。期望下界没有排除满宽间距，但三档各 1,024 例的实际均值仍偏离图示值。复跑时临时动态库与 Python 架构不同，已在 macOS 上按运行中的 Python 选择编译目标，两份副本重算结果一致。
- [Zhang 的保真度](../directions/control/ZHANG_JOINT_COMPARISON.md)。将分母分别写成关于逆读出效率的一次式和关于探测效率平方根的二次式，保留每个点的完整区间。方块和三角各自通过的设置不同。真空测试曾多乘 1/2，已按归一化定义改正。
- [Zen 的门噪声](../directions/qec/ZEN_CHANNELS_COMPARISON.md)。先追踪单个故障的测量与逻辑结果。准备和末端 H 故障在当前指标下无影响。把两比特通道改为两条腿独立会改变总故障概率，仍不能解释原图。
- [Lougovski 的完全可分态](../directions/control/W_DUAL_COMPARISON.md)。线性解出混合权重，另在纯态等值面上移动。逐项重建振幅能检查可行性。九个上界都收紧了，仍不能证明最小值在容差带内。
- [MEK 蒸馏成本](../directions/qec/MEK_TRUNCATION_COMPARISON.md)。先算每种组合误差的最低非零阶。低于该阶的截断会给出零，无法在对数图中比较。分别对整条协议和每轮做截断，同一设置用完十行。270 种方案的最佳结果仍为 7/10。

### 从原始初态和误差棒定位差异

- [AtomMovr 图 5c](../directions/rearrangement/ATOMMOVR_PAIRS_COMPARISON.md)。开始只能确定列次序。核对固定提交的数组复制和重装分支，发现最少供应也高于最大目标。作者的错误位点数合并了空位和错物种，补录 6,000 次终态后，144 位点下 886 次失败同时涉及两类问题。只有新回放能分开这两类，旧数据没有逐格终态。
- [Fujii 与 Nakajima 图 14](../directions/control/FUJII_ESN_COMPARISON.md)。先拼接矢量图中被分段的误差棒，再按方标核对中心和颜色。正文求和的奇偶校验均差为 +0.944。去掉当前输入项后为 −0.043，误差棒仍偏宽。固定网络改用图 5 左栏窗口，标准差更接近原图，均值通过数反而减少。不能只凭通过数选择口径。
- [Duan 与 Kimble 图 2](../directions/control/CPF_SURVIVAL_COMPARISON.md)。逐支归一会改变分支间的相对权重。先保留存活振幅，再共同归一，求有理函数的端点与内部极值。主衰减条件下 T=240 的投影上限仍比容差下界低 0.001175。换归一方式没有消除冲突。
- [Braunstein 与 Kimble 图 2](../directions/control/BK_PROJECTION_COMPARISON.md)。陡坡处相邻像素间距较大。加入连续极值和边界点，双向检查两条轮廓。输入误差在加密后缩至容差内，输出仍差 68.99 像素。测试中误写了中心常数，现已改用独立闭式作为参照。
- [Colmenarez 等图 5](../directions/qec/COLMENAREZ_COUNTS_COMPARISON.md)。按二项误差棒反推采样次数时，同时检查整数错误数和区间倍数。相对坐标误差设为万分之一时，千万次一倍标准误和四千万次两倍标准误同样相容。原仿真仍有两点超差。
- [Lahiri 与 Marquardt 表 I](../directions/qec/LAHIRI_AUTOMORPHISMS_COMPARISON.md)。先比较固定读出下逻辑字的轨道，再直接映射物理支撑。两条轨道分别有 36 和 9 个元素，没有交集。此处只排除指定的仿射置换，不能从其他换基可行推断作者用了哪种基。

### 绝对结果与相对改善分别比较

- [Varma 等的在线匹配](../directions/qec/CMDA_ONLINE_COMPARISON.md)。按引文编号找到两点估计公式。代码仓库有的仍在建设，有的使用粒子滤波。按原公式实现后，固定权重下的 15,000 块与历史逐块相同。严重突变时，在线估计比固定权重少错 512 次，改善幅度与原表接近。两项绝对错误率都比原文高约 0.87 个百分点，需回查共用的噪声输入。
- [磁光阱图 4b](../directions/control/MOT_RESPONSE_COMPARISON.md)。先把相同种子的两条曲线相减，区分扰动生效和策略能够反应的时刻。时标平移会损失端点。限制在共同点比较，同时保留起点、终点和扰动前的误差，平移一步仍无法解释第 24 步。
- [原子检测图 11](../directions/imaging-readout/DETECTION_JOINT_COMPARISON.md)。同一个阈值要同时落在误报与漏报两侧的反解区间。高斯近似在 64 组中有 6 组相容。在相同阈值下，20 ms 的 GN 81² 漏报计数是 1,166，高斯预测为 1,431.49。阈值反解必须与实测尾部计数分开。
- [复合脉冲图 16](../directions/control/ROBUST_JOINT_COMPARISON.md)。由原图两个系数允许的范围先求最大转移概率区间，留意内部极值。原图的 133 个可读频点全都相容。用每条脉冲各自的同一组参数核对三项，本地训练入选方案通过 26 点。单频点从不同种子拼出的曲线不能代表一个脉冲。

### 怎样查出算法、读图和初值的差异

- [Varma 与 Sundari 表 1 的 Union-Find 解码](../directions/qec/CMDA_PEELING_COMPARISON.md)。沿接口追到编译后的赋值，发现写成算法名的字符串会触发另一分支。改用空串后，原图的单端边仍触发越界。追加冗余校验保留了解空间，矩阵分支在两种边界表示下的 180 万个逻辑判定完全一样。剥离法的六组均未落入表 1 的容差。
- [Nie 等图 3a 的 GHZ4 测量反馈](../directions/control/GHZ_FEEDBACK_COMPARISON.md)。保留每一条评估轨迹。先用历史读数决定下一步，再把同一动作序列交给独立轨迹回放。反馈组 56.11%，回放组 7.0425%。反馈确实有用，但固定规则离原文 PPO 的 99.79% 还有明显差距。
- [MEK 表 I 和图 7 的相邻轮次](../directions/qec/MEK_ROUNDS_COMPARISON.md)。数值相等的 9 和 9.0 表示不同的末位容差。回查 TeX 后恢复 BAA 和 BBA 两行的小数位。把前一轮印刷区间通过递推传到下一轮，可以检验表内相容性。固定初值后仍有三行超差。
- [Kimble 等图 4 的固定角噪声谱](../directions/control/QND_SPECTRUM_COMPARISON.md)。初算误把 W 的最低点当作图中最低点。对归一化后的 W/x² 重新求导，最低点移至 x≈1.004420。沿各点反求允许的跟踪比例，一点要求至少 0.216372，另一点要求至多 0.211774，排除了单个比例对整条曲线的解释。
- [Colmenarez 等图 5 与补图 S4](../directions/qec/COLMENAREZ_BASIS_COMPARISON.md)。用布局、方案、码距和物理错误率逐一配对，362 个条件有两侧图值。偏差主要出现在旋转布局的 Z 态。额外桥接噪声仅在 Z 态做过，不能把这一修正沿用到 X 态的表格。
- [Lougovski 图 12 的混态下界](../directions/control/W_ENVELOPE_COMPARISON.md)。三激发概率也约束可分混态。在寻找全局下界时保留这一项，九点中三点提高。下界和可行上界仍未把最小值限定在原图容差内。
- [Deutsch 等图 2 的十轮留存率](../directions/qec/DEJMPS_UNITS_COMPARISON.md)。从图注恢复十轮效率的单位 2⁻¹⁰，再与每次消耗两对的基线相除。遗漏该因子会把倍率放大 1024 倍。即使某些初态下表观倍率接近一千，也解释不了正文的物理增益。

### 从完整目录和绘图指令找漏项

- [Zen 等图 9b 的二维网格电路](../directions/qec/ZEN_GRID_COMPARISON.md)。此前只检查全连接目录，漏掉了同一版本的 7 份二维网格电路。按辅助位相邻的数据位重新对齐编号后，七条理想变换一致。加入门后噪声，两份文件符合图 9b 全部散点和低噪声倍率。只交换图 8e 最后两次以 11 为控制位、7 和 8 为目标的门，即可复现这两份文件的逐阶故障计数。图中印刷门序仍有七点超差。
- [猫码图 8 的虚线端点](../directions/qec/CAT_CAPS_COMPARISON.md)。从源文件的填充四边形发现连续两条短划相互搭接。对足够长的笔划按方端帽假设各向内退半个线宽，贝塞尔曲线的 11 处超差降为 1 处。回到原文件第 2363 行，两个中点相距仅 √2，小于两端共需的 4。保留该点的原值和失败，不折叠成一个点。
- [Duan、Wang 与 Kimble 图 3D](../directions/control/NEUTRAL_MOTION_GRID_COMPARISON.md)。同相时按活跃原子数合并对称分支，直接计算五个亮态即可得到四种规模的均值。初版把每步时变输入和耦合固定在起点，两个共用这一写法的求解器相互吻合，仍不能证明积分正确。改用各子步的实际时间并与原有向量实现对比后，128 个分支值最大差小于 2.78×10⁻¹⁷。两类相位均值仍未达到图 3D 的时变读数。

### 如何区分原图差异与仿真假设

- [Lougovski 图 12 的完全可分混态](../directions/control/W_TANGENT_COMPARISON.md)。实正交网络可把复振幅的测量概率拆成两个实向量的加权结果。混合约束需要单独检查凹性。先比较各支撑线在哪些点给出最紧的界，再在相邻斜率间细分。首批判明 3 点，细分后判明 5 点。最初随机测试没有一个样本落在目标区间，改用非对称赔率，并对真正覆盖的例数设下限。
- [Zen 表 I 的 Shor 码](../directions/qec/ZEN_SHOR_COMPARISON.md)。按目录名事先固定逻辑态，分别按正文两套规则枚举故障。带标签的 8 份文件都支持第 IV 节，另 10 份只列实测逻辑轴。独立的 Stim 计算与标准库实现逐项相同。
- [Colmenarez 图 5a 与补图 S4](../directions/qec/COLMENAREZ_MIRROR_COMPARISON.md)。先比较复位基和错误轴，再检查探测事件与逻辑翻转的联合分布。X 基额外物理 X 翻转不改变模型，换成共轭轴 Z 翻转则有 63 个可读点超差。小电路自测初算漏了目标位 Z 经 CX 反传到控制位，补入这一独立翻转后，解析结果与 Stim 都是 0.039008。正式补图的短误差棒不满足原文件的中点精度，故仅跨版本核对中心。
- [AtomMovr 图 5c 的双物种供需](../directions/rearrangement/ATOMMOVR_REGIONS_COMPARISON.md)。缺少坐标时只数供应会漏掉空间错放。查到目标矩阵的列方向和堆叠顺序后，六组目标及 6,000 个初态的逐格计算均与作者数组相符。即便物种数、空位和错放数都相同，基线仍可出现不同结局。
- [Zhang 图 19 的共同参数](../directions/control/ZHANG_COUPLED_COMPARISON.md)。将每个图点的容差转换为同一个参数的上下界，取下界最大值与上界最小值。最初表述把两个来源写反，按原函数和二次式重新核对，60 mW 的三角给出下界，方块给出上界。两者之差可用二次函数的端点和顶点直接约束。
- [Lahiri 表 I 的逻辑位串](../directions/qec/LAHIRI_INCIDENCE_COMPARISON.md)。先找能把一个物理位送到所有位置的已知映射，再固定该位做颜色细化。每个物理位都是单元素类，说明保持原校验行的群已找全。不能把这一结论扩展到只保持行空间的变换。
- [Yan 表 1 的目标阵列几何](../directions/rearrangement/MMH_CENTER_COMPARISON.md)。先在同一批初态确认原几何逐次相符，再用整比例坐标比较半格与等宽布局。40 到 32 的几何中心和原布局相同，可以作等价检查。另两种尺寸的平移效果方向相反。

### 怎样从公开程序复核原图和统计量

- [Zen 图 10 的八种布局](../directions/qec/ZEN_LAYOUTS_COMPARISON.md)。初读把末行的灰点误计成辅助位。放大图 10a，按附录 P 的 q7、q8 线路交叉确认两行都只有一个活跃辅助位，补录两条 14 门电路。8 种布局均满足设备连线和单故障要求。未剔除与图形不符的仓库候选。
- [Peters 图 7 的学习曲线](../directions/control/PETERS_TRAINING_COMPARISON.md)。预热与训练各有一个中心为 350 的点，按阶段分别保留才有 106 个点。末箱和末十箱两种基准会让首次达到九成奖励的时刻相差 400 回合。复算图中全部标记不能唯一确定正文的统计窗口。
- [BDSW 图 18 的五对纠错](../directions/qec/BDSW_RECOVERY_COMPARISON.md)。先固定表 3 的恢复操作，再逐重量统计恢复后的逻辑错误。图 18 的 16 个无错及单错输入全部恢复。换列保持码空间和纠错能力，但仍改变固定的逻辑标签。原矩阵可逆也没有消除测量歧义。
- [Hu 等表 1 的解码错误率](../directions/qec/GRAPHQEC_STATISTICS_COMPARISON.md)。同一批样本先按旧版奇偶公式复算，再按新版事件概率计算。把每次出错位数的直方图保留下来，含零样本才能恢复总体方差。与作者新版函数比较的 243 个数最大相差 6.94×10⁻¹⁷。没有逐次统计时不补造边际区间。
- [MEK 第 IV 节的分块蒸馏](../directions/qec/MEK_BLOCKS_COMPARISON.md)。同一次接受产生的两个子块数量完全相关。只求总期望可以分别传播各块的边际，取整必须发生在求期望之前。把相关性界写成有理 Bernstein 系数后可以覆盖完整连续区间。
- [Lahiri 表 I 的物理位编号](../directions/qec/LAHIRI_ROWSPACE_COMPARISON.md)。保持原始行集合不能直接推到保持行空间。把重量不超过六的码字拆成两个至多三位的部分，用同余项碰撞找全。两组最小重量集合恰好都是原生成行，才能将先前的 144 个置换结论扩展到两个行空间。
- [Yan 附录 D.4 的增量推理](../directions/qec/YAN_INCREMENTAL_COMPARISON.md)。先分开逐层综合、增量周期和正文端到端延迟，再按各印刷时间反推时钟区间。全部区间没有交集，单改频率不能同时对齐。读出和合计时间的偏差需保留。

### 有动作记录时如何核对编译结果

- [RLIonS 的 MQT 电路](../directions/compilation/RLIONS_MQT_COMPARISON.md)可用每枚离子的门队列独立判断何时执行完毕。起初按文件数估算 SAT 解数，发现 45 份只存整数。对照作者取长度的分支，改用 178 条真实动作列表。补表漏筛的两离子例子也已修正。最终 393 行一致，图 3 的 14.0% 仍超差，保留原容差。
- [量子体积图 4–6 和表 III](../directions/compilation/RLIONS_QV_COMPARISON.md)沿用同一套门依赖检查，在环形存储上按空槽与载离子槽分开计时。分子分母应按原作图顺序先分组再相除。对最大可解规模，要保留不成功的尝试，尤其是完全没有成功的配置。给定动作的仿真不能代替策略训练或限时搜索。

### 如何区分模型、条件和统计误差

- [AlphaQubit 扩展数据图 2a](../directions/qec/ALPHA_READOUT_COMPARISON.md)的密度用跃迁积分和解析式交叉计算。读堆叠图要用每层宽度，不能直接把网络的条件概率当成三态占比。密度的 183 个折点通过后，发现只有泄漏侧后验移动。反解 38 个中段点，先验接近 0.1%。原图注 0.5% 下仍有 202 项超差，另算的 0.1% 未获作者确认。试着用这两个数解释公开分片也全部超差。由测量与泄漏概率成对反推，训练前缀对应约 0.1348%，固定后另两组 25,070 项全部在 1% 相对差内。
- [BDSW 图 19](../directions/qec/BDSW_COHERENT_COMPARISON.md)用固定恢复变换传播四个逻辑矩阵单位。保留 Y 的复相位才能检查相干交叉项。恢复端单独互换码字会让无噪声输入也翻转，因此固定采用式（91）和（92）的列序。双位置例子还说明纠缠保真度相同的通道可以有不同的六态分布。
- [RLIonS 图 4–6](../directions/compilation/RLIONS_BANDS_COMPARISON.md)从作图脚本追到分组分母，先对每组所有题求分母再重抽。最初的测试误以为启发式均值为 1 就应有零宽区间。用一半耗时 1、一半耗时 3 的题组发现均值固定仍有题间差异，已改正测试。84 个均值吻合，图 4 仍有三个端点超差。
- [Zen 图 24](../directions/qec/ZEN_CONCATENATION_COMPARISON.md)的报警块读出不是七个确定的零。先核对逻辑奇偶，再查可用综合征。最初只找与理想态同综合征的逻辑翻转，漏掉了两条故障历史相互混淆的可能。将相同观测分组比较逻辑标签，发现 37,536 组歧义。多留报警块三位校验后歧义消失。这个结论限于目标零态和理想末端测量。

### 怎样判断材料够不够

1. **先定判据。** 记录图表版本、原模型、基线、主指标、样本或训练预算、停止和选取规则。写清原值来自表、数组还是读图，约定误差。候选文件先比轴、单位、样本数和有效范围，再看结果。
2. **试一个点，再找一个能排除误判的点。** 优先选同名基线、极端规模、曲线交叉或多个实现给出不同答案的地方。一个统计量吻合时，再核对原始结构或另一个独立量。通过后才扩到整条曲线。能复用的旧计算注明哪些输入和规则相同。
3. **按找到的内容决定交付范围。** 图能支持读数，原始输出能支持重算，电路或权重连同模型能支持固定方案仿真。独立重跑搜索还要知道如何产生、评分和选择候选以及实际预算。逐次回放才需要足以恢复每一步的日志或状态。每一项分开判断。
4. **明确何时停搜。** 已找到足以回答问题的材料就转入计算。直接来源、引用、反查与版本历史都没有新线索时，记下仍影响结论的最小缺口，继续能做的部分。以后按新版本、附件、仓库或原始日志续查，避免反复搜同一标题。记录“截至某日，在这些来源未找到”，保留访问受限的范围。

在原对照报告里留一段即可。可套用“要核对【版本、图表行、原指标】。沿【引文或查词】找到【链接、版本、文件】。用【能区分候选的点】确认可用于【步骤】，排除【候选及理由】。还缺【具体输入或规则】，取得后可检验【结论】。” 其他论文也可以沿用[公开程序和原图的核对步骤](#怎样从公开程序复核原图和统计量)。本地技能文件 `skills/quantum-paper-reader/references/reproduction.md` 的「怎样上网找复现材料」一节有完整步骤。

### 找不到原始参数或读不懂关键步骤，怎样向作者求证？

本项目只向近五年内发表的论文作者询问缺失的仿真配置。用发信当天往前推五年，未正式发表的预印本看首次公开时间。无法核实日期或超出时限时只查公开材料。对已授权的论文先查公开实现和同题发件记录，使用用户指定的邮箱。收件地址、草稿和回复不放进公开库。

查过正文、补充材料、数据发布页和相关实现后，若仍缺决定结果的参数，或同一句话有几种会改变结果的读法，可以给通讯作者发邮件。公式、图注和示例代码互相矛盾时也适用。先把问题缩到一张图的一个点，让作者能用一条路径、一个数或一句说明回答。

1. **说明卡在哪里。** 写清论文版本、图号、具体条件和已查的章节。缺参数时问数值、单位、抽样分布或配置路径。读不懂时引用最短的相关表述，说清自己的理解和另一种可能，问作者这一步实际怎么做。若有差值，说明本地假设，别把它说成论文有误。
2. **优先索取能区分解释的最小材料。** 例如同一实例在初始化和最优控制下的两份输入，或一次计算的原始计数与最终值。若代码专有，可问是否有可公开的样例、参数表或伪代码。不同疑问按影响排序，先问最关键的一两项。
3. **从正式论文核对通讯作者。** 确认已获用户授权的收件人、发件身份、内容和附件范围。授权范围内不重复询问。发前查同题记录，发送后区分草稿、已发送和已回复，状态不明时先查再重试。未获授权时只拟稿。等待期间继续可独立做的对照。
4. **拿到答复后回到同一个点。** 记下日期、适用版本和作者确认的条件，保留原假设与结果。先按回复重算该点，再看另一个未用来定参数的规模或时段，最后按原约定复跑受影响的曲线。未经允许不公开私人通信或非公开文件。未收到回复时保留缺口。

可按实际疑问选用下面的问法。

- 缺参数时可以问 “I’m reproducing [figure and condition] in [paper]. I checked [sections or dataset] but couldn’t locate [parameter]. Could you point me to the configuration file or clarify the value and units used for this figure?”
- 对方法有两种理解时可以问“我在复现【版本、图号、条件】，已查【章节或数据版本】。我把【一处定义】理解为【做法 A】，但【做法 B】会使【中间量】从【值一】变成【值二】。请问原图如何处理这一步？如果已有【样例或配置】，提供文件路径就很有帮助。”

[Sivak 图 5b 的英文询问信](../directions/qec/SIVAK_FIG5_INQUIRY.md)把问题缩到 d=3、每门 30 个控制量的两个十周期电路。相同门位在控制归零时的错误率能给出底噪，和初始值的差能给出控制带来的附加噪声。仅凭这两份电路不能把灵敏度和初始控制值分别求出，仍要问抽样规则。[公开资料与缺口](../directions/qec/SIVAK_SCALING_COMPARISON.md#公开材料还缺什么)和[复跑目标](../directions/qec/SIVAK_STATIC_COMPARISON.md#同一批失败怎样换算每周期错误率)可一起看。此例仅展示如何提问，作者尚未确认参数。

### 四个实际判断

| 要回答的问题 | 哪一步改变了判断 | 可以说到哪里 |
| --- | --- | --- |
| Lahiri 与 Marquardt 表 I，为什么 ME 三个数偏高？ | 沿引文找到 Colmenárez Gómez 等的[版本 DOI](https://doi.org/10.5281/zenodo.18014961)。直连受限后从公开快照取回 ZIP，大小和 MD5 与记录页相符。四种门序都能给出相同的二阶数，原始电路才确定了实际顺序。初次重建还放错了 H 门并改变了 CX 方向。 | 区分制备和末端验证，按实际读数映射反馈后，码距 5、7、9 的二阶数与论文差值均为零。软件跟踪为 7 层，显式条件 Z 为 8 层。原件没有显式 Z，论文未交代导入时的处理。[原件与表 I](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#原始电路与表-i-的对照) · [逐项结果](../directions/qec/results/lahiri-surface-sources-20261213/metrics.json) |
| 同文图 3a，能否重新用语言模型搜索？ | 两版源包、作者与机构页、仓库及数据索引里找到流程和四个示例程序。按标题命中的仓库收录了论文。FunSearch、OpenEvolve 提供通用搜索循环，仍缺本文的完整提示、验证反馈、岛间调度及配额。 | 可以读回逐代最佳值和仿真给定电路。独立搜索待补配置，复算每条提案的贡献另需逐次记录。[查过的来源和对应缺口](../directions/qec/LAHIRI_SEARCH_COMPARISON.md#同条件重跑还缺什么) |
| 换到原子重排，笔记本所写文件缺失，能用日期相近的文件吗？ | atommovr 的表 1 同名 Hungarian 分属本文和参考文献。候选文件含三种算法、六个规模、每点 100 次。重算指数后再与原图 18 个均值对照，能看出该文件覆盖的范围。 | 三个指数按表中两位小数吻合。新抽样的 BalanceCompact 六点最大相对差 1.84%，指数 0.8511，符合预定范围。两条理论下界还缺逐次数组。[试用问题、原件与逐点对照](comparisons/atommovr-sourcing/README.md) |
| Colmenarez 等图 5，作者电路重跑后为什么只有一组曲线整体偏低？ | 期刊 PDF 把线条转成轮廓。从 DOI 找到预印本源包，按 TeX 引用取矢量图，496 个顶点和期刊标记逐点相符。两个布局用相同解码步骤，只有旋转 UEA 的桥接位比非旋转少一次复位噪声。 | 原电路的 ME 和 UE 共 237 个可读点均在容限内，旋转 UEA 有 63/67 超差。只多加一次桥接位噪声，67 点全进容限。保留原差值，作图时的实际电路版本仍待确认。[图 5 对照](../directions/qec/COLMENAREZ_COMPARISON.md) · [单独诊断](../directions/qec/results/colmenarez-fig5-20261213/diagnostic.csv) |

### 同一篇里既有实测又有仿真，怎样找对参数？

按面板追到方法和补充材料。若主图是曲面，用图号、指标名和基线名找同一实验的二维切片，再查预印本源图、数据包和第三方仓库的实际入口。把原文、仓库说明、运行时参数分开记。检查随机执行与均值评估是否共用同一预算，正则项和奖励按什么数量归一化。记录哪些曲线已被用来估参数，留出其他条件检验泛化。

[Sivak 等](../directions/qec/SIVAK_STIM_COMPARISON.md)的图 5a 来自 Stim，图 4b 才是实测。补图 S8a 给出四条策略轨迹，能比较累计净收益。独立仓库的说明和入口分别写 500 和 1000 轮，入口只跑一个熵系数。沿用其电路和噪声后，逐通道检查发现几何掩码只覆盖 116 条依赖中的 56 条。这里只按本地电路重建了依赖，未能确定原作者的掩码。

[旧对照](../directions/qec/QEC_RL_STEERING_COMPARISON.md#与论文对照)曾把约每 150 轮漂移一周的临界频率归到 Willow，还用一个熵系数推断整个曲面的临界值。核对图 5a、补充 VI A 和图 4b 后已更正，保留原有六组数值。[新扫描](../directions/qec/results/rl-qec-stim-20261213/metrics.json)在每个周期比较三个熵系数，最高净收益在周期 150 为负，300 为正。只能给出这三档的跨零区间。

### 在线学习的最佳探索强度对不上，怎样定位原因？

先把同一预算下的净收益拆成均值策略的收益和随机试错的额外代价，再按时间段追踪分歧。[图 S8 对照](../directions/qec/results/rl-qec-stim-20261213/diagnostics/exploration.png)中，强档的均值收益与原图只差约 0.001，试错代价却高约 0.445。弱档的代价很接近，后半周的均值收益却是 0.922 对约 0.141。单看平均高斯熵只能判断探索宽度的几何平均，无法知道哪个控制量跟不上。

固定物理实例，先[换采样种子](../directions/qec/results/rl-qec-stim-20261213/repeats/summary.csv)，再将每种改动用在所有档位。[12 次追加训练](../directions/qec/results/rl-qec-stim-20261213/diagnostics/summary.csv)中，统一减半熵权重能让中档排第一，强档收益却从负变正，与原图相反。减慢控制均值更新只让弱档后半周收益降到 0.800。要用同一组设置同时比较各档正负、差值、排序和轨迹。仍未确认原始训练配置，本例保留为部分复现。

### 学习曲线偏离原文，先改优化器吗？

若已知一组能取到物理极限的控制量，先在同一实例上直接测初始策略和极限策略。两者都不依赖学习。随后分两次比较，一次固定训练轮数，一次固定实际物理错误率。只在共同覆盖的单调区间插值。若初值或极限已经偏离，优先查电路、噪声和统计方法。

[Sivak 等图 5b、5c 的独立训练](../directions/qec/SIVAK_STATIC_COMPARISON.md)中，d=7 第 500 轮只比原图低 12.4%，但[最优参照](../directions/qec/results/rl-qec-static-20261213/comparison.csv)低了 92.3%。同一个物理错误率下能比较的 113 个点也全都偏低。把[相同样本交给不同解码器](../directions/qec/results/rl-qec-static-20261213/decoder.csv)，先复现原来的 10 个失败数，再换先验，能分开采样和解码的影响。另换存储基也未消除差距。

有两处容易算错。构造局部奖励时最初按 10 周期推断每个位置出现 10 次，逐位置计数才发现边界探测使实际次数为 9 或 11。[训练实现](../directions/qec/scripts/sivak_static.py)已在正式运行前改用实际次数，[测试](../directions/qec/tests/test_sivak_static.py)用同一批原始样本逐位置复算。另一个误判是只看起点是否超过论文阈值。[固定初始向量的幅度扫描](../directions/qec/results/rl-qec-static-20261213/scan.csv)给出本地交叉位置约 0.002714，d=15 起点约 0.002707，不能声称七个码距均从阈值以上开始。保留原始起点，未重抽。大码距下最优参照的失败数过少，[斜率表](../directions/qec/results/rl-qec-static-20261213/slopes.csv)标明无法估计的组。原始配置不全，未通过原条件下的复现检验。

### 理想参照没观测到失败，还能比较什么？

零次失败不意味着失败概率为零。若学习速度的拟合需要多个时刻都有足够的失败数，保留原来的计数要求，另问一个能用现有数据回答的问题。到固定轮次时，即使按有利于本地结果的上限算，离论文读数还有多远？

先核实理想控制与末轮是否分别独立采样。对于两组独立二项计数，可先求失败优势比和末轮失败概率的单侧上限，再检查从概率换算到论文指标时不等号的方向。多个规模一起下结论，要给所有用到的界分配总误差概率。若两组共用随机样本，应改用配对分析。

在 [Sivak 图 5b 第 500 轮的对照](../directions/qec/SIVAK_STATIC_COMPARISON.md#第-500-轮离理想控制还有多远)中，d=15 两组各测 4,194,304 次，理想控制和末轮分别失败 0 和 17 次。相对抑制因子的本地上限为 88.99%，仍低于原图约 93.09%。[七组上限](../directions/qec/results/rl-qec-paired-20261213/endpoint.csv)只计入固定策略下的评估抽样误差。计数越稀少，上限可能越宽，不能按上限给策略排名，也不能用末轮差距推断学习速度。

### 公开仓库能复算多少组，为什么看起来接近原图？

先分清实验设计、完整轨迹、单步测试样例和续训检查点。沿运行入口找到它实际读取的目录、清单及路径键。只在临时目录单独试读历史分支，确认无误再并行训练。我们曾把 qec-rl-lab 计划复用的九组都算成已附的记录。查[样例说明和逐组运行结果](../directions/qec/RL_QEC_LAB_REVIEW.md#先看公开版能运行什么)才发现只有一组完整轨迹，直接走频率入口还缺历史汇总。已更正本地说明。随仓代码的单组分析函数可直接复算，不需要填补其余八组。

复用历史训练时，先找同一批动作和观测，逐项比更新前后的参数。两种数学等价的均方误差在有限精度下有差别，Adam 可能放大它。本地六组比较混用了两版策略。[首批重放](../directions/qec/results/rl-qec-github-20261213/archive.json)中历史实现逐项吻合，默认实现的基线最大差 0.00637。[本地驱动](../directions/qec/scripts/run_qec_rl_steering.py)已统一指定历史实现并拒绝混用。[原六组](../directions/qec/QEC_RL_STEERING_COMPARISON.md)未重训，不能把差异全部归给漂移周期。

能计算动作期望时，可固定学习轨迹，只改变动作相对当轮均值的偏移。先确认缩放到零和一能回到均值与原动作的期望，再同时看归一化收益和原始计数。[图 S8 的重算](../directions/qec/RL_QEC_LAB_REVIEW.md#把尝试幅度缩小会怎样)按原图熵缩小扰动后，收益从 0.132 变为 0.812，接近原图 0.797，但每轮事件数平均绝对差从约 98 万增到 127 万。这个结果定位了探索代价，不能推断重新训练的结果。

若理想控制能消掉学习误差，先固定总预算，单独计算这个参照。[S8 的八组对照](../directions/qec/results/rl-qec-github-20261213/s8_floor.csv)把每次存储从三周期延长到十周期，保留旧项目的两档底噪时，每轮事件仍少约 77%。同一电路换用第三方按原图标定的底噪能接近原图，只能说明底噪选择影响大，不能确认作者的取值。

若最优参照只画了一条横线，先查横坐标是否也有物理限制。[图 5b 的两档底噪试验](../directions/qec/SIVAK_STATIC_COMPARISON.md#旧项目的底噪能解释图-5b-吗)中，固定电路的每个错误机制概率在理想控制时都取最小值。d=5 理想逻辑错误率仅差 2.9%，横轴下限却比论文第 500 轮高 63%。两项不能同时满足。按[预先的比较约定](../directions/qec/results/rl-qec-github-20261213/protocol.md)，这次仍属诊断，未达到原条件下的复现要求。

### 一组共同参数能否同时解释两个指标？

先检查统计分母。我们在核对底噪和起点的错误概率时，曾用翻转目标作字典键。展开 Stim 循环后发现 d=3 有 1,212 条记录，却只检查了 1,003 个不同目标。两个目标相同的条目也可能有不同概率。已在[脚本](../directions/qec/scripts/sivak_floor.py)中保留顺序和重复项，按实际起点逐条检查。[重算 50 个横坐标](../directions/qec/results/rl-qec-joint-20261213/replay.csv)与原值完全相同，旧均值计算本来就逐条计数。压缩表示用于检查时，要确认它保留了被检查的量。

若多个规模共享噪声参数，用一个可直接算出的指标限制参数，取所有规模可行范围的交集，保留另一项指标独立比较。在[图 5b 的四组对照](../directions/qec/SIVAK_STATIC_COMPARISON.md#共同底噪能同时解释起点和理想控制吗)中，训练前横坐标全部相差不到 3%，每周期逻辑错误率仍至少偏低 44.3%。这种对照能发现单看横轴会漏掉的偏差。它没有恢复原文配置。

若给定故障数后，故障位置与类型的条件分布不再依赖待查参数，且解码器固定，可只模拟一次各个分组，用不同参数下的组概率重算结果。要排除连续区间，给每个分组分配超界概率，对未抽到的尾部按最坏情况估计，并保留所有跨越可行边界的参数区间。[图 5b 的四种计数方式](../directions/qec/results/rl-qec-joint-20261213/axes.json)共用同一组条件估计。另用[直接抽样](../directions/qec/results/rl-qec-joint-20261213/intervals.csv)核对时，两个估计各自都有采样误差。若参数会改变组内分布、解码器或统计分母，要重新推导。此次结论只适用于指定的两类门后底噪，原文对照未达标。

### 同一模型为什么能算出不同的均值？

先固定物理输入，分别检查输出分布和统计分母。我们曾默认，固定电路后由噪声记录算出的均值也固定。[图 5b 的同电路对照](../directions/qec/results/rl-qec-paired-20261213/representation.csv)推翻了这个假设。d=3 起点给单、双比特门加来源标签，记录从 1,212 条变成 1,885 条，均值从 0.003329 降到 0.002146。去掉标签后电路相同，按相同探测器翻转目标合并概率也一致。已明确区分原来四种无标签统计的适用范围与新分组。只有用新横轴[重新标定并采样](../directions/qec/results/rl-qec-paired-20261213/joint.csv)后，逻辑错误率才改变。这种分步比较适用于记录可能拆分或合并的统计量，合并公式须由实际事件关系推导。

复用同名噪声模型还要查并行时隙。按 SI1000 原表检查时，发现我们采用的先验漏掉了与测量同时做 Y 门的数据比特。只在[对照分支](../directions/qec/scripts/sivak_paired.py)补上每个电路的 9d² 处，保留历史设置，固定采样分块重放同一批输入。先重现原失败数，再数判断改变的两个方向。[配对记录](../directions/qec/results/rl-qec-paired-20261213/prior.csv)显示改对 2,660 次、改错 4,976 次，只报净变化会隐藏前者。[两项试验](../directions/qec/SIVAK_STATIC_COMPARISON.md#解码先验和横轴计数各影响什么)帮助区分了偏差来源，尚未按论文条件同时复现起点和理想值。

### 起点都接近了，为什么仍要检查另一端？

把同一批十周期失败按[三种公式换算](../directions/qec/results/rl-qec-paired-20261213/readout.csv)，[画出相对原图的偏差](../directions/qec/results/rl-qec-paired-20261213/readout.png)。按单、双比特门分组时起点达标数从 2/7 变到 7/7，理想值始终只有 1/3。高失败率下多次翻转可能抵消，低失败率时三式接近。保留原始分子、分母和周期数，选两个量级比较，能看清换算的影响。反过来用图上小数判断样本量时，先把读图误差传到计数，区间太宽就不作判断。[多个预算和公式均能解释的点](../directions/qec/results/rl-qec-paired-20261213/counts.csv)不能唯一确定作者的算法。

单点吻合也不代表同一组参数能解释全图。按控制通道分组，在[边界取值](../directions/qec/results/rl-qec-paired-20261213/shared_direct.csv)处 d=3 理想值只高 1.33%，但满足横轴条件时，[d=7 起点下限](../directions/qec/results/rl-qec-paired-20261213/channel.json)仍高 22.95%。连续参数范围可以先用单调指标剔除不可能的区间。另一指标若不保证单调，要同时处理各点采样误差和网格内部偏差。这里用[独立门故障、固定解码器和线性概率](../directions/qec/results/rl-qec-paired-20261213/channel_protocol.md)推导了插值误差上限。换成相关噪声或随参数切换的解码器须重新推导。此次排除了几组本地假设，尚未按原条件通过复现检验。

若另一幅图画的是同一批数据的比值或差分，可以多问一步，同一份原始计数能否同时生成两图？先固定配对和允许的读图误差。保留每个区间里所有可能的整数，同一个观测被多处引用时只选一次。若共用线性刻度，用两点插值第三点，插值差的一半就是三点中至少一点需要的误差下限。[Sivak 图 5b 和 5c](../directions/qec/SIVAK_STATIC_COMPARISON.md#两幅图能否由同一批整数计数得到)中，只看后段会漏掉冲突，扩到更早轮次后，[三个点](../directions/qec/results/rl-qec-paired-20261213/cross_three.csv)便能排除固定 5 亿次、共用未平滑计数的三种换算组合。放宽误差后，10 亿次仍有两种解。若作者逐轮改采样数或另做平滑，须重新检验。

### 曲线开头走反了，怎样判断是哪一步造成的？

若怀疑单位换算，先用同一实例的两个极端检查共同分母。保留失败率和原图读数的区间，把容差也放进去，按换算公式的单调方向反推分母。[图 5b 的三种换算](../directions/qec/SIVAK_THRESHOLD_COMPARISON.md#只换每周期错误率的算法能解决吗)中，d=3 的起点要求至少约 6.714 个有效周期，理想端最多约 6.216 个。换算法能让七个起点都接近，却无法同时解释这一个码距的两端。这个判断只适用于已有的计数。真正改变电路长度后要重做仿真。

先把更新前就有的偏差单列。Sivak 图 5b 中，换奖励基线不会改变训练前和控制归零的错误率。再把初始控制、探索随机数和仿真种子配对，只改基线初值。三个大码距的[十轮比较](../directions/qec/SIVAK_THRESHOLD_COMPARISON.md#为什么原来的训练起步慢)中，把所有位置设为 −0.08 时，12 例里有 11 例的横坐标回升。用独立样本估计每个位置的初值后，12 例都下降了，但降得比原图快。这个办法适用于基线可单独估计的策略梯度算法。要报告额外采样成本，不能据此断定原作者用了相同初值。

保留开头回升的失败结果。按时间顺序取第一段连续下降的轨迹时，固定组没有可比较的公共区间，但[每条曲线后来都下穿了论文的固定线](../directions/qec/SIVAK_THRESHOLD_COMPARISON.md#交叉位置与下穿时间是两个问题)。若先按横坐标排序或跳过前 50 轮，就会把两种结论混在一起。

比较变化速度时，用同一公式分别重算两边，另报通过双方筛选的[同码距同轮次交集](../directions/qec/results/rl-qec-threshold-20261214/pilot/window/same_formula.csv)。本地有 71 点，原图有 70 点，真正配对的是 67 点。[重采样](../directions/qec/results/rl-qec-threshold-20261214/pilot/window/sampling.csv)时每次只抽一次共享的理想参照和每个时刻的计数，再重做差分、筛选、配对和拟合。得到的范围只反映已训练策略的评估波动。

这次中断还暴露了保存方式的错误。只存门噪声和评估值可以重新评估，无法从中恢复 Adam 的更新。六组未完训练按原随机流重放，已有的 55 条记录逐项一致。现在每十轮还保存参数、步数和两组矩估计，按轮次恢复随机流。[恢复测试](../directions/qec/tests/test_sivak_resume.py) · [中断与复跑记录](../directions/qec/SIVAK_THRESHOLD_COMPARISON.md#计算量复用与复跑)

### 合并斜率接近，能说明学习速度与规模无关吗？

先查重复之间共用了什么。[图 5b 的两组训练](../directions/qec/SIVAK_THRESHOLD_COMPARISON.md)以前写成了两次独立训练。核对初值、逐轮随机键和候选生成代码，发现固定组和先导组共用初值与探索随机数。这样适合比较两种初始基线，不能给一种方法算两次独立重复。已改成配对训练。后续只复用先导组，换初值及先导、探索、评估的随机键再做两次。理想参照和物理噪声实例仍按码距共用。[训练记录与选点](../directions/qec/results/rl-qec-speed-20261214/protocol.md)

把局部控制量和每轮样本数固定后，先算各规模的斜率，再看合并值。[图 5c 中段](../directions/qec/SIVAK_SPEED_COMPARISON.md#训练中段的直接对照)合并值只差 0.38%，但从最小到最大码距，按图注重算的原图斜率下降 26.8%，本地下降 17.8%。同轮比较用掉相同预算，仍可能处在不同进度。中段所有轨迹共有的进度范围每条仅 2–4 点，未达到约定的 5 点。保留这次失败，利用已存策略补测后段，重叠轮只取一份计数，再按时间差分。用同一个最优参照生成多个速度时，每次重采样都要重新选点。[逐点记录](../directions/qec/results/rl-qec-speed-20261214/centres.csv) · [局部关联数](../directions/qec/results/rl-qec-scaling-20261213/locality.csv)

[后段对照](../directions/qec/SIVAK_SPEED_COMPARISON.md#按相同轮次和相近进度比较近优速度)说明了为什么要同时保留两种选点。原图第 220 轮两个端点还差 11.76% 和 23.34% 才到最优。延长后，同轮比较本地首尾变化为 +7.14%，按相近进度比较为 −5.83%，原图重算也改变方向。后者虽有每条 7–11 个点，重采样却有 5,213/10,000 次点数不足。需同时报合格率及合格样本的范围。只看筛选成功时的拟合会漏掉点数对测量波动的敏感性。[两种选点的图](../directions/qec/results/rl-qec-speed-20261214/matching.png) · [点数分布](../directions/qec/results/rl-qec-speed-20261214/extended_overlap/metrics.json)

### 怎样把更换环境的影响和重复次数的影响分开？

在每个规模上跨环境复用同一对初值和训练随机数，但重新模拟奖励，重估依赖环境的初始基线。只有在公式中确实与环境无关的参照才共用。若旧结果里有无法配对的试验，先单列去掉它以后旧组自身的变化。[图 5c 上轮第 220–330 轮](../directions/qec/results/rl-qec-speed-20261214/extended/trends.csv)的三次训练首尾变化分别为 +34.84%、−1.08%、−7.59%。复算旧组，三次合起来为 +7.14%，能配对的后两次合起来为 −4.51%。直接用旧组三次的结果和新组两次的结果相减，会误把试验构成的变化算到环境上。两组都先平均各自的斜率，再算首尾比值。[配对方案](../directions/qec/results/rl-qec-size-20261214/protocol.md)

把变化分解到每一对训练。更换门灵敏度后，[第一对的首尾变化只差 1.96 个百分点，第二对差 57.22 个百分点](../directions/qec/results/rl-qec-size-20261214/trends.csv)。只看两组平均会漏掉这个差别。保留全部配对，回到同一对的两端分别看，第二对在小码距变慢、大码距变快，比值同时受到两端影响。这个现象不够稳定，不能据此判断更换灵敏度会带来多大收益。

用中心差分估计速度时，先展开拟合的分子。若横轴是剩余差距，纵轴是相邻两点的差，连续窗口中相邻乘积会两两抵消。不能把十二个速度点当作十二次独立测量。保留原指标，在相同中心点上另拟合指数衰减，检查结论是否依赖两端的观测。重采样时从各时刻的原始失败数出发，共用理想值的曲线用同一次理想抽样，再计算差分和筛选。只让理想参照波动时，首尾变化的范围比只让各策略计数波动时还宽。追加测量前，应先拆开这两项，避免只增加训练次数而遗漏共用参照的误差。[含中断窗口的测试](../directions/qec/tests/test_sivak_size.py) · [速度与抽样](../directions/qec/SIVAK_SIZE_COMPARISON.md#为什么还要核对指数拟合)

把不同规模的局部结构调成相同占比时，先看共有的结构能覆盖多少单元。这里若包括 d=3，共有结构在 d=15 只剩 14/1,289 个门，全部涉及边界。按原占比只保留这批门，速度变化就从 −2.70% 变成 −6.50%，之后统一占比数值没再变。若跳过中间一步，会把换了比较对象误解为改了占比的效果。d≥7 时全部门都能匹配，才可以直接比较统一占比前后整组物理门的变化。[分组、覆盖与速度](../directions/qec/SIVAK_SIZE_COMPARISON.md#局部结构能解释多大的差别)

### 整体指标不能按局部单元拆分时，怎样比较不同规模？

逻辑失败要在整套电路跑完、解码后才能判定。按门类别调整物理错误率的权重，不能得到调整后的逻辑失败率。可以先用门及其相邻探测区域的类别分布选结构相近的系统，再保留边界和全部门做整套仿真。[图 5c 的三种码距](../directions/qec/SIVAK_PRECISION_COMPARISON.md#局部结构有多接近)中，码距 13 和 15 的门类别分布重叠 94.06%，探测区域类别分布重叠 95.24%。这能减少局部差异，但不能消除边界占比、门灵敏度等影响。

冻结训练轨迹后独立解码，可以单独估计测量带来的波动。若新样本只够每隔 20 轮取点，先把旧样本也改为每隔 20 轮取点。这里仅改变取点间隔和可用中心轮，旧样本的速度变化就从 +4.65% 变成 −6.49%。直接把新一批与原有 10 轮间隔的结果相比，会把取点的影响归给测量。[补测安排](../directions/qec/results/rl-qec-precision-20261214/protocol.md) · [新旧样本同轮对照](../directions/qec/results/rl-qec-precision-20261214/fits.csv)

当多条曲线共用一个稀有事件参照时，给参照和决定差分的端点增加独立样本，可以明显缩小测量误差。这里码距 15 的理想控制失败数从 39 增至 201。按原间隔合并新旧计数，码距 15 相对 13 的学习速度从快 4.65% 变为慢 4.52%，原图按式 (8) 重算为慢 5.54%。[解码抽样区间](../directions/qec/SIVAK_PRECISION_COMPARISON.md#补测提高了多少精度)宽度从 86.92 降至 40.09 个百分点，仍覆盖零。两套灵敏度下的方向也不同，增加测量精度解决不了训练实例太少的问题。

另一次教训是按最低点数安排独立复测。只用新增样本时刚好有五个候选中心轮，任何一个端点未达标，整次拟合就作废。10,000 次重采样有 5,243 次未通过，其中 4,679 次有计数不足，564 次仅因进度不符。最常出问题的是码距 15 的 B2 第 330 轮，原始失败数只有 27 次，重采样有 3,129 次低于 25 次门槛。已[分列淘汰原因与端点](../directions/qec/SIVAK_PRECISION_COMPARISON.md#单用新样本能看到什么)，保留原预算和门槛。以后应在采样前用先导计数估算所有曲线同时合格的概率，预留多于最低要求的候选轮次。

这次还发现一个会让结果看起来过于确定的错误。原始数据没有凑足五个中心轮时，早期脚本仍会为点数足够的重采样输出区间。用一个端点只有 24 次失败的例子复查，五轮只剩四轮，重采样中却仍可能保留五轮。已改成先看原始点数，不足时只报点数和重采样合格率，不给斜率或区间。[回归测试](../directions/qec/tests/test_sivak_precision.py) · [各组点数](../directions/qec/results/rl-qec-precision-20261214/metrics.json)

### 训练种子和理想参照各自影响了多少？

多条轨迹用同一个参照归一化时，可以固定全部策略观测，独立复测参照，按条件分别合并失败数与总次数。这样能看清参照本身能让结果移动多少。Sivak 图 5c 的 224 个策略点和 12 个拟合轮都没变，码距 15 相对 13 的速度变化却从 −1.92% 移到 +3.93%。接近最优时，参照对 q 的微小影响在 1−q 中占比很大。每个码距每次只重抽一份共享参照，另对各策略时刻各抽一次。参照样本翻倍后，联合测量区间宽度从 37.21 降到 29.61 个百分点。两批仍共用策略，不能多算一次训练。[方案](../directions/qec/results/rl-qec-seeds-20261214/reference/protocol.md) · [区间图](../directions/qec/results/rl-qec-seeds-20261214/reference/reference.png) · [计数](../directions/qec/results/rl-qec-seeds-20261214/reference/counts.csv)

初稿把不同码距的同编号训练配成一对。核对[种子生成公式](../directions/qec/scripts/sivak_speed.py)发现，码距也参与种子计算，只有同一码距内的两套门灵敏度共用随机输入。已去掉逐编号的跨距比值，先在同一码距按种子平均两套灵敏度，再对两距独立抽样。原参照下，初稿引用的删一范围 −11.45% 至 +3.59% 只涉及旧两个种子。逐行核对分组后，四种子范围更正为 −3.57% 至 +1.81%，合并参照后为 −0.73% 至 +4.82%。[逐次删去一个种子](../directions/qec/results/rl-qec-seeds-20261214/reference/leave_one_out.csv) · [回归测试](../directions/qec/tests/test_sivak_reference.py)

初稿还把门级和逻辑指标的方向差异归因于解码。复核[两种指标的定义](../directions/qec/SIVAK_SEEDS_COMPARISON.md#物理门的补充比较)后，发现门级拟合用的是减去底噪的物理门错误率，逻辑指标还涉及非线性换算和估计得到的理想值。这项比较没有单独改变解码器，已撤回因果判断。论文提出的是局部性质不变时的规模无关性，读图得到的小幅下降只描述所选窗口。

### 如何区分参照误差和规模效应？

[Sivak 图 5c 的三距比较](../directions/qec/SIVAK_MATCHED_COMPARISON.md)中，同一码距的所有策略共用一条理想线。固定 24 条轨迹，只替换理想计数，13→15 的式 (8) 速度变化就从 +0.97% 变为 −4.47%。相同电路、底噪和解码条件下，按失败数与总次数合并参照，得到 −0.89%。码距 11 的参照区间缩窄 51.6%，对照时仍保留原图理想值落在本地区间外的差别。

同时增加训练和参照时，先固定全部训练换参照，再固定合并参照比较训练批次。重抽时每个码距只抽一次共用参照，每个时刻只抽一次供相邻差分使用的策略值，再重选共同轮次。[抽样表](../directions/qec/results/rl-qec-matched-20261214/sampling.csv)显示，只重抽策略与只重抽理想对主比较影响已相近。继续只增加理想参照不能消除策略测量误差。

[图 5c 端点复测](../directions/qec/SIVAK_ENDPOINTS_COMPARISON.md)沿用 24 条训练，先看差分公式。等距、等权且中心连续时，拟合分子的相邻乘积抵消，只剩首尾各两轮。按[旧计数的一阶估算](../directions/qec/results/rl-qec-endpoints-20261214/leverage.csv)，这四轮占两个码距策略测量方差的 68% 和 73%。补测后只重抽策略的区间宽度缩小 4.38%，只重抽理想参照缩小 17.71%，联合缩小 11.93%。一阶贡献比例不能当成实际降幅。联合重抽有 2,147 次缺少部分中心，不能一律沿用四端点简式。去掉首个中心时本地变化由 −1.17% 转为 +2.67%，应同时保留[主窗口和相邻窗口](../directions/qec/results/rl-qec-endpoints-20261214/windows.png)。

前次已存的训练计数可用于拟合，但忽略规则排除了复测策略需要的门错误率数组。逐一核对[采样计划](../directions/qec/scripts/sivak_endpoints.py)后，沿用已提交的两份理想参照，补入本轮读取的 64 份策略数组。用[各批记录](../directions/qec/results/rl-qec-endpoints-20261214/blocks/)的文件摘要核对输入，按实验所需文件提交，保留其他训练缓存的忽略规则。

### 训练种子之间的差异有多少来自测量？

当多条训练轨迹共用一份参照时，分别计算种子之间的离散程度和种子均值的误差。共享参照使各条轨迹的速度一起移动，比较种子差异时这部分移动大多相消，计算均值时仍要保留。[图 5c 的事后分析](../directions/qec/SIVAK_DISPERSION_COMPARISON.md)按实际测量次数和共享关系估算[两种方差](../directions/qec/results/rl-qec-dispersion-20261214/seeds.csv)。固定 12 个拟合中心，理想参照约占 13→15 速度变化测量方差的 51.45%。只增加共用同一参照的训练种子消不掉这部分误差。

比较拟合窗口时，在同一次重抽中相减。初稿把三个窗口同时合格的 9,997 次用作主窗口样本，和[上轮结果](../directions/qec/results/rl-qec-endpoints-20261214/sampling.csv)逐项比较才发现漏掉了三次。已恢复主窗口的 10,000 次，只在三窗可比的 9,997 次中求配对差。重筛时第 220、330 轮已有 41、960 次缺失，缩短窗口并不总会删去一个观测点。[窗口对照表](../directions/qec/results/rl-qec-dispersion-20261214/windows.csv)另列全部中心都合格的 7,853 次，确保每次都实际删掉一个点。

### 换一批初值，还是增加每个点的采样量？

先把特殊条件代回公式。若控制归零后灵敏度和初值都消失，重抽它们只能检验起点。先用理想值约束仍起作用的共同参数，留一个没有参与选参的规模检验预测。筛选得到的区间可能只满足必要条件，应从中取点直接计算。比较几套参数时，让它们共用一批随机输入，单列实例数、每个实例的测试点数和每点采样量。

[Sivak 图 5b](../directions/qec/SIVAK_STATIC_COMPARISON.md#重抽初值能解释图-5b-的偏差吗)中，我们按 d=3、7 的理想值筛查两类门的底噪，[剩余 4,761 格](../directions/qec/results/rl-qec-paired-20261213/ideal_bounds.csv)仍须直接检验。极端比例下，未用于选参的 d=5 理想值只高 0.50%。但三套底噪共用 256 组初值和灵敏度时，d=7 的 [1,001 个起点](../directions/qec/results/rl-qec-paired-20261213/instances.png)全部偏高。这些点只有 256 组独立随机输入，不能据此排除所有初始化分布。

**首轮会误判的地方**是只看点估计。所选比例下，[首轮](../directions/qec/results/rl-qec-paired-20261213/ideal_probe.csv)三个理想值都在 ±20% 内，但两个区间跨线。固定参数，另定预算和独立种子，不在达标时提前停，也不把首轮并入复测。[复测](../directions/qec/results/rl-qec-paired-20261213/ideal_confirm.csv)中 d=7 从高 18.96% 变为高 22.18%，同时置信区间整体超限。已按复测更正判断并保留两轮结果。换种子可以检验抽样波动，无法消除看过原图才选参数带来的偏差。仍缺原始设置，不能据此认定已按原文复现。

### 两条曲线只是单位不同吗？

如果怀疑一项统一换算，先固定容差，反算每个点允许的系数。各点范围没有交集，就可以排除这项单独的解释。若存在交集，提前分出其他时段或实例，用整个区间检查。横坐标可插值但纵坐标不一定单调，取上下界时要连同区间内部的节点一起看。另在相同输入上实际切换工具选项，量出它能带来多大差异。

在 [Sivak 图 5b](../directions/qec/SIVAK_STATIC_COMPARISON.md#差距能用同一种单位换算解释吗)中，起点所需的[周期分母](../directions/qec/results/rl-qec-static-20261213/units.csv)互不相容。固定方向扫描看似支持横轴乘 1.46，但直接据此校正训练会误判。对[其他时刻](../directions/qec/results/rl-qec-static-20261213/transfer.csv)放宽倍率和逐点采样区间后，166 点中仍有 76 点超差，且大、小码距偏差方向相反。[实际开关 DEM 分解](../directions/qec/results/rl-qec-static-20261213/dem.csv)只带来 1.05–1.27 倍差异。原始轨迹未作校正。已修正[绘图](../directions/qec/results/rl-qec-static-20261213/static.png)跨接原图 d=5 第 390 轮缺点的问题。复查还发现初始均值和首批探索使用相同种子，原运行保留并注明这一限制。以后应为初始化、探索和评估分配独立随机流。此次为事后分析，作者配置仍不全，不能据此认定技能已按原条件通过检验。

### 同组论文的数值设置能借来用吗？

按作者、物理系统、图号和目标量找同期理论稿。对照驱动、时间条件、可观测量和空间上限。若另一篇给出缺失的截断，先只替换这一项，再放开一个模式，检查高阶矩、平均值和其他对照组是否一起吻合。把这种排查与原先约定的求解分开报告。

[Birnbaum 等](../directions/control/BIRNBAUM_BLOCKADE_COMPARISON.md)的补充图 2 中，加入另一篇时延计算的光子上限后，关联曲线从 0/101 变为 101/101 落入线宽范围。放开一个模式，平均光子数仅变约 0.3%，二阶阶乘矩却约为原来的 2.4 倍。简并和理想强耦合组也排除了把这一限制直接套给所有稳态点的做法。

### 由目标反推脉冲，怎样知道传输真的成功？

[Cirac 等的双腔传态](../directions/control/CIRAC_TRANSFER_COMPARISON.md)给出了脉冲构造和最终占据。复读式 (7) 后的延迟变换发现，旧笔记把第一节点写成了第二节点。原文平移的是发送端算符、驱动和相位，已修正[笔记](kimble/state-transfer-1997.md)。图 2 画的是占据概率，也已改正原先的振幅表述。

1. **先代示例参数，再选根。** 两版式 (18) 在图注参数下都给出负的根号项。按暗态与归一化重推后，两个符号给出的占据相同，只有负的腔模振幅同时使暗态残差为零。[初值与残差](../directions/control/results/cirac-transfer-1997-20261213/metrics.json)保留了印刷式和重推式两条记录。不能据此断定作者计算时用了哪一个式子。
2. **设计和验证分开。** 用暗态、归一化和时间反演设计控制，验证时放开这些约束，保留两个腔模并独立积分泄漏。这样能查出只看图会漏掉的错误。插图与耦合模值吻合，实际驱动若也取绝对值而不补相位，接收概率就从近 1 降到 0.813879。[图 B、D](../directions/control/results/cirac-transfer-1997-20261213/comparison.png)显示了低谷和脉冲反号。
3. **用另一观测量排除局部吻合。** 保留频移的半段解能解释三条占据曲线的形状，反推脉冲却不符合插图。补偿后末态吻合，但发送原子理论零点附近，原图最低仍有 0.00983，超过[事先约定](../directions/control/results/cirac-transfer-1997-20261213/protocol.md)的 0.005。保留[逐点差值](../directions/control/results/cirac-transfer-1997-20261213/comparison.csv)，本篇按部分复现记录。

### 正文保真度吻合，为什么图上的负谷更深？

[Braunstein 与 Kimble 的连续变量传态](../directions/control/BRAUNSTEIN_KIMBLE_COMPARISON.md)给出纯态的保真度和相空间图。按协议名搜到的第三方示例，有的默认猫态相位不同，有的没有探测损耗。先用输入原点的符号和真空方差确定相位、坐标单位，再独立求输出并检查积分。这对有已知输入和归一化条件的分布尤其有用。用卷积算重叠、位移积分和闭式三种方法核对，[量子和经典保真度](../directions/control/results/braunstein-kimble-1998-20261213/metrics.json)都达到[事前约定](../directions/control/results/braunstein-kimble-1998-20261213/protocol.md)的精度。

**离散读图有一个限制。** 逐列只留一个边缘点会漏掉陡坡上相邻两列之间的线段。检查[逐列距离](../directions/control/results/braunstein-kimble-1998-20261213/outlines.csv)发现输入图只有两处超差，补算点到折线的距离后最大值从 17.08 降到 9.76 像素以内。这个补查修正了把长跳跃都解释成物理偏差的风险，原离散判据仍记超差。量子输出有 989 个方向距离超差，换成折线仍有约 69 像素的偏移。今后先按图的画法约定离散点或连续线段，再比较。

**用没参与反推的量检验解释。** 按图中谷深反推的噪声小于无损探测下界，正峰和保真度也随之偏离。仅改变[显示纵幅](../directions/control/results/braunstein-kimble-1998-20261213/outlines.png)能同时对上峰和谷，却把分布积分从 1 改成了 1.22072。把它保留为绘图线索，不能拿它替代归一化结果。缺少作者绘图程序或数组，图 2 继续按未达标记录。本次按原条件通过的范围限于两项保真度和输入中心值。

### 同名协议怎样核对，条件错误率一致就够了吗

[Bravyi 与 Kitaev 的魔态蒸馏](../directions/qec/BRAVYI_KITAEV_COMPARISON.md)给出完整的输入分布、测量、纠正和解码。按 DOI 和题名检索未确认作者工程，改用协议名、输入数和方法名查找[公开实现](../directions/qec/THIRD_PARTY.md#魔态蒸馏)。十五进一示例中的 T 态对应论文 H 型的 A₀。先对目标态、噪声和接受条件，再逐串对照，32768 种输入的分类均相符。公开材料足够定义投影时，可独立计算，留原图和闭式公式作比较。按[事先约定](../directions/qec/results/bravyi-kitaev-20261213/protocol.md)，[三条曲线](../directions/qec/results/bravyi-kitaev-20261213/curves.png)的 300 个顶点与四个公式各 100 点都在容限内。

1. **成功率和条件错误率配对。** 纠正后各分支的未归一化结果完全相同时，只算一支再乘重数。十五进一若只计 μ=0，输入 15% 时成功率从 0.116545 降到 0.000113813，条件错误率始终是 0.167494。用零噪声成功率和全部输入的接受概率都能发现漏计。[投影和递推](../directions/qec/results/bravyi-kitaev-20261213/metrics.json)
2. **分清顺序和成员。** 初次检查把按字典序去重的逻辑基串与按最低位优先枚举的投影支撑集逐行比较，480 个位置有 240 个不符。两边都按完整行排序后，32 个串完全相同。已修正[集合比较](../directions/qec/scripts/bravyi_kitaev.py)，实际位序、相位和解码顺序未动。若比较的是门序或反馈映射，排序会丢失含义。
3. **原式与印刷近似值都要保留。** 先按源图端点和顶点数提出等距假设，用每个横坐标和对角线检查它，避免将坐标取整误差传入陡峭区间。[逐点读数](../directions/qec/results/bravyi-kitaev-20261213/comparison.csv)保留了源图坐标。另用[高精度求根](../directions/qec/tests/test_bravyi_kitaev.py)发现，H 型极化直接算为 0.71704，若先把错误率取三位再换算则为原文的 0.718。两者都报，不能据此认定作者用了哪种顺序。
4. **从原图链接反查书目。** 起初用 DOI 能找到论文，用[同一篇的第 9 页](https://arxiv.org/pdf/quant-ph/0403025v2#page=9)却返回中性原子反馈论文。检索器只识别新版数字编号，旧链接落入了关键词匹配。现已保留旧编号的学科前缀，归并版本，阅读链接仍指向 v2 原页。[检索测试](../tests/test_paper_search.py)用问题、DOI、编号、带页码的链接核对同一运行，另用未收录编号确认不会按关键词返回其他论文。

### 有公开电路和示例脚本，怎样判断哪些条件可以照用

1. **先核对要制备的态和实际计数单位。** Colmenarez 的脚本默认 X 态，图 5 要 Z 态，主运行据图注选 Z。正文说非旋转 d = 5 的 UE 用 44 个门，代入表 1 公式和逐门计数都得到 52。本地按表 1 只数含 CX 的并行层，保留与正文相差 8 个门的记录。遇到总数冲突，把公式、例子和原文件分三列核对。[层数与门数](../directions/qec/results/colmenarez-fig5-20261213/table1.csv)
2. **图上有误差棒时，检查示例公式能否产生原图。** 先把对数轴端点变回概率。示例把 q(1−q) 放在根号外，按它反推，36 个低错误率点只需 11–97 次采样，连一次错误都无法给出这么小的非零概率。按二项标准误推算均接近 1000 万次，和示例 10 万次也不同。作者没定义误差棒，保留推测，本地不沿用示例误差公式，也不据此改[事前容限](../directions/qec/results/colmenarez-fig5-20261213/protocol.md)。[计算结果](../directions/qec/results/colmenarez-fig5-20261213/bar_check.json)
3. **用偏差的分布决定怎么查。** 各组共用输入时先去重，分别看布局、方法和误差方向。孤立低计数点用原输入换种子复查。整条曲线同向偏移时，找同一实现中正常的对照组，比较操作对象、重复次数和次序。先检验换序是否影响结果，再一次只改一项，用新种子检验整条曲线。此次顺序差异可由门对易排除，重复次数能解释偏差，但无法单凭拟合认定作者代码有错。[原始 450 组](../directions/qec/results/colmenarez-fig5-20261213/comparison.csv) · [诊断约定](../directions/qec/results/colmenarez-fig5-20261213/diagnosis.md)

## 用实际论文检验阅读和仿真的方法（2026-12-11）

这次用两道不提供既有答案的题检查论文精读与仿真技能（本地文件 `skills/quantum-paper-reader/SKILL.md`）。第一道给新旧两版同一批材料和同一问题，检验修改带来了什么。第二道换论文和指标，检验这些做法能否迁移。

| 任务 | 实际观察 | 下次能复用的做法 |
| --- | --- | --- |
| GraphQEC，哪种换算生成了发布表，这个点怎样重跑？ | 新旧两版都从 80,000 次采样、每次 12 位、共 173,205 个出错位还原出 3.594316%，辨认出另一份评估代码会给出 3.261713%，也都识别了按失败 shot 停止和同一 shot 中逻辑位的相关性。新版还找到并行进程至少间隔 30 秒才同步，解释了实际记录的 28,754 个失败 shots 如何超过 1,000 的停止阈值，并注明换种子另存结果。[原表计数与本次仿真](../directions/qec/GRAPHQEC_COMPARISON.md) | 先用已经发表的计数判定作图调用了哪个函数。记录何时检查停止条件、进程如何汇总，同时留下实际采集量。相同种子重放和新种子抽样各有用途。 |
| Peters 修订图 3，四个面板各支持什么结论？ | 在另一篇论文上，仅给原始材料。测试者读出浅色带连接理想与受扰仿真，虚线标训练点；实测存活率在 +25 MHz 低于理想曲线，在 −5 MHz 高于它。按 522 个实测回合分组，在 37,456 个窗口上从权重独立计算，实验训练策略给更深阱的比例与归档同为 89.561085%，14 项梯度敏感度的最大绝对差为 9.63 × 10⁻¹⁰。[图 3 对照](../directions/control/CAVITY_COMPARISON.md) · [独立重算](../directions/control/results/peters-fig3-20261211/skill-transfer-comparison.json) | 按面板辨识仿真、实测、带状区域和参照线。检查会推翻局部排序的点。窗口有重叠时，按产生窗口的回合重抽样。 |

这两题分别检验了并行停止规则和跨论文的图表解读。只有 GraphQEC 做了同题新旧对照；这些结果还不能估计通用读对率。

Wang 等人的 Tetris 图 3 同时画出了位移均值、标准差和幂律拟合线。从三条虚线读出非零截距后，还原的指数为 1.0310、0.7357、1.5980，符合图注的 1.03(7)、0.736(6)、1.6(1)。另取顺序搬运的七个原图均值，与仿真均值分别按带截距幂律等权拟合，指数为 1.4701 和 1.4801。两组散点的指数接近，但 289 个目标原子时，平均位移仍比原图少 98.029 格。作者生成虚线时的权重、范围和拟合输入仍待确认。[三条拟合线与 28 点原值和仿真对照](../directions/rearrangement/TETRIS_COMPARISON.md#原图的三条拟合线与散点)

原子不足发生在搬运开始前。按各格独立、装载概率 50% 的假设计算，交错阵列 130,000 个初态中预计有 3,085.87 个不足，实测 3,084 个。论文报告全部仿真中有 0.18% 原子不足，未给各规模的分母。改变装载总数或移动目标起点，都没有同时对上交错阵列各点的均值和标准差。第二份公开实现对同一批紧凑阵列比较了两种原子选取规则，改用其中的优化策略后，八个点的均值仍高于论文 2.067 至 14.163 格。图 3 保留为部分复现，技能在这个目标上的有效性仍未得到验证。[装载条件、搬运规则与剩余偏差](../directions/rearrangement/TETRIS_COMPARISON.md#独立装载是否解释了原子不足和交错位移的差距)

为区分“生成 10,000 个初态”和“取得 10,000 个成功结果”，让每个规模沿同一随机序列补足成功次数。两种停止规则均使用修正前的搬运方案，28 个均值最多相差 0.058 格。顺序 N=289 的 10,000 次原本就全成功，补抽规则对这里的 98.029 格差距没有影响。[两种停止规则的逐点结果](../directions/rearrangement/results/tetris-fig3-20261211/success-budget.json)

图 2a 提供了能逐步检查的初态和目标。检查全部 19 个原子时，发现只回放选中的 16 个会漏掉第六步的端点重合。按图注明确的行内分配顺序处理多余原子后，十步活动行列都与原图相符，整幅阵列九帧相符。将这个行规则用于图 3 同一批紧凑阵列，八个均值差都缩小，仍高出原图 1.245 至 16.805 格。顺序基线另做一次固定配对换计分、一次固定计分换配对，发现横纵计分会使七个规模从偏低变成偏高。[图 2a 逐帧及图 3 配对试验](../directions/rearrangement/TETRIS_COMPARISON.md)

顺序基线先前算出的 16.000 格降幅混合了选哪些原子和把它们分到哪些目标两件事。重放同一批 289 个目标的初态，按横纵距离计分，锁定原子后重新配对使均值降低 1.387 格，随后允许重选原子又降低 14.614 格。此时已用全部候选求最小值，仍比原图高 59.707 格。反向保持直线计分，改用横纵方案选中的原子，只补回原先 98.029 格差距中的 6.502 格。今后遇到同时选成员和配对的算法，可用这两个方向区分选取规则与计分的影响。作者在图 3 中采用的代价和逐次配对仍待确认。[七个规模的逐项对照](../directions/rearrangement/TETRIS_COMPARISON.md#图-3-顺序搬运中选原子与重新配对的影响)

检验技能时，成功范围由事先选定的目标和精度决定。在另一篇 Schuld 论文表 I 上，新旧两版根据原始电路独立仿真，按原文三位小数都还原了六个理论概率中的五个。第二个输入的接受率两版都为 0.913590387，原文为 0.913，整表未达标。此次对照未显示新版成功率提升。[表 I 和两版结果](comparisons/quantum-interference-classifier/README.md#表-i-的两条量子线路)

## 哪些结论复现了，哪些做法值得沿用

| 案例 | 值得沿用的做法 | 论文结果、本次结果和仍有的差异 |
| --- | --- | --- |
| [Sivak 等图 5b、5c](../directions/qec/SIVAK_SCALING_COMPARISON.md) | 从轨迹推算速度时，先查图注公式的值域。折线会省略点，按散点和颜色恢复轮次，固定同一批时刻比较两轴。若局部噪声作用可追踪，用各通道不同的标记概率，比较反向传播和正向探测概率。 | [局部依赖](../directions/qec/results/rl-qec-scaling-20261213/locality.csv)在两基均吻合，d=5 至 15 每个探测器最多涉及 25 个门。原图复算阈值偏 +0.26%。直接按图注重建图 5c 会遗漏 65 个横坐标大于 1 的点。[同一批 315 点](../directions/qec/results/rl-qec-scaling-20261213/paired.csv)用倒数后两轴平均误差均小于 10⁻⁵。已并列两种结果，保留[全框拟合](../directions/qec/results/rl-qec-scaling-20261213/slopes.csv)中档超差。作者的作图过程未确认，原图复算不计作训练。[另做的独立训练](../directions/qec/SIVAK_STATIC_COMPARISON.md)仍缺作者配置，未达到复现标准。 |
| [Sivak 等图 S8](../directions/qec/SIVAK_STIM_COMPARISON.md) | 在线学习有探索成本时，先累计固定、理想、随机和均值策略的计数，再用同一分母拆出跟踪收益和探索代价。排名不符时，固定门噪声，只换采样种子复查。 | [主扫描](../directions/qec/results/rl-qec-stim-20261213/metrics.json)中档收益约 +0.810，原图约 +0.797。强探索的额外事件偏多，弱探索在后半周比原图跟得更紧。[三个种子](../directions/qec/results/rl-qec-stim-20261213/repeats/summary.csv)均未复现排序。周期 150 时中档均值收益为正，计入探索后三次都为负。 |
| [Birnbaum 等表 I](../directions/control/BIRNBAUM_BLOCKADE_COMPARISON.md) | 总激发数守恒的无驱动系统可分块核对态数、简并度与能量，随后另解驱动耗散稳态。 | 19 行非负支和相应负支的简并度全部吻合，能量最大绝对差 0.000427。稳态四点过三点。[能谱](../directions/control/results/birnbaum-blockade-2005-20261213/levels.csv) · [稳态](../directions/control/results/birnbaum-blockade-2005-20261213/steady.csv) |
| Peters 初版图 6，反馈前后的透射率标定 | 两个面板先在阱中心的静止原子上比较读数。锁定热分布样本，只交换探针光子数，再用同一个实测透射率反演。 | 按各自探针重算，101 个点与归档的最大绝对差为 1.31 × 10⁻⁶，初态能量 429(48) μK、末态有效温度 45(10) μK 均与原图一致。若末态误用初态探针，反演温度会低 28.51 μK。[原图、仿真和单参数对照](../directions/control/CAVITY_COMPARISON.md#peters-calibration) |
| Peters 修订图 4，微分控制器最终选参 | 用原验证种子给入围参数重新评分，选定后再用单独的测试种子报告冷却效果。检查不同工况的读出时，固定同一组光子计数和控制器，分别记录归一化读数和限幅后的阱深。 | 两个工况共 2,048 个验证回合，八个平均奖励与作者归档的差值均为 0，赢家均相同。固定七窗重放时，同样的 18 个光子在两种标定下读作 −0.02529 和 +0.03333，最终请求的阱深却都达到上限。仅凭动作相同无法判断输入标定相同。[选参、测试与七窗读数](../directions/control/CAVITY_COMPARISON.md#peters-differentiator-selection) |
| Peters 修订图 4，从头调参能否找到作图用的微分控制器？ | 从原始候选开始，分别固定产生候选和产生动力学轨迹的种子。保存细化和验证的排名，将本轮选出的参数送入测试程序，单独计算能量和存活率。 | 八次搜索的 24 个参数和八个验证奖励均与作者一致。标准工况中最终控制器在细化时排第 7，在同一批验证回合上比细化首名多得 21.59。提前按细化名次截断会错过它。两工况的测试能量和存活率均与原图一致。[搜索名次和论文结果对照](../directions/control/CAVITY_COMPARISON.md#peters-differentiator-search) |
| Peters 修订图 4，Kalman 控制器怎样搜索反馈相位？ | 用原种子重建局部扰动，找到真正跨过周期边界的候选，核对评分时采用的相位。这个做法也适用于以角度为搜索变量的控制器。 | 1,536 个新增扰动中有 81 个相位越界，作者把它们绕回一个周期内。八次搜索选出的 48 个参数与作者逐项相同，两工况的能量、存活率以及高温冷却曲线也吻合。[搜索、测试与相位实例](../directions/control/CAVITY_COMPARISON.md#peters-kalman-search) |
| Peters 修订图 4，同一批粒子滤波轨迹怎样算能量柱和冷却曲线？ | 当不同随机种子留下的幸存数不同时，固定原始轨迹，逐面板核对每个种子等权还是每条轨迹等权。 | 从头调参共 180,224 回合，八次选出的参数和验证奖励与作者逐项相同。两个最终控制器与已独立测试的配置一致，复用 10,000 条轨迹后，能量柱、存活率和 100 点高温冷却曲线的均值与标准误差值均为零。高温能量柱若合并所有幸存轨迹，会高出 0.009402 μK。冷却曲线若改为种子等权，在 1.092 ms 会低 0.018381 μK。[两种工况的对照和幸存数](../directions/control/CAVITY_COMPARISON.md#peters-particle-search) |
| Zen 图 21，七比特 Steane 码的网格连通性 | 将导线上的比特标签与物理布局对应，逐个检查双比特门是否相邻，再核对无噪声下的全部码稳定子、逻辑量和报警位。 | 正确接线的 11 次 CX 都在相邻格点上，8 项无噪声期望均为 +1，两种布局共 54/54 个可辨值达标。故意把行号当标签后，7 次 CX 越过相邻边，4 个码稳定子的期望变为 0，门数、逻辑 Z 和报警位读数仍相同。[图 21 逐点对照与错接试验](../directions/qec/ZEN_STEANE_CONNECTIVITY_COMPARISON.md) |
| Zen 图 21b，两条逐点达标的曲线在低噪声下谁更低？ | 枚举通过报警筛选仍出错的双故障，沿噪声轴分别计算接受概率和“接受且错”的概率。若作者的固定解码表未公开，在两条电路上同时只改一个并列恢复条目，检查排序。 | 本地固定表下，全连接有 1,840 种有害双故障，网格有 1,776 种，低噪声时网格出错更少，p ≈ 0.04850 时两条曲线交叉。另有 6 个并列条目各自足以翻转低噪声排序。原图低噪声下有 6 个可比点读出相反顺序，仍缺作者的逐点计数和解码表。[计数、交叉与原图对照](../directions/qec/ZEN_STEANE_CONNECTIVITY_COMPARISON.md#低噪声下哪些故障会漏过报警) |
| Zen 图 21，五比特电路的网格连通性 | 论文用一个百分数概括两条曲线时，按同一噪声点和同一基线计算相对增幅，同时报告绝对百分点差。单列低噪声拟合系数的比值。 | 75 个可辨点全部达到约定精度。p ≈ 0.05135 处的逻辑错误率高 2.152 个百分点，相对高 48.58%，原图散点约高 2.263 个百分点、相对高 51.69%。图中低噪声拟合系数的相对增幅为 30.67%。附录的“约 25%”缺少对应的区间或平均方式。[图 21 逐点对照](../directions/qec/ZEN_FIVE_CONNECTIVITY_COMPARISON.md) |
| Zen 图 6c、6d，五比特逻辑负态制备 | 从无故障目标确定逻辑 X 的负号，同时保留接受率与接受样本的错误率。曲线交叉或标记重叠时，追到作者作图文件，检查能否分离出各组数据。 | 强化学习相对手工电路的接受率优势在 p ≈ 0.05135 为 18.63 个百分点（原图约 18.65），条件错误率代价为 0.138 个百分点（原图约 0.162）。五条曲线共 94 个点可判，全部达标。基线有 6 个点在源文件中也合成在同一位图，只列仿真值。最后三个高噪声点，仿真中的错误率排序反转，图面至多相差半个纵像素。[原图与逐点对照](../directions/qec/ZEN_FIVE_VERIFICATION_COMPARISON.md) |
| Zen 图 6c、6d，七比特 Steane 制备 | 固定同一编码，在相同的门错误概率下同时比较接受率与接受后的逻辑错误率。放大原图标记，只在能分辨两种电路的点量化优势。 | 接受率 40/40 点、条件错误率 60/60 点符合预定精度。在 p ≈ 0.094 时，强化学习电路比 Goto 多接受约 1.74 个百分点（原图约 1.81），条件错误率少约 0.23 个百分点（原图约 0.40）。原图低噪声处两种标记重叠，逐点排序受读图精度限制。[五条曲线与全部读数](../directions/qec/ZEN_STEANE_VERIFICATION_COMPARISON.md) |
| Zen 图 9b，比较两种逻辑零态制备 | 先求无故障辅助位的联合读数，再分别确定接受规则。用附录曲线检查接受率，按综合征求最佳解码能达到的最低错误率。 | 稳定子测量 20/20 点、flag 法 13/20 点达标。p ≈ 0.028 时，flag 接受率 79.07% 与附图约 79%–80% 一致，逻辑错误率仍高出原图约 0.000496。低噪声改善 4.302 倍，论文约 5 倍，整幅图保留为部分复现。[图 9b 全部 40 点与下界](../directions/qec/ZEN_SURFACE17_COMPARISON.md) |
| Fujii 与 Nakajima 图 5，短时记忆和奇偶校验 | 分别核对单延迟曲线显示的区间与总容量公式的求和区间。每个实例保留端点和背景值，改变计数后重新算标准差。 | 两条线性基线及单虚拟节点的奇偶曲线达到精度。短时记忆峰位五档有四档一致，总容量整线为 0/10。诊断中逐实例扣除零延迟项，奇偶总容量有两档达到门槛，作者作图是否扣除此项仍未知。[537 个图上均值与端点诊断](../directions/control/FUJII_RESERVOIR_COMPARISON.md) |
| Fujii 与 Nakajima 图 5b 左，短延迟奇偶校验 | 用独立的逐窗运算核对标签，再逐实例恢复扣背景前的测试相关系数平方。改变采样时刻时，同时检查理论上应接近零的单节点读出和原图响应强的多节点读出。 | 按原公式回放的 88 万个标签全部一致。V = 50、延迟 3 时，本地扣背景前最高仅 0.15345，原图校正后的均值约 0.94707。段首采样能解释单节点趋零，却使双节点延迟 1 的差距更大。本轮未确认导致主曲线偏低的实现错误，图 5 仍为部分复现。[原图与三种读出条件](../directions/control/FUJII_RESERVOIR_COMPARISON.md#奇偶校验的差距从哪里出现) |
| Zen 等表 I，检查搜索环境能否接受公开的 Steane 电路 | 将已知电路和从空电路训练分开。固定门序，只更换动作到故障的映射，逐门比较分数，再用独立模拟器枚举真实故障。 | 故障分数首次在第 6 门分歧。修正映射后，第 14 门三项均得满分。174 个门后故障中，20 个有害故障都被报警读出检出。[同一电路的三种计分](../directions/qec/ZEN_TABLE1_COMPARISON.md#同一条已知电路在训练环境中能否得满分) |
| Zen 等表 I，训练中找到了哪些最终策略未保留的电路 | 沿有提前结束回合的三个原随机流补记动作，核对回合数、边界和已有的最终门序，再独立检验候选。复跑另记计算量。 | 95 条提前结束的门序全部通过容错检查，其中 7 条达到论文的 11 个双比特门、1 个报警辅助位。按作者规则从最终策略生成电路，入选 0/10。这样可以区分搜索曾经达到的用量和按原规则交付的结果。[训练中找到的电路与最终选取](../directions/qec/ZEN_TABLE1_COMPARISON.md#训练中找到的电路与最终选取) |
| Zen 等表 I，为什么训练能找到合格电路，最终未能选出 | 同一段成功门序分别用发现时和训练结束时的策略打分。固定最终权重和初态，只改变取门方式，并检查网络在重复动作处看到了什么。 | 7 条路径在发现时各有 3 至 7 步使用非首选门。6 号最终按首选门在两个观测之间循环，按概率抽样则有 8/1,024 次达到表 I 用量。仅凭最终生成失败推断训练已遗忘所有合格解，会误判这次结果。[逐门干预与冻结权重对照](../directions/qec/ZEN_TABLE1_COMPARISON.md#为什么训练中能找到合格电路最终却没有入选) |
| Zen 等图 13，距离 5 的逻辑零态制备 | 同为 38 个 CX 和 3 个 flag 的两条公开电路，逐线核对后仅一条与附录相符。用各 flag 均未报警的试次作分母，独立计算逻辑错误率。 | 完整电路的三阶标度、仅编码基线的一、二、二阶标度均复现。52 个可辨点均达预定精度。25 比特电路在图中标为 55 个 CX，附录和对应文件均有 54 个；该项保留差异，原因待查。[论文读数与本次结果](../directions/qec/ZEN_DISTANCE5_COMPARISON.md) |
| Zen 等表 I，全连接的距离 3 逻辑态制备 | 用码稳定子和带符号逻辑算符独立定义目标，先施加逻辑翻转确认能检出错态。两处原文对逻辑轴的定义有分歧时，用同一组电路和故障分别检验。 | 两种方法的 20 组资源逐项相同。按表 I 同页的逻辑轴，理想态与单故障检查通过 16/20。余下四组 Shor 态都符合第 IV 节列出的例外。按这个约定，19 条电路的 4,557 个单故障中，864 个有害故障均触发报警。[逐项数值与 Shor 算符期望](../directions/qec/ZEN_TABLE1_COMPARISON.md) |
| Lahiri 与 Marquardt 表 III，双向码转换 | 将逻辑输入与参考比特纠缠，逐个检查所有测量分支。用原文的故障集合检验两条线路，再按同一规则给图 6a 的失败门序计分。适用于门序、噪声位置和失败条件都已给出的容错线路。 | 两方向各七项均与论文精确一致。1,146 种单故障中，静默超重与不可解码事件均为零。反向 128 个理想分支全对，作者的失败门序则在相同位置重现 1 个静默单故障。技能在这两行通过，整篇仍为部分复现。[逐项对照](../directions/qec/LAHIRI_CODE_SWITCH_COMPARISON.md) |
| Lahiri 与 Marquardt 表 I，四条逻辑零态制备基线 | 按表内文件名或引文图号取电路，用被引论文的生成子独立定义目标态。按给出评分的论文补齐辅助读出，计算同一噪声模型下的门资源、故障数与一阶权重。 | Goto 七比特和 Zen 七、十九、二十五比特四条线路全部达到原表精度。在同一组单故障上忽略报警，分别出现 30、20、156、116 个超重残差；采用原文读出时，四条线路的静默超重单故障均为 0。本轮没有发现新的数值错误。[原表、仿真与忽略报警的对照](../directions/qec/LAHIRI_STATE_PREPARATION_COMPARISON.md) |
| Lahiri 与 Marquardt 表 II，三条立方码逻辑 Hadamard 基线 | 按被引论文的码定义检查理想逻辑门，再按给出表 II 的论文把 X 基制备和读出拆成允许的物理操作，逐个注入单故障。 | 直接用源文件的 X 基读出时，三条线路的理想逻辑结果都正确，深度却各少一层。按 H 门再测 Z 计数，深度恢复为 19、15、18。三行共 21 项均与原表精度相同，1,002 种单故障中无静默逻辑错误。[原表、故障和两种深度](../directions/qec/LAHIRI_CUBE_HADAMARD_COMPARISON.md) |
| Lahiri 与 Marquardt 第二版表 II，两辅助比特的 Reed–Muller 逻辑 H | 用无噪声参考比特检验任意逻辑输入。H 交换 X 和 Z，输出的逻辑 X 应与参考 Z 相关，逻辑 Z 应与参考 X 相关。辅助线测后复用时按测量次序保留各次读数。 | 64 个理想分支全部满足 14 个码稳定子和两项逻辑关联。819 种单故障共 52,416 个分支，静默超重和不可解码均为零，深度 37、双比特门 46，均符合原表。[第二版图 6 与表 II](../directions/qec/LAHIRI_V2_COMPARISON.md) |
| Lahiri 与 Marquardt 表 I，原生表面码的高阶故障 | 辅助线测后不复用、末端仅有条件 Z 时，延迟测量并用受控 Z 实现反馈，检查数据是否处于目标纯态。对线性传播的故障按报警位配对，放宽位置限制后仍无超重残差，就能证明原集合的静默超重数为零。 | 码距 9 的检查覆盖 2⁴⁰ 个理想分支。三、四阶分别检查 288 和 9,134 种去重残差，全都满足重量上限。四个码距的作者电路逐项符合原表。[覆盖范围和低阶独立对照](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#怎样覆盖高阶故障) |
| Lahiri 与 Marquardt 表 I，ME 的局部门序 | 当不同检查的故障贡献可以按对相加时，先用已知门序对照逐位置传播，再允许每对检查独立取最小值。即使选择互相冲突，所得之和仍是下界。 | 48 条电路的分项与总数逐项吻合。单轮、数据位两次 H 的 ME 即使各检查任选 24 种顺序，三个码距仍至少多 4,480、23,744、74,880 对。这排除了单独换序可以消除偏差的解释。[计算和适用范围](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#每个检查单独换序能否消除偏差) |
| Lahiri 与 Marquardt 表 I，复用 ME 和 UEA 的故障计数 | 数据站暂时无法直连时，按版本 DOI 查公开存档，核对记录页的文件大小和摘要。若原件附带破坏性读出，先核对读数引用，再分开制备与验证。逐线核对门序、方向和读出，按实际测量次序重排反馈索引。只有故障位置分组和每组残差重数都保留时，才沿用旧计数。 | 七条原件与已有仿真相符。Stim 正向传播的 12,041 种单故障与反向计算逐项一致。另直接枚举 14,106,762 对不同位置的故障，六项二阶数全部吻合。码距 3 若按辅助位编号排序套用反馈，会得到错误的理想态。[原件与计时](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#原始电路与表-i-的对照) · [逐项结果](../directions/qec/results/lahiri-surface-sources-20261213/metrics.json) |
| Lahiri 与 Marquardt 第二版表 I，144 比特 gross 码制备 | 若报警和残差都按异或传播，且无报警事件的允许重量等于阶数，可以从超重单项出发，逐次消去一个亮着的检测位，最后两项查表。含有无报警真子集的情形由低阶结论覆盖。 | 六阶留下 79,740 种待查残差，每一种都找到重量不超过 6 的代表。一至六阶静默超重数均为零，herald 为 105.60，waste 为 0.00。附录物理态符合预期，独立逻辑基下的位串与原表有别。[高阶检查与位串](../directions/qec/LAHIRI_GROSS_COMPARISON.md) |
| Lahiri 与 Marquardt 图 3a，搜索中每一代的最佳电路 | 多项指标按优先级选同一个程序时，按搜索编号和代数对齐所有面板，保留空值。若不同版本重画了同一次搜索，用各自的刻度换算，再拿附录笔记的代数和分数核对。 | v1 线性图与 v2 对数图的 42 代共 126 项相同。三段笔记的深度变化逐一吻合。无工具 1 第 9 代首次三项清零时是 213 层。若逐列取历史最小值会误报为 165 层，七条曲线合计会错 11 代。[逐代数据](../directions/qec/references/lahiri-search-v2/fig3a.csv) · [读图和选优](../directions/qec/LAHIRI_SEARCH_COMPARISON.md#为什么更深也会刷新纪录) |
| Lahiri 与 Marquardt 图 4，核对不同模型刷新纪录的比例 | 有分子、分母和柱形图时，先按图注限定统计区间，再用分数核对柱长。用公开的单篇笔记确定分词方式，分开记录程序、工具调用和工具内电路评估数。 | 九项比例与图示相差均小于 0.01 个百分点。图 8 按空白分词得到 173、206、445 词，均与图注一致。正向转换的 70 个程序排除了冷启动和最佳代之后的部分，无法推出总预算。[模型贡献](../directions/qec/LAHIRI_SEARCH_COMPARISON.md#图-4-和图-8-的模型贡献) · [图 4 读数](../directions/qec/references/lahiri-search-v2/fig4.csv) |
| Lahiri 与 Marquardt 图 8a，验证模型笔记里淘汰候选的理由 | 笔记给出失败改动和输出残差时，把故障注入位置和最后的数据误差分别记下。沿后续 Clifford 门传播 Pauli，检查测量是否翻转，再用 Choi 检查量对照直接注错后的输出。 | 两条电路同为 20 层。失败方案在 CX 6 → 15 后注入 X₆ Z₁₅，经过 CX 9 → 15 与测量，数据位留下 X₆ Z₉，四个读数仍为 0。逐门结果和作者笔记吻合。[推导与原图](../directions/qec/LAHIRI_SEARCH_COMPARISON.md#第-27-代的成功和失败门序) · [原始故障记录](../directions/qec/results/lahiri-code-switch-20261211-r2/metrics.json) |
| Schuld 等表 II，核对零错误率 | 固定特征和每类训练数，为每个测试样本选出最有利的同类和异类训练点，求正确类别相对另一类的最大概率差。这样能判断某次误判能否靠更换划分消除。 | 在四维 Iris 第 2、3 类先做二阶映射、再全体标准化和逐行归一化、每类取 40 个训练点时，有六朵花只要进入测试集就一定判错。本次分层错误率为 8.080%，论文为 0%。作者的实际特征处理和划分仍待确认。[判决、六个样本与适用条件](comparisons/quantum-interference-classifier/README.md#表-ii-的-iris-零错误率能否直接对照) |
| Schuld 等表 I 和图 4，干涉分类器 | 用作者的两条原始线路核对接受概率和接受后的类别概率。需要同心圆样本时，从原始矢量图取全体 100 个标记，重叠点也保留。 | 表 I 六项精确概率与论文理论值最多相差 0.00059。同心圆二阶映射使错误率从 61.220% 降至 0.125%，原文从 62% 降至零。这个收益没有推广到 Iris 第 2、3 类，二阶映射反而使本地错误率从 7.075% 升至 9.205%。[两张表及数据划分对照](comparisons/quantum-interference-classifier/README.md) |
| AtomMovr 图 2a，原子寿命越长，能以 50% 概率填满的阵列越大 | 先从作者保存的逐次结果重建成功率，再用公开算法独立运行 44 组、每组 500 次。拟合沿用原图的 40 个点，另存原图略去的 36 位点阵列结果。 | 40 点的成功率平均绝对差为 **0.83 个百分点**。寿命为 10、100、1,000 秒时，作者数据拟合的阈值依次为 242.6、887.4、3,137.1 个位点，本次为 247.1、892.8、3,100.3，相差 +4.5、+5.4、−36.8。10,000 秒时两边的阈值都超出最大的 4,624 个位点，只能作为外推。[成功次数、阈值与曲线](../directions/rearrangement/ATOMMOVR_FIG2A_COMPARISON.md) |
| AtomMovr 图 2b，多轮重排能提高填充率 | 先用作者逐次仿真数据恢复原直方图。本地让一、二、三轮重排共用同一批 1,000 个初态，各组独立抽取损耗，保留所有试次，按原分箱比较。 | 两边都是第二轮提升最大，第三轮仍有收益。三轮平均填充率由论文的 98.264% 到本次的 98.434%，高 0.170 个百分点。峰值箱有 465 对 469 次，但低于 95% 的有 22 对 7 次。平均值和主峰相近，低填充率尾部仍有差距。[分布、分箱和逐次数据](../directions/rearrangement/ATOMMOVR_FIG2B_COMPARISON.md) |
| Anteneh 等图 5，带噪标签下的失谐估计 | 按作者日志重跑 20 个候选及各自停止轮数，固定入选配置，从头训练十个集成成员。在相同的 40 个失谐点同时检查论文门槛和方法排名。 | 均方根误差低于 0.52 的点数，作者权重为单网络 39/40、集成 40/40，本次两者均为 40/40。单网络和集成的平均误差，作者日志为 0.225344 和 0.211875，本次为 0.205841 和 0.212879，分别相差 −0.019503 和 +0.001003。抗标签噪声的结论重现，集成的平均误差优势没有重现。[图 5 独立重训](../directions/imaging-readout/ENSEMBLE_COMPARISON.md#图-4图-5-带噪声一维网络的独立重训) |
| Reinschmidt 等图 4b，策略能补偿突然出现的频率偏移 | 在有突变和无突变两组使用相同的 200 个装载噪声种子。按策略第一次能看到突变的时刻对齐动作，再逐步比较到回合结束。 | 第 16 步首次能响应，突变组相对恒定组多调的红失谐约为论文 0.775Γ、本次 0.684Γ，差 −0.091Γ。末步两组都接近论文，但第 24 步已分别高出约 3.841Γ 和 5.324Γ。本次重现了补偿方向，提前进入最大红失谐的差异只有看完整轨迹才发现。[图 4b 逐步对照](../directions/control/COLD_ATOM_COMPARISON.md) |

**公开实验数据的离线重算。** Isogawa 等人图 3 的 60 格通过次数、图 4 对应补表 S1 的 36 组分类计数，均从逐条作答记录重算，与作者逐格相同。图 4 的误差棒沿用作者区间。这一案例能确认已发表统计的计算过程，计入离线重算。[数据、计数和误差棒来源](../directions/control/NV_SENSING_COMPARISON.md)

## 已确认的错误和修正

**复现目录里有记录，Git 里却缺代码。** 在本地提交 `16aeff9` 中，[Bravyi–Kitaev 两套协议](../directions/qec/BRAVYI_KITAEV_COMPARISON.md)已登记成功，但按目录中的结果路径和入口逐一查 Git，发现脚本、测试和对照文件均未提交。用论文源包重算，四个测试通过，指标、数值表和图与留存结果逐字节一致，已在 `cdd2faf` 补交八个文件。[对照数据](../directions/qec/results/bravyi-kitaev-20261213/comparison.csv)可从提交中取回。今后按[研究指南](AGENT_GUIDE.md#数据和结果应怎样解释)核对入口、本地依赖和结果，并在汇报中给出提交号。

**授权推送后，要确认远端分支已更新。** 上一轮补交了本地代码，私有仓库仍停在 `5304634`。两边有独立的提交历史。这次从本地 `87629090` 及此前的提交提取复现文件，在同步副本复跑后推到[私库 main 的 3f9be30](https://github.com/wq19901103wq/quantum-paper-lab/commit/3f9be307e05e9026ab044eb02f78e5587ca06620)，用远端分支确认版本。今后已有推送授权时，按原范围完成这一步并给出链接，保留公开版原有范围。

**从提交导出后再跑一次，才能发现工作区里被忽略的输入。** [Sivak 图 5c](../directions/qec/SIVAK_MATCHED_COMPARISON.md)在工作区能跑完，导出 `e694e17` 后，用计数重算的七份数据和图也一致，但[配对测试](../directions/qec/tests/test_sivak_threshold.py)缺初始和理想门错误率。补入这些数组后，[速度分析](../directions/qec/scripts/sivak_speed_analysis.py)会进一步读取奖励基线。已在 `df761ee2` 和 `24d85f36` 补齐两组输入，104 项相关测试通过。复查时只从外部接入声明的依赖和上游文件，同时跑报告命令和相关测试。用于后续训练的完整模型状态仍由本地保存。

| 错在哪里 | 怎样发现，怎样改 | 修正后的结果与可复查的位置 |
| --- | --- | --- |
| 把图 5a 的仿真频率归给 Willow，按单个熵系数推断整个曲面的临界值。还把周期 150 对应的频率写成低于 1/150。 | 对读图 4b、图 5a 和补充 VI A。已改[旧报告](../directions/qec/QEC_RL_STEERING_COMPARISON.md)与脚本说明，保留六组原记录。 | [三档扫描](../directions/qec/results/rl-qec-stim-20261213/metrics.json)仅能把最高收益跨零的周期夹在 150 和 300 之间。周期 150 中档只看均值为 +0.123，计入探索为 −0.061。 |
| 把单条曲线贴合当作模型截断已经收敛的判断，在光子阻塞例子中会出错。 | 对同一驱动逐个放开偏振上限，同时复查简并和理想对照。借来的上限在两组都超差，已将它限定为[事后排查](../directions/control/results/birnbaum-blockade-2005-20261213/diagnostic-plan.md)。 | [补充图 2 对照](../directions/control/results/birnbaum-blockade-2005-20261213/figure2.png)保留两种曲线。主结果用逐级收敛解，修正点 0.053929 与原文 0.02 的差仍未消除。 |
| Peters 图 4 的本地对照脚本把总状态固定写成通过。 | 已改为根据搜索和测试两项结果给出总状态。在微分控制器正式输出的临时副本中，只改一个幸存回合的能量，搜索仍通过，测试失败，脚本以状态码 1 结束。 | 用原始数据复跑仍通过，逐项对照文件与旧文件逐字节相同。错误影响失败时的报告，已发布的微分控制器数值仍成立。[对照脚本](../directions/control/scripts/peters_differentiator_search_compare.py) |
| Zen 正式版附录 O 称五比特网格电路多 5 个双比特门，与同版图 8 及正文相差 1 个。 | 按图 8b、8d 逐个标出 CX 和 CZ。两条电路各有 2 个报警位，全连接为 9 CX 加 3 CZ，网格为 10 CX 加 6 CZ。 | 图上门数为 12 和 16，实际多 4 个，与正文第 13 页一致。仿真沿用图示门序。[门序与出处](../directions/qec/ZEN_FIVE_CONNECTIVITY_COMPARISON.md#门数与电路来源) |
| Zen 正式版第 14 页的两处文字与图不符。 | 图 9a 逐门数出 12 个 CX，与图注相同，正文写 14 个。正文还称 p < 0.03 时 flag 接受率高于 90%，附录 O 图 21a 在 p ≈ 0.028 的同一布局只有约 79%–80%。 | 按图示门序计算，本地接受率 79.07%。这些出入已定位到原文；图 9b 的七个超差点仍缺少完整解释。[具体门序、读数与差值](../directions/qec/ZEN_SURFACE17_COMPARISON.md) |
| Zen 发布版的 Steane 训练环境漏收单比特动作的故障行，并将为单比特门填充的恒等操作计入分母。 | 逐动作比较本应注入的 3 或 15 种故障与实际查到的集合。修正映射后，用混合一、双比特门的小例单独检查分母。 | 100 个动作只生成了 84 行。修正映射就使附录电路的最终均分由 0.987302 升至 1。分母另有影响，在 18 个真实故障、4 个静默有害的两门例子上，故障分从 0.866667 改为 0.777778。历史作表配置仍未知。[逐门记录](../directions/qec/results/zen-steane-search-20261211/reward-replay.json) · [分母对照](../directions/qec/results/zen-steane-search-20261211/ppo.json) |
| Zen 表 I 首轮把所有非零 flag 读数当成报警，并用完整 Pauli 重量给 CSS 目标计分。 | Perfect 1 的理想辅助位固定读出 01。按第 II 节改为检测相对于 01 的翻转。Steane 0 的一个未报警末态错误是 Z5 Y6，按第 V.A 节只在 q6 有一个翻转分量。固定注入位置和故障，改正末端计分。 | Perfect 1 分步电路的 35 个有害故障全部报警。Steane 0 分步电路的静默超重数由 10 降至 0。另有 Shor 逻辑轴的原文分歧，单列两套结果。[首轮结果、改正依据与实例](../directions/qec/ZEN_TABLE1_COMPARISON.md) |
| 知识索引曾把表 I 的 CSS 逻辑零态制备写成需要分别检查 X、Z 两部分。 | 回到 Lahiri 正文式 (1) 后的说明与表 I 图注。对于这些逻辑零态，只有 X 分量须满足残差重量上限。已改正索引，区分制备任务与逻辑门任务。 | 本轮计分代码使用的就是 X 分量，四条电路的数值均与原表一致。[故障定义与本次结果](../directions/qec/LAHIRI_STATE_PREPARATION_COMPARISON.md) |
| 按双比特门数从 Zen 仓库筛出的唯一五比特候选，不能替代正式版附录 M 第二条电路。 | 两者都有 12 个双比特门，首个 CX 的端点却不同。仓库版多出 2 种输入、2 种 H 和 12 种 CX 故障，均触发报警且残差仍轻，waste 因此高出 32/15。 | 已分别计分。附录电路的 waste 为 14.67，与 Lahiri 第二版相同，仓库版为 16.80。原作者实际读取的文件仍未知。[按故障来源分解](../directions/qec/LAHIRI_V2_COMPARISON.md#三条电路的结果) |
| 初次从表面码作者电路删去 Z 检查来重建 ME，误把 H 放在数据位，CX 方向和顺序也与原件不同。 | 码距 5、7、9 的二阶静默数分别多 5,248、25,664、78,464。改在辅助位做 H 并反转 CX 后，涉及 H 的静默故障对消失。再将 1032 改成 3201，共享一角的四体检查间有增有减，抵消后各少 64 对 CX 故障。 | 八种门序有四种符合二阶数，原文件确认是 3201。按原件修正后三项分别为 19,936、107,904、345,312，差值均为 0。[偏差分解](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#两类改动各解释了多少差值) · [修正后](../directions/qec/results/lahiri-surface-sources-20261213/metrics.json) |
| 从 Pauli 门不注错推断条件门一律不占层，会少算图 5 的深度。 | 图 5 的 q16 在第 2 层结束两次 CX，但第 3 层才得到纠正所需读数。让反馈耗时为零或忽略读数依赖都只算出 3 层。完全删除 ME 纠正和软件记录则只有全零读数得到目标态。 | 等待读数再计一层显式条件门，恢复表 III 的 4 层。表 I 的 ME 原文件没有显式条件门。读出后用软件跟踪符号得到原表的 7 层，显式条件 Z 得 8 层。作者的导入规则仍未确认。[逐项深度和理想分支](../directions/qec/LAHIRI_SURFACE_COMPARISON.md#图-5-如何区分三种计时) |
| 在 gross 码对照试验中，给每次测量加重置会破坏辅助位复用。 | 复制读数后将被测线清零，末 72 位有 66 位变成随机值。附录 B 规定 Z 测量保留 X 分量，读数翻转只影响记录。 | 正式仿真保留测后状态和各次独立记录，末 72 位都确定，其中 18 位理想值为 1。正向与逆向传播对 14,070 种单故障的结果逐位一致。[保留测后状态与重置的对照](../directions/qec/LAHIRI_GROSS_COMPARISON.md#测量后的辅助比特) |
| 读 Lahiri 与 Marquardt 图 3a 时，最初只在每条矢量路径的前 75 个字符里找线型。 | v1 原图有三条曲线，程序却一条也没读到。检查原图绘图命令，发现线宽落在截断位置之后。改为读取首次移笔前的完整样式，按原图摘要限定适用版本。 | 已读出 v1 的三条曲线及 v2 四个面板的 28 条路径，跨版重叠部分逐代相符。[读图脚本](../directions/qec/scripts/lahiri_search_figures.py) · [两版对照](../directions/qec/LAHIRI_SEARCH_COMPARISON.md#怎样读出重叠曲线) |
| 本地把图 3b 的四个 CZ 门抄成了 CNOT。 | 门数、深度和理想逻辑态都与原文相符，枚举单故障才发现多了 8 个静默超重事件。放大作者的矢量线路图，按两个端点的符号逐门核对后改正。 | 静默超重事件由 8 降到 0，不可解码事件由 2 降到 0。论文图 6a 的另一条失败门序仍检出预期的 1 个。[首次运行](../directions/qec/results/lahiri-code-switch-20261211/metrics.json) · [修正后与作者反例](../directions/qec/results/lahiri-code-switch-20261211-r2/metrics.json) |
| Tetris 图 3 主表误用了行规则修正前的紧凑并行结果。 | 追到计算位移时传入的参数。原主表和补足成功次数的运行都关闭了修正，另一次配对试验才在同一批初态上比较了修正前后。将其中修正后的八组均值与标准差填回主表。 | 961 个目标原子时，论文均值 663.2 格，修正前 694.874 格，修正后 680.005 格。八个规模均更接近原图，最大仍高 16.805 格。[图 3 的 28 点主表与配对试验](../directions/rearrangement/TETRIS_COMPARISON.md) |
| Tetris 早期汇总把 1,000 个初态写成 984 个回放成功、16 个原子不足。 | 回到原批次逐组计数，与归档计划数核对，改正摘要文字。 | 实为 985 个回放成功、15 个原子不足，原运行数值无需更改。[原批次与更正](../directions/rearrangement/TETRIS_COMPARISON.md) |
| **Schuld 等 arXiv v2 把式（1）与理想线路的判决当成普遍等价。** 类别数量不等时，两者给训练集多数类的权重不同。 | 从线路的联合概率推导两类分数，再对同一批样本计算式（1）。保留线路作为主结果，另列按印刷公式计算的错误率。 | Iris 第 2、3 类按图注顺序做二阶映射时，普通随机划分中两种判决有 8,917/20,000 个预测不同。固定每类 40 个训练点后，预测完全相同，错误率仍为 8.080%。这个公式问题已经确认，表 II 的零错误率仍未重现。[公式、原文和本次结果](comparisons/quantum-interference-classifier/README.md#表-ii-的-iris-零错误率能否直接对照) |
| **原文附录把两组旋转角的替换顺序写反。** Schuld 等文中两次测试都预测类别 0，仅核对类别标签会漏掉这个问题。 | 从正文的二维输入向量求旋转角，对照图 6 和作者两个 QASM 文件。x′ 应用半角约 ±2.152，x″ 应用 ±1.518。本次仿真沿用各原始文件的正确对应关系。 | 两条线路的接受概率依次为 0.72916 和 0.91359，论文理论值依次为 0.729 和 0.913。表 II 中尚未解释的 Iris 差距另记。[门角、原始线路与概率](comparisons/quantum-interference-classifier/README.md#表-i-的两条量子线路) |
| **本地训练终点用错。** 测量反馈早期训练取 γT = 1.2，期刊正式版取 0.6。 | 用同版正文和补充重新确定终点，每回合从 20 步改为 10 步，BHM 和 GHZ4 都从头训练。旧批次单独保留。 | 修正后 GHZ4 保真度 49.8245%，论文为 99.79%，仍低 49.9655 个百分点。终点确实设错，但改正它只使该种子比旧批提高 0.0085 个百分点。[两批条件与结果](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md) |
| **本地贝叶斯计算把一个网格点的零似然当成整条轨迹失效。** Anteneh 时间抖动测试因此中断。 | 重放该轨迹，用等价公式确认两个接近的数相减后舍入为零。修正后，零似然的点按零权重参与积分，不加人为下限。若所有网格点均无后验支撑，才因这个原因终止。 | 修正后，该轨迹在 100 点和 500 点积分下的后验均值与作者函数均相差约 2.22 × 10⁻¹⁶。[失败位置与处理方式](../directions/imaging-readout/ENSEMBLE_COMPARISON.md#时间抖动计算中的数值问题) · [两种网格的逐项结果](../directions/imaging-readout/results/ensemble-feature-noise-20261102/numerical-regression.json) |
| **作者公开训练 Notebook 对标签多取了一次负号。** Anteneh 图 11 的零标签噪声分支按顺序执行会得到正的训练标签、负的测试标签。 | 将 40 万条公开轨迹逐行对回原文件，确认存储的是失谐幅值。按物理定义，训练和测试都只取负一次，再独立重训十个成员。 | CNN 的 100 点平均 RMSE 为原图约 1.31808、本次 1.31707。作者绘图时所用权重未公开，无法追溯原图究竟使用了哪份训练结果。[原始标签核对](../directions/imaging-readout/results/ensemble-optomech-fig11-20261211/labels.json) · [重训与逐点对照](../directions/imaging-readout/ENSEMBLE_COMPARISON.md#图-11-光机械腔失谐估计) |
| **本地报告把实际使用的 master 提交写成发布标签 1.0。** 两者的 Git 提交不同。 | 将作者标签解析到提交，再与历史运行保存的提交比较。1.0 指向 `087b10d`，本地运行使用 `f2ba16c`。报告已分别注明。 | 两个版本仅 README 和演示动图有变，训练代码、查表数据和图像生成器相同。这次纠正的是来源说明，既有仿真数值仍适用。[冷原子仿真的版本说明](../directions/control/COLD_ATOM_COMPARISON.md) |

下一篇开始前，先固定论文版本、图号、主指标、训练预算和选模规则，再挑一个原始样本走完预处理、单位换算和计分。训练后按原图的分箱或时间步展示差值，保留失败试次。发现具体错误时，用同一条轨迹或同一训练配置复查修正的影响，仍解释不了的差距单独记录。

## 从哪里追一项结果

| 读到的材料 | 应继续追到哪里 | 需要回答的问题 |
| --- | --- | --- |
| 论文中的图表或数字 | 同版正文、补充、数据或模型归档 | 比较的是哪个任务、规模、模型、终点和统计量？ |
| 作者项目或第三方库 | 固定提交、实际调用函数、数据预处理 | 本地究竟沿用了哪一段，哪一段是重新实现？ |
| 本地训练代码 | 当时保存的配置、权重和运行记录 | 实际跑过的参数是什么，是否等于当前默认值？ |
| 汇总指标 | 逐记录数据、聚合脚本与样本选择 | 分母是什么，平均顺序是什么，有没有筛选？ |
| 看板摘要 | 原目录 ID 与原始结果 | 导航是否只是帮助定位，而没有成为第二份手写成绩单？ |

固定这条链后，才容易判断差距属于任务条件、数值计算、优化过程，还是报告方式。源码只是其中一环：读到了文件不表示已经运行，跑通示例不表示完成原论文方法。

## 只看正文容易漏掉的难点

| 层面 | 本项目的具体例子 | 对复现的影响 |
| --- | --- | --- |
| 版本与任务 | 测量反馈旧批 γT=1.2，而 CPL 正式版目标为 0.6 | 同一标题下也可能比较不同终点；应先固定图表与版本 |
| 连续公式到有限步程序 | S4/S5 单高斯近似在本地强测量、较大步长上产生平均占据偏移 | 公式转写正确仍可能有离散误差；需理解近似适用范围 |
| 控制器可获得的信息 | 模拟器知道波函数，但原策略只能看到测量记录 | 把精确能量用于诊断奖励会改变信息约束，不能静默当作原方法 |
| 动作与概率 | actor 均值做 tanh，再采样并裁剪；与采样后 squash 不同 | 执行动作和 PPO likelihood 必须对应自己的概率模型；动作边界的原文歧义仍需保留 |
| 训练目标与主指标 | GHZ 以测量能量训练，最终看目标态保真度；优化器在噪声观测上搜索 | 奖励高、训练极值好，不保证独立测试或推荐参数质量好 |
| 结果选择与聚合 | checkpoint、ensemble、后选择；解码按配置平均再转换 LEPR | 看似很小的约定能改变结果；不能在测试上挑好看的一组替代原规则 |
| 统计单位 | 训练种子、固定策略的测试轨迹、持续解码流、重复计时 | 更多测试轨迹不会增加独立训练次数；吞吐量也不是反馈延迟 |

这些困难有的能从补充或源码找回，有的公开材料仍不足。缺项应写成具体问题，例如“ensemble 的聚合和选取含义未知”，而不是泛称“细节不全”。

## 看过公开代码后，本项目做得不够好的地方

这里区分已经发生的问题和仍在排查的可能性，避免把所有失败都推给论文资料。

| 已有做法中的不足 | 已看到的后果 | 应沿用的改进方式 |
| --- | --- | --- |
| 用无截距的幂律回归 Tetris 图 3 的散点来推断作者虚线的指数 | 黑色散点得到 1.4013，原图虚线有约 12.34 格的截距，按带截距幂律读回的指数为 1.5980 | 原图中分别读取散点、误差棒和拟合线。先确认曲线的截距，再用同一模型和权重比较论文散点与仿真散点，逐点报告实际位移差。[拟合和逐点结果](../directions/rearrangement/TETRIS_COMPARISON.md#原图的三条拟合线与散点) |
| 早期没有先固定正式版目标终点 | 测量反馈完成了一批与正式版终点不同的训练，后来必须重新对齐 | 先对应原图、指标和同版补充，再确定配置；旧批保留，不能改写成原条件结果 |
| 在完整长训练之前，没有充分检查测量近似的有限步行为 | 后续才发现强测量动作下的系统性占据偏移 | 先做小而有物理含义的算例，如对角测量的平均占据守恒；不是只检查归一化和程序能否运行 |
| 早期结果解释太依赖一个保真度均值 | 接近 50% 容易被误读为部分成功，掩盖几乎只有初态的事实 | 增补目标相关的分解：GHZ 两端占据与相干、门操作相位与泄漏；原主指标仍保留 |
| 正常组训练日志过稀 | 无法恢复全过程发现过多少条 F 超过 50% 的轨迹，不能与干预组密集日志直接计数比较 | 对需要研究的事件保留逐更新汇总；已缺失的历史数据写 null，不猜测补齐 |
| 一些机制解释早于足够强的因果对照 | 动作饱和、探索收缩和奖励噪声都与停滞相符，但没有一个解释了全部差距 | 冻结权重与训练干预分开，交叉测试采样规则；明确每个比较只改变了什么 |
| 旧通用神经解码采样没有向 Stim 传入 seed | 仅凭超参数不能复原同一批 shots | 新作者模型入口保存 seed 和原始数据；不能把新约定追溯到旧结果，也不能说 Stim 不支持 seed |
| 部分入口先以通用工具或短训练建立参考 | 容易把“能跑”与“论文方法完成”混在一起 | 原方法、原文基线、本地固定参照和本地扩展分别保留，实际范围回到原报告 |

相关原记录：[测量反馈对照](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md)、[神经解码对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md)、[实现问题记录](IMPLEMENTATION_ISSUES.md)。PureJaxRL 只是通用 PPO/GRU 框架；我们尚未确认测量反馈论文完整作者实现，不能声称通过逐行作者代码对照已经定位唯一错误。

## 怎样把“发现差异”变成可解释的比较

以已有 GHZ 工作为例，比较需要沿着问题递进，而不是看到低分就同时改算法、奖励和物理模型。

| 问题 | 已有比较方式 | 结论边界 |
| --- | --- | --- |
| 测量近似是否有数值偏移？ | 固定输入态和 α，积分不同读数分布 | 能确认单步效应，不能直接推最终策略收益 |
| 偏移对现有策略表现有什么作用？ | 冻结权重，在两种环境中重新生成闭环动作 | 能观察环境改变的即时影响，不能代表重新训练后的表现 |
| 新环境中重新学习能否脱困？ | 精确 Born 环境从头完成本地预算 | 本次仍失败，说明该修正不足以单独解决问题；单训练种子限制泛化 |
| 探索变大只是增加测试噪声吗？ | 两种训练权重 × 两种测试采样规则 | 分开噪声即时损失与学习变化，不能用撤去下限的补充分数替换主结果 |
| 早期探索是否有过有效发现？ | 读逐更新严格阈值计数与最终测试 | 偶发高分存在，但没有转化为稳定最终策略；正常组缺日志，不能估计新增发现数 |

配对比较需保留测试种子与轨迹序号；共享随机流不保证干预后仍是相同物理轨迹。标准误注明来自哪一层随机性，不能用测试轨迹误差条表达训练稳定性。

Peters 图 4 的 SAC 重训给出了一个例子。标准工况的小网络在训练种子 22 上比作者多保留了 27 个原子，幸存者的平均能量却高了 24.818 μK。用同一套评估程序换回作者权重，1,000 个回合的存活标志和能量都与归档一致。按测试种子找出两边均幸存的 876 个回合，这批回合的能量差仍有 +23.760 μK。遇到只统计幸存者的指标，可以先用冻结权重检查评估，再分别查共同幸存组和仅在一方幸存的回合。共同幸存组只用于解释差距，原图指标仍按各自的全部幸存者计算。[两组权重和配对结果](../directions/control/CAVITY_COMPARISON.md#peters-sac-training)

同一张图的高温仿射策略给出了另一种结果。图 4c 按最终存活回看全程，0 ms 两边相差 −12.022 μK。只看共同幸存的 3,656 对回合，起点差为零。另两个超差点在共同组中相差 +0.683 和 −0.334 μK，原曲线相应的差值为 −11.485 和 −5.761 μK。因此，遇到起点就偏离的曲线，先看作者用哪个时刻决定样本去留，再按回合配对。有了共同组和单边幸存组的数量、均值，就能算出样本构成对差值的贡献。此例查明了三个时点的偏差，仿射曲线仍按原标准记为未通过。[三点对照及其分解](../directions/control/CAVITY_COMPARISON.md#peters-affine-survivors)

若策略按累计奖励选出，论文另用物理量报告冷却效果，可用原验证集重放入选策略。先逐回合核对重训日志中的奖励和长度，再把作者发布的策略放进同一验证集。在标准工况的小网络种子 22 上，重训权重精确重现了入选时的 100 个回合，平均奖励比作者权重高 7.006，独立测试的幸存原子能量却高 24.818 μK。这样能分清按规则选中的策略在两个指标上各表现如何。仅有发布权重时，训练首次出现差异的时点仍待查。[验证和测试对照](../directions/control/CAVITY_COMPARISON.md#peters-sac-training)

## 跨方向能复用的认识

| 方向与入口 | 可复用的认识 | 不可直接迁移的部分 |
| --- | --- | --- |
| [门指标](QUANTUM_GATE_METRICS.md)与[里德堡控制](../directions/control/RYDBERG_CONTROL_COMPARISON.md) | 除了最终分数，还要理解分数漏掉了哪些错误；四基态输出不能单独确定完整门 | 态保真度、平均门保真度、保留泄漏的分数和实验 RB 指标不能混排 |
| [带噪优化器](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md) | 最佳带噪观测与最终推荐点真值分开；所有方法的搜索预算及前置成本一起计算 | 合成目标表现不能直接称真实冷原子装置表现 |
| [作者解码重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md) | 固定作者预处理、权重、阈值和聚合，才能判断本地差异来自哪里 | 早期归档与正式论文不同；权重推理、离线重算与训练重建分别说明 |
| [解码成本](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)与[实时条件](NEUTRAL_ATOM_REALTIME_DECODING.md) | 先定义计时起止、输入何时齐备和输出用途，再讨论“更快” | batch 摊销不能替代逐条延迟，离线脚本墙钟不能当装置反馈时延 |
| [等待收益稳定性](../directions/qec/WAITING_STABILITY_COMPARISON.md) | 小的平均收益与有限批次退步可以同时存在；未知和零分开 | 解析平均、重复回放和新独立采样不能相加成样本量 |

共同方法是检查比较对象是否一致，不是把所有方向改成一个统一分数。只要求仿真时，按原文可对齐的仿真任务判断完成；硬件缺失不能成为仿真未完成的理由，纯实验论文的作者数据重算则单独注明。

## 后续阅读与使用

遇到新的低分，先通过 `reproduction-methods` 主题找到对应问题，再读原报告和运行设置；优先复用已有模型、轨迹和分析脚本。对一个原因暂时只能给出“相符”“有限对照支持”或“尚未确定”时，直接保留这一级结论。继续研究前应明确哪个未决问题需要新实验，而不是把所有缺项自动变成下一轮训练。

作者方法、版本和逐点结果的来源见各专题对照报告。完整指标与完成状态仍由 `catalog/papers.json`、`catalog/runs.json` 和原始文件维护。

## 从私库重算既有结果（2026-12-14）

上次归档只核对了入口和汇总表。换到单独目录后，发现部分统计脚本还要用被忽略的数组和初态池，读出图 10、11 甚至在计算结束后还会访问训练源码或权重。本次补入已有的搜索记录、策略输出、独立评估、预测、计时输入、轨迹和曲线。读出新增 `--replay`，按原记录核对输入，保留当时的训练记录。正常训练入口不变。以后归档时在没有训练目录的副本复算，同时核对指标和训练记录。复算不增加独立样本。

五个方向的 47 篇论文中，原私库已有 174 份登记指标、145 个有记录的运行目录和 78 个本地实验入口。另外两项直接调用固定版本的 Auctopus 上游。此处只盘点交付范围，不能据此判断 47 篇都已复现。结果选取、依赖和原始预算以各图对照文档为准。

在临时副本根目录执行以下命令，避免重写原始输出。分别使用对应方向的 Python 环境。[Peters 依赖与上游](../directions/control/CAVITY_COMPARISON.md)固定在 `ad938ca8c7643891f7e21e0e93caba17471b89c9`，将解压后的仓库目录赋给 `A`。另见 [AtomMovr 六组复算](../directions/rearrangement/ATOMMOVR_REPLAY.md)。

```sh
C=research/quantum-paper-lab/directions/control
python "$C/scripts/peters_fig3_compare.py" --source "$A/data/source_data_fig3" --local "$C/results/peters-fig3-20261211"
for k in differentiator kalman particle; do
  python "$C/scripts/peters_differentiator_search_compare.py" --source "$A" --controller "$k" \
    --output "$C/results/peters-$k-search-20261212" --previous-particle-run "$C/results/cavity-full-20261102"
done
I=research/quantum-paper-lab/directions/imaging-readout
python "$I/scripts/ensemble_two_parameter_compare.py" --replay
python "$I/scripts/ensemble_optomech_compare.py" --replay
python "$I/scripts/ensemble_fig12b_compare.py" "$I/results/ensemble-fig12b-20261211"
python -m unittest discover -s "$I/tests" -p test_ensemble_replay.py
```

独立目录复算中，Peters 图 3 和三种控制器的指标数值完全一致，两个 JSON 只有键序不同。读出图 10 的最大绝对差为 1.11 × 10⁻¹⁶，图 11 和 12b 的指标文件一致。AtomMovr 的 12 份指标和 9 张图一致。[Bravyi–Kitaev](../directions/qec/results/bravyi-kitaev-20261213/metrics.json) 图 2、3 从论文源文件重算的 CSV、JSON 与私库逐字节相同。没有重新训练这些论文的模型。

## 规模变化时，把对应门放回同一组局部输入中

[图 5c 嵌入对照](../directions/qec/SIVAK_EMBEDDED_COMPARISON.md)把码距 13 的门逐一映射到 15。旧的门类别重叠率只能比较分布。即使两门使用相同的奖励编号，探测区的 Pauli 支持、门序或重复次数也可能不同。[小电路测试](../directions/qec/tests/test_sivak_regions.py)保留奖励掩码，只改变其中一项，能检出这些差异。改为比较完整依赖后，[467 对通道](../directions/qec/results/rl-qec-embedded-20261214/channels.csv)直接一致。将相同的门率分别送入两套电路，11,200 对奖励期望一致。此方法依赖明确的门和时刻映射。把邻居自身的更新也纳入条件后仅剩 139 对，直接匹配不能保证训练全程隔绝边界影响。

[最初约定](../directions/qec/results/rl-qec-embedded-20261214/protocol.md)将两套电路分别抽样写成了跨距独立。核对候选编号后发现两距使用相同整数种子。已在解码前补记，并将两个码距和两种灵敏度的同编号训练整组保留或删除。初值和精确期望相等，抽样基线仍可能不同。固定训练后更换周边门率可比较当次读数，不能替代重新训练。[局部轨迹和拟合](../directions/qec/results/rl-qec-embedded-20261214/speeds.csv)

## 蒸馏成本与纠缠提纯（2026-12-14）

**比较产率前固定停止条件。** [Deutsch 等的图 2](../directions/qec/DEJMPS_COMPARISON.md)用 2⁻¹⁰ 作单位。按每轮接受率除以 2 累乘，才能得到实际存留比例。初值为 0.55 时，固定十轮和首次达到保真度 0.90 分别得到 3.104 倍和 1049 倍。原文未指定后一个条件，保留[所有预定门槛的结果](../directions/qec/results/dejmps-20261214/sensitivity.csv)，不据此确认“约千倍”。

**先核对图形的边和刻度。** [三维图的左右边框](../directions/qec/results/dejmps-20261214/figure1.csv)遍历方向相反。初版按相同顺序配对，反算保真度超过 1.13。根据面片共边修正配对，用 13 个刻度标定后，121 个节点全部达标。[Bennett 等的图 1](../directions/qec/BBPSSW_COMPARISON.md)则在图框边界出现偏差。改进递推在 F=0.6 的直接差为 −0.00008325。将 F−0.5 和净产率都变换到对数坐标，再连接相邻样本并裁切可解释偏差，但没有作者采样程序，保留[原来的超差点](../directions/qec/results/bbpssw-20261214/figure1.csv)。

**对勘误选用能暴露差异的输入。** 只看 Bell 对角态可能漏掉旋转平均中的错误。换成计算基的 |00⟩ 后，原版与目标 Werner 态的最大矩阵元素差为 7/24。按勘误改成两步随机旋转后降至 1.67×10⁻¹⁶，已加入[测试](../directions/qec/tests/test_bbpssw.py)。

**最优成本要从同一个候选读出。** [Bravyi–Haah 表 I](../directions/qec/results/bravyi-haah-20261214/table.csv)按单个输出的条件错误率筛选，按未舍入的平均输入数排序。先用相同轮数上限跑基线，再放入新协议。仅要求末轮达标，保留中间不降错的路径，才能覆盖论文规定的有序序列。

**极低错误率要避免相近浮点数相减。** [Bravyi–Haah 表 I 的最后一行](../directions/qec/results/bravyi-haah-20261214/table.csv)中，按式 (20) 用双精度从 1 减去正确率会得到 0。改为按重量对错误模式做整数计数，再把概率逐项相加，得到 9.71454 × 10⁻³¹。[用 90 位十进制精度重算原式](../directions/qec/tests/test_bravyi_haah.py)也得到相同结果。

**充分条件失效时，列出未覆盖的情形。** [附录 B](../directions/qec/BRAVYI_HAAH_CLASSIFICATION.md)中，低重对偶字张成全 1 字的办法只覆盖十类中的九类。直接计算发现三角图码的低重空间秩为 38，余下 512 个奇重掩码。逐个限制补零坐标后再删列，全部都有距离 1 的见证。[逐类统计](../directions/qec/results/bravyi-haah-20261214/classification.json)保留了两种计算途径的结果。

## 怎样定位曲线吻合后仍然存在的差异（2026-12-14）

### 先固定比较的目标

[Meier、Eastin 与 Knill 图 6、7](../directions/qec/MEK_COMPARISON.md)的折线都吻合，但只在每条折线自己的输出错误率上比较，553 个点都会选回原顺序。对所有候选序列保留未舍入的输出错误率，再用相邻切换点之间的目标比较成本，发现[六个区间](../directions/qec/results/mek-20261214/optimal.csv)可以更省。枚举之前还要给更长序列的成本做下界，避免把截断搜索当作全局最优。

[Zhang 等第 IV D 节](../directions/control/ZHANG_TELEPORT_COMPARISON.md)中，直接使用 Victor 探测效率得到的保真度为 0.67733，低于论文的 0.69。按 Bob 输出端重新归一化单位增益后，保真度与噪声同时吻合。光学链路先标出每个损耗对应的端口，分开记录幅度可见度和功率效率。固定电子增益做损耗反演是另一个问题。

### 用边界和独立读数排查偏差

[Deutsch 等的收敛扫描](../directions/qec/DEJMPS_COMPARISON.md)中，直接迭代浮点概率会让 1,323 组边界初值在 100 轮内偏离超过 10⁻¹²。由公式先推出边界不变量，再递推到边界的有符号距离，1,326 组都保持在边界。另用四比特门核对首轮，用高精度复算最慢的 130 组，避免把数值漂移误判为不收敛。

[Fujii 与 Nakajima 图 5 中栏](../directions/control/FUJII_MIDDLE_COMPARISON.md)的每张热图有 5,000 个插值色块，只有 66 个网格结点。反推结点时留出等高线独立核对，再看其他分图的重合参数。删去零延迟项会让一条奇偶校验曲线的均方根误差从 1.032 降到 0.149，但改变了求和范围，主结果仍保留原端点。

[Cirac 等图 3](../directions/control/CIRAC_LOSS_COMPARISON.md)仅 3/150 点吻合。先独立积分各通道的概率流，再延长演化时间，排除了概率不守恒和积分窗口过短。更换观测量和损耗约定后，两种不同计算都能覆盖全部点。仅凭图形无法判别作者采用的定义，保留原条件下的偏差。

### 图注中的理想条件覆盖哪些器件

[Zhang 等图 2–5](../directions/control/ZHANG_TELEPORT_COMPARISON.md)的初步取点都在人工读图容差内。改用原图折线后，两条理想曲线随压缩量增大出现相反方向的系统偏差。首轮把理想探测扩展到了 Bob 的分束镜。只将该器件恢复为正文的 99% 功率反射率，两条线从 471/1,202 点提高到 1,202/1,202 点。遇到多个器件串联时，应先列出图注明确设为理想的器件，再查其余器件的正文参数。保留[两种条件的全部差值](../directions/control/results/zhang-curves-20261214/comparison.csv)。

同文第 IV D 节从实测值回推压缩量，单看保真度会接受两种损耗模型。再看原文同时给出的噪声和两项压缩量，只有加入 EPR 模式重叠的一组全部吻合。作者未列出完整传递函数，这个解释仍有不确定性。[回推结果](../directions/control/results/zhang-curves-20261214/metrics.json)

### 换轴与损耗位置对纠缠边界的影响

[Lougovski 等图 2–12](../directions/control/results/kimble-crosscheck-20261214/README.md)中，按 r 和按 R=8rp/(3q²) 取下凸包可得到不同的边界。按各图的横坐标独立核对后，图 3–9 的 202 个采样均达标。计算稀有的多激发概率 r 时，用 1−q−p 相减会在小概率端得到负数，已改为直接累加。图 11、12 的功率透射率虽同为 60%，损耗放在输入端和第一级分束后会给出不同曲线。将损耗移至输入端只使图 11 完全达标，不能据此判定作者采用了这种接法。[逐点误差和不同假设](../directions/control/results/kimble-crosscheck-20261214/w_comparison.csv)

## 单条训练轨迹与长任务断点恢复（2026-12-16）

**原文按多次独立重复报告时，先补种子再判断方法差距。** [鲁棒量子门](../directions/control/ROBUST_ENSEMBLE_COMPARISON.md)此前只有一条两能级神经脉冲轨迹。补跑 4 个同预算种子后，5 粒种子的训练区间平均保真度都超过 0.9998，但图 4 的 `max(p₁)>0.99` 区间一致偏窄（均值 `[−14.567, 19.633] MHz` 对原文 `[−16.5, 22] MHz`），种子间标准差不到 0.8 MHz。这排除了单次初始化偶然性，把差距收敛到批大小、初始网络筛选等待查设置；不能靠挑最好的一粒种子宣称达标。

**分块长任务恢复前，先核对环境指纹是否逐位一致。** GraphQEC BB144 网络 40 万次推理按 16 条流、每流 100 块原子写入。会话中断后，原虚拟环境的 Stim 已从 1.15.0 变为 1.16.0，直接续跑会因 `meta.versions.stim` 不同拒绝已有块。在临时隔离目录装回 `stim==1.15.0` 与 `ldpc==2.3.6` 并核对输入哈希、脚本哈希一致后，8 个 worker 跳过已完成块继续运行，无需重算或混用版本。

## 边缘超差点的独立高计数复核（2026-12-16）

**少量超差先分清抽样波动和持续偏差。** GraphQEC 图 S1 码距 7、p=0.0045 的 Concat-Matching 在 8 万次时比首发高 3.789 个合并标准误。沿用原电路和容差，换不重叠种子追加 32 万次后，合并 40 万次的每轮错误率为 0.01428227，比首发高 0.00051554，进入 ±0.00056020 的范围。[对照与差值](../directions/qec/GRAPHQEC_D5_COMPARISON.md)

同一篇表 1 的 BB72 BP-OSD 在 8 万次时比首发高 +0.00045005，略超上界 0.00044407。追加 32 万次（新种子 424250–424281）后，合并 40 万次得 0.00691448，差值收窄到 +0.00026796，进入 ±0.00028125 的整次容限；不过仍比论文印数 0.00665 高 0.00026448，按 12 位独立的近似也偏严。只比较少量样本时，容易把抽样上沿当成实现差异。[BB72 对照](../directions/qec/GRAPHQEC_BB72_COMPARISON.md)

Colmenarez 等的低计数点也做了同样检查：逻辑加态旋转 UE（d=3）和零态非旋转 UEA（d=9）各追加 5,000 万次后，合并 5,500 万次均进入原容限；但旋转 ME（d=11）在追加 5,000 万次中错 150 次（3.0×10⁻⁶），合并后仍比原图约 1.4×10⁻⁶ 高 1.64×10⁻⁶，略超收紧后的容限 1.22×10⁻⁶。新批次仍保持约两倍的差距，说明不是低计数波动，不再继续盲目加样。复核时保留旧批次，同时列出新增样本和合并样本，并按合并后的试次数重算容差。[Colmenarez 对照](../directions/qec/COLMENAREZ_PLUS_COMPARISON.md)

## 量化复现与三能级模型扩展（2026-12-16）

**先检查 QKeras 的激活函数和缩放。** [旧量化对照](../directions/control/QUANT_SNAP_COMPARISON.md)在导入 TensorFlow 前设置 `TF_USE_LEGACY_KERAS=1`。QDense 的权重量化会启用 `auto_po2`，激活层却曾误用有符号截断。旧 QAT 的 4–8 位测试均值实际为 0.040593–0.077064，旧汇总混入留出集且漏掉 7、8 位，已按原始记录更正。保留真实前向输出进入 15 维传播子，并用零脉冲解析解检查传播。

**带宽要从指定工作点往两侧找。** [Kuzmanović 图 4 的旧表](../directions/control/results/robust-qutrit-20261216/comparison.csv)把所有达标频点的最小值和最大值相减，误报 45.4 MHz。回看[整条曲线](../directions/control/results/robust-qutrit-20261216/windows.png)，零失谐处仅为 94.19%，原区间内 455 点有 397 点没过 99%。已按严格大于的条件逐段拆分，六段都不含零。续训前 47.9 MHz 也应改为 33.1 MHz。矩形和七组 DRAG 的区间不变。[复算](../directions/control/scripts/robust_windows.py)保留各段，零点不达标时返回空值。[测试](../directions/control/tests/test_robust_qutrit.py)覆盖两侧另有达标点、恰等于阈值、缺零点和网格缺口。

**投影后的损失需要重新核对。** 同一案例的三能级模型要同时检查失谐项、脉冲面积和相位约定。Hann 包络 0.25(1−cos t) 在 [−π, π] 上积分为 π/2。按式 (2) 的两能级约定，对角元半差为 −i c_z，取实部会丢失 c_z。旧报告把本地代理损失当成原式，也把错误的带宽归因于未模拟的硬件失真，均已更正。旧运行脚本与提交版哈希不同，未确定退步原因。[计分与训练范围](../directions/control/ROBUST_QUTRIT_COMPARISON.md#旧记录和修正范围)分别说明。

**读图前先核对每次运行的宽度和选模数据。** [Yan 旧 MLP 三组记录](../directions/qec/NEURAL_DECODERS_COMPARISON.md#此前的-mlp-训练条件)的实际隐藏层宽是 512，图 3a 采用 1,024。旧的范围描述还把码距 5 写成了 3。核对输入维度、参数量和签名后，保留历史并撤回同规模比较。将视读改为对数轴矢量插值，码距 5 的图中 MLP 从约 7.1% 修正到约 7.52%。选模集均值和独立最终集均值分别为 9.452% 和 9.790%，差值只能描述跨规模读数。

## 查表下界排除与后处理诊断边界（2026-12-17）

**先用任意查表下界排除解码规则。** Zen 图 9b Surface-17 有 7 个 flag 点偏高。把全部 512 个 X 错误按 4 位 Z 综合征分组后，每个综合征的最低重量代表逻辑奇偶唯一，因此正序、反序、列主序或随机 tie-break 的查表完全相同。进一步对每个综合征逐点选最有利的逻辑纠正位（允许表随噪声变化），所得下界仍高于原图 19/20 个点（含全部 7 个超差点），一次排除任意 4 位 Z 查表的可能，不再逐个试解码规则。[核查记录](../directions/qec/ZEN_SURFACE17_COMPARISON.md)

**做量化／剪枝对照前先确认原文覆盖了哪种模型。** 出版版 Yan 等图 4 的 PTQ、QAT 与剪枝只画 3D-CNN、TCN、Transformer，没有 MLP。在本地已训 d3/10 万 MLP 三种子上做后处理诊断：FP32 前向与归档逐条一致，W8/W4 权重量化的平均 LER 为 1.7860%/1.8053%（FP32 为 1.7853%），而 80% 全局非结构化剪枝升至 8.2180%（同批 MWPM 1.5900%）。权重量化不等于原文 W4A4 QAT，本地默认剪枝比例也不能冒充原表。[对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md)

## 源码趟数与论文时延的量级对照（2026-12-17）

AtomFlow 原文表 I 的重排与出包耗时为 22.3 ms（100 MHz 下 2,230,000 周期）。逐行核对作者控制器源码和论文 §IV-B 的 II=1/II=2 流水后，16×16 的显式循环只有 1,867–52,407 周期（至多占 2.35%）；110/130 个流 beat 和论文明确排除的中间 DDR 写回都无法解释约 218 万周期缺口。先把源码趟数与论文周期分开算清，就能把排查范围收敛到未公开的 `sortLatticeByRowParallel_HLS` 外层非流水循环、重复满容量扫描或 PS/AXI-Stream 取包背压，而不是用其他板卡的时钟凑数。[对照](../directions/rearrangement/ATOMFLOW_COMPARISON.md)

## 跨模型独立复核的收敛判据（2026-12-17）

让独立模型审查残留偏差时，要求同时检验整组曲线的相容性，而不是只凑单点：AtomFlow 用“首包到末包 213 万周期”直接排除只影响初始化的读取/除法开销；Colmenarez 用目标点与其余 28 个低噪声点所需 RX 相位系数区间无交集（≤0.9472p 对 ≥0.9935p），排除统一噪声改法；Zen 图 9b 用 Walsh 反变换独立复算四位下界，并证明即使八位最优查表与连续读出误码仍留下 1.67×10⁻⁵ 的超差。审查脚本与[AtomFlow](../directions/rearrangement/ASTRA_ATOMFLOW_REVIEW.md)、[Zen](../directions/qec/ASTRA_ZEN_REVIEW.md)、[Colmenarez](../directions/qec/ASTRA_COLMENAREZ_REVIEW.md)报告均保留事后假设边界，不改原判定。

## 量子纠错阈值的比较（2026-12-17）

**两表相符时仍要核对原方程。** Fern 与 Whaley 表 III 的散列阈值换算成保真度后与表 V 一致，代回熵方程却高出 2.21×10⁻⁷ 比特。按原始源包逐格比对，再分别用熵方程、闭式解和多项式核对三处超差，结果仍为 27/30。初稿把独立位相列的 (1−2p)² 多开了一次平方根。用第 II 节的解析根代回命题 3 发现并改正，已补测试。程序一直使用命题 3 原式，数值未受影响。 [原文对照](../directions/qec/FERN_WHALEY_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-whaley-20261217/comparison.csv)

**先用解析不动点检查迭代深度。** Fern 等的七比特码在 30 级时临界角仍超差，120 与 240 级一致。初稿将原点当成恒等目标并多计一项。对照原文的 a=0 轴，改为检查临界值两侧分别到达 (0,0) 和 (0,1)，原点只作辅助测试。五个原文数值中两项达标。另两项可由截断解释，系数还依赖中间值精度。 [原文对照](../directions/qec/FERN_CSS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-css-20261217/comparison.csv)

**同一物理量的两处读数分开判。** Smith 与 Smolin 图 2 的单层五比特码和外码长为 1 的五比特码应等价。PDF 中两处允许区间不相交，回查原始 EPS 也相差 4.43×10⁻⁶，保留水平线超差。对照小码的四项联合概率发现，初版多按奇偶取反，交换了部分逻辑标签。已去掉取反并补逐标签测试，49 项阈值均未变。只比熵会漏掉这类排列错误。 [原文对照](../directions/qec/SMITH_SMOLIN_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-smolin-20261217/comparison.csv)

**交换轴时隔两层再求阈值。** Shor′ 码的单层输出交换 X 和 Z，偶数层对应 R(P(x)) 和 P(R(z))。从根两侧各迭代 80 次，在六个临界点两侧分别趋向 0 和 1。对调复合次序会把 0.161842 与 0.214998 归到错误的轴上，却不改变两者的最小值。故需逐轴比较。 [原文对照](../directions/qec/RAHN_COMPARISON.md) · [逐项差值](../directions/qec/results/rahn-20261217/comparison.csv)

**图中的两列要用对应的标记。** 码距 5 的网络在右下，匹配基线在左下。把首发计数换算成每轮错误率后，网络列 14 点均能对回原图。后发布的表多了两个高噪声点，旧读取器误把整张表判为网格错误。已单独排除新增两行，保留原图 14 点的缺失和重复检查，并在冻结预测后重算两版差值。 [原文对照](../directions/qec/GRAPHQEC_D5_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-d5-nn-grid-20261217/comparison.csv)

**图外节点可能影响对数图的可见部分。** Shor 与 Smolin 图 3 在同一横坐标画出多个高度，直接散列的首个可见点相差约 238 倍。保留图外起点做三次插值，取整后重现四条实线起段的 42 个可见顶点。未确认作者作图设置，保留同横坐标下的超差。表 II 的五个偏差都能用上侧网格解释，但四个反例排除了全表统一向上取整。 [原文对照](../directions/qec/SHOR_SMOLIN_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-smolin-20261217/comparison.csv)

**按后验合并前检查 Pauli 方向。** 保留内码综合征，把七比特码表 III 的 78,125 个有序组合按位置对称性压缩为 930 组，八个编码阈值均通过。初版把外码 Y、Z 概率多交换一次，表中结果未暴露错误。用各位置不同的非对称噪声独立穷举，条件熵相差 0.012135 比特。去掉额外交换后与枚举一致。 [原文对照](../directions/qec/FERN_ADAPTIVE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-adaptive-20261217/comparison.csv)

**先检查表格和曲线是否给同一个量留下了共同区间。** Fern 与 Whaley 的表 V 阈值换到图 2 后，外码长 51 的纵坐标相差 56.66 个单位，半线宽只有 2.5。外码长 30 和 84 的顺序也与精算相反。用条件熵链式法则把长码的奇偶分布化成单块偶矩的幂，再在最大偏差处和峰值附近改用有限求和，六个根的熵残差都低于 7×10⁻¹⁵ 比特。初稿把每种 Pauli 的 p 误标为总概率，并在输出里从 p 反推原表 F。核对独立印数后已改回逐列对照，计算和通过数不变。 [原文对照](../directions/qec/FERN_DEPOLARIZING_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-depolarizing-20261217/comparison.csv)

**先读每个子图对应的网络规模，再复用训练命令。** Yan 图 3a 的全部码距都使用 Large，表 9 的码距 3 却使用 Small。初次沿用宽度比例 0.5 的程序跑出了 129,161 个参数。核对图注后暂停，保留 76 轮历史。重新按表 5 和作者模型构造得到 513,553 个参数，并从头初始化。表 11 的统一 dropout 还需要和残差块、分类头的实际值分开核对。当前已核对同批 MWPM，网络选模结果需等三个种子全数完成。[图 3a 条件和基线](../directions/qec/YAN_CNN_COMPARISON.md) · [小网络记录](../directions/qec/results/yan-large-d3-100k-20261217/small-history.json)

**先拼接原图线段，再逐点识别重描的路径。** Rahn 等的 MATLAB 图把相对位移按栈顺序保存。初稿在走完一段后用当前横坐标判断整条线是否结束，拼接时同一横坐标出现了冲突的纵坐标。改为检查已收集的点是否到达左边界，段间共享顶点只计一次。图 5 的第四层曲线有两次完整描画，1,201 个坐标逐一相等，故只计一次。最后用全网格对照仿真，单独枚举二阶错误确认近似系数。 [原文对照](../directions/qec/RAHN_CURVES_COMPARISON.md) · [逐项差值](../directions/qec/results/rahn-curves-20261217/comparison.csv)

**陡峭曲线上，横轴取整和线宽的方向都会影响差值。** Shor 与 Smolin 图 3 在已分析的实线首段之外还有 182 个超差点。把横轴半单位的误差换到对数纵轴，连同纵轴取整和竖直半线宽只能覆盖 51 个。改算二维距离并保留取整范围，仍有 86 个点无法解释，其中 81 个为虚线中点。不能把图面相交当作原函数值达标。[原文对照](../directions/qec/SHOR_SMOLIN_COMPARISON.md) · [逐点诊断](../directions/qec/results/shor-smolin-20261217/geometry.csv)

**长码的逻辑熵可能在浮点数中提前等于 1。** Fern 与 Whaley 表 VI 的独立噪声下，将熵减一写成相位条件熵减逻辑奇偶信息。在内码长 1、外码长 7 的阈值处，外码长 256 的熵显示为 1，稳定计算的残差下界仍为正，约 6.96×10⁻⁵³。以级数余项检查符号，再用 3,081 项有限求和核对 5 位内码配 77 位外码的最优点。初版把一张表通过写成了整篇通过，已将表格、搜索范围与整篇状态分开。 [原文对照](../directions/qec/FERN_INDEPENDENT_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-independent-20261217/comparison.csv)

**临界输入不一定是不动点。** Fern 表 IV 五比特码在边界处的初始三轴不同，首次迭代最大变化约 0.06547。独立枚举 1,024 种 Pauli 错误后，56 个五次插值节点与原文映射完全一致。初次用同一变量的两个端点分别估计多项式正负项，四层下界低到 0.81649657828，无法判断。改用单调性和凹性，向外取整后下界仍高于 0.81649658293，超过对称不动点。整个印数区间都收敛到恒等信道，保留超差。 [原文对照](../directions/qec/FERN_UNOPTIMIZED_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-unoptimized-20261217/comparison.csv)

**峰位吻合时再单独核对峰高。** Fern 与 Whaley 图 4 的双 Pauli 阈值与表 VII 同在外码长 74 取最大，但原图低了约 18.83 个线宽。最初读取 v3 后又核对 v2，50 个点的差异都在两版合计取整区间内。按内综合征与相位把 74 个块分为六类，逐项求和，无须依赖积分或级数。表值的取整两端熵差异号，图示峰值处仍为负。保留两版差异和 48 个超差点。 [原文对照](../directions/qec/FERN_TWO_PAULI_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-two-pauli-20261217/comparison.csv)

**四分量收敛不保证初态可实现。** Fern 等第 10 页取 ε=0.3，原式第 14 级达到目标，但该行平方和已超过 1。按输出期望的最大绝对值检查，300 个收敛初态中只有 74 行可由单比特信道实现。初稿漏了 XY 输出前的负号，终点绝对误差不变。对照第 9 页后已修正两套映射并增加单步符号测试。另将初稿误标的整篇通过改为只认定此数学例子。 [原文对照](../directions/qec/FERN_ROW_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-row-20261217/comparison.csv)

**估计收敛边界与迭代到终点需要的级数不同。** Fern 等在第 10 页用 bₙ ≥ x_c 近似七比特码的收敛区。单位圆上两级就能把临界角估到印数精度，但要让两个分量达到终点容差，已有扫描中最早达标的深度是 40 级。一级近似把 θ=0.3837 的点也收了进来，第二级已落到临界值之下，第 19 级收敛到原点。原有五项判定不变。[公式和适用坐标](../directions/qec/FERN_CSS_COMPARISON.md#估计临界角只要几级) · [逐级对照](../directions/qec/results/fern-css-20261217/region.csv)

**阈值与派生指标要共用未舍入的值。** Fern 与 Whaley 的表 VII 与 VIII 共九对印数。用独立翻转的两倍二元熵换算 5 in 77 阈值允许区间，最高仍比表 VIII 允许的最低熵小 9.31×10⁻¹⁰ 比特。该处与退极化直接散列一项均不能用普通舍入解释。单层五位退极化的印数在表 III 与表 VII 相差一位末位单位，同一个根分别达标和超差。保留每张表的判定。 [原文对照](../directions/qec/FERN_BOUNDS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-bounds-20261217/comparison.csv)

**按层级固定码长时，逐行检查能否择优。** Fern 与 Whaley 表 II 第 1 级指定五位内码，独立 X/Z 的阈值为 11.210421752137%。表 VII 同列可在单层码中选最优，七位码的阈值更高。两表直接共享最优值会造成假偏差。按固定码长配对后，第 2 至 7 级的 18 格都与原文吻合。 [原文对照](../directions/qec/FERN_LEVELS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-levels-20261217/comparison.csv)

**总映射相同也要逐串检查恢复算符。** Fern 的两层例子中，初稿误用 XXII 翻转逻辑类，导致优化标签成了 IIXI。改为全局 XXXX 后得到原文的 IIIX，并在全部 16 个错误串上检查恢复作用。表 II 初稿直接共轭投影还漏了 XI 行 YY 项的负号，物理错误枚举修正了该项。原文 Δ 左式的 II 与同一综合征要求的 IX 在指定输入下相等，用恒等信道即可区分。 [原文对照](../directions/qec/FERN_RECOVERY_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-recovery-20261217/comparison.csv)

**引文中的阈值要换回同一种错误概率。** Fern 与 Whaley 表 IV 的 3 in 19 与 Smith 和 Smolin 的总错误率 0.19086 相符，但同页正文所写的 6.32% 超差。两种算法都显示该点的每码块相干信息仍有 +0.00244935 比特。初次整理把散列基线标在图 2 图注，核对原页后已改为表 IV 表注。 [原文对照](../directions/qec/FERN_OPTIMAL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-optimal-20261217/comparison.csv)

**放大图要单独量线宽。** Fern 与 Whaley 图 3 左图交点通过 5/5，右图仅 1/5。把放大图散列线的两端固定在原横坐标，重算理论纵坐标再插值，交点只偏了 +0.00112650 个百分点，原图却偏了 +0.00330904 个百分点。即使没有码长切换，仍有不能用折线插值解释的部分。 [原文对照](../directions/qec/FERN_GEOMETRY_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-geometry-20261217/comparison.csv)

### 分开比较整数码的阈值与画出的峰

Fern 与 Whaley 的图 2 和图 4 中，把原图整数横坐标上的折点直接当成对应码长的阈值，会误判峰高和最优长度。表中阈值与有限求和相符，曲线却普遍偏低。补齐图框外的控制点，按 gnuplot 的 Bézier 算法采样后再裁切，两版各 131 个纵坐标和图 4 的裁切入口都能复原。这解释了图 2 的峰位从 51 移至 52。原始整数阈值的直接比较仍单列。缺少作者绘图脚本，不能确认具体命令。 [原文对照](../directions/qec/FERN_SMOOTHING_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-smoothing-20261217/comparison.csv)

### 用概览图的其余点检验放大图的解释

Fern 与 Whaley 图 3 两版的红线在放大图上都偏高。只用四个内部点时，平移、缩放和统一熵差都说得通。把两版的取整区间求交，再用重叠范围外的 94 个点检查，三种假设都失败。一种平滑构造能重现红线，但与相位翻转曲线第 27 号采样坐标冲突。改动单个重复位置也不能同时解释这几条线。应保留反例，不能把构造出的网格认定为原始输入。 [原文对照](../directions/qec/FERN_HASHING_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-hashing-20261217/comparison.csv)

### 从有限扫描到全部正整数外码长

Smith 与 Smolin 图 2 只展示五位内码至外码长 16 的结果，正文推测在 25 左右转降。此前扫到 160，最优长度是 51。本次在同一个噪声输入处用整数上下界排除其余长度。取前 64 个位移范围内的路径给出比特熵下界，再以两分支等概率的事件处理无限尾部。三位内码的最优外码长为 19。复核发现，直接将负数上界导出为浮点可能向更负方向舍入，已保存定点整数用于重算。同一编码的水平线和折点还要分别检查作图前的小数位数。复跑时系统默认后端与 Agg 输出的图宽相差两像素，已固定为 Agg。 [原文对照](../directions/qec/SMITH_OUTER_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-outer-20261217/comparison.csv)

### 用奇偶两种中央重量排除任意长的外码

Fern 与 Whaley 表 IV 的一位内码没有其他综合征分支。若只用平局，奇数外码长的熵下界恒为零。把两个互补的中央重量合并，再对有限段用定向舍入，八行均能排除所有其他长度。试算级数截断时，曾把单种 Pauli 的概率直接传给需要总错误率的函数，发现预期递减的比值大于 1。正式计算已把百分数乘 3 再除以 100，并检查两端输入和短码枚举。六位内码的若干短外码仍需将 128 项加到 512 项才能区分符号。原表注直接散列的超差仍保留。 [原文对照](../directions/qec/FERN_OUTER_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-outer-20261217/comparison.csv)

### 搜索达到上限与需要超过上限的位置可能不同

Fern 与 Whaley 图 5 用全部综合征重算 2 至 150 位重复码，直接散列另列。把相位熵与一比特的差写成偶次展开后，能分辨约 10⁻³² 量级的两项。原本猜测 100 个横坐标等距，实际有五个位置超过取整范围。保留原图实际横坐标与等距网格两种结果，均通过半线宽比较。另算相邻长度的阈值交点发现，红叉符合 149 到 150 的位置，右侧一个原图单位仍由 150 位胜出。若把红叉直接当作 151 位首次追平的位置就会误判。 [原文对照](../directions/qec/FERN_ENVELOPE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-envelope-20261217/comparison.csv)

### 列出每级码序再判断是否重现表值

Fern 与 Whaley 表 I 保留全部综合征并用整数权重归并循环等价分支。完美码的四类分支若先用有限精度小数连乘会被拆成多达十五类，改用整数枚举后恢复四类。5 in 5 若只取五位位翻转码就能对上首级，但追加相位码后不符。将 625 位结果拆成逻辑比特熵亏损和相位条件熵，分别增减已知信息并保留取整方向，可以在原表阈值之前确定符号，避免两个接近一的量直接相减。第三列的实际码序仍未确认。 [原文对照](../directions/qec/FERN_DOMINANT_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-dominant-20261217/comparison.csv)

### 从同一个未舍入根比较阈值和物理熵

Fern 与 Whaley 表 VII 的上界用式 (4) 二分求根，再用三种信道各自的闭式根独立核对。将未舍入根代入表 VIII，六项都符合原精度。各表的精度不同，应分别用末位半单位判断。对 Lower 行代入印数和标准误只能检查两表是否相容，不能计入独立求得的阈值。 [原文对照](../directions/qec/FERN_UPPER_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-upper-20261217/comparison.csv)

### 按图注的码长范围重新检查对角交点

Fern 与 Whaley 图 3 和表 VI 共用候选根，搜索范围却不同。选取已算出的可行边界，逐一用条件熵和余项界检查其他候选，得到相同的两个最优码。外码 221 位超出图注上限，只作单独检查。交换 X 和 Z 时内外码长次序不变。复核时还发现，固定 qX 后算出的第二名差距是 qZ 的纵向差，初稿将它写成了两个对角根的差，已改正报告和对应字段。图注的数值和实际绘制的线段仍须分别判断。 [原文对照](../directions/qec/FERN_CROSSING_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-crossing-20261217/comparison.csv)

### 在保留综合征的抽样中用实际错误重标后验

Fern 与 Whaley 图 1 正文的中间概率会使恒等概率为负，图例与图注的数值一致，且可用第 0 至 2 级的精确熵逐一核对。按联合质量抽到真实逻辑错误后，把后验平移到这个原点，就能用零综合征对应的 64 个字逐层相乘求和。平移只改变排列，抽样已经计入综合征的概率，再按归一化分母加权会重复计数。用非对称输入和不同平移核对逐项概率，同时核对下一层抽样均值。抽样误差按同级互不重叠的子树数计算。不同层共享样本。 [原文对照](../directions/qec/FERN_ENTROPY_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-entropy-20261217/comparison.csv)

### 用整数多项式识别相等的后验，再检查原文舍入下界

Fern 表 III 五位码的第二级有 512 行。先以浮点数打破相同分量的平局会得到 23 或 24 类。改成固定整数代表并在 51 个点交叉相乘，证明了至多 50 次的等式恒成立，20 个类即可保留方向。状态编号里的 Y、Z 传给下一层时也要恢复约定的概率顺序。第三级用定点向下取整核对原文舍入下界，仍然超差。二次舍入等解释不改变判定。 [原文对照](../directions/qec/FERN_THIRD_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-third-20261217/comparison.csv)

**按真实选模集和独立测试集分开复算。** 逐轮重放准确率的提升与停止规则，再核对各次预测中的标签与匹配输出。三次初始化共享数据，不能把三次测试当作三份独立样本。 [原文对照](../directions/qec/YAN_CNN_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-large-d3-100k-20261217/comparison.csv)

### 复用同一批抽样点求根时保留参数间的相关性

Fern 与 Whaley 表 II 以第 7 级精确根抽样。改变噪声参数时，除更新整棵子树的后验，还要同时更新六类计数与实际 X 奇偶的似然比。用同一棵树在各点的残差乘积计算标准误，再逐组删除重算根。独立枚举测试曾把 X、Z 的二进制编号直接按错误顺序映射到四列。改用显式转换后，三种信道各五个点的分量和概率比都与内核一致。 [原文对照](../directions/qec/FERN_HIGH_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-high-20261217/comparison.csv)

### 区分选轮差异和固定模型的样本波动

Yan 图 3a 的 Large CNN 三次最低错误率都高于图上的上端。直接找每条轨迹上的最优值，便能排除靠换轮次消除差距的解释。三次初始化共享的 5 万个选模样本有 734 个共同错例。保留每条样本上各模型与基线的联合结果，再按整条抽样，可以估计固定权重下极差的波动。选模集与独立集的实测极差分别为 0.010 和 0.096 个百分点，不能据此推断作者的初始化方差。[原文对照](../directions/qec/YAN_CNN_COMPARISON.md) · [联合计数](../directions/qec/results/yan-large-d3-100k-20261217/spread.json)

### 奇数块长的中央分支数不能按左右各一半计算

Shor 与 Smolin 表 II 的尾项初稿把两个中央读数重量当成等量，导致 k=49 的下界从实际的 3.609855×10⁻¹⁰ 高估为 3.683525×10⁻¹⁰。按 k−1 位读数逐项求和后修正为二项系数 binom(k,⌊k/2⌋)。相位信息上界的递推还把 k+2 误作 2k，现已按相邻同奇偶项直接相除核对。有限段按全部读数求和，奇数 49 和偶数 50 起均可递推。保存精确十进制端点后重新代入，逐一还原区间符号。 [原文对照](../directions/qec/SHOR_TAIL_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-tail-20261217/comparison.csv)

### 检查最优码长切换时的绘图偏移

Fern 与 Whaley 图 3 左图两条单层曲线均在半线宽内，放大图的 12 个内部顶点却全部超差。把此前从散列线得到的控制网格固定下来，逐控制点选码长后再做 Bernstein 平滑，12 点均进入线宽。最接近切换处的一点同时包含 5 位和 7 位码。仍有 3 点不能按整数坐标还原，其中采样轴的偏差与熵公式无关。保留原始判定。 [原文对照](../directions/qec/FERN_SINGLE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-single-20261217/comparison.csv)

### 分开核对互补串的概率比和熵权重

Fern 与 Whaley 图 3 的双层码初算在外码长 2 时给出异常高的边界。检查中央重量向外偏移 r 个位置的分支，发现概率比误用了熵核中的 2r。修正成 r 后，与独立逐重量求和和对称交点一致。两条级联曲线在放大图仍有七个顶点超差。用放大图的网格推回概览图，靠近端点的偏差超过半线宽，无法据此确认作者的绘图流程。 [原文对照](../directions/qec/FERN_PAIR_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-pair-20261217/comparison.csv)

### 区分单层候选与图注限定的级联搜索

Fern 与 Whaley 图 3 中，内码长为 1 时，外码单独工作。两种命名对应的搜索上限却相差很大。原网格平滑后，概览图两条线各有三个点超差。只对这一分支保留长至 1,500 位的单层候选，再做相同平滑，两版概览图均为 200/200。第三版首点的两个整数坐标同时允许 67 种码长。这个检查说明端点对候选范围敏感，无法反推作者程序。主结果仍按外码长不超过 219 计算。[原图与差值](../directions/qec/FERN_PAIR_COMPARISON.md#为何概览图开头偏差大) · [两版逐点偏移](../directions/qec/results/fern-pair-20261217/endpoint.json)

### 分开检查固定长度极限和随噪声改变的最佳长度

Fern 与 Whaley 第 6 页的无限长显式解通过全部四个点。若同步减小相位翻转率并选择最佳的单层码长，最优 n qZ 却接近 1.104。用同一信道对照两个长度的逻辑熵，确认差异会改变能否低于 1 比特的判断。联合错误概率和边缘概率也必须区分。由独立性可直接发现原文 pY、pZ 的二阶系数不能同时成立。 [原文对照](../directions/qec/FERN_SMALLQ_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-smallq-20261217/comparison.csv)

### 区分求物理阈值和在散列边界求逻辑熵

Fern 与 Whaley 第 7 页用物理熵为 1 固定输入，再算 5 in 16 的逻辑熵。表 II 第 5 级用相反方向求阈值。将实际分支的条件熵按多项式重数求和，中心结果与独立傅里叶积分相差不到 5×10⁻¹⁶ 比特。用非对称噪声对换基底和错误类型，可以检查镜像码的方向。对称中心本身无法检出这种错误。 [原文对照](../directions/qec/FERN_HASH16_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-hash16-20261217/comparison.csv)

### 沿临界边界两侧检查渐近公式

七比特 CSS 码的临界偏移小到 10⁻²⁴ 量级时，直接用双精度给轴上临界值加扰动会丢失偏移。改用 80 位和 100 位十进制计算，直接对四阶系数二分，重算相邻扰动的局部幂次。原文公式相符，但将 6.14726 直接用作输入系数时，ε 为 0.001 与 0.0005 的两次迭代到达不同终点。 [原文对照](../directions/qec/FERN_QUARTIC_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-quartic-20261217/comparison.csv)

## 模型与选模规则

**找生成日志那一版的程序。** Peters 更正腔噪声后，训练样例的文件摘要没变。从更正前的作者版本找回种子 27 和原训练入口，避免错用图 4 的验证分数。并行环境按每路累计步数合并，先计入同一步全部完成的回合，再算最近 100 个平均奖励，逐条恢复了独立训练的在线记录。旧模型图 7 从头训练 10,544 个回合，首次达到末箱平均奖励的九成在第 2,750 回合所在箱，较正文约 2,250 回合差 +500，超出 ±50 回合。首次复算把 Python 3.10 与 3.11 的标准差舍入差异误报为归档不一致。11 个箱的标准误最多相差 2.22×10⁻¹⁶，改用样本方差再取平方根后，两版结果文件相同，首达回合未变。 [原文对照](../directions/control/PETERS_ONLINE_COMPARISON.md) · [逐项差值](../directions/control/results/peters-online-20261219/comparison.csv)

**从训练到测试分开查浮点差异。** Peters 的仿射动作重放逐次相同。复测 256 个样本时，分块前后双 Q 首层输出和权重梯度相同。偏置梯度有 407 个分量不同，最大差 7.63×10⁻⁶。输入梯度有 6911 个分量不同，最大差 7.15×10⁻⁶。用完整种子组检验数值实现，保留首轮全部时点。按原预算重训整组高温仿射，修订图 4 的柱值通过 12/12，仿射曲线 100/100 个时点在同时带内，两条 MLP 曲线均为 100/100。高温 546 μs 大 MLP 的幸存者能量最低，修订图 4 达标。[图 7](../directions/control/PETERS_TRAINING_COMPARISON.md)末箱口径下，本地训练仍比正文晚 500 回合，超出 ±50。当时列为部分复现。后续[初版重判](../directions/control/PETERS_V1_COMPARISON.md#初版核心结论复核)保留这项偏差。 [原文对照](../directions/control/PETERS_BLOCKS_COMPARISON.md) · [逐项差值](../directions/control/results/peters-blocks-20261219/comparison.csv)

**先确认待检验的信道是怎样产生的。** Bennett 等在[预印本 v2 源包](https://arxiv.org/src/quant-ph/9604024v2)的 EPP30.tex 第 1911–1952 行用双体态作传态资源，称乘积态 |↑↑⟩ 对应完全退极化信道。初稿把乘积态当成待传输入，在两侧直接加了完全退极化噪声。复查还发现测量结果未参与分支计算，主程序用单位阵代替了 Bell 态。四项自测通过也无法检验原文结论。此项尚未修正，未计入成果。复查时需逐支做 Bell 投影和相应校正，核对分支概率之和是否为 1，再将所得信道作用于最大纠缠对的一半。此前[五对纠错的恢复率](../directions/qec/BDSW_OPTIMAL_RECOVERY_COMPARISON.md)保留。

**把零点误差和计算误差分开。** DiVincenzo 等的逐块轴已做过，本次用独立卷积复核，再对 16 类的印数区间端点计算整数概率与对数界。固定编码下退极化信道的速率单调，3×5 在区间左端已严格为正，整个区间都不可能有根。回查原版还发现 5×5 的数值出自第 V B 节，旧摘录标为 V A，已在新记录更正。 [原文对照](../directions/qec/CAT_BLOCK_AXES_COMPARISON.md) · [逐项差值](../directions/qec/results/cat-block-axes-20261218/comparison.csv)

**比较恢复次序要先撤销已有恢复。** 图 18 的全输入归档保存的是恢复后的逻辑误差。先按表 1 逆推，再用逐门输出核对 16 个综合征和 4 个逻辑类的重量分布。在固定测量下，Pauli 正交性把任意保迹恢复的贡献限制在四个概率的凸包内，表 1 恰好达到上界。F=1 时，概率为零的 15 行不能声称最优恢复唯一。 [原文对照](../directions/qec/BDSW_OPTIMAL_RECOVERY_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-optimal-recovery-20261218/comparison.csv)

**先确定基函数里是否已含组合数。** Duan 与 Kimble 的独立偏振诊断中，初稿直接把路径项系数当 Bernstein 系数，漏除了 C(N,k)。按完整基函数重新展开后用有理数逐点对照，导数的镜像项相消给出全局最大值。仅有对称性不能保证中心为最大值。 [原文对照](../directions/control/DUAN_POLARIZATION_BIAS_COMPARISON.md) · [逐项差值](../directions/control/results/duan-polarization-bias-20261218/comparison.csv)

**等幅方向的常数可能已包含分量数。** Fern 等的原式每个四次幂前是 21。令两个扰动为零，再与三个等幅分量的数值边界相比，系数恰为三分之一。初稿把等幅常数 63 写进求和式，会再多算三倍。已把方向式改回 21，并核对六阶乘积项。 [原文对照](../directions/qec/FERN_CSS_SIGNS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-css-signs-20261218/comparison.csv)

**逐轮跟踪候选是否合并。** 两串奇偶都相同仍可能在丢弃目标后变成同一串。式 (46) 要排除这类轨迹。先用真实门核对源对相位反作用，再用两条小规模轨迹直接枚举，才按非零异或差递推。 [原文对照](../directions/qec/BDSW_COLLISIONS_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-collisions-20261218/comparison.csv)

**合并相同偏振计数的记录前，先检验每条记录的条件态。** Duan 的初稿用常数 1 填保真度，无法检测水平和竖直通道对调。已改为用振幅逐条与 Dicke 基矢作内积，交换标签的反例会触发错误。给定计数再忘记顺序仍是纯态，只给定点击总数则纯度为 1/(m+1)。该结论限于均匀耦合、无旋转且每步都成功的模型。 [原文对照](../directions/control/DUAN_CONDITIONAL_COMPARISON.md) · [逐项差值](../directions/control/results/duan-conditional-20261218/comparison.csv)

**逐门随机搜索要分开报告出现过的成本和按规则选出的最优成本。** BDSW 旧搜索的 31/8 只反映有限预算。保留复合门计数、逐门检查首次成功后，短程批里 60 次恰好 11/6，但按任一种规则选出的都是 9/6。此前把 11/6 称为最短电路容易误读成全局界，已限定为作者搜索所得。无上限批另列，按表 1 逐条复核两批的 73 个代表。 [原文对照](../directions/qec/BDSW_SEQUENTIAL_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-sequential-20261218/comparison.csv)

**BDSW 的接受率和每输入对产率要分开算。** 双边 CNOT 后先核对 11 分支的迹和输出，再除以消耗的两对。先对角化时虽有 1/4 概率保留，保真度只有 1/2。核对式 (20) 还纠正了初稿把下界 h 当作二元熵 H₂ 的错误，h(1/2)=H₂(1)=0，部分转置主子式 −1/16 仍证明有纠缠。 [原文对照](../directions/qec/BDSW_DIRECT_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-direct-20261218/comparison.csv)

**先确认递推是否还留在输入所处的一维曲线上。** Fern 等的广义 Shor 码初稿把退极化输入的总错误率当成可反复迭代的单变量，还把嵌套编码当成两个通道串联。一次映射后的三轴已不同。改用完整 Pauli 递推后，九位码 4⁹ 种错误直接枚举与其相符，两个顺序虽然临界值相同，越过临界点后的剩余错误却不同。 [原文对照](../directions/qec/FERN_SHOR_CHANNEL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-shor-channel-20261218/comparison.csv)

**先按读数校正一次，再比较逻辑通道。** BDSW 初稿重复乘了 Bell 校正，物理分支残差达 0.707，图 15 还漏掉了 Alice 读数。改用直接投影逐分支检查，恢复两边读数和 1/4 振幅后，三路均通过单错检验。相干例中逻辑传态前后保真度相同，Choi 的 IX 项却从 −0.25i 变为 0。 [原文对照](../directions/qec/BDSW_FIVE_LINK_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-five-link-20261218/comparison.csv)

**分清丢掉的方向和保留下来的记录。** 初稿协议把保留标签写成 v 与综合征的点积，它只有一位，无法标识四位综合征的八个陪集。改为逐对合并相差 v 的联合概率再算熵。完整枚举与按同类坐标分组的结果一致。 [原文对照](../directions/qec/CAT_OUTER_PARITY_COMPARISON.md) · [逐项差值](../directions/qec/results/cat-outer-parity-20261218/comparison.csv)

**图注的单个例子要和正文定义、实际门操作分别比对。** 同版源包把奇偶定义为逐位与后模二求和，图 10 的第二个例子与复振幅线路均给 0，与图注的 1 不同。复原态保真度应取重叠模平方，已修正初稿。 [原文对照](../directions/qec/BDSW_PARITY_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-parity-20261218/comparison.csv)

**置换规范轴时要保留旋转方向。** 初稿直接交换 Y、Z，变换的行列式为 −1。已给一条轴补上负号并同步旋转输出平移。两条选定轴逐级对上原文二分量递推，未变换的原信道也单独保留。 [原文对照](../directions/qec/FERN_CANONICAL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-canonical-20261218/comparison.csv)

**同时变换态和算符后，比较真正不变的量。** BDSW 初稿把原相位下的最大振幅差 1/4 复制到所有基。逐个算得 16 种为 1/4、8 种为 √2/4。相对迹才始终为零，足以排除两列只差共同相位。按同一映射变换错误和恢复后，成功数分别保持 16 和 6。 [原文对照](../directions/qec/BDSW_CONVENTIONS_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-conventions-20261218/comparison.csv)

**把恢复项的系数与总和分别核对。** 七位码有六个综合征位，归一化因子为 1/64。初稿误按三个可达位写成 1/8，回查原文并逐项比较 64 个操作后修正。单个操作通常不保迹。印数与高精度根相差约 2.29×10⁻⁷ 弧度，印数两侧各移 10⁻⁷ 弧度都在同一侧，按精确根取点后恢复两种极限。 [原文对照](../directions/qec/FERN_CSS_BRANCHES_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-css-branches-20261218/comparison.csv)

**检验光学相位时，同时比较概率与复目标的保真度。** 相位反号时各记录发生概率相同，三原子示例保真度却从 0.073738 变为 1。初稿混用了两个相位的概率列，已分开计算并逐一对照原有保真度。 [原文对照](../directions/control/DUAN_COMPLEX_CLICKS_COMPARISON.md) · [逐项差值](../directions/control/results/duan-complex-clicks-20261218/comparison.csv)

**判断子集是否泄漏信息，要连同交叉项一起取偏迹。** 初稿把 BDSW 三位子集误写为 4 组。按位置组合核对后改为 10 组，增加了只差相位的反例。纠错条件完全吻合时，固定列序仍可能不同。 [原文对照](../directions/qec/BDSW_SUBSYSTEMS_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-subsystems-20261218/comparison.csv)

**恒等输入要检查一次恢复。** 初版把逻辑 X 行的相位规则用于 Y 行，零角度下一层 YY 变成 −1，两层回到 1。修正后用独立稳定子展开逐元素复查，在旋转前后各加反向半角门也恢复恒等。 [原文对照](../directions/qec/FERN_CSS_ROTATION_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-css-rotation-20261218/comparison.csv)

**临界边界的末位误差会在深层迭代中放大。** Fern 等七位码初算用已舍入的单位圆交点迭代 120 级，误判了端点。改以 70 位精度同时求圆周交点和盘内边界，再逐点计算宽度差后积分。1,001 个高度的一步迭代与闭式最大差 2.07×10⁻¹⁴。 [原文对照](../directions/qec/FERN_CSS_REGION_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-css-region-20261218/comparison.csv)

**延长码长搜索后复查抵消误差。** Smith 与 Smolin 图 1 初稿倒置噪声比，零噪声端点还会计算零的对数。加入两方向比值和零点测试后，以互补串概率比求根、直接概率复算。两种方向的 256 个根区间在高精度下均保持左正右负。 [原文对照](../directions/qec/SMITH_LENGTHS_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-lengths-20261218/comparison.csv)

**先恢复每个测量分支，再求纠缠保真度。** BDSW 初稿使用恢复前的矩阵，最低保真度为零。逐支纠正后 256 组全部达到 1 的容差。把非零分支直接当作预期读出还会漏报错位，改为按物理错误独立查表。测试互换两行的初态后检出 32 组错误。 [原文对照](../directions/qec/BDSW_ALICE_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-alice-20261218/comparison.csv)

**最优离散参数会在一个网格间隔内多次改变。** Smith 与 Smolin 图 1 先对每对相邻码长的速率差求根，再回代所有码长并用 50,001 点网格复查。正文方向出现 32 次切换，按图注字面比值无切换，不能靠交换符号消去两者差别。 [原文对照](../directions/qec/SMITH_TRANSITIONS_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-transitions-20261217/comparison.csv)

**保留综合征与逻辑位的联合质量后再换表。** 图 9b 每个噪声点只做一次故障传播，就能在两条电路上比较 65,536 张共同恢复表。原表唯一达到 33/40，换表无法消除其余七个偏差。单错注入应从故障门之后传播，初稿重复经过该门，按门后噪声修正后符合约束的表仍为 64 张。 [原文对照](../directions/qec/ZEN_RECOVERY_SPACE_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-recovery-space-20261217/comparison.csv)

**检查首次满足条件时真正返回的数。** 表 II 初稿逐行从不同轮次的可达值里挑选，甚至纳入第五轮前的状态，误报 14/14。固定同一代表值并按首次达标停机后，穷举残差阈值区间，最多匹配 11 行。固定同一轮数则最多匹配 12 行。 [原文对照](../directions/qec/SHOR_BISECTION_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-bisection-20261217/comparison.csv)

**用单一错误轴检验级联码方向。** 初稿将 Bloch x 直接当成 X 错误对应的轴，退极化输入下保真度未变，逻辑 X 和 Z 却互换。按原文 x=1−2(P_Y+P_Z) 修正后，三位位翻转内码让 10% 的纯 X 错误降到 2.8%，让纯 Z 升到 24.4%。对九位码又穷举了 262,144 个物理串。 [原文对照](../directions/qec/FERN_CSS_CHANNEL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-css-channel-20261217/comparison.csv)

**用非对称目标查基底约定。** 初稿把多项式的常数项和一次项依次送入旋转行，实际第一项才增加 0 态粒子数。全 h 未能制得非等幅指定态，暴露了端点颠倒。换成正确顺序后检查全部记录，奇偶 N 的非等幅目标均只接受全 h。 [原文对照](../directions/control/DUAN_GHZ_COUNTS_COMPARISON.md) · [逐项差值](../directions/control/results/duan-ghz-counts-20261217/comparison.csv)

**找净率交点前保留每轮耗损。** 每轮都乘以接受概率的一半，才能比较不同停止轮数。初稿把图 9 两个框外点计入且未还原采样网格，已按旧协议排除并改为同时检查横纵坐标。另保留超过旧表比较容差的 16 项，按原显示精度均可解释。 [原文对照](../directions/qec/BDSW_SWITCHES_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-switches-20261217/comparison.csv)

**按完整探测向量查泛化。** 三次选模都已取到各自最低错误率。原始样本摘要核对后，按训练中是否见过相同向量分组，再按各组样本量还原原始 LER。码距 5 选模时未见向量占 91.286%，不能照搬码距 3 的表现，也不能把自然重复视为泄漏。 [原文对照](../directions/qec/YAN_COVERAGE_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-coverage-20261217/comparison.csv)

**把修正的门放回完整电路。** 原图 8b 第三幅的 CZ 连到第 3 线，先前按理想变换定位到第 2 线。把两版放回图 4，枚举全部输入错误，分别展开权重基和幂基。修订版的所有系数恢复正文公式，未改版每个掩码都至少一项不符。 [原文对照](../directions/qec/MEK_REPAIRED_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-repaired-20261217/comparison.csv)

**Yan 图 3a 两个面板的纵轴。** 码距 3 和 5 的上下刻度在同一页面高度，数值却从 1.4% 与 2% 换成了 1% 与 8%。初稿复制了前一面板的公式，只检查结果为正，无法发现错误。已按两端刻度、四个路径读数和容差边界补测，用修正后的公式对照训练记录。 [原文对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-mlp-large-d5-100k-20261217/comparison.csv)

**把行目标放回整个信道。** 初稿把 X 行 [1,0,0,0] 误读为恒等。按 I、X、Y、Z 顺序写出传递矩阵，独立展开七位编码和恢复的首步，并用平均保真度复核，确认这里恒定输出正 X 本征态。已修正文稿，区分非物理输入的代数值。 [原文对照](../directions/qec/FERN_PHYSICAL_ROW_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-physical-row-20261217/comparison.csv)

**对照速率时分别报告最短过线和最高速率的码长。** 在相同的 100 个外长里，总错误率从 0.227091 换到散列根，最短过线由 14 变为 13，峰值仍在 27。先逐点保留未截零的速率，再用更细积分核对过线两侧，避免把最高零率阈值的码长当成最高速率的码长。 [原文对照](../directions/qec/SMITH_BEST_RATE_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-best-rate-20261217/comparison.csv)

**把平均尝试次数和指定期限内的成功概率分开。** 每轮独立且成功率为 p 时，前 T 轮至少成功一次的概率是 1−(1−p)ᵀ。十原子例的 95% 分位数为 168 次，正文平均数为 56 次。初稿误写两例概率均在容差内，按逐行差值检查发现五原子例的两种算法均超出 0.000005，已改正并补测。 [原文对照](../directions/control/DUAN_DURATION_COMPARISON.md) · [逐项差值](../directions/control/results/duan-duration-20261217/comparison.csv)

**按实际排出的表核对不同版本。** Fern 第一版特殊码的第三级连续用了两次五位相位重复。两级相位校验与一次 25 位的校验可以互相恢复，按 5 × 25 计算后表 III、IV 的第三级都通过。第三版源文件中仍有隐藏的第一版列，直接搜文本会把已删除的列带回第三版。已对照三版 PDF，按版本分别计分。 [原文对照](../directions/qec/FERN_SPECIAL_V1_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-special-v1-20261217/comparison.csv)

**把线性映射代回方程，再核对 Choi 重排。** 初稿把印刷 Choi 的第三行错移一列，还把输入为行的互补通道当作输入为列，导致 Y 的输出只有四项。回查 TeX 并要求输出九项后，奇点最大模为 0.5，独立构造的 Choi 与原文吻合。降解矩阵的两处符号差另列。 [原文对照](../directions/qec/SMITH_CHOI_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-choi-20261217/comparison.csv)

**跨所有允许重量共用综合征表。** 初稿按重量重置字典，会漏掉不同重量间可能的逻辑冲突。改用一个 24 位表存储从零错开始的逻辑类。另按两个块各含两错的组合数算得 81,000，与逐层失败数吻合。 [原文对照](../directions/qec/FERN_DISTANCE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-distance-20261217/comparison.csv)

**先检查双边旋转保持哪个纠缠态。** 同一酉变换直接作用在两侧保持单态，换成 Φ⁺ 后第二侧要取复共轭。用理想输入即可发现表示不符，再用非对称混态与 Schmidt 纯态核对矩阵和保真度。初稿把矩阵元误差的上界也套在保真度上，逐项复跑后已分开报告。 [原文对照](../directions/qec/SHOR_TWIRL_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-twirl-20261217/comparison.csv)

**用实际误差检验缩放。** 初稿把预期倍数 4 写成输出，无法检测实现偏差。已用两次直接计算减去各自的一阶预测，再将两次残差相除，得到 3.999999999998。另核对中间通道确实改变最大混合态，避免误用第 IV.A 节的合成公式。 [原文对照](../directions/qec/FERN_GENERAL_NOISE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-general-noise-20261217/comparison.csv)

**同一信道的两种错误率。** 两篇的 p 分别表示两类错误的总率与单轴概率，相差一倍。按同一 Pauli 分布比较后，5 in 74 在散列率仍为正时就有优势。协议初稿把 R−散列率误写成散列率，已按原始目标及实际计算改正。保留原始符号和截零下界，避免两个负率相减造成误判。 [原文对照](../directions/qec/SMITH_TWO_PAULI_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-two-pauli-20261217/comparison.csv)

**重复码的三个选长目标。** 一个长度 m 的码块最多携带一比特，故每位速率不超过 1/m。这个界已排除码长与 1/qz 同阶且同时达到文中散列点渐近式的解释。四个点的比值上升不足以说明比值趋于 1，已改为分别给出熵最小和速率最大的界。零率阈值需另求。 [原文对照](../directions/qec/SMITH_ASYMPTOTIC_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-asymptotic-20261217/comparison.csv)

**把密度矩阵公式换到通道矩阵。** 式 (10) 沿用态上的 ε/2 系数会把输出迹降至 1−ε/2。用式 (3) 的首行和 162 个输入核对后，确认式后文字的 ε 才能恢复单位迹。已将两种写法分列。精确门噪声合成还要求中间通道保持最大混合态。 [原文对照](../directions/qec/FERN_GATES_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-gates-20261217/comparison.csv)

**Fern 与 Whaley 表 I 的两级比较。** 初算把 B 外码的阈值对到了第一级，B 与 P 的命中数不等。统一比较第二级后，同时交换 X 和 Z 以及 B 和 P，216 对端点值一一对应。F 有独立的逻辑映射。648 种轴排列中 16 种与印数相容，仍缺作者对逻辑轴的约定。原表按原码序只通过 4/6 格。 [原文对照](../directions/qec/FERN_FRAMES_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-frames-20261217/comparison.csv)

**按实例化参数和逐轮历史核对网络规模。** Yan 的通用入口在临时范围文字里写死了 Small。对照图 3a 的实际配置、参数量与保存权重，确认本次为 Large，登记时已修正。按每批累积更新次数回算学习率，核对全部选模和独立测试判定。 [原文对照](../directions/qec/NEURAL_DECODERS_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-mlp-large-d3-100k-20261217/comparison.csv)

**Smith 与 Smolin 的噪声方向。** 交换独立 X、Z 翻转概率不会改变散列率，却会改变同一基下重复码的最优长度。固定重复码，保留两种方向的全部阈值和差值。读 EPS 时把末刻度当成图框会漏计两端，已按边框和实际路径分别重算。 [原文对照](../directions/qec/SMITH_RATES_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-rates-20261217/comparison.csv)

**Fern 等 V.B 的多数码。** 初稿将二项多数错率直接当作轴分量，代入三位多项式时不符。改为先将轴分量转成错误率，取多数尾再变回轴分量，逐个核对一至六位多项式和九位递推。两种复合方向保持同一套轴名。四个印数的末位另用有理数查符号，未改动半个末位的判据。 [原文对照](../directions/qec/FERN_GENERALIZED_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-generalized-20261217/comparison.csv)

**Shor 与 Smolin 的式 (6)。** 计算基振幅与表 I 相符，但最初的手写公式把异位分支的 f 系数带入同位分支。对每个前缀回代四个未归一化对角元后，已改正两项。对称初态掩盖了原文的一个标签错误，用不相等的 Bell 权重才能同时发现两处差异。 [原文对照](../directions/qec/SHOR_BRANCHES_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-branches-20261217/comparison.csv)

**MEK 图 8b 的十输入枚举。** 第三幅的两个边缘错误率相等，但触发错误的单故障位置分别有 5 和 9 个。保留每个模式的接受概率与未归一错误概率，可解释为何受影响的位置不同，汇总后却有相同的一阶系数。 [原文对照](../directions/qec/MEK_PRINTED_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-printed-20261217/comparison.csv)

**Zen 图 9b。** 逐线建前驱约束，再用模二线性变换和逐阶计数核对。交换图 8e 相邻两门可解释原图，放宽到任意两槽就有四种解。不能从一次成功的交换推断作者实际使用的门序。 [原文对照](../directions/qec/ZEN_ORDERS_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-orders-20261217/comparison.csv)

## 仿真网格与原图读数

**Kimble 图 4 同一压缩量的检验。** 先用 85 对同频振幅比约束共享参数，再查固定角虚线的形状。仅换坐标会让其他五线从 197/197 降到 3/197，同时换压缩量和坐标则为 53/197。两项对照的物理条件不同。旧 PDF 的 101 点曾被误当成全路径，改读源图后共有 117 点。保留两套分母，允许各坐标浮动 ±0.0005 个绘图单位后，仍无法以共用压缩量和虚线的独立对数轴变换解释全图。 [原文对照](../directions/control/QND_DASHED_COMPARISON.md) · [逐项差值](../directions/control/results/qnd-dashed-20261218/comparison.csv)

**Smith 与 Smolin 的两版源图。** 此前只读修订版，图 1 的噪声方向和图 2 水平线的显示精度都要靠推测。初版图注明写 qz=qx/9，且正文列出三条基线的五位小数。两个源包的图 2 逐字节相同，按正文精度显示的三条独立计算结果都符合期刊图，未舍入根仍只符合两条。图 1 换过图，两版各按自己的上限 40 和 33 计算，不能混用坐标。另发现按图注方向直接计算 1−H 会丢掉长码的微小速率。m=33 的根误算为 0.26718751。改为直接求熵与 1 的差，再与 110 位计算逐根比较，修正为 0.24602324。最佳码长和曲线判定未变。 [原文对照](../directions/qec/SMITH_VERSIONS_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-versions-20261218/comparison.csv)

**曲线积分的端点会随读图误差移动。** Birnbaum 图 6 首段应对上下包络分别积分到各自的首次上穿。初稿固定了首段时长，还误把全程负面积的误差宽度当成面积范围。核对分段和全程梯形积分后已修正。原图全程负面积绝对值 39.0520 ns，保守范围 36.0429 至 42.0610 ns。 [原文对照](../directions/control/BIRNBAUM_DELAY_AREA_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-delay-area-20261218/comparison.csv)

**先区分曲线高度和横轴上的宽度，再检查读图误差是否真能产生该宽度。** Birnbaum 补图的半高交点落在允许线段之内，只给必要条件。逐点调整峰顶和两侧后重新插值，能同时得到所需的两处宽度。左峰高度仍超过所有允许读数，不能把宽度的解释套用到全曲线。 [原文对照](../directions/control/BIRNBAUM_WIDTH_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-width-20261218/comparison.csv)

**检查匹配点的实际坐标顺序。** 初稿只约束顶点编号，关联曲线的 160 对中有 5 处节点倒序。限制在原侧半轴后只看编号得到 159 对，再逐步保留最小可行末节点得到 157 对。小规模穷举和完整指派均通过复核。 [原文对照](../directions/control/BIRNBAUM_SYMMETRY_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-symmetry-20261218/comparison.csv)

**擦除记录要先合并联合概率，再算条件熵。** 猫码的原块顺序允许交换各非参考块，按重量排序后删末位却总删最大重量，不能用位置对称性混同两种规则。已将两者分列，用三块完整记录成对求和核对排序后的实现。 [原文对照](../directions/qec/CAT_OUTER_FLAG_COMPARISON.md) · [逐项差值](../directions/qec/results/cat-outer-flag-20261218/comparison.csv)

**峰两侧要按距离选最近的可行区间。** Birnbaum 初稿误取最左横坐标，夸大了横移。补测右支并在原坐标核对 27 个超差点后，最大所需横移从 0.0540183 修正为 0.000483483。该幅度还允许两曲线的全部约束同时保持严格顺序。插值可行性不能推断真实作图误差。 [原文对照](../directions/control/BIRNBAUM_QUANTIZATION_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-quantization-20261218/comparison.csv)

**先从原图求交，再比较理论根。** 图 8 初稿围绕理论根找邻近横坐标，所得区间必然包含它。改从实线顶点独立求交，跳过虚线空白，模型交点到两条印刷折线的最大距离为 0.4063，低于半线宽 2。陡峭段按原有二维投影统计，已纠正只算纵差导致的误判。 [原文对照](../directions/qec/CAT_ENVELOPE_COMPARISON.md) · [逐项差值](../directions/qec/results/cat-envelope-20261218/comparison.csv)

**曲线上逐点可行不保证同一标定可行。** 对每个读数保留整条折线上的所有允许区间，再求同一尺度下各点允许的偏移交集。初版缩小冲突集时误排了同横坐标的点，已用区间是否重叠替代，最终两侧各有独立三点反例。 [原文对照](../directions/control/BIRNBAUM_CALIBRATION_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-calibration-20261218/comparison.csv)

**同一曲线在多个面板出现时，先看容差区间有没有交集。** Boozer 图 13 和 14 的长短窗在重叠时段各有 14、21 个时刻无交集。按正负时延共用一个值，任意偶函数最多覆盖 355/402、321/402 个读数。两窗预测虽完全相同，均未同时命中。 [原文对照](../directions/control/BOOZER_OVERLAP_COMPARISON.md) · [逐项差值](../directions/control/results/boozer-overlap-20261217/comparison.csv)

**投影前核对每个轴的原点、刻度和变换。** Birnbaum 补图 1 初稿把上图纵轴零点 3131.626909 当作横轴步长。直接读取原图刻度 262.2256，分开左右峰并只用对应网格的节点后，半线宽从覆盖 71 点改为 72 点。原纵差判定保留。 [原文对照](../directions/control/BIRNBAUM_NORMAL_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-normal-20261217/comparison.csv)

**虚线的中点不能代替连续笔画。** 初稿在排序时把虚线中点相连，还把左边框当成第一条曲线的可见起点。重新逐列检查后，最右共用点在 x=2031，左边框七条产率全为负。现在仅在实际中点比较虚线，另求首次进入图框的横坐标。 [原文对照](../directions/qec/SHOR_ORDER_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-order-20261217/comparison.csv)

**Shor 与 Smolin 的虚线中点。** 初稿按原序输出最近投影，块长 4 仍有两对发生倒转。改为从半线宽覆盖的线段中逐点选严格递增的位置，再代回坐标检查。沿用实线图外起点能把覆盖数从 305 提至 409，但图外坐标只用于作图，不能解释为非正产率的对数。 [原文对照](../directions/qec/SHOR_DASHES_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-dashes-20261217/comparison.csv)

**Boozer 长时延读图。** 原计划按坐标轴两端取满 2001 点，检查蓝线的实际路径才发现两侧各缺 3 点。保留仿真值，原图缺口不外推。用同一时间窗内的 402 个旧预测检查单位和传播。两次仿真在重叠范围内一致。图 13c 和 14c 各有 1,995 个可读位置，分别通过 638、506 个。 [原文对照](../directions/control/BOOZER_LONG_COMPARISON.md) · [逐项差值](../directions/control/results/boozer-long-20261217/comparison.csv)

**Boozer 的理论线。** 旧对照引用正文的 0.6，读图后确认图 14d 蓝线约为 0.882。现在同时保留两种差值，竖段保留上下界。独立检查跨流形通量和磁场反号后的偏振互换，排除了整体反号对平均光子数的影响。 [原文对照](../directions/control/BOOZER_DELAY_COMPARISON.md) · [逐项差值](../directions/control/results/boozer-delay-20261217/comparison.csv)

**Birnbaum 补图 1 的透射峰。** 初稿把归档稳态覆盖了原图横坐标当成作者网格的结论。核对求解器输入后发现坐标正是从图中取得。已按两种预定步长分别求解，并要求横移扫描覆盖全部顶点。较细网格只多通过一点。 [原文对照](../directions/control/BIRNBAUM_GRID_COMPARISON.md) · [逐项差值](../directions/control/results/birnbaum-grid-20261217/comparison.csv)

**Shor 与 Smolin 的图 3。** 等距共线控制点的匀速测试发现普通样条切向量大了一倍。已修为相邻差的一半，距离只用图面坐标。两种容差分别匹配有序顶点，避免优先取一个精确点导致后续点漏配。量化解释与同横坐标的产率差分开记录。 [原文对照](../directions/qec/SHOR_SPLINE_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-spline-20261217/comparison.csv)

**猫码图 8 的端点配对。** 用原始角点恢复两个中点，发现第 2363 行的短边沿轴向，已改正最初的端面标注。先用角点的取整界检查轴长，再判断端帽。短划若内退后方向反转，应保留原坐标。 [原文对照](../directions/qec/CAT_CORNERS_COMPARISON.md) · [逐项差值](../directions/qec/results/cat-corners-20261217/comparison.csv)

**Fujii 图 8 的零延迟项。** delay_zero 是已经扣除末项背景的分数。初稿重复扣除了它，并把正文的整线通过数沿用到了去零版本。已补算只多扣一次真实背景的结果，并在每种权重下重新合并各点和均方根误差条件，去零后有 23 条整线吻合。 [原文对照](../directions/control/FUJII_PARITY_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-parity-20261217/comparison.csv)

## 抽样精度和比较次数

**配对抽样需要检查实际相关性。** Fern 与 Whaley 的十层退极化阈值复用中心组，将半距缩小一半，用相同种子重算两侧。左右与中心的相关系数为 0.974 和 0.932。三点按组一起删，插值变化由 0.00001184 降到 0.00000089 个百分点。半距与抽样方式同时改变，不能把改善全归于其中之一。 [原文对照](../directions/qec/FERN_DEPOL_PAIRED_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-depol-paired-20261218/comparison.csv)

**先在不依赖量子耦合的基线上检查输入波动。** Fujii 图 12 的线性回归首次对照五条都超出图面半线宽。单独换 100 条输入，五个原图读数分别有 52、51、54、55、51 次位于本地值之上或与之相等。保留原序列和未通过的结论。固定输入仅换耦合不能覆盖这项波动。 [原文对照](../directions/control/FUJII_RANDOM_NARMA_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-random-narma-20261218/comparison.csv)

**先按各自发布规则筛选，再检验是否共享取点。** GraphQEC 的 BB144 网络仅有 11 个可用点，另三条线各有 14 个。初稿把 14 个候选标签误写成四组各有 14 个有效点，已按输入改正并以组合公式独立核算总数。两种阈值能分别命中，也不能证明同一组取点可以同时解释。 [原文对照](../directions/qec/GRAPHQEC_BB_SUBSETS_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-bb-subsets-20261218/comparison.csv)

**插值敏感度也有抽样误差。** Fern 与 Whaley 的退极化十级扩大 24 倍后，根的标准误从 0.00002054 降到 0.00000490 个百分点。两种插值的根仍相差 0.00001184。按相同组号同时重算两种根，差值的标准误为 0.00000610。保留原精度判据，不能只看单个根的标准误。 [原文对照](../directions/qec/FERN_DEPOL_RESAMPLED_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-depol-resampled-20261218/comparison.csv)

**固定取点后再比较拟合权重。** GraphQEC 的两种 BB 码阈值都随权重移动，按样本量加权时 BP-OSD 交点甚至外推到 0.01865，远超最高采样点 0.0075。先以等权重算旧交点，再对比三种权重，不把错位数当作独立试验数。 [原文对照](../directions/qec/GRAPHQEC_BB_WEIGHTS_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-bb-weights-20261218/comparison.csv)

**比较相邻变化前先对齐两边可读的线段。** Fujii 图 8 初稿用原图 211 对和仿真 240 对比较奇偶校验。逐个检查两端后，仿真的上升数从 206/240 改为 181/211，原图为 161/211。逐组重算最高点也把完整组的原图并列数从 4 改为 1。两项已加入测试。 [原文对照](../directions/control/FUJII_VIRTUAL_GAIN_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-virtual-gain-20261218/comparison.csv)

**取消筛选前先检查输入是否保留被删的观测。** GraphQEC 原提取表已删去 BB144 网络低端三行，初稿两种筛选得到相同的 72 个窗口。核对首发完整计数后补回三行，保留零计数但只对正值取对数，得到 77 个有效窗口。没有一个窗口同时命中两种解码器的印数。 [原文对照](../directions/qec/GRAPHQEC_BB_THRESHOLDS_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-bb-thresholds-20261218/comparison.csv)

**把决定扩样量的首批与最终读数分开。** Fern 与 Whaley 双 Pauli 八级首批的标准误和插值敏感度均超差。固定三点和判据后另开独立种子段，将每组完整子树池数从 1 增至 16，两项分别降至 0.00004224 和 0.00002288 个百分点。每组共享后验的顶层输出不能当独立样本。原文只写约 84，保留固定长度的限定。 [原文对照](../directions/qec/FERN_TWO_RESAMPLED_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-two-resampled-20261218/comparison.csv)

**分解解码倍率时用独立公式核对乘积。** 初稿将最终倍率除以原始倍率定义修正，再乘回去，无法独立发现换算错误。改用有限几何级数算 S11 修正，四项乘积与直接换算最大相差 7.2×10⁻¹⁵ 以下。整次样本误差与印刷舍入分开判断。 [原文对照](../directions/qec/GRAPHQEC_BB_FAILURES_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-bb-failures-20261218/comparison.csv)

**逐层取整时要保留每层实际留存数。** 同一总乘加数分到不同层，时钟开销会变。码距 5 按表 6 计算乘加数落在印数窗内，两平台的周期偏差却反向。分别命中范围不能推出同一层配置可行。 [原文对照](../directions/qec/YAN_LAYER_CLOCKS_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-layer-clocks-20261218/comparison.csv)

**比较两个阈值的优劣，要先按各自精度判断差的符号。** Jesse Fern 两表按同一层级相减，原印数的半个末位和本地的三倍标准误分别相加。表 IV 从第二级起 Steane 超过五比特，14 项方向一致。旧草稿把本地差与印刷半宽直接相比，漏算论文两码之差，已补上原差与偏差。共同的零级输入从优劣统计中剔除。 [原文对照](../directions/qec/FERN_CODE_GAP_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-code-gap-20261218/comparison.csv)

**先固定训练和测试切分，再分别检查信号起点和预测步长。** Fujii 表 I 沿用 1000 步洗出、3000 步训练、1000 步测试。原先把目标数组下标直接当成两个起点的同一物理时间会错一格。已明确相对首样本的时间映射，按已有五个 LR 结果逐项复核。改变起点不改变通过数，换成同步目标则由 4/5 降至 0/5。 [原文对照](../directions/control/FUJII_NARMA_LR_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-narma-lr-20261218/comparison.csv)

**Jesse Fern 表 IV 第三级的 10.960(0)% 必须保留括号。** 旧版把浮点数格式化成 10.960，漏了最后的 (0)。从原页逐格转录后，18 个抽样格之外还要加上一个确定性括号格。其根区间完全低于 10.9600%，排除对这一真值直接截断的解释，原逐格结论不变。 [原文对照](../directions/qec/FERN_TABLE_PRINT_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-table-print-20261218/comparison.csv)

**GraphQEC 的同号种子不足以确定逐次配对。** BP 和匹配法使用不同探测模型，固定两列边际后用共同错数上下界求双侧尾概率。码距 7 本地差 203 个错误，配对检验上界 0.145048，不能确认顺序变化。核对补样时还须对齐物理错误率，0.0045 的补样不能并入 0.005。 [原文对照](../directions/qec/GRAPHQEC_RANKING_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-ranking-20261218/comparison.csv)

**先把每个原图坐标换回百分数再求可行范围。** Yan 图 3a 初稿把码距 5 的均值坐标当成最大值。沿对数轴反算发现该点为 7.516686%，真正上端为 7.804151%。修正后独立测试集原先的可行区间消失，逐个遍历每套样本的 50001 种整数已见数也得到相同结论。 [原文对照](../directions/qec/YAN_SHARED_COVERAGE_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-shared-coverage-20261218/comparison.csv)

**区分截断窗和舍入窗，同时比较时写明分母。** Jesse Fern 两表初稿混用了两个区间的下端点。改为直接拼接印数，按原精度重算所有 32 格。缺少联合样本时仍能用 Bonferroni 和边际正态近似给出 18 格的保守同时区间。两种拼接读法都相容，不能任选其一提升达标数。 [原文对照](../directions/qec/FERN_TABLE_JOINT_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-table-joint-20261218/comparison.csv)

**比较整条曲线时，要按每格的实际分母重新拟合。** GraphQEC 图 S1 合并追加样本后有一格两边分母分别为 8 万与 40 万。初稿要求分母相等，无法覆盖这组对照。改用不等样本量的超几何分配并与小规模组合数逐项核对。两组阈值差都在模拟波动范围内，但都超出了印数精度。 [原文对照](../directions/qec/GRAPHQEC_JOINT_FIT_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-joint-fit-20261218/comparison.csv)

**子树复用时按独立组重算根的不确定度。** Fern 与 Whaley 的退极化十层树按各位置分别建池再重抽标记，组内上层输出共享底部样本。每点 768 组的删组标准误比之前完整树预算下小约 10.9 倍，换插值点却仍移动 0.00001716 个百分点。应同时检查这两种误差。 [原文对照](../directions/qec/FERN_DEPOL_DEPTH_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-depol-depth-20261218/comparison.csv)

**更新单点计数时同步检查拟合输入。** GraphQEC 图 S1 的 32 万次追加结果已进入单点对照，旧阈值仍取首批 8 万次。本次只把该点换成累计 40 万次，首发分母仍为 8 万。单点更接近首发，40 点阈值反而降低约 0.00000325。两种求解器的最大差小于 1.12×10⁻¹⁰。 [原文对照](../directions/qec/GRAPHQEC_POOLED_FIT_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-pooled-fit-20261218/comparison.csv)

**组内重用子树后，按独立组估计误差。** 每棵树的五个子节点取自互不相交的样本集合，复用时按后验重抽实际标记。每组 9,216 个根仍相关。首批 256 组精度不足，独立追加每点 1,024 组后标准误降至 0.00002956 个百分点。两批分开判断。 [原文对照](../directions/qec/FERN_XZ_DEPTH_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-xz-depth-20261218/comparison.csv)

**先看错误分解有没有改变联合分布。** 作者接口返回的边按列异或后能重建全部超边，原有先验最大差为 6.94×10⁻¹⁸。只有在解码端另加各边独立的假设才会丢掉共因。两种码距的 BP 加 OSD 更接近表 18，仍然超差。 [原文对照](../directions/qec/YAN_BP_EDGES_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-bp-edges-20261218/comparison.csv)

**固定网格上的点估计和删组误差分开求。** 初稿把删组根平均值当点估计。已改为全部组的联合加权熵求根，仅用删组根估计标准误。物理采样跳过零概率的 Y，逻辑后验仍保留四项。 [原文对照](../directions/qec/FERN_TWO_DEPTHS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-two-depths-20261218/comparison.csv)

**共享抽样时只共用标签，必须逐点重建条件后验。** Steane 第三级初稿把 343 个物理位误作 1,029 个，并复用了已收缩的后验。正式抽样前修正，补上反转网格和低层精确熵测试。第 5 至 7 级先合并二级的 930 个位置轨道，保留 64 个综合征和四个真实逻辑标签，缩小抽样规模后全部通过。第 3、4 级精度合格仍有点差，未借括号改判。 [原文对照](../directions/qec/FERN_STEANE_JOINT_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-steane-joint-20261218/comparison.csv)

**共用实例的图不能算独立重复。** 在 Fujii 图 5 和图 8 的同条件格点，先比对每个耦合数组和容量，再沿用各图的原容差。原图读数的区间相交，仍有本地奇偶校验容量同时偏高。缺少标记的点不以零值代替。 [原文对照](../directions/control/FUJII_SHARED_SETTINGS_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-shared-settings-20261218/comparison.csv)

**穷举现有轮次可以排除选模解释。** Yan 的三条初始化历史可分别取最小错数来给均值划下界。初稿以最大超差评分选代表轮，平局时误报为均值最近，已加均值距离打破平局。d5 最小均值仍高出 1.411314 个百分点。两端分布的诊断与均值判定分开保留。 [原文对照](../directions/qec/YAN_SELECTION_BOUND_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-selection-bound-20261218/comparison.csv)

**按每种方法找齐累计样本，再比较同码排名。** GraphQEC 表 1 的 BB72 基线初稿只取了首批 8 万次，漏掉另存的 32 万次。用独立种子和错位直方图拼回累计 40 万次后，差从 +0.00045005 降至 +0.00026796，恢复原有相容判定。逐方法看未舍入结果还发现，码距 7 两个基线的排序变化不影响网络领先。 [原文对照](../directions/qec/GRAPHQEC_TABLE_JOINT_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-table-joint-20261218/comparison.csv)

**印刷舍入范围与抽样波动分开列。** Fern 表 III、IV 初稿误把 13 格的通过数写成 9。逐格从印数重算并按表和码型分组后，三组各通过 3、2、2 格。另一种读法使区间相交，仍不代表点估计准确到印刷末位。 [原文对照](../directions/qec/FERN_BRACKET_DIGITS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-bracket-digits-20261218/comparison.csv)

**已经是标准误的棒长不能再除以样本数的平方根。** 图 8 初稿在合并两边标准误后多除了一次 √20。改按两侧均值方差求和，逐格核对 548 个点。短时记忆通过数随读法变化，但奇偶校验可读的 33 条整线仍全部超过均方根误差上限。 [原文对照](../directions/control/FUJII_ERROR_BARS_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-error-bars-20261218/comparison.csv)

**已知失败的试验至少有一个错位。** 初稿计算平方和上界时遗漏了这个限制，小规模穷举暴露了问题。改为每个失败块先分一位，再集中余数。本地直方图也改用自身的均值和导数，避免与首发计数混用。 [原文对照](../directions/qec/GRAPHQEC_TABLE_ERRORS_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-table-errors-20261218/comparison.csv)

**样本构成的解释要同时满足基线。** 选模集上的三次初始化和 MWPM 共用一组比例。初稿忽略空约束，且样本数已在可行区间内时仍要求移到端点。已分别用无解和零变动用例纠正。现有两组实测计数的反演结果不受影响。 [原文对照](../directions/qec/YAN_COVERAGE_SHIFT_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-coverage-shift-20261218/comparison.csv)

**图上缺点时仍可排除整条曲线。** Fujii 图 8 的 28 个点没有可配对的均值和误差棒。可读点的误差平方和除以全部六点再开方，55 条线的下界已经超限。下界低不代表通过。初稿测试依赖输出尚不存在，写过结果后会误报，现改在临时目录重跑并复核 576 行。 [原文对照](../directions/control/FUJII_SPREAD_COMPARISON.md) · [逐项差值](../directions/control/results/fujii-spread-20261218/comparison.csv)

**检查首批是否已包含在完整样本中。** BB144 的 16 条流中，每流第一个块都与先前的 250 次计数和预测摘要相同。全量共计 40 万次。误差按每次 12 个逻辑位的联合错误数估计，不能把 480 万个位当作独立样本。 [原文对照](../directions/qec/GRAPHQEC_BB144_COMPARISON.md) · [逐项差值](../directions/qec/results/graphqec-bb144-full-20261218/comparison.csv)

**区分整数区间允许和强制的余数。** Colmenarez 加态图在候选 4000 万次下有 105 个区间只含一个 4 的倍数。条件概率为 1 源于区间太窄。修正逐点导出中不存在的行号字段后，改用布局、编码、码距和索引定位，362 个区间与旧表一致。 [原文对照](../directions/qec/COLMENAREZ_RESIDUES_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-residues-20261217/comparison.csv)

**先用旧批次估算所需样本量，再冻结独立复算的预算。** 首轮九格的三倍标准误均超出 0.0005 个百分点。退极化第 4 级用 96 倍的新样本后降至 0.000430。第 6 级首轮点估计仅差 +0.000390 个百分点，但三倍标准误为 0.001135，不能判通过。独立抽取 2,359,296 棵树后，差为 +0.000337，三倍标准误为 0.000419，二者才同时达标。第 7 级反过来，精度达标但点估计高出容差上限 0.000071 个百分点。超出的量不到一个本地标准误，按约定记为未通过，不能推断作者算错。独立翻转第 4 级也超差，但这次点估计超过容差上限约 3.80 个本地标准误。归因前要分清相对印数的总差和超出容许区间的距离。独立翻转第 7 级首轮点差达标、精度不足，复算后点差超限、精度达标。两个条件须在同一轮同时满足，不能拿首轮点估计配复算的标准误。九格复算均达到精度要求，最终通过五格。九个概率点和夹根时重放的树共享种子，须按整组删去后重求根，不能把各点预算相加。 [原文对照](../directions/qec/FERN_FIVE_CELLS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-five-cells-20261217/comparison.csv)

**增益的分母决定倍数。** 初稿误把本地抽样中心值标为正文值，且默认括号是统计误差。核对第 7 页后已把两组中心和误差分列，括号只作敏感性假设。比较接近散列界的两种信道时，先在各自信道上减去基线，再区分绝对增量、相对增幅和物理熵。 [原文对照](../directions/qec/FERN_GAIN_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-gain-20261217/comparison.csv)

**Fern 表 IV 的 Steane 第 4 至 7 级。** 对兄弟节点分别生成独立子分布，再对全部八个综合征求和。第三层与轨道枚举差 0.0000172 个百分点。初次第七级点差虽小，三倍标准误超限。增加每个三级节点的抽样数后，三倍标准误降至 0.0000723 个百分点，点差增至 +0.0009834 个百分点，超过 0.0005 的限值。两轮结果均保留。按整批删组估计误差，不能把同一分布抽出的行当作独立样本。 [原文对照](../directions/qec/FERN_STEANE_HIGH_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-steane-high-20261217/comparison.csv)

**Fern 与 Whaley 的多层下界。** 按七个内块的六类计数联合抽样，可减少随机数开销。单棵树内部仍保留所有子块的后验方向。中心点熵与 1 相容不代表阈值达到印刷精度，另看删组标准误和插值敏感度。 [原文对照](../directions/qec/FERN_LOWER_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-lower-20261217/comparison.csv)

**Fern 的有限层采样。** 只合并均匀后验无法验证抽样。先在已知物理错误串上对照独立综合征卷积，再在五个低层精确根处检查残差。每棵树只做一次物理串似然比修正。九个阈值都能直接夹根，但精度仍由独立批次决定。 [原文对照](../directions/qec/FERN_FIVE_MC_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-five-mc-20261217/comparison.csv)

**Colmenarez 补图 S4。** 先按布局、方案、码距、噪声档位和种子拆分计数。首批追样的两个条件与双批超差的两个条件不同，原先的 5500 万次也已含首批。仅补新批后，两个码距 7 的偏差缩小，码距 11 仍超差。两批减同一原图值会引入共同误差。 [原文对照](../directions/qec/COLMENAREZ_S4_REPEAT_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-s4-repeat-20261217/comparison.csv)

**Colmenarez 图 5 与补图 S4。** 用归档中相同布局、方案、距离和索引的两批计数核对追加量。旧高计数表混有一项 Z 基且漏掉两处后续 X 基追样，已改用 S4 的四处 fresh 行，逐项确认双批加新增量等于累计值。计数检验随原图分母改变，不能代替固定读图容差。 [原文对照](../directions/qec/COLMENAREZ_EXACT_COMPARISON.md) · [逐项差值](../directions/qec/results/colmenarez-exact-20261217/comparison.csv)

**Bluvstein 扩展数据图 8a。** 60 个图示半棒与另外约定的六个验收窗口是两组不同的数据。直接读旧比较表会碰到 54 个空窗口，已改用原图矢量读数并在新表单列旧判定。相邻比值必须同时使用同一个中间码距的概率，三种解码共享样本，不能按三倍样本量计算误差。 [原文对照](../directions/qec/ED8A_JOINT_COMPARISON.md) · [逐项差值](../directions/qec/results/ed8a-joint-20261217/comparison.csv)

**Zen 图 9b 的比较次数。** 逐阶核对发现图示门序就是曲线 0，去重后连同基线共 16 条、120 对。初稿把单侧 2.807 用作双侧门槛。按两尾概率反算后，20 点门槛是 3.023，14 条备选的 280 处一起比较则为 3.748。曲线 2 的最大分离 3.705 只超过前者。 [原文对照](../directions/qec/ZEN_DISTINGUISH_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-distinguish-20261217/comparison.csv)

## 如何缩小枚举规模和证明边界

**先用可达工作点排除一类误差，再找能取等的分布。** Takeno 的理想极限在均方根已知时可以先用正弦平方的上界判断。再对相位平方构造凹上界，发现原标称计算已是最不利情形。即使改变相位分布也不能补足 3.9° 的偏差。若只有去均值的标准差或四舍五入的角度，需要另计偏置和标注误差。 [原文对照](../directions/control/TAKENO_IDEAL_COMPARISON.md) · [逐项差值](../directions/control/results/takeno-ideal-20261219/comparison.csv)

**拟合后的基线要用同一参数重算。** Smith 与 Smolin 图 1 首稿把固定比值 9 的散列阈值 0.27358953 填进了偏置中点预测。代回中点后不为零，已改为 0.27359808。图注方向的最佳速率接近机器精度，用有理输入和对数界确认其符号，整个偏置范围均未达到图注阈值。 [原文对照](../directions/qec/SMITH_FIG1_BIAS_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-fig1-bias-20261218/comparison.csv)

**区分绝对误差和近似式的相对偏差。** MEK 初稿误称递推会离开小误差区。固定初始 p=0.001 逐轮复算后，输出错误率从约 9.03×10⁻⁶ 降到 1.48×10⁻¹³²，完整公式与首项之比却从 1.00378 增至 1.12877。已修正解释并用实际递推检查这两种变化。 [原文对照](../directions/qec/MEK_EXPONENTS_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-exponents-20261218/comparison.csv)

**先检验横坐标能否达到，再看两个系数是否同时可达。** 图 21 的五条线路都能单独达到接受指数。九比特全连接在接受指数允许的范围内，两种尺度的错误系数都偏低。七比特全连接仅对数尺度相容。五比特两条线路还含 CZ 门，初稿漏列该门种，已对照逐门记录补正，原始数据不变。 [原文对照](../directions/qec/ZEN_LAYOUT_HULLS_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-layout-hulls-20261218/comparison.csv)

**极限判据中的指数底相同，有限长度的系数仍会移动阈值。** Fern 与 Whaley 表 III 的两项条件信息都可能小到直接求和后看不出差别。提出指数因子并保留中央二项概率，按对数比求根，再用独立有理数界在印数两端判号。首版有理数核对误用了双 Pauli 通道的浮点零，已显式转为分数并测试全部六个端点。 [原文对照](../directions/qec/FERN_LIMIT_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-limit-20261218/comparison.csv)

**分开检验最后的显示精度和每轮中间取整。** MEK 表 I 的相邻成本至少按资源消耗倍数增长。若假设统一截断成本，AA 到 AAA 和 BAA 到 BAAA 都能用两格给出 0.1 的严格间隔。四舍五入允许整条 A 链有共同前缀，但不能据此认定该前缀来自论文规定的同一输入。 [原文对照](../directions/qec/MEK_JOINT_BOUND_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-joint-bound-20261218/comparison.csv)

**先核对联合分布，再按综合征求条件熵。** Smith 与 Smolin 的独立翻转样例初稿两条对角线的概率乘积为 0.0432 与 0.0072，实际相关。改用边缘概率 0.2 和 0.1 的乘积分布，加入独立性测试。把单次信道的 1−H 改为逐综合征的条件码率后，逐串与按重量合并结果相差至多 4.45×10⁻¹⁶。 [原文对照](../directions/qec/SMITH_JOINT_LAW_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-joint-law-20261218/comparison.csv)

**用不相交区间核对最少覆盖数。** 初稿计算下界时先按左端点选，嵌套区间里可能先取宽区间而低估。改按右端点并补嵌套测试。图 1 的 7 个单值和 3 个互不相交的多值区间给出下界 10，恰能覆盖全部 766 点。 [原文对照](../directions/qec/SMITH_PLOT_LENGTHS_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-plot-lengths-20261218/comparison.csv)

**检查单个门的改接，先列全同类门。** 初稿只改第 4 列，复查图 8b 第三块门序发现第 3 列还有一个 CZ。补上该列 9 个改接后，两列共用同一条原始线路，合计 19 条。六组矩阵分别比较均只剩第 4 列的同一解。 [原文对照](../directions/qec/MEK_CZ_LOCATION_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-cz-location-20261218/comparison.csv)

**Smith 与 Smolin 的散列熵检不出物理轴写反。** 初稿的短码翻转率颠倒了 qx/qz，散列曲线仍通过。改用独立的二次方程解并直接检查比值后，把每条综合征的 X、Z 逻辑标记一起交换，两基分布逐项一致，枚举与闭式速率最大差 1.19×10⁻¹⁶。 [原文对照](../directions/qec/SMITH_DUAL_AXES_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-dual-axes-20261218/comparison.csv)

**用未舍入的成本同时核对误差与改善倍数。** MEK 初稿把同块配对数当成了双输出利用率，并直接缩放表中成本。改按两轮实际接受率和跨块利用率分别计算，恢复了原分块成本 27.864410。72 种误差落窗的例子中，充分利用时最高成本 27.84998723，离下界仍差约 0.00001277。 [原文对照](../directions/qec/MEK_PARTIAL_PAIRS_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-partial-pairs-20261218/comparison.csv)

**区分子块内部独立与子块之间独立。** 初稿把两个接受率直接相乘得到 0.981513，遗漏了共同父例程。按每个位置的四种联合事件传播后得到 0.986592，因子化输入才回到原乘积。协方差改为对两个指定输出同时错误的全部四种状态求和。 [原文对照](../directions/qec/MEK_SIBLINGS_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-siblings-20261218/comparison.csv)

**在候选根下方比较其他码长。** 根上方仍可能漏掉更优解。直接相减在长码出现约 10⁻¹⁹ 的伪正值，且初稿把正项级数的首项误作上界。改用整数熵界与 36 层中心项，分别检查奇偶起点和含长度因子的双步增长界。 [原文对照](../directions/qec/SMITH_BIASED_TAIL_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-biased-tail-20261218/comparison.csv)

**单独检查舍入窗的端点。** 初版对等号也给出通过，可能把恰好达到 15.05 的曲线错误排除。已改为严格负的有理 Bernstein 系数，补测等号和中间突起，并用原恢复表单列印刷线路。 [原文对照](../directions/qec/ZEN_ALL_P_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-all-p-20261218/comparison.csv)

**只有目标相同才能比较最佳码长。** 对每个码长求零速率根再比较，与固定在散列点比较条件熵、比较每物理位速率会选出不同的码长。已改为按同一维度比较码长与 1/qz，三个目标各自列出。 [原文对照](../directions/qec/SMITH_BIASED_ZERO_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-biased-zero-20261218/comparison.csv)

**接受率和条件错误率必须在同一电路上配对。** 接受计数与失败计数都一致时才能合并。用两条计数多项式归并 384 组得到 38 类。三条固定电路均不能解释图 21 两个系数，更换恢复表后有 13 类可行，不能把前三条的排除结论推及所有候选。 [原文对照](../directions/qec/ZEN_SHARED_FIT_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-shared-fit-20261218/comparison.csv)

**横坐标要先还原为图上实际的量。** 初稿把图 7 切换处的目标输出误差当成初始 p。按前一段蒸馏序列反解后，13 处均容许 p=0.01。两轮 B 的小概率用高精度计算，并用有理数递推回代，避免相消误差。 [原文对照](../directions/qec/MEK_PREFIX_COST_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-prefix-cost-20261218/comparison.csv)

**多个电路的拟合权重要在同一电路内检验。** 初稿先在噪声点上平均再合并电路，误把等权结果解释成任意共同权重。修正为每个电路类各用 20 个噪声点构造二维凸包。稳定子一轴上限由等权 11.193223 改为 13.664583，仍低于 15.05。另回查附录，图 21a 是接受率，21b 才是条件错误率。 [原文对照](../directions/qec/ZEN_COEFFICIENTS_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-coefficients-20261218/comparison.csv)

**镜像曲线要保留固定轴和两个原坐标。** 反向曲线固定 qZ 时，原图因变量是 qX。初稿把它写入 qZ，逐列对照坐标后已修正，并测试两方向的差值。按原始坐标衡量线宽，另列平滑候选与整数取整，避免把几何吻合当成模型通过。 [原文对照](../directions/qec/FERN_INSET_GRID_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-inset-grid-20261218/comparison.csv)

**用非负和的有限项排除整个长码区间。** Smith 与 Smolin 图 1 只看中央层时，正文两起点都不足以判定。加入相邻三层后，129 和 130 的熵下界分别超过相位上界约 4.60% 和 2.19%。还要核对同奇偶增长及噪声单调性，才能由起点推及更长码字。 [原文对照](../directions/qec/SMITH_LENGTH_BOUND_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-length-bound-20261218/comparison.csv)

**先分开读取原始列和替代电路列，再求固定点。** 初稿两次用了印刷替代列，漏掉图 4 的阈值。现逐重量核对全部 44 行。以 t=p/(1/2−p) 变换后，图 4 的分子只有一次符号变化，替代列的非零系数全正。计数时要先把系数化为符号，不能比较相邻数值是否相等。 [原文对照](../directions/qec/MEK_FIXED_POINTS_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-fixed-points-20261218/comparison.csv)

**图点都通过后还要比较整条条件曲线。** 同一电路族内保留无故障门的标签重数，再按故障阶展开整数多项式并交叉相乘。等价门序的代表可能与印刷排列不同，已改用归档的线路先后关系类别核对。 [原文对照](../directions/qec/ZEN_CURVE_CLASSES_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-curve-classes-20261218/comparison.csv)

**排除任意长外码前先平衡数值尺度。** 组合数转为浮点会溢出，改用对数组合数。再从残差扣除偶矩余项，除以偏置二阶矩的正幂。有限段相对余量最小仍有 0.05494，分奇偶检查后续单调性。 [原文对照](../directions/qec/FERN_INDEPENDENT_TAIL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-independent-tail-20261218/comparison.csv)

**比较长码时在同一噪声强度下复算残差。** Fern 与 Whaley 表 VII 原先只检查长度 51 至 100。扩至 512 后，在外码长 74 的未舍入阈值处用更细的积分步长重算。其余 511 个长度扣除级数尾界后，最小残差仍有 8.64×10⁻¹¹ 比特，超过预定筛查线。不同位置的熵接近 1 时不能用舍入后的熵排序。 [原文对照](../directions/qec/FERN_TWO_TAIL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-two-tail-20261218/comparison.csv)

**看得到的最优值和正产率阈值分开比较。** Shor 与 Smolin 的阈值排序无法推出正产率的高低。用二元熵的弦给长码产率求上界后，块长至少 41 的产率至多约 2.21×10⁻⁷，低于图 3 下缘。较短码按单调性对比相邻网格区间的相反端点。 [原文对照](../directions/qec/SHOR_ENVELOPE_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-envelope-20261218/comparison.csv)

**在未舍入的根处比较所有码长。** 表 VI 将上限从 256 扩到 512 后，八行均未出现更好的外码长。初稿可能把残差略大于零的参照长度既剔除又补回。现单独保留参照并逐行检查区间无重叠且覆盖全部长度。级数余项界不涵盖浮点舍入和 512 以外的码长。 [原文对照](../directions/qec/FERN_OUTER_TAIL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-outer-tail-20261217/comparison.csv)

**比较编码电路时保留全部辅助位输入。** 初稿把 32 列算符乘以 16 行码基，较短向量截断了配对，误报九个解。补成 I₂ ⊗ V 并拒绝维度不合的乘法后，52 种单端点改动仅一项恢复图 8b 等式。另用收缩后的两支 K± 乘 V，得到同一项。 [原文对照](../directions/qec/MEK_WIRING_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-wiring-20261217/comparison.csv)

**恢复位置要逐列核对。** 初稿按综合征的位数取位置，把第 7 列错恢复到第 3 列。单次翻转的奇偶性相同，逻辑总数掩盖了错误。现按列号恢复，逐个检查 128 个掩码的残余综合征，另用组合数复核全部失败计数。 [原文对照](../directions/qec/FERN_STEANE_DISTANCE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-steane-distance-20261217/comparison.csv)

**基线相交处要单独取点。** 先分别对零率和原文散列率求根，再对两者较大值计算优势。初稿在下端误把已相交基线的残差当作另一条基线的余量。按交点名称区分后，两端对另一基线的余量都为正，另测了区间内 257 点。 [原文对照](../directions/qec/SMITH_WINDOW_COMPARISON.md) · [逐项差值](../directions/qec/results/smith-window-20261217/comparison.csv)

**先分清物理误差与编码后的恢复。** 起初少计了块内一个相位位，还把公式直接写进计算列。改用逐串卷积和块内相位异或后，又查出外层恢复 IIIIIZ 的综合征与合成恢复不同。现由两层综合征分别算出恢复并相乘，另用五个稳定子逐串核对实际误差。 [原文对照](../directions/qec/FERN_SYNDROME_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-syndrome-20261217/comparison.csv)

**Fern 等 VI.A.1 的连续收敛区域。** 整个矩形的第二步下界比轴根低，仅切分 b 仍会丢掉 |a| 的下界。先把 b 区间压到单点，确认误差来自另一个变量，再保留 |a| 的下限并向外舍入。12 个箱覆盖印数以上的区域，另 8 个箱向下逼近分界。再用盘内一个不收敛到目标的初态，将临界高度夹在 0.92733387157 与 0.92733387159 之间。 [原文对照](../directions/qec/FERN_DISK_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-disk-20261217/comparison.csv)

**Jesse Fern 表 IV 的七比特码。** 直接展开 28⁷ 个有序组合代价过高，按浮点尾数分组也可能合并不同后验。改为整数质量的最简分数，并按 168 个 Fano 自同构在重数模式下归并排列。用三类信道检查全部 3⁷ 种输入，核对总质量和展开计数后确定第三级根区间。 [原文对照](../directions/qec/FERN_STEANE_BITS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-steane-bits-20261217/comparison.csv)

**Fern 等的四分量收敛。** 小分量的符号不同，化简时应保留绝对值相等这一条件。先界定第一步之后离临界点还有多远，再用扰动四次方与这一距离之比的衰减排除退回。用印刷近似根替代精确根会改变极限。 [原文对照](../directions/qec/FERN_INTERVAL_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-interval-20261217/comparison.csv)

**Lougovski 图 12 的局部搜索。** 在每个分量真空概率均为正时，直接逐态展开可以检出权重和投影的归一化问题。最好的新见证仍比旧定位态解高约 0.00012615，所以保留旧解。局域赔率有限的参数化不能精确覆盖零真空的边界。 [原文对照](../directions/control/W_MIXTURES_COMPARISON.md) · [逐项差值](../directions/control/results/w-mixtures-20261217/comparison.csv)

**Lougovski 图 12 的最后一个未决点。** 对乘积态按单激发概率重加权，以分量预算限制输出方向。定位态附近单独推导解析界，其余区域用整数 Bernstein 系数覆盖。这样可以给所有混合态的最小值划下界，解决有限次优化无法决定的 R=0.5。 [原文对照](../directions/control/W_CERTIFICATE_COMPARISON.md) · [逐项差值](../directions/control/results/w-certificate-20261217/comparison.csv)

## 同时核对多个约束

**区分相似的标定和同一份标定。** Zhang 图 10 只写腔损耗与图 7 相似。以前要求三张图共用损耗的排查不能排除各图使用不同标定。本次放开逐档损耗，只要求同档两支共用它，仍有六档冲突。把损耗算两次、把半宽加倍可使下游七个三角全对，上游仍失败，不能用末图倒推一条计算链。 [原文对照](../directions/control/ZHANG_PUMP_MODEL_COMPARISON.md) · [逐项差值](../directions/control/results/zhang-pump-model-20261219/comparison.csv)

**先看后作是否沿用了前作的图。** Shor 与 Smolin 的前两版和 DiVincenzo 等的后作，图文件摘要各异，但画出七条曲线的指令逐字节相同。两篇论文的表格有五行在各自印刷末位内没有交集，不能把后作复用的图当作第二份独立结果。 [原文对照](../directions/qec/SHOR_COMMON_ROOTS_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-common-roots-20261218/comparison.csv)

**逐级施加约束时检查首次减少的位置。** AtomFlow 在固定扣除 3 ms 后，重排和总时延的均值窗口完全等价。初稿提前加入了每步约束，把 8,310 降到 6,432 记在了重排阶段。已分开判定并测试各阶段计数。最终可行数没有变化，舍入顺序仍会改变它。 [原文对照](../directions/rearrangement/ATOMFLOW_TABLE_STEPS_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-table-steps-20261218/comparison.csv)

**用重复画出的基线检查纵轴。** Yan 图 3a 的码距 9 主图使用对数刻度，0.5% 刻度下还有留白，插图使用线性刻度。各自定标后，两处及图 3b 均读为 0.64%。三次初始化共享同一选模集，图中基线也只算一批。 [原文对照](../directions/qec/YAN_FIGURE3_MWPM_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-figure3-mwpm-20261218/comparison.csv)

**用稳态的非对角元约束实际可测范围。** Boozer 两模仅按光子数放宽相干项时，99 点均有数学解。反幺正对称性约束了虚部，但实部可以非零。直接重算 97 个非零点的相干矩阵，最小特征值仍比原图高至少 0.00066593。改用任意无损偏振分析器也解释不了这些偏差。 [原文对照](../directions/control/BOOZER_MODE_SYMMETRY_COMPARISON.md) · [逐项差值](../directions/control/results/boozer-mode-symmetry-20261218/comparison.csv)

**比较子样本与全样本时要固定均值再求最小方差。** AtomFlow 的五次数据标准差大于十次印数，仍不足以排除同批。剩余值相等时取得最小离差平方和，比较精确中心与印数窗口后结论不同。初稿的均值和标准差写成常量，已改为读取归档计算，并检查所有可行元组。 [原文对照](../directions/rearrangement/ATOMFLOW_TABLE_BOUNDS_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-table-bounds-20261218/comparison.csv)

**统一网格的可行例和无解证明要分开。** 两个印数窗约束端点，第三行限制最小步长，把实数网格压到 32 种间隔数。核对七行的必要条件排除全部间隔，再用九组具体网格验证全部 3003 个六行子集。有限试步未命中本身无法证明无解。 [原文对照](../directions/qec/SHOR_GRID_CONFLICT_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-grid-conflict-20261218/comparison.csv)

**先比较占据数相同的两行。** 共用列顺序要求同长度前缀一致。图 7b 两对等长行各自至少差两格，恰好达到全枚举下界。两版逐行数不同，不能把这四格当作全板差格。 [原文对照](../directions/rearrangement/ATOMFLOW_STORAGE_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-storage-20261218/comparison.csv)

**AtomFlow 的总数吻合仍可能放错行。** 源行 8、12、16 的容量都足以保留全部可用原子。逐次核对后用所有 8 格子集复算，每行任意重排至少还差 2、2、1 格。只截断原分配时，统一上限 12 的全板总数正确，但三行差 +1、−2、+1。 [原文对照](../directions/rearrangement/ATOMFLOW_DECISIONS_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-decisions-20261218/comparison.csv)

**网格相位要与原始坐标共用原点。** 初稿把舍入边界减去各行的根再取余，混用了相对和绝对相位。改用根与舍入边界分别对步长取余，以有理数复查等号和首个可行区间。图 3 分曲线统计间距，避免交错采样。 [原文对照](../directions/qec/SHOR_GRID_PHASE_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-grid-phase-20261218/comparison.csv)

**最小值要有可行态和同时达到的下界。** 图 11 旧候选取自图 12 优化，R=0.2 时给出 0.60518044，只能当上界。将四臂等赔率态与定位态混合后，九点均达到解析下界。初稿把分量平方和直接平均，定位态反例暴露了错误。现对未归一化的相干向量先取范数，再按混合权重相加。 [原文对照](../directions/control/W_HIGH_R_COMPARISON.md) · [逐项差值](../directions/control/results/w-high-r-20261218/comparison.csv)

**相干输出要保留交叉项和纯偏振端点。** 仅凭两个偏振的平均光子数不能判定干涉输出。以柯西不等式约束交叉项后，99 点都可落入容差，但未证实稳态具有所需相干性。变换到幅度比坐标时遗漏的纯偏振端点已补回并单测。 [原文对照](../directions/control/BOOZER_COHERENCE_COMPARISON.md) · [逐项差值](../directions/control/results/boozer-coherence-20261218/comparison.csv)

**同一状态类的最小值要合并所有有效上下界。** 上次汇总只采用较宽的界，把图 12 完全可分态 R=0.5 列为未决。核实损耗臂、逐行归一和真空根相同后，已用全局下界 0.3523 排除该点，超出容差上沿 0.00033228。 [原文对照](../directions/control/W_JOINT_BOUNDS_COMPARISON.md) · [逐项差值](../directions/control/results/w-joint-bounds-20261218/comparison.csv)

**按身份追踪原子，区分数目差和位置差。** AtomFlow 两套固定序列都多出 5 个原子，但作者序列另缺 11 格。沿现有轨迹删除无法补回缺位。逐动作查出第 6、10、13 行从第 12、19、26 步起持续超额，第 19 行总数一致仍有换侧错位。 [原文对照](../directions/rearrangement/ATOMFLOW_ROUTING_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-routing-20261218/comparison.csv)

**区分可行态与全局最小值。** Lougovski 图 11 的 R=0.2 可行态比原图高 0.022390，但下界仍在允许范围内，不能据此排除。反之图 12 的 R=0.1 可行上界已低于允许下限，无需知道最优态即可排除。应先按全部 16 个振幅核对态的约束。 [原文对照](../directions/control/W_PRODUCT_POINTS_COMPARISON.md) · [逐项差值](../directions/control/results/w-product-points-20261218/comparison.csv)

**直接在印数容许区间两端算熵的上下界。** 表 II 有 5 行的两个端点都严格低于 1 bit。判据改为读取区间的严格符号，避免以浮点近似根替代证明。图 3 还要区分可见首点与零产率交点，对数轴不显示零。 [原文对照](../directions/qec/SHOR_RATE_BRACKETS_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-rate-brackets-20261218/comparison.csv)

**用首尾估计时钟，另外比较去掉两个锚点后的边界。** 图 8 初稿混用了快慢队列的开始与结束约束。分开建立一次函数上界后，回放两端都通过，越过任一端即超差。首尾来自同一条记录，不能把它们也当作独立预测。 [原文对照](../directions/rearrangement/ATOMFLOW_CLOCK_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-clock-20261218/comparison.csv)

**同图两类曲线要分开取值。** 初稿把 2+2 的图示值用作完全可分目标。按原始表的 cut 字段选取后，复查真空概率、单激发质量与 R，用角度导数界覆盖网格间隙。固定可行态给最小值的上界，只有整段上界都低于读图下沿才据此排除。 [原文对照](../directions/control/W_SHARED_WITNESS_COMPARISON.md) · [逐项差值](../directions/control/results/w-shared-witness-20261218/comparison.csv)

**用最坏点检验共同的偏振读出。** 把各点误差带写成权重平面中的半平面，二分最小可行误差。初稿假设合成测试也带图号和横坐标，引发缺字段错误。改为仅在实际点保留这些字段后，用已知最优值的合成例复查。 [原文对照](../directions/control/BOOZER_POLARIZATION_COMPARISON.md) · [逐项差值](../directions/control/results/boozer-polarization-20261218/comparison.csv)

**块长会改变共同参数的单位。** 将每个表值的允许区间映射到产率后，检查所有正上端点即可找到最大覆盖数。初稿把每对的公共区间逐行乘以 k，导致每块下限随行变化。改为先换算各行再求交集，两种单位下 k=5 和 6 仍互相冲突。 [原文对照](../directions/qec/SHOR_YIELD_FLOOR_COMPARISON.md) · [逐项差值](../directions/qec/results/shor-yield-floor-20261218/comparison.csv)

**区分有序路径和实际点击记录。** Duan 与 Kimble 的两例若按同一比例接受可分端点，先分别求概率和倒数次数的允许区间。初稿混用了两种模型的端点权重，现分开回代。直接计数下连续比例下限为 82.67%，若只按无序点击集合确定性取舍，共同下限升到 12/14。 [原文对照](../directions/control/DUAN_ENDPOINTS_COMPARISON.md) · [逐项差值](../directions/control/results/duan-endpoints-20261218/comparison.csv)

**总位置数和整层数要分开求。** Yan 表 2 初稿漏算受保护输出层周期，并把总位置数限制为整层。修正后逐层回代，码距 9 的 720 个位置对应两平台 778.8 与 313.5 周期，后者在容差边界。但论文表 6 给出 900 个位置，仍不能按原网格解释。 [原文对照](../directions/qec/YAN_JOINT_CYCLES_COMPARISON.md) · [逐项差值](../directions/qec/results/yan-joint-cycles-20261218/comparison.csv)

**等价门序要按每条线上的先后识别。** Zen 初稿用全局排列认印刷门序，交换互不相交的门后漏掉了同类电路。按逐线顺序重新归类后定位到第 2 类，从存档核对了两条原曲线。先用固定基线筛表，再重算各类的联合概率，可区分 384 个相容组合与原条件下的偏差。 [原文对照](../directions/qec/ZEN_JOINT_RECOVERY_COMPARISON.md) · [逐项差值](../directions/qec/results/zen-joint-recovery-20261218/comparison.csv)

**共用角度偏移时，先把各图的反射率区间换回相对各自标称值的角度。** Lougovski 图 11 和 12 在角度域内有一段共同区间。端点和中点均用四模网络及可达输入态复算，印刷条件仍只通过 2/12。 [原文对照](../directions/control/W_COMMON_ANGLE_COMPARISON.md) · [逐项差值](../directions/control/results/w-common-angle-20261217/comparison.csv)

**先从直接读数给出下界，再代回整条队列。** 图 8 的两个超差边界共用第 11 包的到达时刻。初稿将包序号 11 写成时间戳，按逐包记录改为 14。将同一时间戳的约束取交集后，仅提前 1.900217 μs 即可同时满足两条队列的全部边界，稍往回移就再次超差。 [原文对照](../directions/rearrangement/ATOMFLOW_ARRIVALS_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-arrivals-20261217/comparison.csv)

**把互为倒数的两个印数同时比较。** 五原子改用 11 个脉冲，按原式平均轮数在容差内但概率超差。按路径计数恰好相反。将占用概率按水平点击数展开，用每一项的单调性确定停止位置后，穷举 124 个模型与脉冲数组合，五原子没有共同解。 [原文对照](../directions/control/DUAN_PULSES_COMPARISON.md) · [逐项差值](../directions/control/results/duan-pulses-20261217/comparison.csv)

**分清能构造的值与最小值。** 初稿固定左右两块的轻重次序，遗漏反射率镜像分支。交换两块，并在单激发向量已对齐后用块内双激发补足剩余概率，能让构造值逐段达到混态下界。解析反解后仍须用论文固定反射率比较。 [原文对照](../directions/control/W_REFLECTIVITY_COMPARISON.md) · [逐项差值](../directions/control/results/w-reflectivity-20261217/comparison.csv)

**先按完整的整数质量分组，再用码的循环对称性。** 初次计算超时。五位双 Pauli 模型用有序的四元质量合并 16 个综合征，得到重数为 1、5、5、5 的四类。按循环旋转将二级 1,024 个有序组合缩成 208 组，与不归并的加权和一致。不要只按熵分组，后续外码还会用到轴方向。 [原文对照](../directions/qec/FERN_FIVE_TWO_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-five-two-20261217/comparison.csv)

**队列会把同一偏差传到两个边界。** 快速执行第 11 条恰在生成完成时开始，两个超差边界对应同一次到达。慢速执行因前一动作尚未完成而不受这次偏差影响。固定首包和间隔按印数各浮动半末位，最早可达时刻仍比容许上限晚 0.0008 ms。已把固定间隔预测与逐包回放分别计分。 [原文对照](../directions/rearrangement/ATOMFLOW_PACING_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-pacing-20261217/comparison.csv)

**相同阈值下的两种熵。** 初稿把给定的 10.963% 填入计算结果，产生没有比较意义的零差。已删去这一行，改为反解两个物理熵的允许区间。单轴后验只有在两轴独立、同分布且综合征可分解时才能乘二。用它重算表 IV 的前两级可验证分解，无法据此确定极限。 [原文对照](../directions/qec/FERN_PHASE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-phase-20261217/comparison.csv)

**BDSW 五对电路。** 按复合门数找到电路后再拆门，无法判断拆分后的最低成本。把成本加到每条边，分别按两个优先级搜索，就能分清 10 步与 6 个 BXOR 不能同时实现。用复振幅检查发现恢复位序互换会使两条电路分别漏掉 6 和 10 种输入。 [原文对照](../directions/qec/BDSW_COST_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-cost-20261217/comparison.csv)

**预共享辅助串与临时随机串的区别。** [BDSW 原文](https://arxiv.org/abs/quant-ph/9604024v2)把 1-EPP 转成量子纠错码时，允许双方事先约定辅助串。按第 2 至 5 对的顺序，Alice 的串 a 与 Bob 的串 b 逐位异或，才是[表 3](../directions/qec/results/bdsw-five-20261214/reference.csv)的测量索引。按表 3 取十位末态的第 4、6、8、10 位，等于将投影矩阵里缺失的列指标补为 ℓ，即 δ(ℓ, 2(m+k))。这是根据表格和正文作的解释，未见作者勘误。无错索引为 0001，若将其归零，恢复表也要同步重排。

表 3 前两行给出一个反例。Bob 都读到 0001 时，a 为 0000 对应无错，首对标签 00，按表 1 不操作。a 为 0010 则对应第一对 X 错误，首对标签 01，需要 X。若 a 临时随机且 Bob 不知情，单看 b 无法同时处理这两种输入。[已有振幅结果](../directions/qec/BDSW_LOGICAL_COMPARISON.md)固定 a 为 0000，并约定单侧 Z 在 Alice 端。后续[双侧振幅仿真](../directions/qec/BDSW_ALICE_COMPARISON.md)覆盖了 Alice 的全部 16 种制备。

**Duan 与 Kimble 的探测效率。** 概率与平均次数互为倒数，印数却各自舍入。先把次数区间取倒数并逆转端点，再与概率区间求交。五原子原文式及占用计数在标称效率下都超差。初稿把概率反推的脉宽标为次数反推，逐式核算后已分列两组数值。 [原文对照](../directions/control/DUAN_EFFICIENCY_COMPARISON.md) · [逐项差值](../directions/control/results/duan-efficiency-20261217/comparison.csv)

**AtomFlow 图 8 和图 7。** 曾将 22 条显示动作当成原始包数。旧版过滤空包后还错开时间与动作，原始步数图显示实际有 29 包。按 27 个读包间隔能解释三个长间隔，仍有一个边界超差。图 7 反转暂存选择后实际重跑，中心不变，外围仍多五个原子。 [原文对照](../directions/rearrangement/ATOMFLOW_PACKETS_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-packets-20261217/comparison.csv)

**AtomFlow 图 7 的原子数。** 行内改位无法改变该行总数。逐动作回放后把行内余量和跨侧错位拆开，可以看出真正需要额外移除的是 5 个原子，另有一次跨侧换位。把六个多余格全部算作额外移除会漏掉一处缺位，已按净差修正。 [原文对照](../directions/rearrangement/ATOMFLOW_EDGES_COMPARISON.md) · [逐项差值](../directions/rearrangement/results/atomflow-edges-20261217/comparison.csv)

## 有损测量中，固定相位会改变求极小值的范围

W 态图 11 用 50/50 分束器时，允许反相与限制同相的曲线难以区分。图 12 换成 55/45 后，固定第二输入端 60% 透射，限制同相能同时解释原有 37 个有损读数和随后新取的 42 个坐标。但在 R=0.4 只改变局域振幅的符号，就能构造 Δ=0.346986 的完全可分态，低于图上允许的下沿 0.395923。

确认要避免的错误是把理想对称系统里的实正代表态当成一般约束。先固定网络相位基准，保留原文容许的输入相位。保持激发数概率不变，构造在某个输出处相长的张量积，直接从全部振幅重算概率。这个上界已足以排除对应的最小值，无需证明数值搜索达到全局最优。初探中吻合的同相曲线保留为诊断。论文仍未说明实际损耗位置，不能据此归因于作者程序。 [原文对照](../directions/control/W_PHASES_COMPARISON.md) · [逐项差值](../directions/control/results/w-phases-20261219/comparison.csv)

## 用两段割线的斜率比核对整条曲线的缩放

Kimble 等图 4 的固定角虚线此前只排除了横轴对数倍率在 0.1 到 10 的解释。对更小的倍率，谷底右侧两段割线的斜率比原图至多 0.454，式 (52) 至少 0.814。更大倍率下，右端另两段的比值分别至少 1.264 和至多 1.004。要先用谷底两侧的读数限定真实频率，再用中值定理约束斜率，才能消除未知平移和缩放。

旧版把 101 个 PDF 抽样点称为全部顶点，回查 EPS 后已更正为 117 个。此次用原文件逐行核对六条线的 314 个顶点。只看虚线的拟合会忽略另四条曲线对压缩因子的限制，不能把更换压缩因子后调坐标得到的吻合用作原图通过的依据。 [原文对照](../directions/control/QND_SCALES_COMPARISON.md) · [逐项差值](../directions/control/results/qnd-scales-20261219/comparison.csv)

### 图 5c 的速度为什么对训练起点敏感？

Sivak 等的原图把首末点也画了出来。旧比较只给本地轨迹算中心差分，漏掉了单边点。对照 PDF 对象顺序后，先在连续序列上算二阶差分，对被裁切的 P=30 轨迹接回图 5b 前一点，再按计数和距最优值的距离筛选。这样能解释 778/780 个对象。其余两个在 P=10、码距 11 末尾，保留为未解释。P=1 七个首点占横坐标平方和的 82.07%，去掉首点，原图拟合就从 8.020 变为 9.209。

固定每参数灵敏度使起点平均绝对差从 5.254 降到 0.535，却让六组都从阈值下方起步。沿用 P=30 的门噪声和先导基线后，六组都能下穿固定阈值，速度仍比原图红线低约三成。起点、下穿与学习速度需要同时对照，只靠延长训练无法修正初始条件。 [原文对照](../directions/qec/SIVAK_SENSITIVITY_COMPARISON.md) · [逐项差值](../directions/qec/results/sivak-sensitivity-20261219/comparison.csv)

**若偏差只出现在最后两个点，先查末次评估是否另排了时间。** 上次把全部时刻固定为十轮间隔，没能解释每门 10 个参数、码距 11 最后的两个速度。保持此前网格不变，用最后三点的二次插值同时算两个导数。末段从 10 改为 200 轮时，最大差从 0.008796 降到 0.00000924。原容差内还允许 180–228 轮的其他整数，所以能判断等间隔假设有问题，不能据此确定总训练轮数。另 13 条小参数曲线仍只符合 10 轮。[资料与推导](../directions/qec/SIVAK_FIG5C_SETTINGS.md) · [逐距结果](../directions/qec/references/sivak-fig5c/schedule.csv)

### 搜索中出现过的方案会被选中吗？

BDSW 五对搜索里，只有一次尝试首次满足式 (74) 时才保存电路。沿同一段门序计算第 9、10、11 步的联合成功次数，可以扣除已经停机的路径。2³¹ 次尝试预期有 53.73 次恰好为 11/6，旧记录实际有 60 次。初算两种排名时漏分了 10/7，按总步数排它优于 11/6，按 BXOR 数排却相反。逐一列出优胜条件并补测后，两种概率分别为 1.59×10⁻¹² 和 6.49×10⁻¹⁰。即使目标常出现，追加试验也可能让更短的方案胜出。 [原文对照](../directions/qec/BDSW_FIRST_HIT_COMPARISON.md) · [逐项差值](../directions/qec/results/bdsw-first-hit-20261219/comparison.csv)

### 两张图中的同一参数能否只靠舍入解释？

把每档两张图的峰值、带宽分别反解成泵浦区间，要求四项同时成立。图 5、6 的末两档单看带宽就互相矛盾。初稿按显示的 1.0 给峰值留了 ±0.05，逐项核对旧表才发现这里是精确值，容差应为 10⁻⁹。修正后末档冲突对从一对增加到五对。已用原表逐行检查容差，并用等价公式复算各区间端点。 [原文对照](../directions/control/BROADBAND_PUMP_COMPARISON.md) · [逐项差值](../directions/control/results/broadband-pump-20261219/comparison.csv)

### 第一步下降会妨碍级联收敛吗？

Fern 的七位码在等幅小扰动下，用首步输出与不动点比较，得到约 6.147276。改与初值比较才是约 15.032422。原文取 7，七档都先降后收敛。初稿从有限位数的根算第二项，末几位偏了约 1.2×10⁻¹¹，已按 90 位解析根重算。源稿中未发表的第二个系数可以帮助区分取整路径，不能把它当成另一项已发表的结果。 [原文对照](../directions/qec/FERN_SOURCE_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-source-20261219/comparison.csv)

### 两个范围相交时，用的是同一组参数吗？

van Loock 图 5、6 同档共用一个泵浦。先分别算两个阈值区间可以排除不相交的档位，但 ε=0.6 处看似相交的上下端来自不同泵浦。消去共同阈值后，图 5 的带宽上界 14.956404 低于允许的 15.15。两图的泵浦与阈值必须同时成立。首份归档的 JSON 是摘要，字段与脚本实际输出不同，已用原命令重新生成，并在独立目录逐字节比较两份输出。 [原文对照](../directions/control/BROADBAND_JOINT_COMPARISON.md) · [逐项差值](../directions/control/results/broadband-joint-20261219/comparison.csv)

### 以实测量为输入的点也可能是仿真目标

初读 Takeno 图 3 时误把黑方块当作实测点。重读图注后确认方块是理论值，逐档输入来自实测。100 mW 可独立代入，其余八档仍缺标定，不能用曲线的损耗拟合替代。分类已更正，未改变原有逐点判定。[图注与资料查找](../directions/control/TAKENO_IDEAL_COMPARISON.md) · [九档方块](../directions/control/TAKENO_SQUARES_COMPARISON.md)

### MEK 正式刊版的图和表能否同时满足

开放全文索引指向预印本时，从 DOI 进入出版社卷期目录可找到正式 PDF。图 6 嵌套在两层页面对象内，逐层解开后，图 5–7 的绘图指令与预印本源包完全一样。复用旧坐标前还要核对轴标、标签和裁切范围。同一曲线换版重印不能算作两次独立支持。

在表格指定的输入处按双对数折线插值，给横纵坐标各留半个线宽。AA、AAAA 的读数仍高于表 1 的舍入上界，AAA 的两区间有交集，须另用公式判断。把印出的近似值当成保证能达到的上限也会选错方案。首次计算要求每个上限都能在表列方案中找到解，遇到 BAAA 的 10⁻²⁹ 时失败，现已保留空值并用 450 位闭式递推复查。第三电路的受控相位门在刊版仍跨三行，改接两行只作诊断。作者实际采用的舍入方式仍未知。 [原文对照](../directions/qec/MEK_JOURNAL_COMPARISON.md) · [逐项差值](../directions/qec/results/mek-journal-20261219/comparison.csv)

### 中性原子门图 3 的波形纵轴和保真度

若时间波包按离散平方和归一，绘图曲线的平方积分会接近采样间隔。用输入曲线估计间隔并固定网格后，直接预测四个反射分支的绝对高度，3,833 点全符。同一约定仍解释不了八个保真度，不能把显示约定推广为模拟器的内部参数。

首次把 48 个耦合点均分给三条线，在 N=2 的 g/κ=4.6667 缺值。已改为逐条从矢量路径读取，实际是 19、19、10 点。缩短积分步长和加密频率网格应分开检查。采用引文中的布居衰减定义时 52 个静态损失点均吻合，正文振幅衰减定义下均超差，未把引文结果替换进正文结果。 [原文对照](../directions/control/NEUTRAL_BATH_COMPARISON.md) · [逐项差值](../directions/control/results/neutral-bath-20261219/comparison.csv)

### 从期刊位图读宽带传态的阈值交点

图 5–7 的曲线在保真度 0.51 附近很平。横向宽度即使相差 0.1，也可能在同一笔画内。按同一像素行配对两边的交点，整幅图共用刻度，再以 0.55 复查，避免为不同曲线各选有利的刻度。七个可见的正文约数和连续解可以同时落在笔画内，另外三个约数在画外。图 5 的边框附近仍有墨迹，若把被裁切的端点当成交点，会把超过 12 的宽度压到图框内。已将这些项单列为画外。

在严格阈值处，先比较未舍入的保真度。图 5 最强泵浦的 ω=9.9 给出 0.509999000100，先保留五位小数会误判为达标。使用有理数算出它比 0.51 低 1/1,000,100，并用这个反例做回归测试。正文约数可以由单侧截位或离散扫描产生，不能据此确认作者的计算顺序。 [原文对照](../directions/control/BROADBAND_JOURNAL_COMPARISON.md) · [逐项差值](../directions/control/results/broadband-journal-20261219/comparison.csv)

### 印出的临界值能不能直接用作输入？

**先求实际去向，再核对显示精度。** Fern 等的七个临界量各用印数及左右相邻一格做初值，两侧全部到不同终点。用完整四分量迭代的最终去向二分四阶系数，最接近边界的样本要到第 171 级才落入目标精度。把超时记为失败会移动分界。末档系数与论文公式只差 1.62×10⁻¹¹。原半末位通过 4/9，一末位直接比较通过 8/9。用正文已显示的 x、k 换算能解释剩下的派生近似数，不能据此推出作者计算顺序。

**已确认的错误。** 把正文的近似根 0.870807 用作精确初值会掩盖四阶偏移。取 ε=10⁻⁶、c=7，使用印数到零，按不动点方程求解后到目标。程序仅在核对显示值时使用印数，实际初态保留高精度根。即使用精确根，取 c=6.14727 仍到零，6.14728 才到目标。误差范围内的近似数不能直接充当收敛保证。 [原文对照](../directions/qec/FERN_THRESHOLDS_COMPARISON.md) · [逐项差值](../directions/qec/results/fern-thresholds-20261219/comparison.csv)

### 同一组谱的宽度不符时，怎样区分刻度问题和取点问题

**先检查阈值两侧。** 宽带传态的十个正文频带内都满足 F≥0.51，但每侧向外再走 0.01 仍然合格。只查带内会误把可用区间当成最大区间。现在对每条谱的正、负频率分别求根，再检查两侧。图 5 泵浦 1 的正文全宽约 19.6，在带外频率 9.85 仍有 F=40409/79218，超过 0.51。正文约数偏保守，无法据此确定具体取点方法。

**若两组模型有相同的项，先相减再检验共同参数。** 直接传态与交换后传态的全宽平方差除以泵浦后应为常数。把宽度误差传播到比值，头两档区间就已分离。再用两条单调相反的宽度比求得必要误差，用其余曲线确认可以同时达到。这个下限来自放宽条件的诊断，不能拿来改写原仿真容差。 [原文对照](../directions/control/BROADBAND_SPECTRA_COMPARISON.md) · [逐项差值](../directions/control/results/broadband-spectra-20261219/comparison.csv)

### 四位小数恰在两个印数中间时怎样取舍

2026 年 12 月 19 日，[Shor 与 Smolin，分块纯化](../directions/qec/SHOR_CHART_COMPARISON.md)。**含推断设置，作者未确认。** 我们先前把逢半向上时的 13/14 上限说成了任意舍入下的上限。重新纳入舍入窗的两个端点，发现三处恰半点需要下、上、下。用整数保存百万分位再做最近偶数舍入，0.809650、0.809950、0.810850 分别显示为 0.8096、0.8100、0.8108。直接格式化二进制浮点数会把中间一项写成 0.8099。现已[逐行列出两种结果](../directions/qec/results/shor-chart-20261219/display.csv)。原证明限于逢半向上，连续根仍为 9/14。

源图的分段路径有共享端点。逐段提取后，[202 个正产率节点](../directions/qec/results/shor-chart-20261219/nodes.csv)支持 0.0001 的作图间隔。先算节点再插值，七条曲线的 832 个位置都在半线宽内。只按图上横坐标反算产率仍为 609/832。图上的作图间隔不能直接当作表 II 的步长。表 II 的 0.000060 来自旧报告七行印数和变号条件的联合约束，已见全表，不能称为盲测。

### 公式编号和注释编号相同时，勘误到底改了哪一处

2026 年 12 月 19 日，[DiVincenzo 等，猫码](../directions/qec/CAT_ERRATUM_COMPARISON.md)。[期刊勘误](https://doi.org/10.1103/PhysRevA.59.1717)改了式 (36)、(37)，没有改注 [36]。在 p=3、f=0.81112 代回两处旧印法，[联合概率总和](../directions/qec/results/cat-erratum-20261219/mass.csv)为 1.596271。v3 和既有程序均为 1。已把首轮报告中 5×5 阈值出处从 V A 更正为 V B，首轮数据保留原标签。

遇到方向相反的阈值，先找一个能区分先后次序的输入。3×5 在 f=0.8098 时，忽略一部分条件信息后[每位下界](../directions/qec/results/cat-erratum-20261219/bound.csv)仍为 +0.000009983，直接散列为 −0.003349525。共同的单调显示规则无法解释逆序。没有作者实现，不能确定差异来源。

两篇的绘图路径相同，读图单位不同。沿用前篇的取点和平滑规则时，仍逐一检查本篇的虚线两端。方端帽只处理长度足够的整对短划，保留过短及孤立的端点。[原始坐标与投影](../directions/qec/results/cat-erratum-20261219/figure8.csv)中，样条的 3 个超差点均落入半线宽，未用上次拟合的全图平移。含推断设置，作者未确认。

### 从曲面内部读网格，用整图界限检验谷底

2026 年 12 月 19 日，[Braunstein 与 Kimble，连续变量传态](../directions/control/BK_MESH_COMPARISON.md)。对图 2a 内部网线做频谱分析，两轴都在 60 格处有峰。固定后再比较图 2b。原图下缘在相邻列间从第 703 行跳到 738 行。按整列投影的输入仅剩一处离散距离超差，沿相邻点连线比较就能解释。此前把每列的极值当作完整轮廓点集，会在陡坡处漏掉中间线段。已[分列两种距离](../directions/control/results/bk-mesh-20261219/metrics.json)，保留原判据。

透视图中心列的谷底也可能来自原点以外。对式 (8) 整个曲面去掉两项正峰，给干涉项取最深负值，再放宽倾斜和刻度。图 2b 对应的行号仍不超过 857.54，原图为 892。[仅改变显示](../directions/control/results/bk-mesh-20261219/comparison.png)可同时对上外缘与纹理，但把放大后的量当作密度，积分会变成 1.22072。此处含推断设置，作者未确认，不能据此断定作者算错。

### 图注漏写驱动峰值时，怎样核对绝热脉冲的幅值与显示比例

2026 年 12 月 19 日，[Duan、Kuzmich 与 Kimble，热囚禁原子单光子源](../directions/control/DUAN_HOT_COMPARISON.md)。**含推断设置，作者未确认。** 论文式 (20)–(23) 的图注给出了 $g$、$\gamma_s$、$\Delta$、$T$ 和高斯脉宽 $t_w=T/5$，却漏写了图 2–5 的驱动拉比频率峰值 $\Omega_m$（或 $r_o\alpha_m$）。先从 arXiv 源包提取 CorelDRAW 矢量路径，用式 (18) 的理想虚线反推 $\Omega_m/g$，得到图 2 = 3、图 3 = 20、图 5 = 2、图 7/8 = 5；五幅图的 256 个顶点全部落在 1 EPS 点内，其中图 5、7 全部在半线宽内。

**幅值整体偏小且随 $\sqrt{T}$ 变化时，先查离散网格的归一化方式。** 五张图的纵轴读数都等于按 $\int_0^T|f|^2dt=1$ 归一后的曲线乘 $\sqrt{T/255}$，对应 256 点时间网格上按单位间距求和的作图习惯。物理损耗 $P_{\rm spon}$ 和脉冲失配 $P_{\rm mis}$ 必须回到式 (24)–(26) 的未舍入积分计算，不能用显示比例代替归一化。

**已确认的版本差异与未解决项。** arXiv v1 TeX 图 6 图注写 $\Omega_m=3\kappa,6\kappa,3\kappa$，正式版 PDF 改为 $15\kappa,30\kappa,15\kappa$，复算以正式版为准。图 3 短脉冲（$T=5/\kappa$）的精确解给出 $P_{\rm spon}=33.71\%$、$P_{\rm tran}=6.76\%$，与正文 36% / 3.2% 及原图实线峰值不符；网格加密（$N=300$ 对 $N=1000$）不改变结论。图 7、8 原子运动时，若保持 $\Omega_m$ 固定或 $\Omega_m/g$ 恒定，$g(t)\to0$ 处暗态退耦合使损耗远低于正文，说明作者运动过程中的驱动包络写法仍缺信息。 [判据](../directions/control/results/duan-hot-2003-20261219/protocol.md) · [逐项差值](../directions/control/results/duan-hot-2003-20261219/comparison.csv)

### 蒸馏电路同一比特两层出错：数据端相消但辅助比特翻转

2026 年 12 月 19 日，[HHPW 低空间开销魔态蒸馏](../directions/qec/HHPW_COMPARISON.md)。**部分复现。** 距离、T 成本和输出数原来直接写成了表中常量，现明确为引用值。独立比较的是九个首项系数，协议 20 的内码构造含推断设置，作者未确认。 在 $H=TZT^\dagger$ 测量电路中，$T$ 与 $T^\dagger$ 层各有一个 $Y$ 错误落在同一物理比特上时，数据端 $Y^2=I$ 不留残余错误，但第一个错误传播到控制-$Z$ 会翻转测量辅助比特。若输入魔态本身有错，这一对错误恰好掩盖输入错误，是 Steane 协议三次项 $35=7\times4+7$ 中不可漏掉的 7 种模式。同理，用 $H=T^\dagger Z T$ 反序搭建电路会把无错误时的接受率压到 0.25；按原文 $H=TZT^\dagger$ 应先加 $T^\dagger$、再加控制-$Z$、最后加 $T$。

均匀角度模型 $\epsilon_{\rm in}=\frac12-\frac{\sin\theta}{2\theta}$ 避免了对 $10^{-10}$ 量级输出错误做 $10^{10}$ 次采样的问题。对 8 量子比特 Steane 电路按批次做态矢量模拟，四档各 20,000 次都要保留。θ=0.4 时输出误差与首项的比值为 1.055，含四次项的预测为 8.421×10⁻⁵，模拟为 8.545×10⁻⁵。附录未逐行列出的 `[[16,2,4]]` 附加校验按逻辑对代表元补定，单独标明为推断设置。 [判据](../directions/qec/results/hhpw-protocols-20261219/protocol.md) · [逐项差值](../directions/qec/results/hhpw-protocols-20261219/comparison.csv)

### 用误差传播矩阵复算容错阈值：先还原编码器时间步，再分离 X/Z 分量

2026 年 12 月 19 日，[AGP 级联距离 3 码阈值](../directions/qec/AGP_THRESHOLD_COMPARISON.md)（部分复现）与[van Loock 与 Braunstein 多部位传态网络](../directions/control/MULTIPARTITE_CV_COMPARISON.md)（完整复现）。

**AGP 阈值枚举。** dvips 生成的 XY-pic EPS 可直接按纵坐标还原 7 条量子线，按横坐标还原时间步。Steane 编码器的 18 个位置是 7 个制备（第 5 比特延迟一步）、9 个 CNOT 和 2 个等待；漏掉延迟制备或把验证 CNOT 放到编码器循环外，会使每个 1-EC 从 142 个位置错成 97 或 121 个。对抗性噪声下，同一前级 1-EC 内的故障对按原文直接判为良性；验证辅助块是否通过取决于综合征与逻辑本征值是否同时正确。利用 CSS 电路 X、Z 分量独立传播，先预计算单故障的 7 元组效应，再用异或组合两故障，可在数秒内精确枚举 575 个位置的全部 165,025 对，得到与原文完全一致的 35,235（无存储时 22,701）。退极化加权枚举还需核对制备/测量故障的 Pauli 权重约定，暂保留部分复现。

**多部位传态曲线标定。** Mathematica EPS 的边框左下角不一定是第一个刻度值。van Loock 与 Braunstein 图 1 的纵轴 0.4 刻度在 y=77.971 pt，而底边框在 y=73.3961 pt；若误把边框当 0.4，所有曲线会出现约 +0.0082 的系统偏差。按相邻两个主刻度线标定后，两图 12 条曲线 357 个顶点全部在 $1.15\times10^{-5}$ 内吻合。 [AGP 判据](../directions/qec/results/agp-threshold-20261219/protocol.md) · [多部位传态判据](../directions/control/results/multipartite-cv-20261219/protocol.md)

## 复算后怎样修订结论

2026-12-20 逐项回看八组经验。下文列出能让原实现暴露问题的输入、改法和边界。[逐篇结果](SIMULATION_PROGRESS.md)保留全部差异。[判定规范](AGENT_GUIDE.md#每篇论文怎样判定完成)适用于后续批次。

### 1. 图形坐标和矩阵演化

[Bose](../directions/control/BOSE_SPIN_CHAIN_COMPARISON.md) 反射端点可用正交余弦基，先检查基的完备性，再取本征矢矩阵的首末两行。绘图指令重复经过同一点，图 2 应比较 79 根柱和 79 个纠缠值。[离子门](../directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md)保留所有端点后，图 7 的最大偏差为 81.748 个 EPS 单位，峰值四舍五入吻合仍会超差。

[路径积](../directions/control/CHRISTANDL_PERFECT_TRANSFER_COMPARISON.md)原来把同一个解析值填在两列。改用完整图演化后，最大差为 6.67×10⁻¹⁶。[KLZ](../directions/qec/KLZ_THRESHOLDS_COMPARISON.md)取矩阵非零元的比值，NSi 一行分别为 −1 和 1，不能用整体符号解释。对[熵函数](../directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md)直接测真空极限，发现两边共用同一函数会一起算错。

### 2. 梳状波函数和振子模序

[GKP 图 2](../directions/qec/GKP_CODEWORDS_COMPARISON.md)按式 (31) 分别构造奇偶两族峰，旧代码把奇族也放在了偶格点。相邻傅里叶项 s、s+1 可在半格点相消，s 和 −s 同奇偶，不能这样消去。窄峰要分段积分，同时检查尾端梳齿对二阶矩的贡献。[Glancy–Knill](../directions/qec/GLANCY_KNILL_GKP_COMPARISON.md)只保留 ±5 个周期时，99% 档的光子数算成 22.02466。扩至 ±12 并用解析积分核核对后为 22.06547，与原文 22.1 相符。先把根舍入再代回则只有 22.02706。

[Eisert](../directions/control/EISERT_NEMS_ENTANGLEMENT_COMPARISON.md)将按 q、p 分组的协方差误作按模分组，两个独立压缩态也显示出纠缠。改序后短窗峰为零，延长到 t=50 才看到 0.071377。[Parker](../directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md)在 d=1 的零分支反而下降 0.03768。二维波函数若按 Δx² 的测度归一，离散约化矩阵也要带 Δx²。积分核只带一重 Δx 时，取迹还需一重。

### 3. 目标函数、条件概率和渐近式

[Cochrane](../directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md)绝对差最大时 λ=0.372026，相对提升最大时 λ=0.322185。按原文选前者。相位密度先写清积分是 dφ 还是 dφ/(2π)，再由积分为一确定常数。[Duan 纯化](../directions/control/DUAN_GAUSSIAN_PURIFICATION_COMPARISON.md)中固定 j 的条件熵不变，平均产率随损耗变化，子空间维数 j+1 只适用于两个模式。

[经典到达时间](../directions/control/CHRISTANDL_ARBITRARY_TRANSFER_COMPARISON.md)在 d=2 的精确值是 18，渐近式给 14。完整链与缩并链吻合，不能据此说原文印错。[Duan 判据](../directions/control/DUAN_GIEDKE_INSEPARABILITY_COMPARISON.md)补了 123 个非对称损耗点，检查局域参数是否真能分别变化。[Olivares](../directions/control/OLIVARES_IPS_TELEPORTATION_COMPARISON.md)提高级数截断可验证闭式，仍须补图 4。

### 4. 辛谱、测量分支和同调类

[Wolf](../directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md)用 Fock 概率谱复算零距离熵，发现换算错误，5.2136 改为 2.336909 ebits。[多部位纠缠](../directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)要从同一个 12 模全态取不同约化态。[Simon](../directions/control/SIMON_PERES_HORODECKI_CV_COMPARISON.md)先检查样本的物理性，再比较部分转置。[Vidal–Werner](../directions/control/VIDAL_WERNER_NEGATIVITY_COMPARISON.md)真空方差 1/2 的例子中，部分转置最小辛值为 0.255418，对数负性为 0.969068 bit。先对 iΩV 的本征值取模并检查配对，不能按实部随意取半。

[簇态](../directions/control/RAUSSENDORF_CLUSTER_QC_COMPARISON.md)的 384 个门分支先各自归一，再比保真度。[GHZ/W](../directions/control/DUER_VIDAL_CIRAC_GHZ_W_COMPARISON.md)实乘局域矩阵后比较振幅，最大差 2.49×10⁻¹⁶。[Dennis](../directions/qec/DENNIS_TOPOLOGICAL_MEMORY_COMPARISON.md)在 p=0.02 时，仅零错和单错的概率就有 0.950491。旧基线 0.8881 低于这个下界。相同综合征的错误先与代表元异或成闭链，再比较同调类，同重取概率最高的类后达到 0.991115。

### 5. 积分精度、独立副本和版本

[Hofmann](../directions/control/HOFMANN_TRANSFER_OPERATOR_COMPARISON.md)的 64×64 积分残差 1.55×10⁻⁵，160 点求积配合 81 个 Fock 态降为 2.49×10⁻¹⁴。换元时仅把与 Gauss–Hermite 权重相同的因子计一次，其余高斯因子和雅可比必须保留。比基矢还要查相位模长。[Fiurášek](../directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md)独立双拷贝没有跨块相关，投影前后部分转置辛值均为 0.255418。

[Browne](../directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md)的 λ=0.5 示例源于 v5，不能填进 v1 的图 4。[Majorana 链](../directions/control/KITAEV_MAJORANA_WIRE_COMPARISON.md)短链劈裂带振荡，七个点的拟合长度与渐近值仍差约 8%。[超辐射](../directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md)的迹求和无法核实能级间距、占据数和分离比例。

### 6. 资源表、纠错噪声和受限优化

[中继器](../directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md)要把条件成功率、资源和时间分开列。B 方案 128 段计算 692.49，原文 329，公式通过不能覆盖这个差异。[Murao](../directions/control/MURAO_MULTIPARTICLE_PURIFICATION_COMPARISON.md)用约化 Werner 态进入两体递推，逐轮累计存活率，未收敛时保留零产率。图 2 间接路线最大差 0.011920，仍超 0.01。

[Gutiérrez](../directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)的逻辑系数实算 3.499、10.123，原文为 558、7870。填入论文系数只能做代数估算。逐门噪声不能用单次综合征扰动替代。构造 CNOT 置换时两个目标位取值都要翻转，NumPy 列切片原地归一前先复制。[相对熵](../directions/control/VEDRAL_PLENIO_RELATIVE_ENTROPY_COMPARISON.md)在 F=0.5 的可分边界应为零。对实 X 态要同时检查两块正半定和 PPT，受限最优不代表一般最优。

### 7. 相对误差和不等号方向

[光子晶体](../directions/control/DOUGLAS_PHOTONIC_CRYSTAL_COMPARISON.md)将小于 1 的参考量抬到 1，使 4.316% 误报为 0.651%。改为按参考值作分母，分段求积后最大相对差 7.93×10⁻¹⁵。[格林函数](../directions/control/ASENJO_QUASI_1D_GREEN_COMPARISON.md)恢复直接解线性方程，透射谱差 5.14×10⁻¹⁵，反射和透明谱仍待比较。

[高斯排序](../directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md)式 (42) 的大于等于表示保持排序，反转取严格小于，修正后网格内 90 个反转点。[QPA](../directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md)的根差 7.44×10⁻⁷ 仍超 5×10⁻⁷，不能因为恰好可截位便改判。

### 8. 导引公式、复矩阵和见证范围

[Cavalcanti](../directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md)式 (74) 在 n=1 得 0.883883。式 (64) 图线和判据统一用 √2/4 归一化，μ=0.65 时比值从 1.30 改为 0.919239。[四比特分类](../directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md)按 CKW 因子 4 恢复 GHZ 三缠结 1。复正交合同检验转置，幺正检验共轭转置。复特征值相位本身不能推翻纠缠单调性。

[Lewenstein](../directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md)应在复积态上求极小。原实现丢掉虚部并用错误分母归一。修正后首步 W₁ 的迹为 1，三档各 5000 个积态最低期望为 0.010353。有限抽样不能证明全域非负，更不能称为最优见证。[Horodecki](../directions/control/HORODECKI_TELEPORTATION_SINGLET_FRACTION_COMPARISON.md)新增混态准蒸馏，n=16 时份额为 0.997403，成功概率只有 0.002350，两者需要同时报告。
