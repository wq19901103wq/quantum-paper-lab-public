# 原文核对与筛选记录

整理日期：2026-10-23。初始清单保留 24 条用于溯源；按用户要求，4 篇学位论文不再进入看板，也不继续核对正文。其余 20 篇加上 4 篇补充研究，看板共 24 篇。本记录说明本轮处理的原待确认条目与新增论文；相关正文核对不等于全文评审或复现实验。

![一条论文描述怎样回到原文核实？ 找到一手入口，确定题名、版本和可读范围 → 定位章节或表，区分实际输入、仿真、设备测试与未来工作 → 核对方法及指标，保留分母、样本和可比条件 → 调整筛选说明，写明已确认内容与尚缺材料。](figures/original-verification.svg)

## 原待确认条目

| 论文与一手入口 | 核对范围 | 结果与筛选处理 |
| --- | --- | --- |
| [Rearrangement of Single Atoms by Solving Assignment Problems via Convolutional Neural Network](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)；DOI 10.3390/app14177877 | §3–5、表1–2；PDF 第10页（印刷页9）表格已渲染核对 | 监督 CNN 拟合 assignment 最优解，使用计算数据集，无真实原子实验。21×21 网格单位置准确率 97.24%，整阵列无缺陷率 4.45%；10×10、13×13 的后者分别为 87.85%、68.54%。速度对比硬件不同，不能泛化为公平通用加速。保留为探索性方法，未列重点。 |
| [Comparison of Atom Detection Algorithms for Neutral Atom Quantum Computing](https://arxiv.org/html/2409.16856)；DOI 10.1109/QCE60285.2024.00124 | §IV–VI、表I | 使用经验证成像模型生成的模拟荧光图像，非真实原子检测实验；Gauss–Newton 精度较好，ROI 较快但精度弱。RL 在文中指 Richardson–Lucy 反卷积，不能当作强化学习。GPU/FPGA 部署属于未来工作。作为非 AI 算法基线保留。 |
| [Accelerating the Assembly of Defect-Free Atomic Arrays with Maximum Parallelisms](https://arxiv.org/html/2210.10364)；[正式版 DOI](https://doi.org/10.1103/PhysRevApplied.19.054032) | §II–IV、表1 | Tetris 算法、FPGA 流水及 AOD 移动光镊表征；随机占据输入做 FPGA 在环测试，不含真实原子捕获与成像。相机延迟另测后注入，移动速度由设定换算。保留为平台工程参考，明确硬件测试与真实原子组装的边界。 |
| [Logical quantum processor based on reconfigurable atom arrays](https://www.nature.com/articles/s41586-023-06927-3) | 纠错解码正文、图3–5、后选择相关结果 | 真实中性原子逻辑电路实验，最多 48 个逻辑量子比特。相关匹配解码并非神经解码；错误检测后选择存在样本丢弃开销，不能表述为持续容错长计算已全部实现。保留为逻辑处理器背景。Nature 卷期年份为2024，在线发表日为2023-12-06。 |
| [Deep learning for optical tweezers](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013) | 一手标题、摘要与引言；相关章节尚未逐项核对 | 综述涉及从原子到生物细胞的光镊应用。保留为背景阅读，不能把其中所有结果当作中性原子量子计算的验证。标为“背景综述（摘要核对）”。 |
| [Rapid parallel atomic array assembly method via reduced path-planning algorithm](https://opg.optica.org/oe/fulltext.cfm?uri=oe-33-24-50034) | 正文入口受限，未完成原文核对 | 保留待核对线索，未列重点；已撤去未经独立确认的原子数量、步数与实验条件表述。不能用参考页转述代替一手证据。 |

本轮原待确认的 10 条：4 条相关正文已核对，1 条确认到摘要/引言，1 条正文受限，4 条学位论文按要求排除。其余原清单条目的既有摘要核对状态不升级为正文核对。

## 用户点名补收

[Reinforcement learning control of quantum error correction](https://www.nature.com/articles/s41586-026-10759-2)（Nature 655, 879–884，2026-07-08；[arXiv 正文](https://arxiv.org/html/2511.08493)，首投2025-11-11，v4为2026-06-19）已补收并列为重点。

- 已核对 RL 微调、漂移控制、实时性与扩展相关正文。Google Willow 的 d5/d7 surface code 与 d5 color code 量子存储实验，用纠错检测事件反馈调整物理控制参数，核心是强化学习控制。
- 常规校准后逻辑错误率进一步降低约20%。注入漂移实验中，逻辑错误率波动的标准差改善2.4倍；联合 decoder steering 后才达3.5倍，不能混为一个结果。
- 实验每 shot 重置并执行短逻辑任务；不中断长计算的控制演示是 d3 仿真，d15 近4万参数的扩展也是仿真。decoder steering 依赖逻辑错误率估计，其实时扩展仍有限制。

其他 3 篇补充为 AlphaQubit、Rethink the Role of Neural Decoders、GraphQEC。当前 24 篇 = 原清单入选20篇 + 补充4篇。

## 排除的学位论文

| 原清单条目 | 溯源入口 |
| --- | --- |
| Quantum control methods for neutral atoms | https://kups.ub.uni-koeln.de/80227/ |
| Automated optimization, learning and control for cold atom platforms | https://kups.ub.uni-koeln.de/79363/ |
| Systems and Methods for Generating Large Arrays of Optical Traps in Neutral Atom Array Quantum Processors | https://uwspace.uwaterloo.ca/items/8144a1d6-91df-4f6c-88c1-dde8f558f0a2 |
| A Guide to Rearranging Neutral Atoms | https://epub.ub.uni-muenchen.de/135506/2/A_guide_to_rearranging_neutral_atoms.pdf |

## 逐篇质量筛选结论

现有 24 篇的阅读取舍、入选依据及证据局限见 [逐篇筛选表](quality-screening.md)，并已同步到看板列表与详情。仅复用既有核对材料，不把摘要核对升级为正文核对。

## 后续获取的筛选边界

学位论文不收录。自动抓取依据标题及元数据中明确的学位文献声明排除，缺少类型信息时仍可能漏判。普通研究论文只是引用或基于学位工作，不据此自动排除。

重点关注结合主题相关性、方法与基线、实验或数据依据判断；理论、仿真、预印本逐篇标清证据与限制，不用期刊名或关键词命中冒充质量结论。自动获取的新候选标为“自动初筛 · 待人工核对”，给出匹配依据、摘要原句与证据局限；初筛边界见 [筛选说明](quality-screening.md)。
