# 参考论文与收录范围

整理于 2026-10-23。各论文出处见下表。

原始清单共 24 条，保留溯源；其中 4 篇学位论文按用户要求排除主看板，其余 20 篇入选。看板另补充 4 篇研究论文，共 24 篇。核对分为标题/摘要、相关正文与待核对，不代表全文评审或复现。10 条短摘要摘录用于离线筛选回归。[本轮原文核对记录](original-verification.md)说明证据与局限。

![最初的参考清单怎样进入看板？ 初始题录，保存原始来源以便回查 → 按收录范围筛选，学位论文另留溯源，研究论文继续核对 → 加入补充研究，按主题和已有材料记录纳入依据 → 整理阅读入口，注明只读摘要、读过正文或仍待核对。](figures/readme.svg)

## 订阅入口

| 来源 | 当前接入状态 | 用途 |
| --- | --- | --- |
| arXiv quant-ph、physics.atom-ph、physics.optics、cond-mat.quant-gas | 已实现 RSS / API 抓取 | 日常新稿；跨分类按 arXiv ID 去重 |
| PRL / PRApplied、Nature 系列、Quantum、MLST、AAAI、QCE、DATE | 参考书目来源，尚未实现出版社新刊自动抓取 | 补足正式发表版本与仅会议/期刊发表的论文 |
| 学位论文库 | 不收录主看板 | 仅保留初始清单中的 4 条溯源记录 |

自动实验、纠错与神经解码继续作为主线。新增 AI 原子重排/光镊、AI 态读出；按参考页对 AtomFlow 的重视程度，默认另收录中性原子平台工程并标为“非 AI”，可用 `include_platform_engineering: false` 关闭。

## 参考目录

