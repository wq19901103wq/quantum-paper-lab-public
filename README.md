# Quantum Paper Lab · AI × 量子计算知识库

从一个具体问题开始读。相机拍到亮点，怎样知道哪些原子要搬？量子电路怎样从样本学习分类？一颗光子又怎样把信息送到远处的原子？

![三条阅读路线分别追踪测量记录怎样变成控制动作、经典样本怎样经过量子电路得到预测，以及原子态怎样借光子传到远端。](research/quantum-paper-lab/docs/assets/research-reading-map.svg)

[看五个实验方向怎样衔接](research/quantum-paper-lab/docs/RESEARCH_MAP.md) · [看量子机器学习论文](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md#量子机器学习) · [沿 Kimble 时间线读光与原子](research/quantum-paper-lab/docs/KIMBLE_VISUAL_GUIDE.md)

**找论文**可[按自己的问题找原文、章节和代码](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md#按问题找材料)。133 篇交叉书目中，102 篇直接研究 AI 与量子问题，31 篇提供背景。**找代码**可从下表直接打开 Python 文件。书目中有 38 篇进入实现登记，登记表逐项说明已运行部分和仍缺的条件。[逐篇书目](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md) · [实现登记](research/quantum-paper-lab/PAPERS.md) · [完整文档导航](research/quantum-paper-lab/docs/README.md)

## 仿真复现进展

五个方向共登记 47 篇论文、175 条运行记录。实现登记与上方专题书目的范围不同。按论文整体判定，[Bravyi–Kitaev 魔态蒸馏](research/quantum-paper-lab/directions/qec/BRAVYI_KITAEV_COMPARISON.md)已达标。其余工作按图表和单项仿真分别记录，见[复算示例](research/quantum-paper-lab/docs/REPRODUCTION_DIAGNOSIS.md)。

[强化学习控制量子纠错图 5c](research/quantum-paper-lab/directions/qec/SIVAK_EMBEDDED_COMPARISON.md)仍为部分复现。码距由 13 增至 15 时，整码学习速度按论文式（8）从原图重算约下降 5.54%，本地下降 2.64%。在直接更新条件一致的 467 对门上，局部超额错误率的衰减速度只相差约 0.35%。[从保存的计数和门率复算](SYNC_SCOPE.md#图-5c-的局部条件对照)无需重新训练。

[整码与局部对照图](research/quantum-paper-lab/directions/qec/results/rl-qec-embedded-20261214/changes.png) · [配对区域](research/quantum-paper-lab/directions/qec/results/rl-qec-embedded-20261214/region.png) · [分析代码](research/quantum-paper-lab/directions/qec/scripts/sivak_embedded_analysis.py)

## 论文算法源码

| 研究问题 | 直接看 Python 实现 | 和论文的对照 |
| --- | --- | --- |
| 如何把原子分配到目标位点？ | [MMH 两阶段匹配](research/quantum-paper-lab/directions/rearrangement/scripts/assignment.py)先最小化最长搬运距离，再最小化距离平方和。 | [原子重排仿真](research/quantum-paper-lab/directions/rearrangement/MINIMAX_COMPARISON.md) |
| 如何从测量记录判断逻辑错误？ | [AlphaQubit 解码器](research/quantum-paper-lab/directions/qec/scripts/alphaqubit_model.py)按论文方法和补充材料，用 PyTorch 实现循环 Transformer。 | [网络结构、训练预算与结果](research/quantum-paper-lab/directions/qec/ALPHAQUBIT_COMPARISON.md) |
| 如何根据连续测量反馈调节量子态？ | [循环 PPO 控制器](research/quantum-paper-lab/directions/control/scripts/measurement_ppo.py)基于 PureJaxRL 适配连续动作策略和训练过程。 | [反馈控制与态制备实验](research/quantum-paper-lab/directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md) |
| 如何从荧光图像判断原子占据？ | [原子图像读出基线](research/quantum-paper-lab/directions/imaging-readout/scripts/atom_detection.py)在本地高斯成像模型上实现区域积分、反卷积与拟合。 | [成像模型、作者模拟器与读出误差](research/quantum-paper-lab/directions/imaging-readout/ATOM_DETECTION_COMPARISON.md) |
| 如何为量子电路选择编译步骤？ | [自适应编译](research/quantum-paper-lab/directions/compilation/scripts/adaptive_compilation.py)将电路编码为图，用 GINE 提取特征，并接入作者的编译操作。 | [策略、基线与评估条件](research/quantum-paper-lab/directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md) |

浏览其余实现可从[五个方向的源码索引](research/quantum-paper-lab/docs/CODE_INDEX.md)进入，按文件名、函数名或类名查找。按论文查已运行的部分和仍缺的条件，见[逐篇实现登记](research/quantum-paper-lab/PAPERS.md)。

## 论文和运行记录

| 我想找什么 | 从哪里开始 |
| --- | --- |
| 某一方向有哪些论文，用了哪些方法？ | [AI × 量子计算逐篇书目](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md)按研究任务列出论文、方法、来源和阅读范围。 |
| 解码赶得上下一次纠错反馈吗？ | [一次提问读多篇论文](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md#一次提问读多篇论文)并排看条件门、连续纠错轮和 GPU 推理的计时。 |
| 某个实验用哪个脚本启动？ | [实验清单](research/quantum-paper-lab/catalog/experiments.json)列出实验 ID、方向和入口脚本，可按下方命令查询。 |
| 某个结果用的是什么指标和预算？ | [运行索引](research/quantum-paper-lab/catalog/runs.json)中的路径相对于研究目录。每条记录可追到指标文件和对应研究报告。 |
| 换一台器件，自动调参还有效吗？ | [跨器件双量子点粗调](research/quantum-paper-lab/docs/CROSS_DEVICE_DOT_TUNING.md)列出两台器件的结果、判定方法及作者源码入口。 |
| 相位翻转更多时，表面码的比特应该加在哪里？ | [三种噪声下的晶格改动](research/quantum-paper-lab/docs/NOISE_ADAPTED_SURFACE_CODES.md#三种噪声下怎样加比特)对照随机加比特、学习选位置与局部噪声热点。 |
| 训练置信传播的权重能少解错多少？ | [对照同一码和噪声下的失败率](research/quantum-paper-lab/docs/NEURAL_BELIEF_PROPAGATION.md#同一码和噪声下少错多少)，看哪些错误减少、哪些更难发现。 |
| 自动实验、量子纠错和神经解码还缺哪些答案？ | [核心主题内容盘点](research/quantum-paper-lab/docs/CORE_TOPIC_COVERAGE.md)列出已有结果、仅有摘要的条目，以及噪声与实验条件上的缺口。 |
| 查论文和做复现，哪些经验值得下次沿用？ | [实践笔记与原案例](research/quantum-paper-lab/docs/RESEARCH_PRACTICE.md) · [暗图成像问题的四次联网对照](research/quantum-paper-lab/docs/GPT_LOW_CLUE_COMPARISON.md) |
| 这套知识库参考了哪些做法？ | [五个公开知识库的组织与内容对比](research/quantum-paper-lab/docs/KNOWLEDGE_BASE_DESIGN.md)用实际条目说明怎样找概念、论文原图、代码与可比较的运行。 |
| AI 怎么按主题检索？ | [Agent 指南](research/quantum-paper-lab/docs/AGENT_GUIDE.md)解释主题别名、稳定 ID、文档与实验之间的关联。[机器可读索引](research/quantum-paper-lab/catalog/knowledge.json)支持按任务查询。 |
| 腔量子电动力学与量子网络从哪里读起？ | [Kimble 书目](research/quantum-paper-lab/docs/KIMBLE_BIBLIOGRAPHY.md)与[阅读索引](research/quantum-paper-lab/docs/KIMBLE_READING_INDEX.md)分别列出版记录和已有笔记。[Kimble 全文清单](research/quantum-paper-lab/references/kimble/FULLTEXT_STATUS.md)可按中文主题词找到馆藏主文。 |

## 查找和运行

从仓库根目录运行以下命令，可按问题找论文或列出登记的实验入口。

```sh
cd research/quantum-paper-lab
python3 scripts/find_papers.py 'AlphaQubit 的大码距是芯片实测还是模拟？' --limit 1
python3 scripts/run_experiment.py --list
```

例如，查找直接研究神经解码的论文及其收录理由：

```sh
jq -r '.topics[] | select(.id=="ai-quantum-papers") | .relations[] | select(.task_ids | index("neural-decoding")) | [.id,.reason] | @tsv' catalog/knowledge.json
```

## 公开范围

此版本收录整理后的书目、阅读笔记、原创分析、仿真适配代码、测试、已登记运行的指标和第三方许可说明。随附复算所需且获准再发布的图表和数据。私人信息、第三方整仓源码、模型权重、原始日志和论文全文不随本版发布。需要外部依赖的实验请按对应方向的 README 和 THIRD_PARTY.md 取得指定版本。运行记录里的机器路径已改为相对位置或通用占位符。
