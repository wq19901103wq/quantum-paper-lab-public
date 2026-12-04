# 中性原子学习路线与资料

[文档分类](README.md) · [知识库](KNOWLEDGE_BASE.md) · [光镊冷却与重排](NEUTRAL_ATOM_TWEEZERS.md) · [驱动与里德堡门](NEUTRAL_ATOM_FOUNDATIONS.md) · [噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md) · [门指标与比较方法](QUANTUM_GATE_METRICS.md)

整理日期：2026-10-31。这里收录基础综述、代表性实验和官方教程，帮助理解现有五个研究方向。每项注明本次实际阅读范围；摘要级资料用于选读，不据此补写实验细节。学习资料与 [逐篇实现登记](../PAPERS.md)分别管理，综述和教程不新增“算法已实现”状态。

![理解中性原子计算，可以沿哪条实验链读？ 光镊俘获和冷却，形成能单独装载原子的阱阵列 → 成像和重排，找出各阱占据，填好目标阵列 → 里德堡驱动，利用受控相互作用构造纠缠门 → 稳定子测量与解码，从测量记录估计逻辑信息，追踪损耗。](assets/guide-neutral-atom-learning.svg)

## 先读什么

建议按以下顺序建立框架，再按研究问题深入：

1. 读[中文综述《中性原子量子计算研究进展》](https://wulixb.iphy.ac.cn/article/doi/10.7498/aps.68.20182133)，认识光镊、编码、里德堡激发与阻塞。
2. 跟读 [PennyLane 中性原子教程](https://pennylane.ai/demos/tutorial_neutral_atoms)，把单原子驱动、双原子阻塞和受控相位联系起来。先画能级与脉冲顺序，再看代码。
3. 读 [Pulser 的编程模型](https://docs.pasqal.com/pulser/programming/)和[单位、基底约定](https://docs.pasqal.com/pulser/conventions/)，对照本地 [Pulser 例子](../directions/control/scripts/run_rydberg.py)，弄清每个参数代表什么。
4. 读本库[门指标说明](QUANTUM_GATE_METRICS.md)，再看 Evered 等人的高保真门实验。先说明怎样测得保真度，再讨论数值高低。
5. 读[噪声与纠错笔记](NEUTRAL_ATOM_NOISE_QEC.md)，从相位错误和三比特重复码算起，再看擦除转换与逻辑处理器论文，区分物理错误、可用的测量信息和解码表现。
6. 跟读[中性原子逻辑处理器实验](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md)，将编码、错误传播和解码接到实测结果；对照原文基线，算清 Bell 评分、XEB 与后选择成本。
7. 读[AlphaQubit 神经解码精读](NEURAL_DECODING_ALPHAQUBIT.md)，理解数据微调、软信息和强基线；这篇研究的是超导平台，迁移到中性原子须重新匹配噪声、读出和电路。
8. 接着读[中性原子神经解码](NEUTRAL_ATOM_DECODING.md)：以 Bluvstein 等人的四轮表面码实验为例，比较丢失感知 MLE、神经集成与混合方法，分清正式版结果和早期公开归档。数据结构和检索方式见 [Agent 指南](AGENT_GUIDE.md)。

配套的[光镊冷却与原子重排笔记](NEUTRAL_ATOM_TWEEZERS.md)从制备过程讲起：高斯势阱、运动基态、边带测温、随机装载和搬运；四组算例区分“困住”“冷好”和“填满”。接着读[中性原子驱动与里德堡门学习笔记](NEUTRAL_ATOM_FOUNDATIONS.md)，从 π 脉冲与 Blackman 面积，到双原子的 √2 集体振荡，再逐个输入推导 CZ 相位。后者复用已有 Pulser 数值，并标明教程正文与 API 在系数、单位上的差异。

预备知识包括复向量、张量积、两能级系统、密度矩阵和基础 Python。暂时不熟悉开放系统时，可以先看无噪声布居变化；读到衰减、泄漏和门指标时，再补 Lindblad 方程与量子通道。

## 从装置到算法的学习顺序

| 阶段 | 需要理解什么 | 推荐资料 | 学完应能回答 |
| --- | --- | --- | --- |
| 1. 光镊与冷却 | 光场如何束缚中性原子；温度与运动为何影响后续控制 | [光镊笔记](NEUTRAL_ATOM_TWEEZERS.md)；Grimm 综述；Kaufman 2012 实验 | 阱深与温度有何区别？单轴基态占据怎样连接三维制备？ |
| 2. 装载、成像与重排 | 从随机占据到目标阵列；搬运速度、损耗和并行限制 | Barredo 实验；光镊笔记中的概率与搬运算例；本库重排与成像方向 | 规划成功、原子存活、平均填充与整阵列成功为什么不是一个指标？ |
| 3. 里德堡相互作用 | 激发、失谐、相位、阻塞；有效自旋模型 | Saffman 综述；PennyLane；Pulser | 增大原子间距会怎样改变双激发？阻塞为何不自动等于高保真门？ |
| 4. 脉冲与数字门 | 逻辑态、辅助态、相对相位、单比特与纠缠操作 | Henriet 综述；Evered 实验；本库控制报告 | 布居转移正确以后，还要看什么才能判断门操作？ |
| 5. 噪声与性能 | 自发衰减、Doppler、幅度/失谐误差、泄漏、测量协议 | [噪声笔记](NEUTRAL_ATOM_NOISE_QEC.md)；Pulser 1.6.6 噪声文档；门指标说明 | 报告的保真度是否含损失、SPAM 和后选择？ |
| 6. 模拟、编译与纠错 | 连续哈密顿量演化、门电路、可重构连接、syndrome 和逻辑编码 | Browaeys–Lahaye；Bloqade；IBM 纠错课程；Wu；Bluvstein | 模拟量子程序、物理门和逻辑电路各自解决什么问题？知道错误位置为什么有帮助？ |

## 精选资料

### 基础综述

| 资料与版本 | 用途与难度 | 本次阅读范围 |
| --- | --- | --- |
| **许鹏等：《中性原子量子计算研究进展》**，物理学报 68, 030305（2019）；[期刊页 / DOI 10.7498/aps.68.20182133](https://wulixb.iphy.ac.cn/article/doi/10.7498/aps.68.20182133) | 中文入门，先建立平台和术语框架；较早的综述适合学基础 | 期刊摘要、作者与出版信息 |
| **Grimm, Weidemüller & Ovchinnikov, Optical dipole traps for neutral atoms**，Advances in Atomic, Molecular and Optical Physics 42, 95–170（2000）；[arXiv:physics/9902072v1](https://arxiv.org/abs/physics/9902072v1)，[DOI](https://doi.org/10.1016/S1049-250X(08)60186-X) | 光偶极势、光散射、冷却与高斯阱的基础；中级 | v1 日期 1999-02-24；II.1.1–3、III.1.1、IV.1.1 开头，式 (1)–(14)、(36)–(38)；推导与算例见[光镊笔记](NEUTRAL_ATOM_TWEEZERS.md) |
| **Henriet et al., Quantum computing with neutral atoms**，Quantum 4, 327（2020）；[arXiv:2006.12326v2](https://arxiv.org/abs/2006.12326v2)，[正式发表版](https://doi.org/10.22331/q-2020-09-21-327) | 入门到中级，串起模拟计算、数字门和可扩展架构 | v2 摘要与元数据，版本日期 2020-09-18 |
| **Kaufman & Ni, Quantum science with optical tweezer arrays of ultracold atoms and molecules**，Nature Physics 17, 1324–1333（2021）；[期刊页](https://www.nature.com/articles/s41567-021-01357-2)，[NIST 介绍](https://www.nist.gov/publications/quantum-science-optical-tweezer-arrays-ultracold-atoms-and-molecules) | 中级，补光镊、冷却、组装及不同原子/分子平台的物理背景 | 期刊摘要、图目录与机构介绍 |
| **Saffman, Walker & Mølmer, Quantum information with Rydberg atoms**，Rev. Mod. Phys. 82, 2313（2010）；[arXiv:0909.4777v3](https://arxiv.org/abs/0909.4777v3)，[正式发表版](https://doi.org/10.1103/RevModPhys.82.2313) | 进阶基础，适合查里德堡相互作用、门协议及误差机制 | v3 正文 I.1、II.1、III.1、III.2，重点为 Fig. 2、式 (1)、(20)–(28)；版本日期 2010-05-12；解读见[基础笔记](NEUTRAL_ATOM_FOUNDATIONS.md)，其余章节未标作精读 |
| **Browaeys & Lahaye, Many-Body Physics with Individually-Controlled Rydberg Atoms**，Nature Physics 16, 132–142（2020）；[arXiv:2002.07413v1](https://arxiv.org/abs/2002.07413v1)，[正式发表版](https://doi.org/10.1038/s41567-019-0733-z) | 中级，理解里德堡阵列的多体模拟；与数字门路线对照阅读 | v1 摘要与元数据，版本日期 2020-02-18 |

### 代表性实验与纠错研究

| 资料与版本 | 重点看什么 | 与现有研究的关系及阅读范围 |
| --- | --- | --- |
| **Kaufman, Lester & Regal, Cooling a single atom in an optical tweezer to its quantum ground state**，Physical Review X 2, 041014（2012）；[arXiv:1209.2087v1](https://arxiv.org/abs/1209.2087v1)，[正式发表版](https://doi.org/10.1103/PhysRevX.2.041014) | 从偏振梯度冷却到 Raman 边带冷却；通过谱线理解运动基态 | 读 v1 正文与 Fig. 1–3，未读补充材料；v1 日期 2012-09-10，题名以 Laser cooling a neutral atom 开头，与正式题名不同；结果按 v1，见[光镊笔记](NEUTRAL_ATOM_TWEEZERS.md) |
| **Barredo et al., An atom-by-atom assembler of defect-free arbitrary two-dimensional atomic arrays**，Science 354, 1021–1023（2016）；[arXiv:1607.03042v1](https://arxiv.org/abs/1607.03042v1)，[正式发表版](https://doi.org/10.1126/science.aah3778) | 随机装载后，用移动光镊组织出目标阵列；区分平均填充与完整阵列成功 | 读 v1 正文与 Fig. 1–3，未读补充材料；v1 日期 2016-07-11，解读见[光镊笔记](NEUTRAL_ATOM_TWEEZERS.md)。本地规划器不因此成为该实验复现 |
| **Evered et al., High-fidelity parallel entangling gates on a neutral-atom quantum computer**，Nature 622, 268–272（2023）；[开放正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC10567572/)，[预印本入口](https://arxiv.org/abs/2304.05420)，[DOI](https://doi.org/10.1038/s41586-023-06481-y) | 重复门、随机旋转序列、相位校准和误差来源；看清实验评分协议 | 用于学习“怎样证明门做好了”。本次读 benchmark 正文、Fig. 2–3、Extended Data 3/6 及相关 Methods；具体比较见[指标文档](QUANTUM_GATE_METRICS.md) |
| **Wu et al., Erasure conversion for fault-tolerant quantum computing in alkaline earth Rydberg atom arrays**，Nature Communications 13, 4657（2022）；[开放正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC9363413/)，[正式发表版](https://doi.org/10.1038/s41467-022-32094-6) | 理论与数值研究：把可探测衰减转为位置已知的擦除；读清阈值的噪声假设和基线 | 引言、擦除机制、含噪纠错模拟与 Fig. 2–4 相关正文；未精读补充材料；发表 2022-08-09，解读见[噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md) |
| **Bluvstein et al., Logical quantum processor based on reconfigurable atom arrays**，Nature 626, 58–65（2024）；[arXiv:2312.03982v1](https://arxiv.org/abs/2312.03982v1)，[正式发表版](https://doi.org/10.1038/s41586-023-06927-3)，[开放正式正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC10830422/) | 可重构原子阵列怎样连接逻辑编码与电路操作 | 已作为背景关联在[纠错清单](../directions/qec/PAPERS.md)，不重复新增条目。在此前 v1 阅读上，补读正式版 Fig. 2–5 及相关正文，Methods 的相关解码、态评分、滑动筛选、表面码、XEB 与物理比较，以及 Extended Data Fig. 4/7；其余补充材料与 Fig. 6 未逐项精读。v1 日期 2023-12-07，正式版在线发表 2023-12-06；见[实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) |
| **Bausch et al., Learning high-accuracy error decoding for quantum processors**，Nature 635, 834–840（2024）；[开放正式正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11602728/)，[DOI](https://doi.org/10.1038/s41586-024-08148-8) | **超导平台**的神经解码：真实 Sycamore 小码距与 Pauli+ 模拟扩展；重点看强基线、每轮错误率和训练成本 | 正式版在线发表 2024-11-20；读正文、Fig. 1–6 图注、相关 Methods 和 Extended Data 图注，补充架构伪代码尚待逐项阅读。已查公开数据入口与第三方代码，详见[精读笔记](NEURAL_DECODING_ALPHAQUBIT.md)；不新增论文或升级本地实现状态 |

### 教程与可复用代码

这些工具解决的层次不同。链接指向官方维护的入口；实际运行继续使用各方向锁定的版本，网页更新不自动改变本地依赖。

| 教程 / 工具 | 适合做什么 | 使用限制与本地关联 | 本次阅读范围 |
| --- | --- | --- | --- |
| **PennyLane：Neutral-atom quantum computers**，Alvaro Ballon；[教程与 Notebook/Python 下载入口](https://pennylane.ai/demos/tutorial_neutral_atoms) | 用小例子认识单原子驱动、阻塞与 π–2π–π 门协议；入门 | 示例幅度、耦合采用示意数值；正文的部分系数、时间单位与官方 API 不一致，具体见[基础笔记](NEUTRAL_ATOM_FOUNDATIONS.md)；两态示例没有显式传播完整逻辑门 | 编码、光驱动、包络、单比特门、阻塞、受控 Z 的正文与代码，并对照 `rydberg_drive` API；页面发布 2023-05-29、更新 2026-06-18 |
| **Pulser / Pasqal**：[文档](https://docs.pasqal.com/pulser/)、[源码](https://github.com/pasqal-io/Pulser) | 定义原子位置、通道、波形和序列，模拟相互作用及噪声；入门到中级 | 本地[例子](../directions/control/scripts/run_rydberg.py)采用无噪声 MockDevice；已有软件例子不代表实机脉冲已校准，也不替代四能级 IU/TU 模型 | 编程模型、[约定](https://docs.pasqal.com/pulser/conventions/)、[1.6.6 噪声模型](https://docs.pasqal.com/pulser/v1.6.6/noise_model/)；已读驱动、相互作用、基底次序、测量约定及噪声参数/采样/泄漏接口，访问 2026-10-31；未改动本地依赖 |
| **IBM：The repetition code revisited**，[纠错课程](https://quantum.cloud.ibm.com/learning/en/courses/foundations-of-quantum-error-correction/stabilizer-formalism/repetition-code-revisited) | 从重复码理解稳定子、奇偶校验与 syndrome；入门 | 通用教学模型，理想多数表决不能代表完整含噪量子纠错；算例见[噪声与纠错](NEUTRAL_ATOM_NOISE_QEC.md) | 编码、奇偶观测、对易性与 syndrome 表；网页未注明版本，访问 2026-10-31 |
| **Bloqade Analog / QuEra**：[文档](https://queracomputing.github.io/bloqade-analog/latest/)、[源码](https://github.com/QuEraComputing/bloqade-analog) | 表达里德堡模拟程序的几何与波形，连接模拟器和相应硬件接口；中级 | 本次作为学习参考，未接入新实验；这里特指 `bloqade-analog`，安装与迁移按该项目说明 | 首页、功能说明和代码片段 |
| **ARC Alkali Rydberg Calculator**：[文档](https://arc-alkali-rydberg-calculator.readthedocs.io/en/latest/)、[源码](https://github.com/nikolasibalic/ARC-Alkali-Rydberg-Calculator) | 查询/计算原子能级、跃迁及原子对相互作用等参数；中级 | 用来理解物理参数来源；计算时须指定原子、量子数和适用条件，不承担脉冲优化或 RL 训练 | 首页与部分 API；本次未将 ARC 参数替换进既有实验 |
| **QuTiP**：[5.2 系列指标文档源码](https://qutip.readthedocs.io/en/qutip-5.2.x/_modules/qutip/core/metrics.html)、[源码](https://github.com/qutip/qutip) | 密度矩阵、Lindblad 演化和量子通道指标；中级 | 已用于本地[四能级控制](../directions/control/scripts/rydberg_control.py)，当前实现固定 5.3.1；本次查阅的文档版本为 5.2 系列，未变更环境 | `fidelity`、`process_fidelity`、`average_gate_fidelity` 的定义与实现 |

## 把几个核心概念串起来

**光镊（optical tweezer）**用聚焦光场通过原子极化率产生束缚势。中性不意味着不受电磁场作用。**冷却（cooling）**降低运动激发，**装载（loading）**获得原子，**重排（rearrangement）**调整已装载原子的位置，**成像（imaging）**判断占据；这些步骤各有时间和损耗。公式与例子见[光镊笔记](NEUTRAL_ATOM_TWEEZERS.md)，对应 Grimm 选章、Kaufman 2012 与 Barredo 的实验正文。

**逻辑态与辅助态**承担不同任务。数字门可把量子比特编码在长寿命态中，临时激发到里德堡态参与相互作用，再返回逻辑空间；模拟量子程序也可直接用基态/里德堡态组成有效自旋。因而同样写“两个能级”，所代表的计算任务可能不同。本地 CNOT 每原子保留 `|0⟩、|1⟩、|e⟩、|r⟩`，不能把两能级教程直接当成它的完整模型。

按 [Pulser 编程模型](https://docs.pasqal.com/pulser/programming/)采用的一种旋转框架约定，两能级驱动与 van der Waals 相互作用可写成：

```text
H/ℏ = Σ_i [ Ω_i/2 · (exp(−iφ_i)|g_i⟩⟨r_i| + h.c.) − δ_i n_i ]
      + Σ_{i<j} V_ij n_i n_j
n_i = |r_i⟩⟨r_i|，V_ij = C6/(ℏ R_ij^6)  （此处 C6 使用能量×长度^6）
```

`Ω` 是驱动强度，`δ` 是失谐，`φ` 是驱动相位，`R` 是原子距离。如果数据表给的是 `C6/ℏ`，计算 `V` 时不再除一次 ℏ；如果给的是 `C6/h`，转到角频率还差 `2π`。代码还可能同时用 ns、μs 和 μm，必须在输入边界转换。相位符号随约定变化，需要连同基底和哈密顿量一起比较。

**里德堡阻塞（Rydberg blockade）**指强相互作用使双激发偏离共振，从而抑制同时激发；在这个简化模型中可用 `|V|` 与 `|Ω|` 的相对大小建立直觉。它只是门协议的物理机制之一。完成数字门还需要正确的相位、回到逻辑空间以及可接受的噪声与时长。实际耦合可能涉及更多能级或不同相互作用形式，应回到相应原子与协议的模型。

**模拟计算与数字计算**分别从目标哈密顿量演化和门序列出发。学习 Pulser/Bloqade 时，应先说明在模拟什么；学习 CNOT/CZ 时，应明确整个逻辑通道的目标。局部 Z 相位若要在实验中补偿，需要已有的相位控制或参考系更新能力，并说明后续门如何配合；不能只在评分时把相位消掉，就称实际操作已完成。

## 怎样接到已有论文与代码

| 学习问题 | 现有入口 | 可以直接复用的内容 |
| --- | --- | --- |
| 光镊怎样困住、冷却并组织原子 | [光镊冷却与重排笔记](NEUTRAL_ATOM_TWEEZERS.md) | 高斯阱、运动基态、边带比值、储备原子数量和填充概率；论文的比较对象与统计条件 |
| 怎样从公式读懂脉冲与门 | [基础精读笔记](NEUTRAL_ATOM_FOUNDATIONS.md) | π 脉冲与单位、Blackman 面积、集体阻塞、CZ 相位表和已存数值的解释 |
| 两能级驱动、阻塞和单位 | [Pulser 示例](../directions/control/scripts/run_rydberg.py) | 单原子解析布居、两种间距的双原子模拟；作为理解模型的小例子 |
| 脉冲怎样变成完整门 | [四能级模型](../directions/control/scripts/rydberg_control.py)、[完整通道分析](../directions/control/scripts/run_rydberg_gate_objective.py) | 保留辅助态和衰减，分别计算四基态分数、相干门分数与泄漏 |
| 论文指标和基线如何比较 | [里德堡原文与本地对照](../directions/control/RYDBERG_CONTROL_COMPARISON.md)、[指标说明](QUANTUM_GATE_METRICS.md) | 原文 IU/TU 与分段协议表、本地短训练及后续扩展的条件差异 |
| 目标阵列怎样装配 | [重排方向](../directions/rearrangement/README.md)、[MMH](../directions/rearrangement/MINIMAX_COMPARISON.md)、[Tetris](../directions/rearrangement/TETRIS_COMPARISON.md) | 分配、搬运和并行规划；模型损耗与硬件损耗分别解释 |
| 成像如何支持阵列控制 | [成像与读出方向](../directions/imaging-readout/README.md) | 占据检测、光场生成、图像重建的任务区分 |
| 物理噪声怎样连接逻辑错误 | [噪声与纠错笔记](NEUTRAL_ATOM_NOISE_QEC.md)、[Stim 基线](../directions/qec/scripts/run_mwpm.py) | 比较通用 Pauli 电路噪声、泄漏与已知擦除；说明每次实验、每轮和后选择指标 |
| 逻辑实验怎样比较 | [逻辑处理器实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) | 区分相关解码、筛选前后、反馈参考与物理电路估算；本地存储电路尚未对齐该实验 |
| AI 解码收益来自哪里 | [AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md) | 强基线、概率输入、训练和集成预算；每轮错误率与相对改进算例，以及超导到原子平台的迁移条件 |
| 原子丢失怎样进入解码 | [中性原子解码研究](NEUTRAL_ATOM_DECODING.md) | 正式论文 Fig. 2 与 Methods、作者 Zenodo 分析和源码、延迟丢失教程；结果版本与实际阅读范围详列于该页 |
| 连接、调度与逻辑保护 | [编译方向](../directions/compilation/README.md)、[纠错方向](../directions/qec/README.md) | 现有公共算法与逻辑实验入口；离子阱/超导相关工作保留平台标记 |

## 小练习与阅读范围

下面是学习练习建议。前两题的计算和已有数值已写入[基础笔记](NEUTRAL_ATOM_FOUNDATIONS.md)，第三题见指标文档；本次没有新增训练或硬件实验。

1. **单原子：**从共振常量驱动算出 `P_r(t)=sin²(Ωt/2)`，找出 π 脉冲的时间；对照本地 Pulser 例子里的单位和末端插值说明。
2. **双原子：**固定其余条件，把间距加倍。在上述 van der Waals 模型下相互作用变为原来的 `1/64`；预测双激发布居的变化，再看既有例子。
3. **门的相位：**比较理想 CNOT 与输出再加控制位 Z 的 CNOT。两者四基态分数同为 1，完整门分数不同；推导见[指标文档](QUANTUM_GATE_METRICS.md)。
4. **读一张实验图：**在 Evered 的 Fig. 3 中找输入制备、重复序列、读出量、拟合方式和误差条，写出这个实验能够支持的结论。
5. **读一张训练表：**在本地里德堡报告首部找原文 IU/TU 的预算和本地预算，列出仍无法直接比较的条件。
6. **光镊与运动：**沿用[光镊笔记](NEUTRAL_ATOM_TWEEZERS.md)的参数，比较 10 μK 与径向、轴向能级间隔；解释为什么低于阱深的温度仍不保证运动基态。
7. **阵列与概率：**25 个位置各以 96% 概率独立填好，整阵列成功率是多少？储备区平均有 50 个原子，为什么不保证每次都能填满 50 个目标？笔记附计算结果及标准库代码。
8. **错误与信息：**为什么相位变化可能不改变计算基布居？三个独立位翻转率均为 1% 时，理想重复码的失败率是多少？[噪声与纠错笔记](NEUTRAL_ATOM_NOISE_QEC.md)附推导与输出。
9. **后选择：**10,000 次实验只保留 2,000 次，其中 20 次错误，怎样同时报告条件错误率与保留代价？为什么不能据此把未保留的实验全部算作逻辑错误？见噪声笔记的计数例子。
10. **读实际实验：**为什么两个态的 XX、ZZ 相同，Bell 保真度仍可能不同？为什么不能把单组保留率直接配给两组平均的 XEB？[逻辑实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md)附例子与原文位置。
11. **读神经解码结果：**25 轮后实验错误率为 10%，为什么每轮错误率不能直接用 10% 除以 25？为什么要与相关匹配和张量网络比较？[AlphaQubit 精读](NEURAL_DECODING_ALPHAQUBIT.md)附公式、输出与原文基线。

光镊、冷却、重排、驱动、门相位以及噪声与纠错的入门讲解已有配套算例；运动和成像误差如何定量传递到具体门及逻辑电路，仍须结合相应实验另作分析。基础综述中尚只读摘要的条目继续保留原阅读范围。原论文训练配置、基线协议和预算等缺项仍集中在[实现问题记录](IMPLEMENTATION_ISSUES.md)，本次学习笔记不改变其完成状态。