| # | 文献与方向 | 核对范围与注意事项 |
| --- | --- | --- |
| 1 | [Reinforcement learning in cold atom experiments](https://www.nature.com/articles/s41467-024-52775-8)<br>自动实验与校准 | 已核对一手来源标题与摘要。真实 MOT 反馈控制；仿真训练迁移到实验，并考察扰动适应。 |
| 2 | [Creation of a tweezer array for cold atoms utilizing a generative neural network](https://arxiv.org/abs/2401.06014)<br>AI 原子重排与光镊生成 | 已核对一手来源标题与摘要。真实锶原子装载；arXiv 分类为 physics.optics、physics.atom-ph，单抓 quant-ph 会漏检。 |
| 3 | [Neural-Network-Assisted Bayesian Qubit Readout at the Single-Photon Level for Scalable Atomic Quantum Processors](https://journals.aps.org/prl/abstract/10.1103/y222-kfxl)<br>AI 量子读出与成像 | 已核对一手来源标题与摘要。单参考态校准；神经网络加速贝叶斯荧光读出。属于态读出，不是纠错 syndrome 解码。PRL 137, 013601 (2026)。 |
| 4 | [Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning](https://arxiv.org/abs/2605.04628)<br>量子控制与编译 | 已核对一手来源标题与摘要。摘要明确为理论门控制研究；数值保真度不能当作真实硬件闭环结果。 |
| 5 | [Deep Reinforcement Learning for Individual Atomic Control and Cooling](https://arxiv.org/abs/2606.30765)<br>自动实验与校准 | 已核对一手来源标题与摘要。腔内单原子实时反馈；仿真训练后迁移实验并在线微调，不是大规模阵列演示。 |
| 6 | [Magnetic field regression using artificial neural networks for cold atom experiments](https://arxiv.org/abs/2305.18822)<br>自动实验与校准 | 已核对一手来源标题与摘要。参考页误链到 2401.06014，此处更正。期刊 DOI: 10.1088/1674-1056/ad0cc8；通过外围磁场预测中心场，用于 Er 冷原子装置。 |
| 7 | [Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments](https://arxiv.org/abs/2312.13397)<br>自动实验与校准 | 已核对一手来源标题与摘要。九种优化方法在真实 Rb molasses 上比较，10/18 个可调参数；MLST 2024，arXiv 首投 2023。 |
| 8 | [Deep learning for optical tweezers](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013)<br>背景综述 | 已核对一手来源标题与摘要；相关章节尚未逐项核对。涵盖光镊设计、校准、跟踪与控制的深度学习综述，对象从原子到生物细胞。作为背景阅读保留；其中各项结果需回到对应研究原文，不能全部归为中性原子量子计算验证。 |
| 9 | [Quantum control methods for neutral atoms](https://kups.ub.uni-koeln.de/80227/)<br>背景学位论文 | 学位论文，已排除主看板；未继续核对正文。Juhi Singh，Cologne，2026；用于拓展参考文献。 |
| 10 | [Automated optimization, learning and control for cold atom platforms](https://kups.ub.uni-koeln.de/79363/)<br>背景学位论文 | 学位论文，已排除主看板；未继续核对正文。Martino Calzavara，Cologne，2025；用于拓展参考文献。 |
| 11 | [Systems and Methods for Generating Large Arrays of Optical Traps in Neutral Atom Array Quantum Processors](https://uwspace.uwaterloo.ca/items/8144a1d6-91df-4f6c-88c1-dde8f558f0a2)<br>中性原子平台工程（非 AI） | 学位论文，已排除主看板；未继续核对正文。Soroush Khoubyarian，Waterloo，2025；参考页描述 PID 闭环，不等于机器学习。 |
| 12 | [A Guide to Rearranging Neutral Atoms](https://epub.ub.uni-muenchen.de/135506/2/A_guide_to_rearranging_neutral_atoms.pdf)<br>背景学位论文 | 学位论文，已排除主看板；未继续核对正文。Sascha Benz，LMU，2026；参考页描述完整重排系统与误差仿真，不宜称作 AI 系统综述。 |
| 13 | [AI-Enabled Rapid Assembly of Thousands of Defect-Free Neutral Atom Arrays with Constant-time-overhead](https://arxiv.org/abs/2412.14647)<br>AI 原子重排与光镊生成 | 已核对一手来源标题与摘要。PRL 135, 060602 (2025)，DOI 10.1103/2ym8-vs82；真实二维/三维无缺陷阵列，2024 原子、约 60 ms 组装。 |
| 14 | [Towards Real-Time Neutral Atom Array Assembly via Unsupervised Hologram Generation and Path Optimization](https://ojs.aaai.org/index.php/AAAI/article/view/39967)<br>AI 原子重排与光镊生成 | 已核对一手来源标题与摘要。AAAI 2026；最长路径目标与自监督 Fourier U-Net 全息图生成；摘要算法实验不自动等于真实原子演示。 |
| 15 | [An Algorithm for Fast Assembling Large-Scale Defect-Free Atom Arrays](https://arxiv.org/abs/2604.08669)<br>AI 原子重排与光镊生成 | 已核对一手来源标题与摘要。GNN + auction decoder；约 5 ms 是规划推理，约 0.5 ms 是势场生成；不能表述成已完成一万原子的真实实验。 |
| 16 | [Machine learning-enhanced optical tweezers for defect-free rearrangement](https://arxiv.org/abs/2401.04893)<br>AI 原子重排与光镊生成 | 已核对一手来源标题与摘要。PPO 求重排路径；需要从全文确认实验环境和对比条件。 |
| 17 | [Rearrangement of Single Atoms by Solving Assignment Problems via Convolutional Neural Network](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)<br>AI 原子重排与光镊生成 | 已核对原文相关方法与结果（§3–5，表1–2）。监督 CNN 拟合 assignment 最优解，仅计算数据集评估。21×21 网格的单位置准确率为 97.24%，整阵列无缺陷预测率仅 4.45%；速度对比使用不同硬件。缺少真实原子验证，作为探索性方法保留，未列重点。 |
| 18 | [Logical quantum processor based on reconfigurable atom arrays](https://www.nature.com/articles/s41586-023-06927-3)<br>量子纠错背景 | 已核对原文相关实验与局限（纠错解码、图3–5及后选择）。真实可重构原子阵列，演示最多 48 个逻辑量子比特电路。相关匹配解码和错误检测后选择提升结果，但保真度提升有样本丢弃代价；属于逻辑处理器背景，不是神经解码，也不代表持续纠错长计算已全部实现。 |
| 19 | [AtomFlow: An End-to-End FPGA-Based Control Architecture for Neutral Atom Quantum Computers](https://arxiv.org/abs/2607.11490)<br>中性原子平台工程（非 AI） | 已核对一手来源标题与摘要。参考页标为 VERY IMPORTANT；成像与重排同一 FPGA，16×16 评估端到端 25.3 ms、首条移动指令 4 ms；硬件测试不自动代表真实原子演示。 |
| 20 | [Comparison of Atom Detection Algorithms for Neutral Atom Quantum Computing](https://arxiv.org/abs/2409.16856)<br>中性原子平台工程（非 AI） | 已核对原文相关方法与结果（§IV–VI，表I）。在经过验证的成像模型生成的模拟图像上比较算法：Gauss–Newton 精度最佳，ROI 最快但精度较弱。这里的 RL 指 Richardson–Lucy 反卷积，不是强化学习；GPU/FPGA 部署为未来工作。属于非 AI 算法基线。 |
| 21 | [Efficient Image Reconstruction Architecture for Neutral Atom Quantum Computing](https://arxiv.org/abs/2603.03149)<br>中性原子平台工程（非 AI） | 已核对一手来源标题与摘要。DATE 2026；115 μs 是 256×256 图像、10×10 阵列的图像处理时间；基线不同，加速倍数不同。 |
| 22 | [Accelerating the Assembly of Defect-Free Atomic Arrays with Maximum Parallelisms](https://doi.org/10.1103/PhysRevApplied.19.054032)<br>中性原子平台工程（非 AI） | 已核对原文相关方法与结果（§II–IV，表1）。Tetris 算法结合 FPGA 流水线与多光镊并行控制。系统用随机占据输入做 FPGA 在环测试，并实际生成移动光镊；相机延迟另行实测后注入，未进行真实原子捕获与成像。不能把耗时扩展结果当作已完成千原子组装。 |
| 23 | [Design of an FPGA-Based Neutral Atom Rearrangement Accelerator for Quantum Computing](https://arxiv.org/abs/2411.12401)<br>中性原子平台工程（非 AI） | 已核对一手来源标题与摘要。arXiv 2024 / DATE 2025；约 1 μs 是 FPGA 规划计算，50×50 初始到 30×30 目标，不是物理移动总时间。 |
| 24 | [Rapid parallel atomic array assembly method via reduced path-planning algorithm](https://opg.optica.org/oe/fulltext.cfm?uri=oe-33-24-50034)<br>中性原子平台工程（非 AI） | 仅参考页资料；正文入口受限，仍待核对原文。Optics Express 2025 的 reduced path-planning 方法。正文入口受限，参考页中的组装规模、步数及实验条件尚未独立确认；仅保留为待核对线索，未列重点。 |

## 读结果时的边界

- 神经网络荧光态读出与量子纠错 syndrome 解码分开标注；auction decoder 也不是纠错解码。
- 组装总耗时、规划推理耗时、势场/全息图生成耗时、成像耗时分别比较；60 ms、5 ms、115 μs 不能直接排名。
- 真实原子实验、FPGA 硬件测试、数值仿真和理论结果分别解读；摘要中的“experiment”不保证是真实原子实验。
- 磁场回归论文链接已从误指的 2401.06014 更正为 2305.18822；AI 并行组装保留参考页标题别名。
- 软件页的“Ising1.5”“白泽？”信息不足，未认定为可用工具。其 [Quantum 框架链接](https://quantum-journal.org/papers/q-2026-07-29-2177/)待核对，未作为已接入工具。
