# Quantum Paper Lab · AI × 量子计算知识库

按研究问题查论文，沿同一条目找到原文、阅读笔记、仿真源码和指标。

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
| 某一方向有哪些论文，用了哪些方法？ | [AI × 量子计算逐篇书目](research/quantum-paper-lab/docs/AI_QUANTUM_PAPERS.md)收录 101 篇，其中 73 篇直接研究交叉问题，28 篇提供基线、平台或相邻研究背景。 |
| 某个实验用哪个脚本启动？ | [实验清单](research/quantum-paper-lab/catalog/experiments.json)列出实验 ID、方向和入口脚本，可按下方命令查询。 |
| 某个结果用的是什么指标和预算？ | [运行索引](research/quantum-paper-lab/catalog/runs.json)中的路径相对于研究目录。每条记录可追到指标文件和对应研究报告。 |
| AI 怎么按主题检索？ | [Agent 指南](research/quantum-paper-lab/docs/AGENT_GUIDE.md)解释主题别名、稳定 ID、文档与实验之间的关联。[机器可读索引](research/quantum-paper-lab/catalog/knowledge.json)支持按任务查询。 |
| 腔量子电动力学与量子网络从哪里读起？ | [Kimble 书目](research/quantum-paper-lab/docs/KIMBLE_BIBLIOGRAPHY.md)与[阅读索引](research/quantum-paper-lab/docs/KIMBLE_READING_INDEX.md)分别列出版记录和已有笔记。[Kimble 全文清单](research/quantum-paper-lab/references/kimble/FULLTEXT_STATUS.md)可按中文主题词找到馆藏主文。 |

## 查找和运行

从仓库根目录运行以下命令，可列出登记的实验入口。

```sh
cd research/quantum-paper-lab
python3 scripts/run_experiment.py --list
```

例如，查找直接研究神经解码的论文及其收录理由：

```sh
jq -r '.topics[] | select(.id=="ai-quantum-papers") | .relations[] | select(.task_ids | index("neural-decoding")) | [.id,.reason] | @tsv' catalog/knowledge.json
```

## 公开范围

此版本收录整理后的书目、阅读笔记、原创分析、仿真适配代码、测试、已登记运行的指标和第三方许可说明。历史报告中提及的本地模型、原始日志、论文全文和实验数据，可用性见各条目的原始出处。需要外部依赖的实验请按对应方向的 README 和 THIRD_PARTY.md 取得指定版本。运行记录里的机器路径已改为相对位置或通用占位符。
