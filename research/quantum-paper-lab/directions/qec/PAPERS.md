# 纠错与神经解码：逐篇实现状态

17 项运行记录；完整复现 0 篇。共享基线运行不代表论文方法已实现。

![纠错与神经解码的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`0c04ab41242a3a665f7cf82e8368cfd2652442ace7d52a0830a988a951c016ca`

## Learning high-accuracy error decoding for quantum processors

[论文](https://www.nature.com/articles/s41586-024-08148-8) · `alphaqubit`

平台：超导量子比特；可迁移解码思路。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。作者d3、25轮Pauli+数据前缀及完整scaling尺寸网络；1024步短训练测试507/2048错，LEPR为1.34834%/轮。仅完成短预算重建训练，未复现原主结果。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [AlphaQubit公开Pauli+短预算训练](results/alphaqubit-diagnostic-20261102/metrics.json)：原d3、25轮数据前缀，完整尺寸循环Transformer训练1024步；测试507/2048错。 限制：无原SI1000预训练和完整Pauli+微调；全零预测仅本地参照，原MWPM-Corr基线尚缺。

可复用源码：

- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：可参考表面码电路、探测事件与模拟样本生成，帮助理解神经解码器的数据输入；不包含 AlphaQubit 的循环 Transformer 或真实处理器训练数据。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：公开Pauli+ TFRecord数据；按Methods与ED8重建循环Transformer；复用Google Lion优化器。

缺少的条件：原网络源码及预训练权重未取得；SI1000预训练、原Pauli+预算、d5–11、相关MWPM与模拟读出基线尚缺；部分网络算子和辅助目标掩蔽为本地补全。 公开GCS清单仅含数据；已审阅第三方同名复现，其Pauli+实际为简化Stim噪声，不能补作原基线。

比较方式与限制：主指标为LEPR，保留shot错误率；短预算从零训练不代替原预训练/微调。公开数据可取得，不能继续记为数据未公开。

来源与版本：

- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Input representation；Syndrome transformer；Readout network
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Quantum error correction on current quantum devices；Finetuning
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Quantum error correction on current quantum devices
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Decoding at higher distances；Termination
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Generalization to a streaming decoder；Utility beyond error correction
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Combining different datasets；Ensembling
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Discussion and conclusion；Decoding speed
- [Nature 正式 HTML，2024-11-20，DOI 10.1038/s41586-024-08148-8](https://www.nature.com/articles/s41586-024-08148-8)：Data availability；Code availability

## Rethink the Role of Neural Decoders in Quantum Error Correction

[论文](https://arxiv.org/abs/2605.12046) · `arxiv:2605.12046`

平台：跨平台稳定子码；含 Sycamore 数据。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。历史简化模型不能确认论文data-first或量化结论。已转用作者五类网络并完成接口和训练适配测试；d3/10万MLP三种子最终LER为1.778%–1.794%，同批MWPM为1.590%。d3/50万三种子各100轮均完成，最终1.522/1.504/1.522%，平均1.516%；三个配对比较经Holm调整后均未达0.05显著性水平，尚不能确认稳定优势。与10万点相比数据和计算量同时增加，不能单独归因于数据规模；完整网格与量化未完成。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [历史简化神经解码器参考运行](results/local-neural-decoders/metrics.json)：Stim 表面码 Z-memory 数据上四类神经解码器的数据规模扫描：本次 MLP 的测试 LER 随训练集增加而下降；最大集为 49/8000 个错误，同集 MWPM 为 61/8000。区间重叠，缺少配对统计和多种子重复，未确定稳定优势；其他架构误差仍较高，W8/W4 权重量化探针不能判断原文低比特结论。 限制：历史网络与作者结构不同，噪声仅 after-Clifford；原文最小训练集为 1e5，不能一概称为 1e6–1e7。旧 PTQ 量化轴错误且没有激活量化；采样为 OS 熵，未保存原始样本、权重或配对预测。GNN、QAT/剪枝和 Sycamore 未纳入此运行。
- [作者神经解码器 d3/10万 MLP 三种子](results/author-neural-d3-100k-20261102/metrics.json)：d3、10万训练样本、MLP三种子各100轮；seeds 17/29/43最终LER为1.784/1.794/1.778%，同批MWPM 1.590%，三种子均较差。 限制：仅MLP一个网格点；其余四模型、更大码距/数据量、QAT与Sycamore未做；MWPM为本地同数据参照。
- [作者神经解码器 d3/50万 MLP 三种子](results/author-neural-d3-500k-20261102/metrics.json)：三种子各100轮；seeds 17/29/43最终LER为1.522/1.504/1.522%，平均1.516%，同批MWPM 1.590%；三个配对比较的Holm调整p均>0.05，尚不能确认稳定优势。 限制：仅d3、MLP、ratio=.5一个原网格点；三种子共用50,000条final数据。相比10万点同时增加数据与计算量，不能单独归因于数据规模。完整网格、QAT/PTQ/剪枝与Sycamore仍缺。

可复用源码：

- [神经解码器基准作者实现](https://github.com/GrahamYan/QEC-neural-decoder-benchmark)（作者源码；许可：未声明）：ICML 2026 官方页面 Software 链接；包含五类网络、训练、量化与剪枝。
- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：可用于生成稳定子纠错电路的测试样本，为比较解码准确率准备输入；不包含本文的五类神经网络、量化或 FPGA 部署实现。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：已取得 ICML 2026 官方论文页所链接的作者工程，固定 aeca633b4c30022193dfe1b18a41e860d3496b87；五类原网络和训练循环的小样本运行完成，新增断点续训入口。旧简化模型结果独立保留。

缺少的条件：已完成d3、MLP、ratio=.5、10万和50万样本两个网格点的三种子训练，每种子100轮；其余数据规模、d5/7/9及CNN/TCN/Transformer/GNN完整训练仍缺。QAT/PTQ/剪枝、Sycamore微调及资源估计的软件对照未完成；作者依赖版本与本机不同。

比较方式与限制：原主指标为每 shot LER，原测试集 50,000 shots。新增入口沿用作者模型、四处噪声、优化器和选择规则，额外保留独立 final 集及配对预测。MLP 为控制内存拆分前向批次，保留累积目标与更新次数，dropout 序列不同。历史运行仅 after-Clifford 噪声且网络结构不同，PTQ 沿错误轴量化，不能用于原文 W4A4 结论。 10万/50万两点共用相同selection/final数据，三种子也共用数据，不能合并为独立样本。每种子总更新为400/1600次，训练集不嵌套；完整配对统计和预算见NEURAL_DECODERS_COMPARISON.md及50万运行目录的comparison.json。

来源与版本：

- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：2 Preliminary
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：3.1 Implementation of Neural Decoder Architectures
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：3.2 Model Compression Pipeline；Quantization scheme.；Layer mapping.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：3.3 FPGA Resource Estimation；4 Experiment Results；4.1 Neural Decoder Benchmarking；Synthetic datasets.；Evaluation metric.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：4.1 Neural Decoder Benchmarking；Sycamore datasets.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：4.1 Neural Decoder Benchmarking；4.2 Model Compression and Optimization
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：3.3 FPGA Resource Estimation；Hardware specifications.；Resource derating methodology.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：4.3 Resource Estimation
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：D.4 HLS Synthesis Validation
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：Saturation of the data-first regime.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：E.2 The Necessity of Inductive Bias: Architectural Scalability Analysis；Systematic comparison across architectures.；Deep dive into MLP failure mode.；GNN: A case of misaligned inductive bias.；Implications for architectural design.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：E.4 Cross Error-Rate Generalization and Noise Model Robustness；Experimental setup.
- [arXiv:2605.12046v1，2026-05-12；正文与附录数字均按此版本记录](https://arxiv.org/html/2605.12046v1)：Quantization-aware training (QAT).；Pruning.；D.2 Quantization and Pruning；PTQ implementation.；QAT implementation.

## Efficient and Universal Neural-Network Decoder for Stabilizer-Based Quantum Error Correction

[论文](https://arxiv.org/abs/2502.19971) · `arxiv:2502.19971`

平台：跨平台稳定子码。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。已运行作者 BB72、5 轮神经解码与 BP+OSD，三点各 1024 shots；以原文每逻辑位每轮错误率比较，神经方法三点均低于传统方法。

运行记录：

- [作者 BB72 + BP/OSD](results/graphqec-20261027-r2/metrics.json)：3 个噪声点各 128 shots；p=0.005 时逻辑块错误 19/128。 限制：历史小样本 BP+OSD 运行；后续神经与传统解码对照见 qec-graphqec-comparison，历史数值保持原样。
- [GraphQEC 作者神经网络与 BP+OSD 对照](results/graphqec-comparison-20261102/metrics.json)：BB72、5 轮，三点各 1024 shots；按作者每逻辑位每轮错误率公式从整数计数重算，三点神经方法均优于 BP+OSD。 限制：CPU 递推移植，未与 CUDA 对照；样本未达作者停止预算，ZX/Z 非配对。不是整篇复现。

可复用源码：

- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：可参考稳定子电路采样与探测器错误模型，为理解 GraphQEC 的解码任务准备模拟输入；不包含 GraphQEC 网络，码族、噪声和输入格式需另行配置。
- [Bloqade Decoders](https://github.com/QuEraComputing/bloqade-decoders)（可借用工具；许可：Apache-2.0）：可通过统一接口试用 BP+OSD、BP+LSD 等传统解码器，作为学习 GraphQEC 时的对照方法；不含论文的神经网络，也不保证与论文比较设置一致。
- [GraphQEC 作者实现](https://github.com/Fadelis98/graphqec-paper)（作者源码；许可：MIT）：已运行作者 BB72 神经权重及 BP+OSD；CPU 线性注意力递推移植，完整范围见对照报告。

可实现部分：作者模型、权重、电路及 BP+OSD；CPU 推理移植和原公式对照见 directions/qec/GRAPHQEC_COMPARISON.md。

缺少的条件：仅覆盖 BB72、5 轮及 p=0.003/0.005/0.0075，未达到作者错误数停止预算、全噪声网格和多码族。使用 FLA CPU 递推移植，未做 CUDA 数值对照；未重训。

比较方式与限制：surface/color/QLDPC 分开记录逻辑错误率和批次延迟，不能跨噪声模型直接排名。

来源与版本：

- [arXiv:2502.19971v2；本次静态归档正文](https://arxiv.org/html/2502.19971v2)：归档段 15、归档段 16、归档段 17、归档段 18、归档段 28、归档段 29、归档段 30、归档段 31、归档段 32、归档段 33、归档段 73
- [arXiv:2502.19971v2；本次静态归档正文](https://arxiv.org/html/2502.19971v2)：归档段 20、归档段 21、归档段 22、归档段 24、归档段 46
- [arXiv:2502.19971v2；本次静态归档正文](https://arxiv.org/html/2502.19971v2)：归档段 38、归档段 40、归档段 52、归档段 91、归档段 92、归档段 102、归档段 103、归档段 114、归档段 115
- [arXiv:2502.19971v2；本次静态归档正文](https://arxiv.org/html/2502.19971v2)：归档段 77、归档段 78、归档段 79、归档段 80、归档段 81、归档段 82、归档段 83、归档段 84、归档段 85、归档段 86、归档段 108、归档段 109、归档段 110

## Logical quantum processor based on reconfigurable atom arrays

[论文](https://www.nature.com/articles/s41586-023-06927-3) · `https://www.nature.com/articles/s41586-023-06927-3`

平台：中性原子逻辑处理器。材料：正文摘录。收录：参考库。角色：background。

当前状态：**背景与综述**。保留为中性原子实验架构背景。

运行记录：

- 背景条目，不作为单一算法复现任务。

可复用源码：

- [ZAC](https://github.com/UCLA-VAST/ZAC)（可借用工具；许可：BSD-3-Clause）：可参考分区中性原子架构的布局、原子移动与门调度，帮助理解逻辑处理器中的空间调度问题；不包含本文 48 逻辑比特实验的控制程序。
- [MQT NAViz](https://github.com/munich-quantum-toolkit/naviz)（可借用工具；许可：LGPL-3.0 + 链接例外）：可将自己编写的原子移动与门序列做成动画，辅助理解可重构阵列的操作过程；不自带本文实验轨迹，也不模拟量子态演化。

可实现部分：复用 Stim/Bloqade 相关工具探索小型逻辑电路和错误检测后的筛选统计。

缺少的条件：本篇以装置实验为主，尚无已确定的单一算法仿真目标；可对齐公开数据分析和明确的理论模型，不能用通用SDK示例代替实验结论。

比较方式与限制：逻辑电路表现与保留样本比例一起记录；不声称复现 48 逻辑比特处理器。

来源与版本：

- [Nature 626, 58–65 (2024)；在线发表于 2023-12-06；本次期刊 HTML 归档](https://www.nature.com/articles/s41586-023-06927-3)：归档段 7、归档段 18、归档段 20、归档段 21、归档段 22、归档段 60、归档段 66、归档段 67
- [Nature 626, 58–65 (2024)；在线发表于 2023-12-06；本次期刊 HTML 归档](https://www.nature.com/articles/s41586-023-06927-3)：归档段 24、归档段 26、归档段 27、归档段 28、归档段 29、归档段 85、归档段 86、归档段 95、归档段 96、归档段 97
- [Nature 626, 58–65 (2024)；在线发表于 2023-12-06；本次期刊 HTML 归档](https://www.nature.com/articles/s41586-023-06927-3)：归档段 31、归档段 33、归档段 34、归档段 35、归档段 36、归档段 38、归档段 39
- [Nature 626, 58–65 (2024)；在线发表于 2023-12-06；本次期刊 HTML 归档](https://www.nature.com/articles/s41586-023-06927-3)：归档段 41、归档段 42、归档段 44、归档段 45、归档段 46、归档段 47、归档段 54、归档段 56、归档段 57
- [Nature 626, 58–65 (2024)；在线发表于 2023-12-06；本次期刊 HTML 归档](https://www.nature.com/articles/s41586-023-06927-3)：归档段 140、归档段 141

## ADAPTIVE REINFORCEMENT LEARNING FOR QUANTUM ERROR CORRECTION UNDER NON-STATIONARY NOISE: A CONTINUAL/META-RL FRAMEWORK FOR DRIFT-ROBUST DECODING

[论文](https://doi.org/10.34218/ijcet_17_05_007) · `doi:10.34218/ijcet_17_05_007`

平台：表面码数值模拟；探索候选。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**配套基线已运行**。已完成 d3 三轮平稳 MWPM 十种子 30 万评分窗：LER 1.16%，原表 1.14%；CMDA 与漂移条件尚未实现。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [持续/元 RL 论文的平稳 MWPM 基线](results/adaptive-rl-stationary-20261102/metrics.json)：d3 三轮、p=0.004，十种子 30 万评分窗，逻辑错误率 1.16%；原表 1.14%。 限制：精确作者噪声电路未取得；未实现 CMDA、漂移条件和消融。批量摊销不是独立窗口响应。

可复用源码：

- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：复用 Stim 与传统匹配对照，先核对已执行 d=3 试验的数据和噪声漂移协议。

缺少的条件：种子 0–9 与已执行 d3 预算已确认；仍缺精确噪声电路、CMDA 代码、NRSM 分组、热点与 PPO/Reptile 细节。d5/7 属原文计划。

比较方式与限制：突变与平稳噪声分开；保留弱于匹配解码的条件，不仅摘取最好结果。

来源与版本：

- [出版社PDF，IJCET 17(5),83–98](https://iaeme.com/MasterAdmin/Journal_uploads/IJCET/VOLUME_17_ISSUE_5/IJCET_17_05_007.pdf)：框架与计划，PDF页6–8
- [出版社PDF，IJCET 17(5),83–98](https://iaeme.com/MasterAdmin/Journal_uploads/IJCET/VOLUME_17_ISSUE_5/IJCET_17_05_007.pdf)：已执行试验，PDF页9–10
- [出版社PDF，IJCET 17(5),83–98](https://iaeme.com/MasterAdmin/Journal_uploads/IJCET/VOLUME_17_ISSUE_5/IJCET_17_05_007.pdf)：结果与消融，PDF页11–12
- [出版社PDF，IJCET 17(5),83–98](https://iaeme.com/MasterAdmin/Journal_uploads/IJCET/VOLUME_17_ISSUE_5/IJCET_17_05_007.pdf)：延迟与假设检验，PDF页13–14

## A unified framework for calibration, decoding and resource-aware processing in hybrid quantum–classical machine learning

[论文](https://doi.org/10.1098/rsos.260812) · `doi:10.1098/rsos.260812`

平台：混合框架；含超导硬件 pilot 声称。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**配套基线已运行**。已审查 QCOP 作者演示，另运行真实 Stim/PyMatching 对照。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。

可复用源码：

- [QCOP](https://github.com/hekimoghlu/QCOP)（作者源码；许可：MIT）：已有题名与作者对应核对；尚未审计实现和运行结果。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：已恢复正式版全文；从题名/作者匹配的 QCOP 仓库检查校准、解码和资源模块入口。

缺少的条件：QCOP 演示的 MWPM 是阈值判断，hsd_err 以人工系数调整，CNN/GRU 未训练；不能据此复现论文逻辑错误率。5 qubit 与 d=5 映射、训练数据和设备记录仍需核实。

比较方式与限制：多数数据来自设备校准模拟；pilot、模拟和规划中的实验分别列出，不先采信性能数字。

来源与版本：

- [Royal Society Open Science 正式版 · PMC13682866.1](https://pmc-oa-opendata.s3.amazonaws.com/PMC13682866.1/PMC13682866.1.pdf)：PDF 第 9 页 · 3.4. Hybrid quantum machine learning training speed-up
- [Royal Society Open Science 正式版 · PMC13682866.1](https://pmc-oa-opendata.s3.amazonaws.com/PMC13682866.1/PMC13682866.1.pdf)：PDF 第 3 页 · 2.3. Hierarchical syndrome decoder
- [Royal Society Open Science 正式版 · PMC13682866.1](https://pmc-oa-opendata.s3.amazonaws.com/PMC13682866.1/PMC13682866.1.pdf)：PDF 第 6 页 · 3.1. Experimental set-up
- [Royal Society Open Science 正式版 · PMC13682866.1](https://pmc-oa-opendata.s3.amazonaws.com/PMC13682866.1/PMC13682866.1.pdf)：PDF 第 14 页 · 4.3. Planned and ongoing hardware experiments
- [Royal Society Open Science 正式版 · PMC13682866.1](https://pmc-oa-opendata.s3.amazonaws.com/PMC13682866.1/PMC13682866.1.pdf)：PDF 第 3 页 · 2. Framework
- [Royal Society Open Science 正式版 · PMC13682866.1](https://pmc-oa-opendata.s3.amazonaws.com/PMC13682866.1/PMC13682866.1.pdf)：PDF 第 12 页 · 3.12. Hardware pilot: syndrome decoding on an IBM superconducting processor
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1098/rsos.260812)：Abstract（归档文本）

## A fault-tolerant neutral-atom architecture for universal quantum computation

[论文](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) · `doi:10.1038/s41586-025-09848-5`

平台：中性原子；四轮表面码 X/Z 存储 d=3/5 的作者数据；另有 ED8a CSS Pauli 模型 d=3/5/7/9、1–20 轮仿真。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。已完成作者归档100模型推理、六方法重算及Fig. 2d/2e归档图重绘；12项LEPR、6项抑制比及原cells标准误与归档一致。MLE用作者缓存，未重训。另完成ED8a论文模型重建和原图端点定量对照，复用已有样本、未新采样；d3/d5明显不符，另两组较接近，未完整重现。具体仿真偏差原因未定位，不把本地边界约定直接当成原因。整篇仍为部分复现，ED8b、MLE端到端和原预算训练未完成。详见 directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md。固定前缀K=1/2/5/10的本地成本扩展另见 directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md。

运行记录：

- [中性原子作者权重解码重算](results/neutral-atom-decoding-20261101-r2/metrics.json)：十配置共100模型，四轮d=3/5存储；12项LEPR、6项码距抑制比与作者归档输出一致。d=5 MLE/ML/Hybrid分别1.0790/0.7041/0.6228 %/轮；d=3分别1.8232/1.3317/1.3346 %/轮，混合略逊于纯神经集成。逐配置与逐记录输出完整保存。 原cells重画Fig. 2d，Bare ML/ML w loss对应Hybridbare/Hybrid，d3图值按象限先换算；派生PNG/SVG/JSON保存在同结果目录paper-figure-2d/，无新推理。 原cells 3/25/26/27重画Fig. 2e，完整曲线、原样图与仅修正d3 MLE区间引用的图保存在paper-figure-2e/；复用已有预测，无新推理或采样。 限制：仅归档权重推理，无训练或新模拟采样；MLE从作者缓存读取，未运行求解器。归档与正式版配置不同；纯ML d5为0.7041%，正式版为0.71%。未独立确认全部训练划分，d3象限记录不视作独立shots。Fig. 2e原区间名义覆盖率65.865%，原d3 MLE阴影误引用d5，修正版不改点值；作者NumPy为1.22.4、本机1.26.4；尚未在作者版本重做并列值排序，正式版逐点值未取得。ED8a新采样单列qec-neutral-atom-rounds；ED8b尚未完成。
- [中性原子解码集成收益与成本](results/neutral-atom-decoding-cost-20261101-r2/metrics.json)：固定checkpoint前缀K=1/2/5/10，无新训练。K5相对K10模型存储减半，两配置两遍的CPU单条热调用下降；d5 Hybrid LEPR从0.6228升至0.6633 %/轮，d3从1.3346降至1.3298 %/轮，未证明稳定优势。全部两遍耗时与IQR保留。 限制：本地固定前缀扩展，未重复随机子集；成本只测d5-X和d3-X-ll。批量计时波动，含单块测量；RSS不是模型字节。MLE只用缓存，未测完整MLE/Hybrid在线成本；归档与正式版差异和原部分复现状态不变。
- [中性原子论文 ED8a 轮数仿真](results/neutral-atom-rounds-20261101/metrics.json)：按论文描述的p=0.006旋转CSS表面码与普通MWPM，d=3/5/7/9、1–20轮共80点、2560万shots；20轮相对4轮的相邻码距抑制比变化为−15.35%、−17.99%、−19.37%。总墙钟609.52秒，峰值RSS约111.31 MiB；保存电路、整数计数和逐点区间。 限制：ED8a未完整重现：原图d3/d5在4→20轮基本持平或略升，本地下降且绝对水平偏低；另两组较接近。原文约17%是抑制比下降，不是改善，具体数值与读图容差见paper-comparison/comparison.json。作者电路、精确原值、DEM/匹配配置、shots/seed/版本未取得；本地时间边界保留，偏差原因未定位。读图范围不是统计区间，本地区间逐点而非同时区间。无丢失、训练或神经/MLE比较，不代表ED8b。未保存原始shots；墙钟不是实时延迟。

可复用源码：

- [Surface code data and analysis](https://zenodo.org/records/15685795)（作者源码；许可：CC-BY-4.0）：作者实验数据、网络与100个权重；运行原预处理和推理并重算缓存MLE混合结果。

可实现部分：作者 DenseDecoder、MemorySimulator、Preprocess、全部公开测试数据和权重；原 Notebook LEPR/抑制比汇总及 Fig. 2d/2e 绘图。ED8a 复用 Stim 无噪声表面码结构与 PyMatching，按论文描述插入 Pauli 噪声。

缺少的条件：未重跑原预算预训练/微调及其收益对照；正式版 GELU/Adam 与归档 ReLU+Dropout/AdamW 及调度指标有差异；完整训练划分独立性未确认；MLE 逐 shot 丢失模型、参数标定和求解器未重建。Fig. 2e 作者 NumPy 版本与正式版逐点原值未取得，原绘图区间问题另列。ED8a 已完成原图端点读图对照但未完整重现，d3/d5 明显不符；缺作者电路、精确逐点值、DEM/匹配设置及 shots/seed/版本，具体偏差原因未定位；ED8b 原 Fig. 3 电路、无丢失/加倍 Pauli 噪声与 MLE 未完成。仅要求软件与仿真，不以硬件复建或真实反馈为条件。

比较方式与限制：沿用四轮 LEPR、六方法同数据比较及原象限/基底聚合；12项LEPR和6项抑制比与归档一致。Fig. 2d 归档数值和四条系列已重现，正式版抑制比1.24(5)、1.69(8)、2.14(13)与本地舍入值一致；图例Bare ML/ML w loss对应Hybridbare/Hybrid。d3图值先逐象限换算再平均，打印表先平均概率再换算。d5 Hybrid优于MLE/ML，d3 Hybrid略逊于ML；归档纯ML 0.7041与正式版0.71分列。 Fig. 2e 已执行原 cells 3/25/26/27；记录加权、>0.5判错、末点N−1，与2d打印表不同；原阴影引用问题另存修正版，点值不变。ED8a 复用已有80点采样与原图端点比较，未完整重现：d3/d5绝对水平与4→20轮变化明显不符，另两组较接近。原文约17%指抑制比下降，不是改善；撤回仅凭区间包含17%而作的趋势相近概括。具体数字读主报告和paper-comparison/comparison.json，读图容差不是作者统计区间，本地逐点区间不是同时区间。

来源与版本：

- [Nature 649, 39–46 (2026); online 2025-11-10; early arXiv:2506.20661 has a different title](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/)：Fig. 2、相关正文、Methods / Decoding、Loss detection、Benchmarking surface code 及 Extended Data Fig. 8a/b 仿真说明；非全篇精读
- [published 2025-06-24; updated 2025-06-25; ZIP MD5 4c45c542b63a9bbcda7f2fbd85577eb8](https://zenodo.org/records/15685795)：SurfaceCodeAnalysis.ipynb cells 3、13–23、25–27、ML_decoder、Data；原权重推理、汇总及 Fig. 2d/2e 绘图已执行
- [Stim 1.16.0; accessed 2026-11-01](https://github.com/quantumlib/Stim/blob/v1.16.0/src/stim/gen/gen_surface_code.cc)：表面码生成器；复用无噪声 rotated_memory_z 的门序、detector、observable，论文噪声由本地包装插入
- [arXiv:2207.06431v1; Nature 614, 676–681 (2023), DOI 10.1038/s41586-022-05434-1](https://arxiv.org/html/2207.06431v1)：ED8a ref. 131 的 Fig. S11；仅参考邻接次序和末端测量，不采用完整 Google ZXXZ/CZ+H 模型
