# Kimble 实验室研究导读

[阅读索引](KIMBLE_READING_INDEX.md) · [机制图解](KIMBLE_VISUAL_GUIDE.md) · [完整书目](KIMBLE_BIBLIOGRAPHY.md) · [代码与资料](KIMBLE_RESOURCES.md) · [来源快照](../references/kimble/README.md) · [知识库](KNOWLEDGE_BASE.md)

Kimble 的研究连接了单光子的量子性质、原子与光的可控交换、远程量子存储，以及用纳米光子结构组织原子相互作用。这条路线补充了本知识库已有的光镊、里德堡门和纠错内容：它关心的不仅是处理器内部怎样计算，也包括量子信息怎样在物质节点和传播光之间转换。

本专题更新于 2026-12-03，以 Caltech 官方作者目录和旧实验室清单为骨架，合并 **257 条出版记录**，另整理代码、补充文件、公开电影和教学入口。作者目录时间为 1973–2020 年；它包含 Kimble 加入 Caltech 之前的工作，不能全部归为 Caltech 实验室时期。257 是书目记录数，不是全文下载数；全文、补充、代码和数据尚未全部取得；逐条文件状态、版本和缺口见[全文清单](../references/kimble/FULLTEXT_STATUS.md)，下载与阅读分开记录。相关团队的后续研究按具体问题联系另设阅读入口，保留其作者与机构，不并入这 257 条。[官方作者目录](https://feeds.library.caltech.edu/people/Kimble-H-J/)与[Caltech 生平介绍](https://www.caltech.edu/about/news/caltech-mourns-the-passing-of-jeff-kimble-1949-2024)分别用于书目和任职背景。

**近期覆盖说明：** 截至 2026-11-19，所查官方目录、arXiv 和出版社页面未确认漏收的 2021–2026 年 Kimble 署名研究论文。Kimble 于 2021 年荣休并迁居 Austin，原实验室停止运作的确切时间尚不明确。相关团队则有新成果：现收录 22 篇近期来源，覆盖 NBI、Columbia / Asenjo-Garcia、MIT / Harvard / Yelin、ICFO / Chang 及其合作线，以 2025–2026 年成果为主，部分预印本首版始于 2023 年。六篇全文笔记连接原子阵列—波导实验、暗态与光子纠缠、相分离和集体辐射；此前补完八篇正文笔记及可得附录、补充材料，加入普适衰减界、原子运动与冷却、稳态自旋序、受约束腔 QED 和原子阵列超透镜。此前再读三篇已正式发表的研究，加入 Malz / Trivedi 的 Markov 光源干涉、Lipson / Gaeta 的频率模式操作，以及 Hafezi / Grankin 的莫尔激子合作线。此前沿 Chang 与 Schmitt / Lenarčič 等合作补入神经网络辐射动力学，并加入 Jaworowski / Chang 的有限阵列 Laughlin 态。此前补入 Li / Marino / Chang / Flebus 的固态公共磁库，以及 ICFO 目录关联的 Ilin / Poshakinskiy / Solntsev 的 Λ 原子弛豫；后者没有 Chang 署名，两篇均无 Kimble 署名。本次补入 Minati / Andreoli / Sciarrino 等的网络随机性认证，按 ICFO 目录关联收录，也无 Kimble 或 Chang 署名。来源、机构与版本见[近期成果阅读表](KIMBLE_READING_INDEX.md#相关团队近期成果20252026)与[覆盖范围](KIMBLE_READING_INDEX.md#补录八篇正文阅读与覆盖范围)，不是各团队的全量书目。

新增[2009 非经典光讲稿](kimble/neoclassical-light-2009.md)，可沿反聚束、压缩光、EPR 和系综纠缠四类实验阅读。[2005 光子阻塞实验](kimble/blockade-experiment-2005.md)已补三幅原图、四页补充和扣背景前后的实测值。此前的[1995 条件相移](kimble/conditional-phase-shifts-1995.md)连接单原子非线性与量子逻辑。原书目相关笔记 41 篇（34 篇通读正文，7 篇选读），相关团队 22 篇，共 63 篇。此前十四篇所列版本的可得附录和补充已整理完，此前三篇的可得配套材料也已整理：Markov 正式附录 A–G 已读，补上局部最优读出的限定；莫尔正式正文与 SI 已读，所比较的关键结果与 v2 一致；频率分束器正式补充仍缺，新增通用性按正式正文记录。此前两篇的正文及可得附录已读；神经网络论文仅确认 jVMC 通用库，Laughlin 作者代码数据包已取得但未运行，Fig. 17 参数差异保留待澄清。此前固态与 Λ 原子两篇的预印本正文已读，固态磁库接受稿的关键结果已比较；Λ 原子正式全文与符号疑点仍待补。本次网络随机性正式正文与关键版本差异已读；正式 SI 和作者归档包未取得，公开代码目录与 README 已读。原书目的阅读范围与缺项仍逐篇保留。实际版本与范围见[阅读索引](KIMBLE_READING_INDEX.md)，其中分列已读、继续阅读范围与暂缺资料。[三张图解](KIMBLE_VISUAL_GUIDE.md)连接时间线、网络接口与计算流程，时间线底部接入近期分支，并注明正文与补充材料的阅读范围。下表仍是主题导读；未列入阅读的原书目论文主要依据官方摘要，不能将 257 条记录写成已经逐篇精读。作者轨迹代码和附属资料另见[资料说明](KIMBLE_RESOURCES.md)。

![Kimble 的工作如何从单个光子走向网络节点？ 看光子如何到达，用相关测量辨认非经典光场 → 让原子与单模强耦合，用光腔增强单量子相互作用 → 把激发交给光子，设计节点的发射、传输与接收 → 研究多节点或多原子，沿腔网络、集体辐射和波导方向分读。](assets/guide-kimble-lab.svg)

## 研究问题与主题路线

| 主题 | 核心问题 | 先读什么 | 与现有知识库的连接 |
| --- | --- | --- | --- |
| 单光子与腔 QED | 一个原子能否显著改变一个光子的传播和统计 | [1977 反聚束](kimble/antibunching-1977.md) → [2003 单原子激光](kimble/one-atom-laser-2003.md) → [2004 激光理论](kimble/one-atom-laser-theory-2004.md) → [2005 光子阻塞](kimble/blockade-experiment-2005.md) | 区分发射机制、四态与多能级模型、光子统计和相干门；不要把光子阻塞等同于里德堡阻塞 |
| 量子网络与存储 | 怎样让光携带量子态，在远处原子中存下并读出 | 相干路线：1997 → 2007 可逆映射；系综路线：2003 光子对 → 2005 纠缠 → 2007 功能节点；另读 2008 光子纠缠存取，汇入 2008 综述 | 存储、herald、读出与通信接口，补充本地门和逻辑纠错 |
| 连续变量与压缩光 | 怎样利用光场正交分量的关联改善测量或传态 | 1986 → 1992 EPR → 1998 传态理论与实验；1986 → [2002 QND 干涉仪](kimble/qnd-interferometers-2002.md)另成测量分支 | 区分噪声方差、高斯通道、指定输入的保真度与量子门指标 |
| 纳米光子与集体辐射 | 怎样用光子环境改变原子间作用和辐射通道 | 2014 PCW 接口 → 2015 超辐射 / 多体模型 → 2016 带边 / 自旋设计 / 暗态逻辑门 → 2017 Green 函数与选择性辐射 → 2019 多能级纠缠波导 / [二维晶体](kimble/two-dimensional-2019.md) | 从器件场分布到有效模型，连接数值电磁学与多原子动力学 |
| 原子输运与光镊集成 | 怎样把冷原子送入表面附近的强耦合区域 | 2019 时钟化输运与作者代码 → [2020 Optica 装置](kimble/apparatus-2020.md)与 AQT 光镊集成；对照 2020 LG 光镊 | 与[光镊、冷却和重排](NEUTRAL_ATOM_TWEEZERS.md)共用运动与损耗概念，但几何、表面力和成功定义不同 |
| 精密测量与光力学 | 量子噪声和器件热运动怎样限制测量 | 1992 压缩光光谱 → [2002 QND 干涉仪](kimble/qnd-interferometers-2002.md) → [2020 PCW 光力学](kimble/optomechanics-2020.md) | 连接[指标与比较方法](QUANTUM_GATE_METRICS.md)中的测量条件意识，保留原噪声与位移指标 |

如果先了解总体方向，可从 [The quantum internet](https://doi.org/10.1038/nature07127) 和 [Quantum matter built from nanoscopic lattices of atoms and photons](https://doi.org/10.1103/RevModPhys.90.031002) 入手，再沿下表进入原始结果；2018 综述已有[三条路线笔记](kimble/nanoscopic-review-2018.md)。需要实际计算入口时先读[2019 输运笔记](kimble/delivery-2019.md)与[代码说明](KIMBLE_RESOURCES.md#作者轨迹代码)。

此前八篇把上述路线接到四组问题：[普适衰减界](kimble/related-correlated-decay-scaling-2026.md)与[基态选择](kimble/related-decay-ground-selection-2025.md)区分所有态上限、动态峰值和最终分支人口；[集体冷却](kimble/related-collective-cooling-2025.md)与[运动中的极化激元](kimble/related-polaron-polaritons-2026.md)说明暗模既能帮助冷却，也会被声子散射；[光力学自组织](kimble/related-optomechanical-organization-2025.md)与[稳态自旋序](kimble/related-steady-spin-order-2026.md)分别研究原子位移反馈与泵浦下内部自旋序；[受约束腔 QED](kimble/related-constrained-cavity-2026.md)与[原子超透镜](kimble/related-atomic-metalens-2025.md)则把可设计光学作用用于多体动力学和聚焦。八篇中自组织为实验与模型，其余为理论研究。可得附录和补充已整理完，近简并下的慢收敛、特定几何的加热、线宽优势尚未确立及有限阻塞修正等关键限制已融入笔记与图解；模型条件、有限规模和材料缺口见逐篇笔记。

此前三篇进一步连接资源、操作与探测：[Markov 光源干涉](kimble/related-markov-interferometry-2026.md)从压缩光和 QND 测量走向具有时间关联的连续输出，区分 QFI 上界与具体读出的灵敏度；[参量频率分束器](kimble/related-frequency-beamsplitter-2025.md)在三频率模式中演示两光子干涉，把光子源接到频率操作；[莫尔激子](kimble/related-moire-excitons-2025.md)把 Green 函数和二维阵列的集体散射用于探测固体电荷序，光锥内的拓扑指标不等于完整能带不变量。三篇的版本、主要结果与剩余材料见[新增阅读表](KIMBLE_READING_INDEX.md#本次扩展光源频率操作与莫尔激子)。

此前两篇连接计算方法与强关联态：[神经网络辐射动力学](kimble/related-neural-radiance-2026.md)用 POVM 概率与 TDVP 表示 Green 张量主方程的演化，补上低阶 cumulant 在晚期失效的情形；小系统量子轨迹对照与大系统容量收敛分别解释，不能把近 1/3 指数写成普适定律。[原子阵列 Laughlin 态](kimble/related-laughlin-arrays-2025.md)把二维集体光学接到有限蜂窝阵列的硬核关联与 LG 光学读出；静态重叠、弱驱动条件态与实际激发人口分别说明。两篇均为相关团队理论与数值研究，版本和配套资料见[本次阅读表](KIMBLE_READING_INDEX.md#本次扩展神经网络辐射动力学与-laughlin-态)。

本次[网络随机性认证](kimble/related-network-randomness-2026.md)沿网络与纠缠见证路线，补上对攻击者猜测概率的限制。两个独立源、中心联合测量与 scalar extension 将观测分布转成最小熵下界；实验再分析依赖公平采样，熵按每次接受事件计。它没有新增网络硬件，理想理论中的 4 bit 也不能当作实际生成率。

## 方法与物理直觉

**腔 QED 把微弱的单次相互作用变成可见的量子动力学。** 光在受限模式中与原子反复交换激发；耦合、腔损耗和原子耗散的相对大小决定能否保持相干。不同论文对线宽与 cooperativity 的约定可能不同，比较时应回到原定义。非等间距能谱可以抑制第二个光子的进入，但测到反聚束还没有给出完整光子量子门的输入输出。[2005 光子阻塞](https://doi.org/10.1038/nature03804)和[2004 腔辅助光子计算方案](https://doi.org/10.1103/PhysRevLett.92.127902)分别回答这些问题。

[2004 单原子激光理论](kimble/one-atom-laser-theory-2004.md)把四态的量子/半经典机制比较扩展到 32 个 Zeeman 态与两种腔偏振，近似解释 2003 实验。其腔长缩放同时改变耦合和损耗：继续缩短可进入快速腔衰减的 Purcell 区间，不能把“更短”直接等同于“强耦合更强”。腔通量相对特定荧光支路的优势也不等于完整光源效率。

**网络节点需要可逆接口和存储。** 传播光容易连接远处节点，原子激发适合暂存；关键是产生可被接收端吸收的光波包，并保持相位。系综实验还利用探测事件宣告纠缠已经准备好，再等待其他节点就绪。因此应同时看条件态质量、准备概率、等待时间和读出损耗，不能只看成功事件的保真度。[1997 态传输理论](kimble/state-transfer-1997.md)与 [2007 可逆映射](kimble/reversible-transfer-2007.md)解释理想控制和单原子接口。系综路线沿 [2003 非经典光子对](kimble/photon-pairs-2003.md) → [2005 远端纠缠](kimble/remote-entanglement-2005.md) → [2007 网络节点](kimble/functional-nodes-2007.md)推进，分别检验写入—读出关联、保留真空的存储纠缠下界和多对异步准备的增益。[2008 光子纠缠存取](kimble/entanglement-memory-2008.md)则先产生两路光学纠缠，再用 EIT 写入、读出同一原子云的两个存储区域，把光源制备和存储映射分开。[2009 W 态判据](kimble/w-state-verification-2009.md)说明如何联合光子数权重与投影方差，排除低阶分组及其混合，并处理非理想测量。[2009 四光学模式实验](kimble/four-optical-modes-2009.md)将它用于单光子分布的四路光场，改变两组模式间相位噪声来检验可见证的纠缠阶数；此时尚未完成四存储器存取。[2010 四存储器](kimble/four-memories-2010.md)进一步宣告四区域共享的 W 态，用光子数污染与相干性联合见证四方纠缠；它与两对纠缠共同读出的任务不同。

**纳米光子结构既改变耦合，也改变原子间相互作用。** 光子晶体的带边和空间模式影响辐射与交换；Green 函数方法把经典电磁环境连接到多原子的相干、耗散动力学。集体态可以增强或抑制某些辐射通道，但“亚辐射寿命长”和“能高效写入、读出目标光模式”是两个条件。[2017 Green 函数](https://doi.org/10.1103/PhysRevA.95.033818)与[选择性辐射](https://doi.org/10.1103/PhysRevX.7.031024)适合连读。[2019 多能级纠缠波导](kimble/entangled-waveguiding-2019.md)再问多个基态会不会留下发射者记录：基态纠缠可消除路径区分，但不同偏振的相干色散还须匹配，才能保持暗态。其有限链衰减和态重叠不等于存储或传输效率。

**近表面输运把光学设计变成原子运动问题。** 光场决定偶极势，表面还引入 Casimir–Polder 力；有限温度初态沿这些势演化，最后才形成探测光谱。Peng 的作者代码采用经典运动轨迹与光谱模型，不是任意多体量子态的通用求解器。[2019 输运笔记](kimble/delivery-2019.md)和[代码说明](KIMBLE_RESOURCES.md#作者轨迹代码)解释这一计算链及输入缺项。[2020 光镊与波导集成](kimble/tweezer-integration-2020.md)补上机械往返的实测结果；它的横向反射阱转移与 [LG 光镊](kimble/lg-tweezers-2020.md)的轴向输运使用不同光场和捕获条件。

## 代表性论文与结果身份

以下按研究主线列代表作；完整标题、作者、发表信息及已取得的文件入口都在[书目](KIMBLE_BIBLIOGRAPHY.md)。本表的“理论”包括具体物理模型中的解析或数值研究，“实验”不自动表示已实现论文展望中的完整系统。

### 单光子和腔 QED

| 年份与论文 | 类型 | 主要结果及范围 |
| --- | --- | --- |
| [1977 Photon Antibunching in Resonance Fluorescence](https://doi.org/10.1103/PhysRevLett.39.691) | 早期实验 | [已通读笔记](kimble/antibunching-1977.md)：低通量钠原子束的非经典荧光；不是确定俘获单原子，发生在 Caltech 任职以前 |
| [1997 Deterministic generation of a bit-stream of single-photon pulses](https://doi.org/10.1080/09500349708231869) | 理论方案，正文待读 | 单光子脉冲源；旧实验室清单中有此篇，本次官方作者总目录缺失，已单独补入 |
| [2003 Experimental realization of a one-atom laser in the regime of strong coupling](https://doi.org/10.1038/nature01974) | 实验与模型 | [已通读正文及补充](kimble/one-atom-laser-2003.md)：持续俘获的单原子输出与反聚束；四能级机制仿真和实验参数分别说明 |
| [2004 Comparison of theory and experiment for a one-atom laser in a regime of strong coupling](https://doi.org/10.1103/PhysRevA.70.023814) | 理论与数值 | [已通读 v2 笔记](kimble/one-atom-laser-theory-2004.md)：阈值、腔长与回收瓶颈；多能级模型重用 2003 测量作近似比较，原文记号差异另列 |
| [2004 Scalable photonic quantum computation through cavity-assisted interactions](https://doi.org/10.1103/PhysRevLett.92.127902) | 理论方案 | 通过腔反射实现条件作用，提出光子计算路线；不等于当时已完成可扩展处理器 |
| [2005 Photon blockade in an optical cavity with one trapped atom](https://doi.org/10.1038/nature03804) | 实验 | 单原子强耦合系统中的光子阻塞与输出反聚束；[实验笔记](kimble/blockade-experiment-2005.md)列出单原子存留筛选、扣背景前后的测量和补充材料的多能级计算 |
| [2007 Reversible State Transfer between Light and a Single Trapped Atom](https://doi.org/10.1103/PhysRevLett.98.193601) | 实验 | [已通读笔记](kimble/reversible-transfer-2007.md)：弱相干输入的可逆映射与相位测试；区分转移概率、干涉可见度及吸收效率估计 |

### 量子网络和原子存储

| 年份与论文 | 类型 | 主要结果及范围 |
| --- | --- | --- |
| [1997 Quantum State Transfer and Entanglement Distribution among Distant Nodes in a Quantum Network](https://doi.org/10.1103/PhysRevLett.78.3221) | 理论 | 利用可控发射与吸收连接远端节点；理想模型方案与实测网络分开 |
| [1997 Quantum state transfer in a quantum network: A quantum-optical implementation](https://doi.org/10.1080/09500349708231842) | 理论，正文待读 | 同年另一篇实现方案文章；是不同 DOI，不与 PRL 按近似题名合并 |
| [2003 Generation of nonclassical photon pairs for scalable quantum communication with atomic ensembles](https://doi.org/10.1038/nature01714) | 实验 | [已通读笔记](kimble/photon-pairs-2003.md)：写入与读出光子违反经典关联不等式；尚不是远端系综纠缠 |
| [2005 Measurement-induced entanglement for excitation stored in remote atomic ensembles](https://doi.org/10.1038/nature04353) | 实验 | [已通读笔记](kimble/remote-entanglement-2005.md)：单次探测宣告远端共享激发；区分未修正、损耗修正的存储纠缠下界及内部态推测值 |
| [2007 Functional quantum nodes for entanglement distribution over scalable quantum networks](https://doi.org/10.1126/science.1140300) | 实验 | [已通读笔记](kimble/functional-nodes-2007.md)：相距约 3 m 的节点、异步存储和读出；Bell 检验限定在每个节点各一个读出光子的符合子空间 |
| [2008 The quantum internet](https://doi.org/10.1038/nature07127) | 综述 | 节点、信道、纠缠分发和存储的系统图景；适合作为主线入口 |
| [2008 Mapping photonic entanglement into and out of a quantum memory](https://doi.org/10.1038/nature06670) | 实验 | [已通读笔记](kimble/entanglement-memory-2008.md)：已有光子纠缠经 EIT 存取；两个存储区域相隔 1 mm，存取效率、纠缠转移比和可见度分开 |
| [2009 Verifying multipartite mode entanglement of W states](https://doi.org/10.1088/1367-2630/11/6/063029) | 理论与数值 | [已通读笔记](kimble/w-state-verification-2009.md)：光子数权重与投影方差联合排除低阶分组及混合；解释 2010 四存储器见证的理论来源和测量修正 |
| [2009 Characterization of multipartite entanglement for one photon shared among four optical modes](https://doi.org/10.1126/science.1172260) | 实验 | [已通读笔记](kimble/four-optical-modes-2009.md)：单光子分到四模式，联合光子数与干涉测量见证纠缠阶数；组间相位噪声保留组内相干，尚未写入四存储器 |
| [2010 Entanglement of spin waves among four quantum memories](https://doi.org/10.1038/nature09568) | 实验 | [已通读笔记](kimble/four-memories-2010.md)：四个区域共享单激发 W 态，局域读出后联合 (Δ,yc) 见证四方纠缠；不是四个远距离站点或两对 Bell 态 |
| [2019 Optical waveguiding by atomic entanglement in multilevel atom arrays](https://doi.org/10.1073/pnas.1911467116) | 理论与数值 | [已通读正式版及补充](kimble/entangled-waveguiding-2019.md)：基态纠缠与偏振色散匹配共同支撑亚辐射波导态；自由空间对称类对照经过布居筛选，衰减和态重叠不等于存储效率 |

### 纳米光子接口和集体动力学

| 年份与论文 | 类型 | 主要结果及范围 |
| --- | --- | --- |
| [2011 Strong interactions of single atoms and photons near a dielectric boundary](https://doi.org/10.1038/nphys1837) | 实验与模型 | [已通读笔记](kimble/dielectric-boundary-2011.md)：v1 主文与预印本 SI；计数触发后的条件光谱支持近表面强耦合，轨迹模型连接 CP 力与原子运动。反聚束关联与模拟捕获分开；正式 SI 待补 |
| [2012 Demonstration of a State-Insensitive, Compensated Nanofiber Trap](https://doi.org/10.1103/PhysRevLett.109.033603) | 实验与模型 | [已通读笔记及勘误](kimble/nanofiber-trap-2012.md)：实际俘获与近自然线宽光谱；勘误修正魔术波长和阱势。实测线宽、拟合原子数与归一化反射谱分别解释；正式版和独立补充待比较 |
| [2014 Atom–light interactions in photonic crystals](https://doi.org/10.1038/ncomms4808) | 实验 | 少量原子与光子晶体波导耦合，建立后续带边和多原子实验的接口 |
| [2015 Quantum many-body models with cold atoms coupled to photonic crystals](https://doi.org/10.1038/nphoton.2015.57) | 理论与数值 | [已通读笔记](kimble/many-body-2015.md)：带隙束缚态、可调交换和损耗取舍；有限距离作用核与器件电磁对照分开 |
| [2015 Subwavelength vacuum lattices and atom–atom interactions in two-dimensional photonic crystals](https://doi.org/10.1038/nphoton.2015.54) | 理论 | 亚波长束缚与二维光子晶体中的作用设计，表面力与场分布是关键条件 |
| [2015 Superradiance for Atoms Trapped along a Photonic Crystal Waveguide](https://doi.org/10.1103/PhysRevLett.115.063601) | 实验 | [已通读笔记](kimble/superradiance-2015.md)：少原子集体衰减；位置/原子数平均、拟合时间窗口和 Γ₀/Γ′ 分母分别保留 |
| [2016 Atom–atom interactions around the band edge of a photonic crystal waveguide](https://doi.org/10.1073/pnas.1603788113) | 实验 | [已通读笔记](kimble/band-edge-2016.md)：带隙内相干频移与导模耗散抑制；保留其他损耗及未解释展宽，正文按 2017 年 v2 阅读 |
| [2016 Quantum spin dynamics with pairwise-tunable, long-range interactions](https://doi.org/10.1073/pnas.1603777113) | 理论与数值 | [已通读笔记](kimble/spin-design-2016.md)：梯度、多频 Raman 光和空间相位选择耦合；保留可调自由度与有限 XY 模型误差指标 |
| [2016 Universal quantum computation in waveguide QED using decoherence free subspaces](https://doi.org/10.1088/1367-2630/18/4/043041) | 理论与数值 | [已通读笔记](kimble/waveguide-dfs-2016.md)：集体耗散约束暗态编码，弱局域控制实现逻辑门；DFS 与逻辑空间、指定输入根保真度与平均门保真度分开 |
| [2017 Atom-light interactions in quasi-one-dimensional nanostructures: A Green’s-function perspective](https://doi.org/10.1103/PhysRevA.95.033818) | 理论 | 从电磁 Green 函数计算集体响应、透射与 EIT，是跨几何建模入口 |
| [2017 Exponential improvement in photon storage fidelities using subradiance and selective radiance in atomic arrays](https://doi.org/10.1103/PhysRevX.7.031024) | 理论与数值 | 有序原子阵列中的存储误差缩放；限定在论文模型与目标辐射通道 |
| [2018 Colloquium: Quantum matter built from nanoscopic lattices of atoms and photons](https://doi.org/10.1103/RevModPhys.90.031002) | 综述 | [正文通读笔记](kimble/nanoscopic-review-2018.md)：Green 响应连接集体耗散、手性与带隙作用，分开实测、模拟和器件预测 |
| [2019 Two-dimensional photonic crystals for engineering atom–light interactions](https://doi.org/10.1073/pnas.1822110116) | 器件实验与设计 | [已通读笔记](kimble/two-dimensional-2019.md)：制造和 T/R 光学表征已实测；方向性、J/Γ 和光学输运属于计算与方案，原子多体功能未实验实现 |

### 输运、压缩光与精密测量

| 年份与论文 | 类型 | 主要结果及范围 |
| --- | --- | --- |
| [1986 Generation of Squeezed States by Parametric Down Conversion](https://doi.org/10.1103/PhysRevLett.57.2520) | 早期实验 | [已通读笔记](kimble/squeezing-1986.md)：亚阈值 OPO 压缩；直接噪声功率比减去放大器噪声，未修正光学损耗；十倍压缩是模型推断 |
| [1992 Realization of the Einstein-Podolsky-Rosen paradox for continuous variables](https://doi.org/10.1103/PhysRevLett.68.3663) | 实验 | [已通读笔记](kimble/epr-1992.md)：以 signal 单束真空为基线，推断方差乘积 0.70±0.01；不是传态或无漏洞 Bell 检验 |
| [1992 Spectroscopy with squeezed light](https://doi.org/10.1103/PhysRevLett.68.3020) | 实验 | 压缩光改善光谱测量噪声，热噪声修正与直接观测的 dB 值不同 |
| [1998 Teleportation of Continuous Quantum Variables](https://doi.org/10.1103/PhysRevLett.80.869) | 理论 | [已通读笔记](kimble/teleportation-theory-1998.md)：有限压缩与探测损耗构成高斯噪声通道，保留 η² 效率与猫态保真度条件；连接 1992 EPR 和同年传态实验 |
| [1998 Unconditional Quantum Teleportation](https://doi.org/10.1126/science.282.5389.706) | 实验 | [已通读笔记](kimble/teleportation-1998.md)：在给定相干态输入集合上实现超过相应经典界限的传态；连读 1986 单模压缩与 1992 双束推断，区分资源与操作 |
| [2002 Conversion of conventional gravitational-wave interferometers into quantum nondemolition interferometers by modifying their input and/or output optics](https://doi.org/10.1103/PhysRevD.65.022002) | 理论设计 | [通读笔记](kimble/qnd-interferometers-2002.md)连接频变压缩、读出关联与滤波腔；分开无损设计、含损耗噪声和所需功率，不把设计性能等同于当时已安装的 LIGO 结果 |
| [2019 Clocked atom delivery to a photonic crystal waveguide](https://doi.org/10.1073/pnas.1817249115) | 实验与轨迹模型 | 将原子周期性送到波导附近，连接运动轨迹与时变光谱；有 Peng 作者代码线索和两份公开视频 |
| [2020 Advanced apparatus for the integration of nanophotonics and cold atoms](https://doi.org/10.1364/optica.384408) | 装置短文 | [正式版通读笔记](kimble/apparatus-2020.md)：紧凑真空、Y 形光学接入与远端光镊装载；与 AQT 文章为同一平台，约 50% 装载、90% 条件存活和最高 80% 光学耦合分别解释 |
| [2020 Integration of Photonic Crystal Waveguides with Atom Arrays in Optical Tweezers](https://doi.org/10.1002/qute.202000008) | 装置实验与模型 | [已通读正式版与补充](kimble/tweezer-integration-2020.md)：已装载单阱从 3 mm 外移到距波导 10 μm 再返回；条件往返存活约 90%。反射阱转移来自模拟，导模交接仍是方案 |
| [2020 Reduced volume and reflection for bright optical tweezers with radial Laguerre–Gauss beams](https://doi.org/10.1073/pnas.2014017117) | 光学模型与实验表征 | 径向 LG 模式叠加改变聚焦体积和反射干涉；公开归档目前定位到一份视频，数值数组未取得 |
| [2020 Coupling of Light and Mechanics in a Photonic Crystal Waveguide](https://doi.org/10.1073/pnas.2014851117) | 实验与模型 | [正式版与 SI 通读笔记](kimble/optomechanics-2020.md)：室温 2.3844 MHz 热运动和毫弧度相位已实测；约 1 MHz 单声子耦合为有限元预测，量子极限读出以基态冷却为前提 |

## 数字怎样阅读

| 论文与位置 | 原指标及条件 | 使用限制 |
| --- | --- | --- |
| 1977 反聚束，p. 694 / Fig. 3 | 背景修正后 λ(0)≈−0.6，即 1+λ(0)≈0.4 | 未给该近似值误差；理论曲线缩放至相同峰值，只作定性比较，不是单光子效率 |
| 1986 压缩光，p. 2522 / Fig. 3 | 两组条件的最小噪声功率比分别 0.47±0.02、0.41±0.05 | 已减电子噪声，未修正光学与探测损耗；不是十倍压缩的直接测量 |
| 1992 EPR，p. 3665 / Fig. 3 | 推断方差 0.835±0.008、0.837±0.008，乘积 0.70±0.01 | 单束真空归一；依次切换相位测两分量，不违反单束不确定性关系 |
| 1992 压缩光光谱，官方摘要 | 噪声降低 3.1 dB；校正热噪声后 3.8 dB | 直接观测和修正结果分别保留，不能拼成同一测量值 |
| 1998 无条件传态，正式版 Fig. 5 | 相干态传态保真度 0.58 ± 0.02；该输入集合的经典界限 0.5 | 不是通用逻辑门保真度，也不是所有输入先验的统一经典界限 |
| 2003 单原子激光，主文 p. 3 / 补充 Fig. B | 腔输出相对特定荧光分支约十倍，由模拟布居推断；机制仿真 I₄=2 且共振 | 不是同时直接测两路总通量；实验 I₄≈13 且有失谐，不能与 Fig. B 混为同参数结果 |
| [2008 纠缠存取](kimble/entanglement-memory-2008.md)，v2 Figs. 2–3 / Table I | 1.1 μs 存储：ηr=17±1%，Cin=0.10±0.02、Cout=(1.9±0.4)×10⁻²，λ=20±5% | C 为存储器表面经损耗修正的下界；探测端未修正值另列。ηr、λ、可见度均不作保真度 |
| [2010 四存储器](kimble/four-memories-2010.md)，v1 Fig. 2b / p. 5 | 最佳点 Δ=0.07⁺⁰·⁰¹₋₀·₀₂、yc=0.038±0.006；原子到光场 λ=F̃γ/F̃A=0.39±0.04 | 四方纠缠由联合见证确认，λ 不是成功概率，也不同于 2008 的 concurrence 比；ηread 两处误差不同，笔记保留 |
| 2014 PCW 原子接口，官方摘要 | 平均原子数 1.1 ± 0.4；Γ₁D/Γ′ = 0.32 ± 0.08 | 分母是其他衰减通道，不能把该比值直接称为发射到波导的概率 |
| 2020 光镊集成，p. 7 | 去程、保持、返程各 0.1 s，条件往返存活 Ps≈0.90 | 分母为初始确认装载的单阱事件；不含空阱，不是完整阵列成功率。Fig. 9 的近表面反射阱概率另属模拟 |
| 2020 LG 光镊，正文 Fig. 1 的近轴例子 | w₀ = 1 μm、λ = 1 μm；强度三个方向 FWHM 的乘积约 8.6 对 0.39 μm³，V₀/VΣ ≈ 22 | 是指定模型和体积定义下的光学比较，不能直接当作原子装载率或整套高 NA 装置的提升倍数 |

## 资料范围与仍缺的内容

官方作者目录列出 185 条 article、65 条 book_section、4 条 monograph 和 1 条 teaching_resource。旧站另外补出两篇 1997 年文章；同题会议稿与正式版各自保留。书目已列出全部 257 条的出处，50 条作者记录还附有共 107 个文件入口。其余 205 条文件 API 遇到限流，不能从这一访问失败推断论文没有公开全文。

目前确认的一份作者仿真仓库是 [Lucas Peng 的 trajectory_julia](https://github.com/lucasp0927/trajectory_julia)，作者身份出处见[资源页](KIMBLE_RESOURCES.md#作者轨迹代码)。所读根目录没有明确的环境锁定文件和 LICENSE，示例还有作者机器上的场文件路径。因此本库保存固定提交和使用说明，不把它标成已经可复现的完整包。三项 CaltechDATA 记录都是电影，不能替代轨迹数组、场数据或实验原始采样。

按既定范围，学位论文已移出书目、来源索引和阅读路线。作者代码仅保留必要的作者身份出处。本次阅读不改变[算法论文清单](../PAPERS.md)的计数。讲座、历史页面与档案入口保留为辅助资料，尚未逐段观看；档案馆页面返回 403，未声称读过其内部材料。

## 后续仿真从哪里开始

本轮是资料整理，没有启动仿真或训练。若下一步进入复现，可按以下顺序补齐原文条件；最终以原论文可对齐的仿真图表为目标，不要求搭建硬件。

| 方向 | 可沿用的起点 | 开始计算前仍须明确 |
| --- | --- | --- |
| 原子向 PCW 输运 | 固定作者 Julia 提交、2019 论文与[输运笔记](kimble/delivery-2019.md) | 哪张原图、实际场文件、几何与坐标、初态温度、轨迹数、步长/容差、光谱归一化与原比较条件；这些不是学习训练预算 |
| 光镊与 PCW 集成 | [2020 集成笔记](kimble/tweezer-integration-2020.md)：Table 1 与 Fig. 9c–d | FDTD 两偏振透射/反射，以及反射阱转移概率分别比较；几何、场/势输入、轨迹分布、运动轮廓、采样和捕获判据待固定 |
| 径向 LG 光镊 | 2020 正文 Fig. 1 与同版补充 | 从近轴到有限 NA Debye 模型各自的参数、功率归一化、体积定义、反射边界和比较高斯束；公开视频未提供全套数值输入 |
| Green 函数与选择性辐射 | 2017 PRA、PRX 的理论模型 | 原子排列、Green 张量、衰减约定、写入/读出协议、误差定义与有限尺寸范围；尚未确认对应论文的完整作者源码包 |
| 腔 QED 与光子阻塞 | 原文能级、驱动、耗散和探测模型 | 先查原论文是否有可对齐的仿真曲线；通用两能级示例只能是学习算例，不能替代真实论文条件 |

## 与已有研究的联系

沿[中性原子学习路线](NEUTRAL_ATOM_LEARNING.md)进入本专题时，重点补表面力、光子模式和读出接口；沿[测量反馈](MEASUREMENT_FEEDBACK_GHZ.md)进入时，重点看连续观测、herald 和存储等待；沿[噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md)进入时，先区分光子损耗、条件成功、原子存储退相干和逻辑错误。它们可以共同约束系统设计，但没有一个统一数字能替代各自的原指标。

在看板中搜索 Kimble、腔 QED、量子网络、选择性辐射、PCW 或压缩光，可进入对应主题；论文、作者代码与公开电影入口均连接到[书目](KIMBLE_BIBLIOGRAPHY.md)与[资源说明](KIMBLE_RESOURCES.md)。
