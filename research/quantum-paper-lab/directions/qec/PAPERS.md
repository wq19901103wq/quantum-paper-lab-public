# 纠错与神经解码：逐篇实现状态

336 项运行记录；完整复现 4 篇。共享基线运行不代表论文方法已实现。

![纠错与神经解码的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`ec2ed49f8696357b63119f1e75f825385331702b0d7bc11d9640fd548a1b9218`

## Learning high-accuracy error decoding for quantum processors

[论文](https://www.nature.com/articles/s41586-024-08148-8) · `alphaqubit`

平台：超导量子比特；可迁移解码思路。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。作者d3、25轮Pauli+数据前缀及完整scaling尺寸网络；1024步短训练测试507/2048错，LEPR为1.34834%/轮。仅完成短预算重建训练，未复现原主结果。简化 d=3 电路的 36,864 条终轮标签与同一测量记录逐条吻合。三态读出密度的 183 个折点全部吻合，图注先验下的后验有 833/1035 项吻合。同时满足全部读数要求泄漏先验为 0.09832% 至 0.10175%。图注 0.5% 只通过 833/1,035 项。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [AlphaQubit公开Pauli+短预算训练](results/alphaqubit-diagnostic-20261102/metrics.json)：原d3、25轮数据前缀，完整尺寸循环Transformer训练1024步；测试507/2048错。 限制：无原SI1000预训练和完整Pauli+微调；全零预测仅本地参照，原MWPM-Corr基线尚缺。
- [AlphaQubit 第三方终轮标签](results/alpha-trajectory-20261215/metrics.json)：简化 d=3 电路的 36,864 条终轮标签与同一测量记录逐条吻合。 限制：该结论只适用于所测版本的终轮，未覆盖原论文训练。
- [AlphaQubit 扩展数据图 2a 的三态读出](results/alpha-readout-20261215/metrics.json)：三态读出密度的 183 个折点全部吻合，图注先验下的后验有 833/1035 项吻合。 限制：泄漏先验改为 0.1% 时后验吻合，仅作诊断。图注为 0.5%，未确认作图配置。距离 3 的归档读数对应约 0.1348% 的等效先验。
- [AlphaQubit 扩展数据图 2a 的三态先验](results/alpha-simplex-20261216/metrics.json)：同时满足全部读数要求泄漏先验为 0.09832% 至 0.10175%。图注 0.5% 只通过 833/1,035 项。 限制：图形约束无法确认作图参数，公开样本的等效先验 0.1348% 也不在区间内。

可复用源码：

- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：可参考表面码电路、探测事件与模拟样本生成，帮助理解神经解码器的数据输入；不包含 AlphaQubit 的循环 Transformer 或真实处理器训练数据。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：公开Pauli+ TFRecord数据；按Methods与ED8重建循环Transformer；复用Google Lion优化器。

缺少的条件：原网络源码及预训练权重未取得；SI1000预训练、原Pauli+预算、d5–11、相关MWPM与模拟读出基线尚缺；部分网络算子和辅助目标掩蔽为本地补全。 公开GCS清单仅含数据；已审阅第三方同名复现，其Pauli+实际为简化Stim噪声，不能补作原基线。该结论只适用于所测版本的终轮，未覆盖原论文训练。泄漏先验改为 0.1% 时后验吻合，仅作诊断。图注为 0.5%，未确认作图配置。距离 3 的归档读数对应约 0.1348% 的等效先验。图形约束无法确认作图参数，公开样本的等效先验 0.1348% 也不在区间内。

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

当前状态：**作者工程部分已运行**。历史简化模型不能确认论文data-first或量化结论。已转用作者五类网络并完成接口和训练适配测试；d3/10万MLP三种子最终LER为1.778%–1.794%，同批MWPM为1.590%。d3/50万三种子各100轮均完成，最终1.522/1.504/1.522%，平均1.516%；三个配对比较经Holm调整后均未达0.05显著性水平，尚不能确认稳定优势。与10万点相比数据和计算量同时增加，不能单独归因于数据规模；完整网格与量化未完成。 表 19 的 MWPM 完成 3480 万次独立采样，与原表最大绝对差 0.05533 个百分点。表 9 中 TCN 与 Transformer 的 8 项参数量全部一致，3D-CNN 的 4 项低于原表。表 20 的匹配解码共模拟 3,450 万次，8 个均值都落在预定范围内。最大差出现在码距 7、p=0.004，论文为 2.17%，本次为 2.13533%，差 −0.03467 个百分点。表 18 的 BP 与 BP+OSD 在两个码距共测试 30 万次，四项逻辑错误率均低于论文值，超出描述性范围。BP+OSD 的剩余综合征全部为零。表 2 的四个 TCN 乘加数按实际输入形状均超差。改用表 6 的测量轮数，前三个吻合，码距 9 仍多 14,728,128 次。资源总量一致。267 周期在 350 MHz 下耗时 0.762857 μs，比表 16 低 0.007143 μs。按公开网络的层宽，四行乘加次数与周期均有可行分配。计入容量后只有码距 3 仍可能吻合。 图 3a，码距 3 的 Large 三次平均 LER 为 1.93133%，原图约 1.84467%，相差 +0.08667 个百分点。同批 MWPM 为 1.6700%。两者落在事先约定的范围内。 图 3a 的 Large MLP 在码距 3、10 万训练样本下三次平均错误率为 1.82000%，原图约 1.67667%，相差 +0.14333 个百分点。同批 MWPM 为 1.6700%。二者同时落在预定的描述性范围内。 图 3a 的 Large MLP 在码距 5、10 万训练样本下三次平均错误率为 8.92800%，原图约 7.51669%，相差 +1.41131 个百分点。同批 MWPM 为 1.3580%。二者未同时落在预定的描述性范围内。 码距 3 和 5 的选模集输入覆盖率分别为 94.92% 和 8.714%。码距 5 未见输入中，三次都错而 MWPM 正确的有 2,130 条。 表 6 网格下码距 3、5、7 同时满足两平台周期和 MAC。码距 9 需要放宽为 720 个位置，周期为 778.8 和 313.5。 固定组内错率，码距 3、5 分别至少需再有 421、6,560 个已见输入，才使两项均值及三次 MLP 的范围约束同时成立。 原文 d3、d5 均值 1.676666%、7.516686%，实算 1.820000%、8.928000%，差 +0.143334、+1.411314 个百分点。各一百万种组合中同时符合均值和三次初始化范围的均为 0。 码距 3、5 的 BP 加 OSD 原文为 2.05%、1.59%，本次 1.73267%、1.35067%，差 −0.31733、−0.23933 个百分点。BP 也超差。 图 3a 码距 5 大网络选模均值 8.928%，比原文 7.516686% 高 1.411314 个百分点。固定组内错误率时，码距 3 和 5 的选模数据都找不到满足均值、两端和 MWPM 的共同已见比例。 表 2 码距 5 的周期数为 75 和 35，按表 6 的尺寸逐层算得 78.1 和 31.9，差 +3.1 和 −3.1。四个码距均无同时命中乘加数及两个周期数的位置数。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [历史简化神经解码器参考运行](results/local-neural-decoders/metrics.json)：Stim 表面码 Z-memory 数据上四类神经解码器的数据规模扫描：本次 MLP 的测试 LER 随训练集增加而下降；最大集为 49/8000 个错误，同集 MWPM 为 61/8000。区间重叠，缺少配对统计和多种子重复，未确定稳定优势；其他架构误差仍较高，W8/W4 权重量化探针不能判断原文低比特结论。 限制：历史网络与作者结构不同，噪声仅 after-Clifford；原文最小训练集为 1e5，不能一概称为 1e6–1e7。旧 PTQ 量化轴错误且没有激活量化；采样为 OS 熵，未保存原始样本、权重或配对预测。GNN、QAT/剪枝和 Sycamore 未纳入此运行。
- [作者神经解码器 d3/10万 MLP 三种子](results/author-neural-d3-100k-20261102/metrics.json)：d3、10万训练样本、MLP三种子各100轮；seeds 17/29/43最终LER为1.784/1.794/1.778%，同批MWPM 1.590%，三种子均较差。 限制：Small MLP 不计入图 3a 的 Large 结果。其余四模型、更大码距/数据量、QAT与Sycamore未做；MWPM为本地同数据参照。
- [作者神经解码器 d3/50万 MLP 三种子](results/author-neural-d3-500k-20261102/metrics.json)：三种子各100轮；seeds 17/29/43最终LER为1.522/1.504/1.522%，平均1.516%，同批MWPM 1.590%；三个配对比较的Holm调整p均>0.05，尚不能确认稳定优势。 限制：码距 3 的 Small MLP 不计入图 3a 的 Large 结果。三种子共用50,000条final数据。相比10万点同时增加数据与计算量，不能单独归因于数据规模。完整网格、QAT/PTQ/剪枝与Sycamore仍缺。
- [Yan 等表 19 匹配解码错误率与表 9 网络参数量](results/yan-tables-20261211/metrics.json)：表 19 的 10 组 MWPM 仿真共 3480 万次，五档噪声下降时逻辑错误率均下降，最大绝对差 0.05533 个百分点。表 9 的 TCN 和 Transformer 共 8 项与原表相等，3D-CNN 的 4 项差额均可由第一全连接层宽度加倍解释。 限制：表 19 的高两档噪声按 D.1 通用预算每次测试 5 万条，差值参照原表两位小数。TCN 零样本及微调后的错误率尚未复现，CNN 在原训练中的实际宽度也未确认。
- [Yan 等表 20 的匹配解码](results/yan-si1000-20261215/metrics.json)：表 20 的匹配解码共模拟 3,450 万次，8 个均值都落在预定范围内。最大差出现在码距 7、p=0.004，论文为 2.17%，本次为 2.13533%，差 −0.03467 个百分点。 限制：空闲噪声按每轮开始前的数据错误处理，作者入口只给出统一噪声。表 20 的 TCN 迁移与微调尚未重训。
- [Yan 等表 18 的两种经典解码基线](results/yan-bp-20261215/metrics.json)：两个码距共 30 万次测试，四项逻辑错误率均低于论文值，超出描述性范围。BP+OSD 的剩余综合征全部为零。 限制：作者未公布 BP 参数，神经网络的训练与表 18 主比较仍未完成。
- [Yan 等表 2 的时间卷积解码器](results/yan-resources-20261215/metrics.json)：表 2 的四个 TCN 乘加数按实际输入形状均超差。改用表 6 的测量轮数，前三个吻合，码距 9 仍多 14,728,128 次。 限制：缺逐层掩码、计算位置和跳零规则。
- [Yan 附录 D.4 的增量推理](results/yan-incremental-20261215/metrics.json)：资源总量一致。267 周期在 350 MHz 下耗时 0.762857 μs，比表 16 低 0.007143 μs。 限制：没有共同频率能解释全部时间。尚缺作者 HLS 实现。
- [Yan 表 2 的三维卷积解码器](results/yan-cnn-20261216/metrics.json)：按公开网络的层宽，四行乘加次数与周期均有可行分配。计入容量后只有码距 3 仍可能吻合。 限制：首个全连接层加倍能解释表 9，但与公开代码不同。还缺剪枝掩码和原训练结果。
- [Yan 神经解码 d5/10万 MLP 三种子训练](results/author-neural-d5-100k-20261216/metrics.json)：码距 5、10 万样本的 Small MLP 三种子选模集均值 9.452%，图 3a 的 Large 约 7.517%，跨规模相差约 +1.935 个百分点。独立最终集均值 9.790%，同批 MWPM 为 1.468%。 限制：CPU 2 线程、Torch 2.5.1 与作者 GPU/Torch 2.9.1 环境不同；隐藏层宽 512，图 3a 为 1,024，不能按同规模评判。
- [Yan d3 MLP 权重量化与剪枝后处理诊断](results/yan-mlp-ptq-20261217/metrics.json)：出版版图 4 无 MLP 行；本地 d3/10 万 MLP 三种子上 W8/W4 权重量化 LER 均值为 1.7860%/1.8053%（FP32 为 1.7853%），80% 剪枝升至 8.2180%。 限制：本地权重量化与剪枝诊断，非原论文 W4A4 QAT 训练；80% 剪枝比例沿用表 2 TCN 默认值。
- [Yan 图 3a 的 Large CNN 码距 3、10 万训练样本](results/yan-large-d3-100k-20261217/metrics.json)：图 3a，码距 3 的 Large 三次平均 LER 为 1.93133%，原图约 1.84467%，相差 +0.08667 个百分点。同批 MWPM 为 1.6700%。两者落在事先约定的范围内。 限制：三次共享相同样本，选模集准确率参与权重选择。原始种子未知，设备与部分依赖版本不同，未覆盖完整网格。
- [Yan 图 3a 的 Large MLP，同批样本与匹配解码基线](results/yan-mlp-large-d3-100k-20261217/metrics.json)：图 3a 的 Large MLP 在码距 3、10 万训练样本下三次平均错误率为 1.82000%，原图约 1.67667%，相差 +0.14333 个百分点。同批 MWPM 为 1.6700%。二者同时落在预定的描述性范围内。 限制：三次共享样本，选模集准确率参与选轮。作者种子未知，库版本、设备与批内分段会影响数值和随机序列。范围仅限这一格。
- [Yan 图 3a 码距 5 的 Large MLP，同批样本与匹配解码基线](results/yan-mlp-large-d5-100k-20261217/metrics.json)：图 3a 的 Large MLP 在码距 5、10 万训练样本下三次平均错误率为 8.92800%，原图约 7.51669%，相差 +1.41131 个百分点。同批 MWPM 为 1.3580%。二者未同时落在预定的描述性范围内。 限制：三次共享样本，选模集准确率参与选轮。作者种子未知，库版本、设备与批内分段会影响数值和随机序列。范围仅限这一格。
- [Yan 图 3a 的大网络在哪些样本上出错？](results/yan-coverage-20261217/metrics.json)：码距 3 和 5 的选模集输入覆盖率分别为 94.92% 和 8.714%。码距 5 未见输入中，三次都错而 MWPM 正确的有 2,130 条。 限制：作者未公开分组结果。分组可定位本地偏差，无法确定相对原图超差的原因。
- [Yan 等表 2：同一剪枝分配能否同时解释 MAC 与周期？](results/yan-joint-cycles-20261218/metrics.json)：表 6 网格下码距 3、5、7 同时满足两平台周期和 MAC。码距 9 需要放宽为 720 个位置，周期为 778.8 和 313.5。 限制：作者程序四行 MAC 都超差。720 不能排成 100 个空间位置的整数层，未确认实际掩码或精度。
- [Yan 图 3a：覆盖率变化能否同时解释 Large MLP 与 MWPM？](results/yan-coverage-shift-20261218/metrics.json)：固定组内错率，码距 3、5 分别至少需再有 421、6,560 个已见输入，才使两项均值及三次 MLP 的范围约束同时成立。 限制：原选模集未改变。覆盖率反演只要求三次预测都落入原图范围，不能确认端点或作者的样本构成。
- [Yan 图 3a：Large MLP 的整轮次范围能否解释差异？](results/yan-selection-bound-20261218/metrics.json)：原文 d3、d5 均值 1.676666%、7.516686%，实算 1.820000%、8.928000%，差 +0.143334、+1.411314 个百分点。各一百万种组合中同时符合均值和三次初始化范围的均为 0。 限制：固定六条历史和 MWPM。d3 原均值合格，d5 均值超差，换轮次仍无法消除偏差。
- [Yan 表 18 的探测器错误分解对照](results/yan-bp-edges-20261218/metrics.json)：码距 3、5 的 BP 加 OSD 原文为 2.05%、1.59%，本次 1.73267%、1.35067%，差 −0.31733、−0.23933 个百分点。BP 也超差。 限制：作者给出电路错误拆分，未给出经典解码参数。把各边视为独立只用于判断差异，图 3a 和 500 万样本的 GNN 未改判。
- [Yan 图 3a：大网络共同已见比例与两套样本约束](results/yan-shared-coverage-20261218/metrics.json)：图 3a 码距 5 大网络选模均值 8.928%，比原文 7.516686% 高 1.411314 个百分点。固定组内错误率时，码距 3 和 5 的选模数据都找不到满足均值、两端和 MWPM 的共同已见比例。 限制：独立测试集仅码距 3 有可行比例。事后重加权不参与原文选模，不能证明训练数据差异的成因。
- [Yan 等表 2 的逐层周期数](results/yan-layer-clocks-20261218/metrics.json)：表 2 码距 5 的周期数为 75 和 35，按表 6 的尺寸逐层算得 78.1 和 31.9，差 +3.1 和 −3.1。四个码距均无同时命中乘加数及两个周期数的位置数。 限制：沿用种子 17 的剪枝计数。缺作者实际训练掩码和跳零规则。图 3a 大网络码距 5 的误差仍高 1.411314 个百分点。

可复用源码：

- [神经解码器基准作者实现](https://github.com/GrahamYan/QEC-neural-decoder-benchmark)（作者源码；许可：未声明）：ICML 2026 官方页面 Software 链接；包含五类网络、训练、量化与剪枝。
- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：可用于生成稳定子纠错电路的测试样本，为比较解码准确率准备输入；不包含本文的五类神经网络、量化或 FPGA 部署实现。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：已取得 ICML 2026 官方论文页所链接的作者工程，固定 aeca633b4c30022193dfe1b18a41e860d3496b87；五类原网络和训练循环的小样本运行完成，新增断点续训入口。旧简化模型结果独立保留。

缺少的条件：三组 Small MLP 历史保留，Large MLP 已对照图 3a 码距 3 和 5、各训练 10 万条这两格。Large 3D-CNN 仅对照图 3a 码距 3、训练 10 万条这一格，其他格子和 TCN、Transformer、GNN 的完整训练仍缺。QAT/PTQ/剪枝、Sycamore 微调及资源估计的软件对照未完成；表 19/20 TCN 迁移与微调、表 18 BP 参数和 HLS 实现仍缺。

比较方式与限制：原主指标为每 shot LER，原测试集 50,000 shots。新增入口沿用作者模型、四处噪声、优化器和选择规则，额外保留独立 final 集及配对预测。MLP 为控制内存拆分前向批次，保留累积目标与更新次数，dropout 序列不同。历史运行仅 after-Clifford 噪声且网络结构不同，PTQ 沿错误轴量化，不能用于原文 W4A4 结论。 10万/50万两点共用相同selection/final数据，三种子也共用数据，不能合并为独立样本。每种子总更新为400/1600次，训练集不嵌套；完整配对统计和预算见NEURAL_DECODERS_COMPARISON.md及50万运行目录的comparison.json。 表 19 均匀退极化 MWPM 的 10 行均已对照，E.4 未单列预算的两档按 D.1 每次 5 万条采样。原表均值保留两位小数。表 5 的 CNN 隐藏宽度与公开代码一致，若仅将该宽度加倍，四个码距的参数总数都与表 9 相等。 d5/10万 MLP 三种子已完成（author-neural-d5-100k-20261216），与原文图 3a 一样明显高于 MWPM，数值比原图读数高约 +2.7 个百分点。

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

当前状态：**作者工程部分已运行**。BB72 的作者神经模型与传统 BP+OSD 在 14 个噪声点各完成 1,024 shots。BP+OSD 在 p=0.0075 按原表 80,000 次采样重跑，差 +0.04346272 个百分点。新增 48 万次采样。三个低噪声点均在预定范围内。表 1 的每逻辑位每轮错误率为 0.665%，本次为 0.708296%，按作者锁定版本为 0.709657%。物理错误率 0.55% 时，每逻辑位每轮错误率从作者数据的 1.000352% 变为本次的 1.068118%，高 0.067766 个百分点。新增 24 万次采样，三个新点中只有 0.60% 在预定范围内。首次混用两个版本时有 5/9 点符合范围，本地错误率均偏高。按作者版本补算 32 万次后，9 个点中4 个在范围内，4 个超差，1 个无法判定。两版共有 20 对输入完全相同，其中 20 对的错误位数直方图一致。BP+OSD 新增五点均在三倍合并标准误内。14 点共 9 点在范围内、4 点超差、1 点未定。表 1 的 p=0.005 仍超差。按原计数复算，19 项中心值均吻合。独立仿真在 p=0.005 得到 0.007097，原表为 0.00665。图 S1 码距 3 的 GraphQEC 和 Concat-Matching 共 28/28 点在三倍合并标准误内。表 1 的神经网络错误率为 0.025967，原文为 0.0252。完整电路只读 Z 后，BP-OSD 每轮错误率为 0.038677，原文 0.0384，首发 14/14 点与表 1 该行三项均通过。码距 5 三项均与表 1 相容，图 S1 的匹配基线 69/70 点通过。用作者旧版拟合重算首发计数，两个颜色码阈值达到印刷精度。两列经典基线共通过 10/10 项。新增的三个 BP-OSD 错误率依次为 0.019011、0.017303、0.016022。网络列通过 5/5 个码距，三种解码器共通过 15/15 项。网络错误率在 5 个码距上低于两个基线。BB72 网络的每位每周期错误率为 0.0015098，论文为 0.00153，按首发计数判为相容。BB144 基线的每位每周期错误率为 0.0018612，论文为 0.00174，按首发计数判为相容。BB72 基线首批 8 万次超差，合并至 40 万次后按整次统计相容。BB144 网络前 4,000 次有 12 次出错、51 个错位，每逻辑位每周期错误率为 0.000088628，论文为 0.0000955。 固定发布权重完成 14 万次计分，首发 14/14 点、后续 v2 14/14 点在三倍合并标准误内。 BB144 全部 40 万次中有 1,277 次出错、错 5,465 位。每逻辑位每周期错误率 0.0000949776，相对首发计数判定为相容。 表 1 的 19 个发布标准误均与独立逻辑位公式相符。BB144 网络印数为 1.30×10⁻⁶，按整次解码的下界为 2.69×10⁻⁶。 19 项均与首发计数相容，12 组比较中网络都领先。BB144 基线相对网络的错误率倍数由首发 18.1911 到实算 19.5958，差 +1.4047。 正文阈值为 0.005299，首发计数重算 0.005298725，差 −0.000000275。本地合并后为 0.005274648，差 −0.000024352，仍超差。 图 S1 原文阈值 0.005299，合并追加计数后为 0.005274648，差 −0.000024352。首批与合并批对首发计数的双侧抽样尾概率为 0.4953、0.4303。 表 1 的 d=7 印数 0.0192 并列，首发 BP 多错 2 次，本地少错 203 次，每轮差 −0.00045873。两批分别校正五个码距后均仅 d=3、9、11 对任意配对稳健。 BB144 网络原印数 0.0000955，本地 0.0000949776，差 −0.0000005224。基线相对网络的 S11 倍率从首发 18.1911 到本地 19.5958，主要来自错块率的 14.9021 倍。 BP-OSD 和网络阈值原文为 0.007582、0.007619，首发筛选差 +0.000293737、−0.000289693。原规则 72 个窗口和补回正计数后 77 个窗口均无共同命中。 BP-OSD 与网络正文阈值为 0.007582、0.007619。等权差 +0.000293737、−0.000289693，独立位逆方差加权差 +0.000120420、+0.000207126。四种权重均未命中。

运行记录：

- [作者 BB72 + BP/OSD](results/graphqec-20261027-r2/metrics.json)：3 个噪声点各 128 shots；p=0.005 时逻辑块错误 19/128。 限制：历史小样本 BP+OSD 运行；后续神经与传统解码对照见 qec-graphqec-comparison，历史数值保持原样。
- [GraphQEC 作者神经网络与 BP+OSD 对照](results/graphqec-comparison-20261102/metrics.json)：BB72、5 轮，三点各 1024 shots；按作者每逻辑位每轮错误率公式从整数计数重算，三点神经方法均优于 BP+OSD。 限制：CPU 递推移植，未与 CUDA 对照；样本未达作者停止预算，ZX/Z 非配对。不是整篇复现。
- [GraphQEC 的 BB72 高噪声点按发布样本量重跑 BP+OSD](results/graphqec-bposd-budget-20261211/metrics.json)：BB72、5 轮、p=0.0075 共 80,000 个 shots，每逻辑位每轮错误率作者为 3.59431607%，本次为 3.63777879%，差 +0.04346272 个百分点。 限制：用作者种子固定样本量，未重建跨进程计时停止；两版 Stim、ldpc 不同。作者仅发布聚合计数，无法进行配对比较。
- [Hu 等表 1 的 BB72 解码](results/graphqec-band-20261215/metrics.json)：新增 48 万次采样。三个低噪声点均在预定范围内。表 1 的每逻辑位每轮错误率为 0.665%，本次为 0.708296%，按作者锁定版本为 0.709657%。 限制：五个 BP+OSD 噪声点分别达到发布表的 8 万次样本量。没有复原按失败数和分布式时间同步停止的过程。其余基线点和全部神经网络点仍为小样本，其他码族、原预算训练和 CUDA 对照未完成。
- [Hu 等 BB72 解码的相邻噪声点](results/graphqec-neighbor-20261215/metrics.json)：物理错误率 0.55% 时，每逻辑位每轮错误率从作者数据的 1.000352% 变为本次的 1.068118%，高 0.067766 个百分点。 限制：锁定版主种子下相邻两点均超差，斜率区间只反映本地抽样波动。
- [Hu 等 BB72 的九个噪声点](results/graphqec-tail-20261215/metrics.json)：新增 24 万次采样，三个新点中只有 0.60% 在预定范围内。合计 9 点有 5 点符合范围，本地错误率均偏高。 限制：九点来自两组软件版本，不能把差异仅归因于噪声。
- [Hu 等的 BB72 解码基线](results/graphqec-locked-20261215/metrics.json)：同一套版本下的 9 个噪声点中，4 个在范围内，4 个超差，1 个无法判定。两版共有 20 对输入完全相同，其中 20 对的错误位数直方图一致。 限制：五个更低噪声点仍需多批分布式采样。尚未复现作者的停止规则与神经网络训练。
- [Hu 等的 BB72 解码基线](results/graphqec-multichunk-20261215/metrics.json)：BP+OSD 新增五点均在三倍合并标准误内。14 点共 9 点在范围内、4 点超差、1 点未定。表 1 的 p=0.005 仍超差。 限制：多批采样时作者各随机流的实际分配未知。
- [Hu 等表 1 的解码错误率](results/graphqec-statistics-20261215/metrics.json)：按原计数复算，19 项中心值均吻合。独立仿真在 p=0.005 得到 0.007097，原表为 0.00665。 限制：新版数据包尚未取得，旧版基线仍超差。
- [Hu 等图 S1 的三角颜色码](results/graphqec-color-20261216/metrics.json)：图 S1 码距 3 的 GraphQEC 和 Concat-Matching 共 28/28 点在三倍合并标准误内。表 1 的神经网络错误率为 0.025967，原文为 0.0252。 限制：表 1 的 BP-OSD 为 0.036635，原文为 0.0384，超差。未重训或覆盖全部码族。
- [GraphQEC 表 1 码距 3 的完整空闲噪声](results/graphqec-versions-20261216/metrics.json)：完整电路只读 Z 后，BP-OSD 每轮错误率为 0.038677，原文 0.0384，首发 14/14 点与表 1 该行三项均通过。 限制：码距 3 的首发差异已由完整空闲噪声解释。GitHub v2 计数与直接运行的代码吻合，训练和速度尚未对齐。
- [GraphQEC 表 1 的码距 5、图 S1 的匹配基线与四项阈值](results/graphqec-d5-20261216/metrics.json)：码距 5 三项均与表 1 相容，图 S1 的匹配基线 69/70 点通过。用作者旧版拟合重算首发计数，两个颜色码阈值达到印刷精度。 限制：匹配基线在码距 7 有一点超差，独立仿真阈值未达印刷精度。BB 两项阈值从首发计数也未能还原，未重训模型。
- [GraphQEC 表 1 的两列颜色码基线](results/graphqec-bp-20261216/metrics.json)：两列经典基线共通过 10/10 项。新增的三个 BP-OSD 错误率依次为 0.019011、0.017303、0.016022。 限制：该比较只覆盖表 1 颜色码的基线，图 S1 的一个超差点仍保留。
- [GraphQEC 表 1 的五个颜色码与三个解码器](results/graphqec-networks-20261216/metrics.json)：网络列通过 5/5 个码距，三种解码器共通过 15/15 项。网络错误率在 5 个码距上低于两个基线。 限制：沿用发布权重，未重训，网络速度和其他码族另计。
- [GraphQEC 表 1 的 BB72 网络和两种 BB 码基线](results/graphqec-bb72-20261216/metrics.json)：BB72 网络的每位每周期错误率为 0.0015098，论文为 0.00153，按首发计数判为相容。BB144 基线的每位每周期错误率为 0.0018612，论文为 0.00174，按首发计数判为相容。BB72 基线仍超差。 限制：固定样本量，没有重训或恢复原始多进程分配。BB144 网络的 40 万次推理尚未完成。
- [GraphQEC 表 1 的 BB144 网络首批解码](results/graphqec-bb144-20261216/metrics.json)：前 4,000 次有 12 次出错、51 个错位，每逻辑位每周期错误率为 0.000088628，论文为 0.0000955。 限制：首批只占 40 万次的 1%，不作达标判断。
- [GraphQEC 图 S1 码距 7 Concat-Matching 追加采样](results/graphqec-figs1-d7-20261216/metrics.json)：码距 7、p=0.0045 追加 32 万次后与旧 8 万合并，40 万次错误率 0.01428227 进入首发容限。 限制：仅覆盖图 S1 一个此前超差的网格点；未重训模型。
- [GraphQEC 表 1 BB72 BP-OSD 追加 32 万次对照](results/graphqec-bb72-bposd-400k-20261216/metrics.json)：合并 40 万次得每轮错误率 0.00691448，比首发高 0.00026796，进入三倍合并标准误范围。 限制：比论文印数 0.00665 高 0.00026448；固定样本量，未重训或恢复原始多进程分配。整篇保留部分复现。
- [GraphQEC 图 S1 码距 5 网络曲线](results/graphqec-d5-nn-grid-20261217/metrics.json)：固定发布权重完成 14 万次计分，首发 14/14 点、后续 v2 14/14 点在三倍合并标准误内。 限制：每点 1 万次，低于首发样本量。未重训，未复刻作者分布式停止过程。
- [GraphQEC 表 1 的 BB144 网络全量结果](results/graphqec-bb144-full-20261218/metrics.json)：BB144 全部 40 万次中有 1,277 次出错、错 5,465 位。每逻辑位每周期错误率 0.0000949776，相对首发计数判定为相容。 限制：固定发布权重，首发动态停机过程未还原。网络与基线的输入不同。
- [GraphQEC 表 1：19 行误差棒反算](results/graphqec-table-errors-20261218/metrics.json)：表 1 的 19 个发布标准误均与独立逻辑位公式相符。BB144 网络印数为 1.30×10⁻⁶，按整次解码的下界为 2.69×10⁻⁶。 限制：四个 BB 项的印数均低于按整次计算的最小标准误。首发直方图未知，原有解码比较仍按整次统计。
- [GraphQEC 表 1 同码联合对照](results/graphqec-table-joint-20261218/metrics.json)：19 项均与首发计数相容，12 组比较中网络都领先。BB144 基线相对网络的错误率倍数由首发 18.1911 到实算 19.5958，差 +1.4047。 限制：BB72 基线首批超差，加至 40 万次后相容。码距 7 两个基线的次序有变化。未重训或重建动态停机。
- [GraphQEC 图 S1 追加样本后的匹配阈值](results/graphqec-pooled-fit-20261218/metrics.json)：正文阈值为 0.005299，首发计数重算 0.005298725，差 −0.000000275。本地合并后为 0.005274648，差 −0.000024352，仍超差。 限制：只更新码距 7、p=0.0045 的计数。此点对阈值的局部影响排第 36/40，不能用单点通过推断整条曲线达标。
- [GraphQEC 图 S1：40 点计数波动与共同阈值](results/graphqec-joint-fit-20261218/metrics.json)：图 S1 原文阈值 0.005299，合并追加计数后为 0.005274648，差 −0.000024352。首批与合并批对首发计数的双侧抽样尾概率为 0.4953、0.4303。 限制：只在逐格同率且抽样独立的假设下说明波动量级。两次本地拟合均超出原文印数范围，未重训或重跑 BB144。
- [Hu 等 GraphQEC 表 1：颜色码经典基线排序与配对约束](results/graphqec-ranking-20261218/metrics.json)：表 1 的 d=7 印数 0.0192 并列，首发 BP 多错 2 次，本地少错 203 次，每轮差 −0.00045873。两批分别校正五个码距后均仅 d=3、9、11 对任意配对稳健。 限制：两法同为 8 万次，逐次共同错数未知。补样在另一 p 值，不重复累加。沿用 BB144 已完成的 40 万次推理，未重训。
- [Hu 等 GraphQEC 表 1 中两种 BB 码的失败结构](results/graphqec-bb-failures-20261218/metrics.json)：BB144 网络原印数 0.0000955，本地 0.0000949776，差 −0.0000005224。基线相对网络的 S11 倍率从首发 18.1911 到本地 19.5958，主要来自错块率的 14.9021 倍。 限制：四行均超出印数半个末位，按整次样本三倍合并标准误与首发相容。沿用 BB144 网络 40 万次与基线 8 万次，未复现训练与动态停止。
- [Hu 等 GraphQEC 正文 BB 阈值复算](results/graphqec-bb-thresholds-20261218/metrics.json)：BP-OSD 和网络阈值原文为 0.007582、0.007619，首发筛选差 +0.000293737、−0.000289693。原规则 72 个窗口和补回正计数后 77 个窗口均无共同命中。 限制：只复算首发计数，仍缺原预算训练与动态停止过程。零错误行不取对数。
- [GraphQEC BB 阈值：固定首发选点的四种加权](results/graphqec-bb-weights-20261218/metrics.json)：BP-OSD 与网络正文阈值为 0.007582、0.007619。等权差 +0.000293737、−0.000289693，独立位逆方差加权差 +0.000120420、+0.000207126。四种权重均未命中。 限制：按样本量、错位数和独立位逆方差加权仅作诊断。位间相关性及动态停止过程未知，未重训。

可复用源码：

- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：可参考稳定子电路采样与探测器错误模型，为理解 GraphQEC 的解码任务准备模拟输入；不包含 GraphQEC 网络，码族、噪声和输入格式需另行配置。
- [Bloqade Decoders](https://github.com/QuEraComputing/bloqade-decoders)（可借用工具；许可：Apache-2.0）：可通过统一接口试用 BP+OSD、BP+LSD 等传统解码器，作为学习 GraphQEC 时的对照方法；不含论文的神经网络，也不保证与论文比较设置一致。
- [GraphQEC 作者实现](https://github.com/Fadelis98/graphqec-paper)（作者源码；许可：MIT）：已运行作者 BB72 神经权重及 BP+OSD；CPU 线性注意力递推移植，完整范围见对照报告。

可实现部分：作者模型、权重、电路及 BP+OSD；CPU 推理移植和原公式对照见 directions/qec/GRAPHQEC_COMPARISON.md。

缺少的条件：九个 BP+OSD 噪声点分别达到发布表的 8 万次样本量。未复原按失败数和分布式时间同步停止的过程。锁定版主种子下相邻两点均超差，斜率区间只反映本地抽样波动。BB72 神经网络点仍为小样本，其他码族、原预算训练和 CUDA 对照未完成。多批采样时作者各随机流的实际分配未知。已取得 GitHub v2 精度表，完整 Zenodo 包未取得。码距 3 的 BP-OSD 初次为 0.036635，完整空闲噪声下为 0.038677，与表 1 的 0.0384 相容。GitHub v2 计数与直接运行的代码吻合，训练和速度尚未对齐。匹配基线在码距 7 有一点超差，独立仿真阈值未达印刷精度。BB 两项阈值从首发计数也未能还原，未重训模型。该比较只覆盖表 1 颜色码的基线，图 S1 的一个超差点仍保留。沿用发布权重，未重训，网络速度和其他码族另计。固定样本量，没有重训或恢复原始多进程分配。BB144 网络已按首发权重完成 40 万次解码。未重训，未恢复动态停机过程。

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

当前状态：**配套基线已运行**。d3 三轮平稳 MWPM 用十个种子评估了 30 万窗。论文逻辑错误率为 1.14%，本地为 1.16%。同批窗口按已知本地分布解码为 0.9643%，少错 587 次。理论最小错误率为 0.9398%。另按本地漂移模型测试 150 万个评分窗口。固定权重的两档渐变和中度突变与原文相容。严重突变时，已知真实噪声仍比论文高 0.809 个百分点。在线匹配在六种条件中有四种数值相容。严重突变错误率为 4.1377%，论文 3.27%，差 +0.8677 个百分点。异质噪声倍率的均值改成 1 后，在线匹配错误率为 1.125%，论文为 1.12%，差 +0.005 个百分点。冗余边界下剥离法 0/6 组相容。

运行记录：

- [Stim + PyMatching](results/mwpm-20261027/metrics.json)：d=3/5、4 种噪声，共 16,384 shots，记录逻辑错误和 95% 区间。 限制：通用表面码基线，不是 AlphaQubit、元 RL 或神经解码器复现。
- [持续/元 RL 论文的平稳 MWPM 基线](results/adaptive-rl-stationary-20261102/metrics.json)：d3 三轮、p=0.004，十种子 30 万评分窗，逻辑错误率 1.16%；原表 1.14%。 限制：精确作者噪声电路未取得；未实现 CMDA、漂移条件和消融。批量摊销不是独立窗口响应。
- [自适应解码表 1 的平稳噪声](results/cmda-faults-20261215/metrics.json)：论文 MWPM 为 1.14%，本地为 1.16%。同批窗口按已知本地分布解码为 0.9643%，少错 587 次。理论最小错误率为 0.9398%。 限制：已知本地模型的最优解码不代表论文 CMDA 的训练结果或漂移表现。
- [Varma 等表 1 的五种噪声漂移](results/cmda-drift-20261215/metrics.json)：150 万个评分窗口中，固定权重的两档渐变和中度突变与原文相容。严重突变时，已知真实噪声仍比论文高 0.809 个百分点。 限制：作者噪声生成器仍未取得，尚未复现 CMDA 策略训练。
- [Varma 与 Sundari 表 1、2 的在线解码](results/cmda-online-20261215/metrics.json)：在线匹配在六种条件中有四种数值相容。严重突变错误率为 4.1377%，论文 3.27%，差 +0.8677 个百分点。 限制：未确认逐门噪声和热点规则，尚未完成 CMDA 训练。
- [Varma 与 Sundari 表 1 的 Union-Find 解码](results/cmda-peeling-20261215/metrics.json)：异质噪声倍率的均值改成 1 后，在线匹配错误率为 1.125%，论文为 1.12%，差 +0.005 个百分点。冗余边界下剥离法 0/6 组相容。 限制：尚未确认作者的解码分支、边界处理和热区规则，CMDA 训练仍缺。

可复用源码：

- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：已运行的传统表面码解码对照，不包含本文神经网络或控制策略。

可实现部分：复用 Stim 与传统匹配对照，先核对已执行 d=3 试验的数据和噪声漂移协议。

缺少的条件：种子 0–9 与已执行 d3 预算已确认；仍缺精确噪声电路、CMDA 代码、NRSM 分组、热点与 PPO/Reptile 细节。d5/7 属原文计划。已知本地模型的最优解码不代表论文 CMDA 的训练结果或漂移表现。作者噪声生成器仍未取得，尚未复现 CMDA 策略训练。未确认逐门噪声和热点规则，尚未完成 CMDA 训练。尚未确认作者的解码分支、边界处理和热区规则，CMDA 训练仍缺。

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

当前状态：**作者工程部分已运行**。已完成作者归档100模型推理、六方法重算及Fig. 2d/2e归档图重绘；12项LEPR、6项抑制比及原cells标准误与归档一致。MLE用作者缓存，未重训。另完成ED8a论文模型重建和原图端点定量对照，前次复用已有样本、未新采样；d3/d5明显不符，另两组较接近，未完整重现。具体仿真偏差原因未定位，不把本地边界约定直接当成原因。整篇仍为部分复现，ED8b、MLE端到端和原预算训练未完成。详见 directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md。固定前缀K=1/2/5/10的本地成本扩展另见 directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md。新增 400 万次采样。4 到 20 轮的 d3/d5 抑制比原图约 2.00→2.06，主方案 1.841→1.570。未分解图为 2.058→2.130，仅作诊断。1,600 万次配对中普通匹配通过 2/6 个端点，关联匹配通过 0/6。7/9 的原图降幅为 19.38%，正文概括为约 17%。五组已有计数的固定比例混合不能同时满足六个原图窗口，其中三个窗口已构成冲突。按计数中心，所有固定权重中最小的最大偏差在原图误差棒半长的 17.0405 至 17.0582 倍之间。 普通匹配有 16 轮、关联匹配有 19 轮与原图不相容。未分解匹配在 20 轮中均未被排除，原六个判定点仍为 0/6。

运行记录：

- [中性原子作者权重解码重算](results/neutral-atom-decoding-20261101-r2/metrics.json)：十配置共100模型，四轮d=3/5存储；12项LEPR、6项码距抑制比与作者归档输出一致。d=5 MLE/ML/Hybrid分别1.0790/0.7041/0.6228 %/轮；d=3分别1.8232/1.3317/1.3346 %/轮，混合略逊于纯神经集成。逐配置与逐记录输出完整保存。 原cells重画Fig. 2d，Bare ML/ML w loss对应Hybridbare/Hybrid，d3图值按象限先换算；派生PNG/SVG/JSON保存在同结果目录paper-figure-2d/，无新推理。 原cells 3/25/26/27重画Fig. 2e，完整曲线、原样图与仅修正d3 MLE区间引用的图保存在paper-figure-2e/；复用已有预测，无新推理或采样。 限制：仅归档权重推理，无训练或新模拟采样；MLE从作者缓存读取，未运行求解器。归档与正式版配置不同；纯ML d5为0.7041%，正式版为0.71%。未独立确认全部训练划分，d3象限记录不视作独立shots。Fig. 2e原区间名义覆盖率65.865%，原d3 MLE阴影误引用d5，修正版不改点值；作者NumPy为1.22.4、本机1.26.4；尚未在作者版本重做并列值排序，正式版逐点值未取得。ED8a新采样单列qec-neutral-atom-rounds；ED8b尚未完成。
- [中性原子解码集成收益与成本](results/neutral-atom-decoding-cost-20261101-r2/metrics.json)：固定checkpoint前缀K=1/2/5/10，无新训练。K5相对K10模型存储减半，两配置两遍的CPU单条热调用下降；d5 Hybrid LEPR从0.6228升至0.6633 %/轮，d3从1.3346降至1.3298 %/轮，未证明稳定优势。全部两遍耗时与IQR保留。 限制：本地固定前缀扩展，未重复随机子集；成本只测d5-X和d3-X-ll。批量计时波动，含单块测量；RSS不是模型字节。MLE只用缓存，未测完整MLE/Hybrid在线成本；归档与正式版差异和原部分复现状态不变。
- [中性原子论文 ED8a 轮数仿真](results/neutral-atom-rounds-20261101/metrics.json)：按论文描述的p=0.006旋转CSS表面码与普通MWPM，d=3/5/7/9、1–20轮共80点、2560万shots；20轮相对4轮的相邻码距抑制比变化为−15.35%、−17.99%、−19.37%。总墙钟609.52秒，峰值RSS约111.31 MiB；保存电路、整数计数和逐点区间。 限制：ED8a未完整重现：原图d3/d5在4→20轮基本持平或略升，本地下降且绝对水平偏低；另两组较接近。原文约17%是抑制比下降，不是改善，具体数值与读图容差见paper-comparison/comparison.json。作者电路、精确原值、DEM/匹配配置、shots/seed/版本未取得；本地时间边界保留，偏差原因未定位。读图范围不是统计区间，本地区间逐点而非同时区间。无丢失、训练或神经/MLE比较，不代表ED8b。未保存原始shots；墙钟不是实时延迟。
- [Bluvstein 等 ED8a 的解码设置](results/ed8a-rounds-20261215/metrics.json)：新增 400 万次采样。4 到 20 轮的 d3/d5 抑制比原图约 2.00→2.06，主方案 1.841→1.570。未分解图为 2.058→2.130，仅作诊断。 限制：更换匹配图能改变 d3/d5 的趋势，无法由此确定原文参数。
- [Bluvstein 等扩展数据图 8a 的三条曲线](results/ed8a-correlated-20261216/metrics.json)：1,600 万次配对中普通匹配通过 2/6 个端点，关联匹配通过 0/6。7/9 的原图降幅为 19.38%，正文概括为约 17%。 限制：首轮多等待一次仅通过 1/6 个端点，作者匹配图与时序仍未知。
- [Bluvstein 扩展数据图 8a 的共同解码条件](results/ed8a-envelope-20261216/metrics.json)：五组已有计数的固定比例混合不能同时满足六个原图窗口，其中三个窗口已构成冲突。 限制：考虑抽样区间后未决。尚不能排除真实概率的混合，原文时序和解码配置未确定。
- [Bluvstein 扩展数据图 8a 的整条曲线](results/ed8a-shape-20261216/metrics.json)：按计数中心，所有固定权重中最小的最大偏差在原图误差棒半长的 17.0405 至 17.0582 倍之间。 限制：图上半长的统计含义未知。考虑抽样误差的保守区间仍允许全部点相容。
- [ED8a 60 窗口同时概率检验](results/ed8a-joint-20261217/metrics.json)：普通匹配有 16 轮、关联匹配有 19 轮与原图不相容。未分解匹配在 20 轮中均未被排除，原六个判定点仍为 0/6。 限制：仅复用 1,600 万次本地仿真。原图半棒的含义、解码配置及作者预算未确认。

可复用源码：

- [Surface code data and analysis](https://zenodo.org/records/15685795)（作者源码；许可：CC-BY-4.0）：作者实验数据、网络与100个权重；运行原预处理和推理并重算缓存MLE混合结果。

可实现部分：作者 DenseDecoder、MemorySimulator、Preprocess、全部公开测试数据和权重；原 Notebook LEPR/抑制比汇总及 Fig. 2d/2e 绘图。ED8a 复用 Stim 无噪声表面码结构与 PyMatching，按论文描述插入 Pauli 噪声。

缺少的条件：未重跑原预算预训练/微调及其收益对照；正式版 GELU/Adam 与归档 ReLU+Dropout/AdamW 及调度指标有差异；完整训练划分独立性未确认；MLE 逐 shot 丢失模型、参数标定和求解器未重建。Fig. 2e 作者 NumPy 版本与正式版逐点原值未取得，原绘图区间问题另列。ED8a 已完成原图端点读图对照但未完整重现，d3/d5 明显不符；缺作者电路、精确逐点值、DEM/匹配设置及 shots/seed/版本，具体偏差原因未定位；ED8b 原 Fig. 3 电路、无丢失/加倍 Pauli 噪声与 MLE 未完成。仅要求软件与仿真，不以硬件复建或真实反馈为条件。更换匹配图能改变 d3/d5 的趋势，无法由此确定原文参数。首轮多等待一次仅通过 1/6 个端点，作者匹配图与时序仍未知。考虑抽样区间后未决。尚不能排除真实概率的混合，原文时序和解码配置未确定。图上半长的统计含义未知。考虑抽样误差的保守区间仍允许全部点相容。

比较方式与限制：沿用四轮 LEPR、六方法同数据比较及原象限/基底聚合；12项LEPR和6项抑制比与归档一致。Fig. 2d 归档数值和四条系列已重现，正式版抑制比1.24(5)、1.69(8)、2.14(13)与本地舍入值一致；图例Bare ML/ML w loss对应Hybridbare/Hybrid。d3图值先逐象限换算再平均，打印表先平均概率再换算。d5 Hybrid优于MLE/ML，d3 Hybrid略逊于ML；归档纯ML 0.7041与正式版0.71分列。 Fig. 2e 已执行原 cells 3/25/26/27；记录加权、>0.5判错、末点N−1，与2d打印表不同；原阴影引用问题另存修正版，点值不变。ED8a 复用已有80点采样与原图端点比较，未完整重现：d3/d5绝对水平与4→20轮变化明显不符，另两组较接近。原文约17%指抑制比下降，不是改善；撤回仅凭区间包含17%而作的趋势相近概括。具体数字读主报告和paper-comparison/comparison.json，读图容差不是作者统计区间，本地逐点区间不是同时区间。

来源与版本：

- [Nature 649, 39–46 (2026); online 2025-11-10; early arXiv:2506.20661 has a different title](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/)：Fig. 2、相关正文、Methods / Decoding、Loss detection、Benchmarking surface code 及 Extended Data Fig. 8a/b 仿真说明；非全篇精读
- [published 2025-06-24; updated 2025-06-25; ZIP MD5 4c45c542b63a9bbcda7f2fbd85577eb8](https://zenodo.org/records/15685795)：SurfaceCodeAnalysis.ipynb cells 3、13–23、25–27、ML_decoder、Data；原权重推理、汇总及 Fig. 2d/2e 绘图已执行
- [Stim 1.16.0; accessed 2026-11-01](https://github.com/quantumlib/Stim/blob/v1.16.0/src/stim/gen/gen_surface_code.cc)：表面码生成器；复用无噪声 rotated_memory_z 的门序、detector、observable，论文噪声由本地包装插入
- [arXiv:2207.06431v1; Nature 614, 676–681 (2023), DOI 10.1038/s41586-022-05434-1](https://arxiv.org/html/2207.06431v1)：ED8a ref. 131 的 Fig. S11；仅参考邻接次序和末端测量，不采用完整 Google ZXXZ/CZ+H 模型

## Unitary fault-tolerant encoding of Pauli states in surface codes

[论文](https://doi.org/10.1038/s41534-026-01362-4) · `arxiv:2601.05113`

平台：旋转和非旋转表面码，码距 3、5、7、9、11，电路级噪声下制备逻辑零态。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。用作者 450 条 Z 态电路采样 14.1 亿次。表 1 的 30 种设计逐项相符。图 5 的 370 个可读点有 306 个在预设容限内，UE 与 ME 可成对比较的 111 组均为 UE 错误率更低。旋转 UEA 的原电路有 4/67 点达标。按整次试验选择电路，额外噪声分支至少要占 97.40% 才能覆盖 67 个可读点。逻辑加态按两组种子各采样 14.1 亿次。新旧两批各有 360/362 个可读点达标，超差点不同。234 组编码排序中，新批 233 组与原图同向，合并后 234 组同向。原仿真仍通过 360/362 点。假设坐标相对误差至多万分之一，362 点同时兼容千万次一倍标准误和四千万次两倍标准误。Z 基有 64/370 点超差，X 基有 2/362 点超差。旋转布局加桥接噪声后 Z 基 67/67 点相容。正式补图与预印本标记中心最大相对差 0.0317%。添加额外 Z 翻转后，X 基旋转 UEA 由首批 64/64 通过降至 1/64。 码距 7 两处新批进入原容差。合并不重叠计数后 S4 通过 361/362，旋转 ME 码距 11 仍超差。 旋转 ME 码距 11 累计 177/6,000 万，每百万次比图高 1.55，仍超差。旋转 UEA 码距 7 双批的同率检验取决于原图分母。 按 4000 万次和相对读图误差 10⁻⁴，362 个加态区间中 105 个只允许 4 的倍数，257 个也允许其他余数。 两版各 272 组中 271 组方向相同。旋转 ME 码距 9 到 11 的抑制比，正式版约 11.9296，固定双批为 5.5926，差 −6.3370。 索引 5 原图每百万次 1.4000 个错误，原方法 2.9500，差 +1.5500。改权重为 2.8333，差 +1.4334，均超出 1.2151 的容差。相邻两点仍通过。 加态 225 组中 178 组两布局均有图值，两版各 174 同向、3 反向、1 并列，布局差均在两侧原容差之和内。 150 组中有 109 组读数齐全，两版均为 UE 错误率最低，本地一致 109/109。最差的 S4 最低率读数 0.14666052，本地 0.14725750，差 +0.00059698。 两个版本各 24 组原图和固定双批曲线均有交点。非旋转 UE 码距 9 至 11 的交点从图上约 0.0717286 移到 0.0720148，差 +0.0002862。 正式版 S4 的 332 个可比区间与仿真全部同向。斜率最大差在旋转 ME 码距 11，原图 7.695453、双批 5.575638，差 −2.119815。预印本同处差 −2.120182。

运行记录：

- [Colmenarez 等表 1 与图 5 的表面码逻辑零态制备](results/colmenarez-fig5-20261213/metrics.json)：用作者 450 条 Z 态电路采样 14.1 亿次。表 1 的 30 种设计逐项相符。图 5 的 370 个可读点有 306 个在预设容限内，UE 与 ME 可成对比较的 111 组均为 UE 错误率更低。 限制：旋转 UEA 有 63/67 超差，非旋转 UEA 有 1/66 超差。桥接位加噪和独立重采仅作诊断。未确认作图电路版本、逐点次数和误差棒含义，未跑补图 S4 的加态。
- [表面码图 5a 的桥接位噪声](results/colmenarez-bridge-20261215/metrics.json)：旋转 UEA 的原电路有 4/67 点达标。按整次试验选择电路，额外噪声分支至少要占 97.40% 才能覆盖 67 个可读点。 限制：混合区间只针对两组既有计数。作者作图电路和另 8 个点仍无法确定。
- [Colmenarez 等的表面码逻辑加态](results/colmenarez-plus-20261215/metrics.json)：14.1 亿次采样。原图可读的 362 点中 360 点在容限内，两点超差。234 组配对的方案优劣全部同向。 限制：88 点没有独立读数。两处超差均在旋转布局，论文未公开逐点预算与误差棒定义。
- [Colmenarez 等的逻辑加态图 5](results/colmenarez-slice-20261215/metrics.json)：新增 14.1 亿次采样。新旧两批各有 360/362 个可读点达标，超差点不同。234 组编码排序中，新批 233 组与原图同向，合并后 234 组同向。 限制：合并后码距 7 仍有两点超差。原论文未给逐点试次和误差棒的统计含义。
- [Colmenarez 等图 5 加态的采样次数](results/colmenarez-counts-20261215/metrics.json)：原仿真仍通过 360/362 点。假设坐标相对误差至多万分之一，362 点同时兼容千万次一倍标准误和四千万次两倍标准误。 限制：作者采样次数与区间倍数无法分别确认。
- [Colmenarez 等图 5 与补图 S4](results/colmenarez-basis-20261215/metrics.json)：Z 基有 64/370 点超差，X 基有 2/362 点超差。旋转布局加桥接噪声后 Z 基 67/67 点相容。 限制：额外噪声是本地诊断，X 基未做相同改动。
- [Colmenarez 图 5a 与补图 S4](results/colmenarez-mirror-20261215/metrics.json)：正式补图与预印本标记中心最大相对差 0.0317%。添加额外 Z 翻转后，X 基旋转 UEA 由首批 64/64 通过降至 1/64。 限制：两基不能用同一比例追加共轭轴翻转，作者作图电路未确认。
- [Colmenarez 三处临界低计数点的 5500 万次对照](results/colmenarez-highcount-20261216/metrics.json)：各追加 5000 万次后，逻辑加态旋转 UE d=3 和零态非旋转 UEA d=9 进入容限；旋转 ME d=11 仍略超收紧后的容限。 限制：ME d=11 偏差约 1.6e-6 不能用泊松波动解释；整篇保留部分复现。
- [Colmenarez 旋转 ME d=11 电路与误差棒一手核查](results/colmenarez-me-d11-20261217/metrics.json)：直接读取 Zenodo v1 确认电路与表 1 完全一致；作者示例误差棒多除了 √N，原图误差棒与 N=10⁷ 二项标准误一致；167/5500 万仍比原图高约 1.64e-6。 限制：无法区分原图 14/10⁷ 是偶发低计数还是作图电路版本差异。
- [Colmenarez S4 旋转 ME d=11 噪声相容性 Astra 审查](results/astra-colmenarez-review-20261217/metrics.json)：目标点入容限要求 RX 相位错误 ≤0.9472p，其余 28 个低噪声点共同要求 ≥0.9935p，无交集；14/10⁷ 的超几何条件尾概率约 0.00156。 限制：低阶敏感性分析，未核对 v2 作图电路，保留原超差判定。
- [Colmenarez 补图 S4，两个码距 7 的偏差随采样缩小](results/colmenarez-s4-repeat-20261217/metrics.json)：码距 7 两处新批进入原容差。合并不重叠计数后 S4 通过 361/362，旋转 ME 码距 11 仍超差。 限制：追样按旧残差选点，88 个条件缺读数。未确认作者逐点分母与作图版本。
- [Colmenarez 图 5 加态与正式版 S4：计数诊断报告](results/colmenarez-exact-20261217/metrics.json)：旋转 ME 码距 11 累计 177/6,000 万，每百万次比图高 1.55，仍超差。旋转 UEA 码距 7 双批的同率检验取决于原图分母。 限制：原始采样次数未知。宽支持的情形仅报上界 1，追加条件有选择偏差，不改变 361/362 的累计判定。
- [Colmenarez 补图 S4 对应加态读数能否确定错误数是 4 的倍数？](results/colmenarez-residues-20261217/metrics.json)：按 4000 万次和相对读图误差 10⁻⁴，362 个加态区间中 105 个只允许 4 的倍数，257 个也允许其他余数。 限制：只用预印本图 5 加态坐标。候选分母、点内伯努利模型和条件概率不能确认作者预算或跨点独立性。
- [Colmenarez 加态的相邻码距抑制](results/colmenarez-distance-20261218/metrics.json)：两版各 272 组中 271 组方向相同。旋转 ME 码距 9 到 11 的抑制比，正式版约 11.9296，固定双批为 5.5926，差 −6.3370。 限制：固定双批通过 360/362 点，加入四处追样后为 361/362。比值比较未加入追样，也未另设容差。
- [Colmenarez 补图 S4 的剩余偏差与匹配图边权](results/colmenarez-dem-20261218/metrics.json)：索引 5 原图每百万次 1.4000 个错误，原方法 2.9500，差 +1.5500。改权重为 2.8333，差 +1.4334，均超出 1.2151 的容差。相邻两点仍通过。 限制：重放已有 8,000 万次，不增加独立样本。分解方式只用于排查，作者实际作图版本和试次分母未知。
- [Colmenarez 加态：旋转与非旋转布局对照](results/colmenarez-layout-20261218/metrics.json)：加态 225 组中 178 组两布局均有图值，两版各 174 同向、3 反向、1 并列，布局差均在两侧原容差之和内。 限制：41 组缺两侧，6 组缺非旋转。两版共用样本，排序对照不覆盖逐点超差。
- [Colmenarez 加态：三种编码中逐点最低者](results/colmenarez-best-20261218/metrics.json)：150 组中有 109 组读数齐全，两版均为 UE 错误率最低，本地一致 109/109。最差的 S4 最低率读数 0.14666052，本地 0.14725750，差 +0.00059698。 限制：41 组缺图值，其中 22 组三者皆缺。全体原图单点仍通过 360/362，排序一致不消除数值偏差。
- [Colmenarez 加态相邻码距曲线交点](results/colmenarez-crossings-20261218/metrics.json)：两个版本各 24 组原图和固定双批曲线均有交点。非旋转 UE 码距 9 至 11 的交点从图上约 0.0717286 移到 0.0720148，差 +0.0002862。 限制：交点是读图诊断。固定双批通过 360/362，未纳入选择性追样。
- [Colmenarez 加态逻辑错误率随 p 的相邻斜率](results/colmenarez-p-slopes-20261218/metrics.json)：正式版 S4 的 332 个可比区间与仿真全部同向。斜率最大差在旋转 ME 码距 11，原图 7.695453、双批 5.575638，差 −2.119815。预印本同处差 −2.120182。 限制：88 个区间缺读，未跨缺口连接。斜率为本地诊断，不并入追样，固定双批仍为 360/362。

可复用源码：

- [Surface code encodings](https://zenodo.org/records/18014961)（作者源码；许可：CC-BY-4.0）：原包的 noisy_circuits、clean_circuits 以及 plot_main.py 的错误率计算方法。
- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：采样检测事件和可观测量，构建检测器错误模型。
- [PyMatching](https://github.com/oscarhiggott/PyMatching)（可借用工具；许可：Apache-2.0）：沿用作者方法，以未分解的检测器错误模型批量解码。

可实现部分：Zenodo v1 的 ME、UE 和 UEA 电路，Stim 采样和 PyMatching 解码方法。预印本的矢量源图可与正式版标记逐点核对。

缺少的条件：逻辑零态的旋转 UEA 有 63/67 点超差，非旋转 UEA 有 1/66 点超差。桥接位加噪和独立重采仅作诊断。作者作图电路和另 8 个点仍无法确定。逻辑加态有 88 点没有独立读数。首次两处超差都在旋转布局，两批合并后两种布局在码距 7 各有一处超差。未确认逐点次数和误差棒含义。作者采样次数与区间倍数无法分别确认。额外噪声是本地诊断，X 基未做相同改动。两基不能用同一比例追加共轭轴翻转，作者作图电路未确认。

比较方式与限制：表 1 只计含 CX 的层。非旋转 d = 5 的 UE 按表和原件为 52 个门，正文写 44。图 5 按布局、方案、码距与错误率比较，合并共享的 ME，未读到的点留空。

来源与版本：

- [npj Quantum Information 12, 159 (2026)](https://www.nature.com/articles/s41534-026-01362-4.pdf)：第 4–7 页式 (1)–(3)、图 3–5、表 1 和数据声明
- [arXiv:2601.05113 源包，2026-12-13 取得](https://arxiv.org/src/2601.05113)：main.tex 及 fig-5-zero-new.pdf 的逻辑零态曲线和误差棒
- [Colmenarez 等正式版补充材料](https://static-content.springer.com/esm/art%3A10.1038%2Fs41534-026-01362-4/MediaObjects/41534_2026_1362_MOESM1_ESM.pdf)：图 S4 为加态，另查补充材料有无逐点采样次数
- [Zenodo v1，2025-12-20，CC BY 4.0](https://doi.org/10.5281/zenodo.18014961)：surface_code_encodings.zip 内 Z 态的全部噪声和无噪声电路及 plot_main.py 第 69–143 行
- [互联网档案馆 2026-12-08 快照](https://web.archive.org/web/20261208172153id_/https://zenodo.org/records/18014961/files/surface_code_encodings.zip)：原始压缩包。大小和 MD5 与 https://web.archive.org/web/20261208172152/https://zenodo.org/records/18014961 的 Zenodo 记录一致

## Agentic AI for Discovering Fault-Tolerant Quantum Circuits

[论文](https://arxiv.org/abs/2611.18504) · `arxiv:2611.18504`

平台：全连接 Clifford 电路上的五比特完美码、Steane 码、Reed–Muller 码、色码、表面码和 144 比特 gross 码，立方体连线的八比特码，以及原生近邻布局的旋转表面码。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。v1 表 III 双向转换、表 I 四条制备基线、表 II 三条立方码基线，以及 v2 逻辑 H 和两条 Zen 基线均符合原表。按公开原件修正 ME 后，三项二阶偏差归零。ME 读出后用软件跟踪纠正时，原生表面码 11 行数值全部吻合。显式执行条件 Z 时，四条 ME 均多一层。另核对 gross 码附录的物理态和全部表列数值，一至六阶静默超重数均为零。原表标作 010101000000，在 Bravyi 等表 7 的基下读作 010010000011。表 I 标注 010101000000，独立逻辑基读作 010010000011，相差 5 位。固定基平移有 36 种读数，原顺序无命中，另许重排时有 6 个偏移可命中。表 I 为 010101000000，固定基为 010010000011，相差 5 位。144 个合法映射中最少仍差 3 位。144 个物理置换给出 36 个不同读数，最近的仍差 3 位。已证明 144 个置换覆盖所有保持两类行空间的重编号，最近的读数仍差 3 位。16 种预设规范相对原文 010101000000 相差 2 至 9 位。本地和公开库的 24 个算符全部相同，读数 110001110001 与论文 010101000000 相差 5 位。4,096 个把本地标签映至表 I 标签的矩阵全部奇异，最大秩 10，缺两维。384 种群自同构下，原串与目标的轨道秩始终为 6 和 4，无法相互变换。

运行记录：

- [Lahiri 与 Marquardt 第一版表 III 的双向码转换](results/lahiri-code-switch-20261211-r2/metrics.json)：两方向共 14 项与原文相同。正向深度 20、双比特门 40 个，反向深度 4、双比特门 22 个。图 6a 的错误门序在原位置重现一个静默单故障。 限制：覆盖两条给定电路和论文的单故障模型。整篇的其他电路与大语言模型搜索未在本轮重跑。
- [Lahiri 第一版表 I 引用的三条 Zen 逻辑零态制备基线](results/lahiri-state-preparation-20261211-r2/metrics.json)：7、19、25 比特电路在原表精度下逐项一致。深度 8、18、16，herald 为 1.33、12.53、10.93。距离 5 的两条电路合计枚举 775,677 对双故障，静默超重数为 0。 限制：覆盖三个指定文件和原文的故障模型，未重训 Zen 的强化学习算法，也未重跑 Lahiri 的候选搜索。
- [Lahiri 表 I 引用的 Goto 七比特制备基线](results/lahiri-goto-preparation-20261211/metrics.json)：按 Goto 图 1c 的门序和 Methods 的目标态，重现深度 7、双比特门 11、herald 2.53、waste 7.00。199 种单故障中，静默超重数为 0。 限制：按 Lahiri 的评分计算距离 3 所需的单故障。Goto 原论文在另一噪声模型下的逻辑门错误率属于不同目标。
- [Lahiri 表 II 引用的三条立方码逻辑 Hadamard 电路](results/lahiri-cube-hadamard-20261213-r2/metrics.json)：三条电路各七项与原表一致，不可解码代价分别为 32.33、42.93、54.47。逐个注入 1,002 种单故障，静默逻辑错误均为零。 限制：本次复现 Kuehnke 图 3 的三条已发表基线。表 II 中作者新发现的三条电路及生成候选电路的语言模型搜索仍待复现。
- [Lahiri 与 Marquardt 第二版表 II 的 Reed–Muller 逻辑 H](results/lahiri-rm-hadamard-20261213/metrics.json)：两辅助比特电路的 64 种理想分支都实现逻辑 H。819 种单故障中无静默超重，不可解码代价 0.00，深度 37，双比特门 46 个，逐项符合原表。 限制：只检验第二版图 6 给出的两辅助比特程序，未重跑语言模型搜索。
- [Lahiri 第二版表 I 引用的 Zen 五比特和十九比特制备电路](results/lahiri-zen-v2-20261213-r2/metrics.json)：按 Zen 附录 M 和 S 的门序，两行逐项相同。五比特逻辑一态的 waste 为 14.67，十九比特逻辑零态的 384,727 对双故障中无静默超重。 限制：同为 12 个双比特门的仓库电路 waste 为 16.80，门序与附录不同。第一版十九比特的四辅助位电路另列。
- [Lahiri 表 I 原生表面码的作者电路和初次基线重建](results/lahiri-surface-20261213-r3/metrics.json)：作者电路深度依次为 6、7、7、7，各自检到一至四阶均无静默超重。初次重建的三条 UEA 和码距 3 的 ME 数值吻合。码距 5、7、9 的 ME 二阶静默数分别多 5,248、25,664、78,464。 限制：码距 7 的完整数据取自第一版。初次重建在数据位做 H，即使各检查独立换序仍至少多 4,480、23,744、74,880 对。改在辅助位做 H 并反转 CX 后有四种顺序符合二阶数，后续由原文件确定具体门序。
- [Lahiri 表 I 与 Colmenárez Gómez 公开的七条 ME、UEA 原始电路](results/lahiri-surface-sources-20261213/metrics.json)：四条 ME 均在辅助位做 H，按本地 3201 顺序控制 CX。码距 5、7、9 的二阶静默数为 19,936、107,904、345,312，三项差值均为 0。末端用软件跟踪纠正时，七条基线逐项符合原表。 限制：码距 7 取第一版原值，其余取第二版。原件没有显式条件 Z，本地按实际读出顺序补入纠正。软件跟踪为 7 层，显式执行为 8 层，比原表多 1 层。尚未确认 Lahiri 的导入规则，未重跑搜索。
- [Lahiri 表 I 的 144 比特 gross 码逻辑态制备](results/lahiri-gross-20261213/metrics.json)：附录指定物理态在全部理想分支上成立。一至六阶静默超重数均为 0，深度 15，双比特门 828，herald 为 105.60，waste 为 0.00，均符合原表。 限制：原表将 30 处翻转标作 010101000000。按 Bravyi 等表 7 的逻辑基读到 010010000011。未取得作者完整逻辑算符，未重跑搜索。
- [Lahiri 与 Marquardt 表 I 的逻辑位串](results/lahiri-gross-basis-20261215/metrics.json)：表 I 标注 010101000000，独立逻辑基读作 010010000011，相差 5 位。固定基平移有 36 种读数，原顺序无命中，另许重排时有 6 个偏移可命中。 限制：事后选择位序或换基无法证明作者采用了该逻辑基。
- [Lahiri 与 Marquardt 表 I 的逻辑字](results/lahiri-automorphisms-20261215/metrics.json)：表 I 为 010101000000，固定基为 010010000011，相差 5 位。144 个合法映射中最少仍差 3 位。 限制：未取得完整的有序逻辑算符，未排除其他基或更一般的置换。
- [Lahiri 表 I 的逻辑位串](results/lahiri-incidence-20261215/metrics.json)：144 个物理置换给出 36 个不同读数，最近的仍差 3 位。 限制：作者有序逻辑基未取得，结论不涵盖只保持行空间的变换。
- [Lahiri 表 I 的物理位编号](results/lahiri-rowspace-20261215/metrics.json)：已证明 144 个置换覆盖所有保持两类行空间的重编号，最近的读数仍差 3 位。 限制：固定逻辑基下无法命中，作者所用有序逻辑基未知。
- [Lahiri 等表 I 的逻辑基](results/lahiri-logical-20261216/metrics.json)：16 种预设规范相对原文 010101000000 相差 2 至 9 位。 限制：未取得作者的有序逻辑算符，无法据此判定原文标签有误。
- [Lahiri 表 I 与 qLDPC 标准形](results/lahiri-standard-20261216/metrics.json)：本地和公开库的 24 个算符全部相同，读数 110001110001 与论文 010101000000 相差 5 位。 限制：作者选取的有序逻辑基仍未知。
- [Lahiri 表 I 的逻辑标签与平移约束](results/lahiri-commutant-20261216/metrics.json)：4,096 个把本地标签映至表 I 标签的矩阵全部奇异，最大秩 10，缺两维。 限制：只排除保持两种标准平移作用的换基，作者有序逻辑基仍不明。
- [Lahiri 表 I 的环面平移与逻辑标签](results/lahiri-normalizer-20261216/metrics.json)：384 种群自同构下，原串与目标的轨道秩始终为 6 和 4，无法相互变换。 限制：未确定作者十二对有序逻辑算符，目标标签仍相差 5 位。

可复用源码：

- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：按作者程序和被引电路模拟态制备、逻辑门与码转换，检查理想输出、辅助读出和故障传播。

可实现部分：v2 第 18–21 页的原生表面码多码距制备、Reed–Muller 逻辑 H 和 144 比特 gross 码制备程序。v1 图 3b 和附录 D.4 的双向转换电路。基线取自 Goto、Zen、Colmenarez 的论文和 Zen、Kuehnke 的公开实现，以及 Colmenárez Gómez 在 Zenodo 发布的四条 ME 和三条 UEA 原始电路。

缺少的条件：未取得完整搜索器与验证器，缺原始提示及反馈格式、工具限额、岛数、冷启动轮数、各档调度和迁移周期。图 3a、4 只重读作者结果，未重跑语言模型搜索。部分全连接制备、六边形布局和立方码新电路缺逐门清单。未取得作者的 gross 码完整逻辑算符，不能独立确认表 I 的位串标注。ME 原件无显式条件 Z，Lahiri 与 Marquardt 导入时如何处理末端纠正仍不确定。事后选择位序或换基无法证明作者采用了该逻辑基。未取得完整的有序逻辑算符，未排除其他基或更一般的置换。作者有序逻辑基未取得，结论不涵盖只保持行空间的变换。固定逻辑基下无法命中，作者所用有序逻辑基未知。未取得作者的有序逻辑算符，无法据此判定原文标签有误。作者选取的有序逻辑基仍未知。只排除保持两种标准平移作用的换基，作者有序逻辑基仍不明。未确定作者十二对有序逻辑算符，目标标签仍相差 5 位。

比较方式与限制：按版本保留表 I 两条不同的十九比特基线。原生表面码用 v2 程序，码距 7 的具体数值取自 v1 表 I。整数逐项比较，代价按两位小数比较。v1 图 6a 是转换失败的反例，v2 图 6 是逻辑 H。分开原始电路的制备和验证，按 MX 次序补入本地纠正，分别计算软件记录和显式条件 Z 的深度。用 v2 图 5 与表 III 核对显式反馈计时。gross 码分别对照附录 flip 指定的物理态和 Bravyi 等表 7 逻辑基下的读数。

来源与版本：

- [arXiv:2611.18504v2](https://arxiv.org/pdf/2611.18504v2)：第 3–5 页条件门、并行压缩与选优，第 6–10 页表 I–III 和模型档位，第 11–12 页图 3–4 的工具和模型对照，附录 B、D 的验证、搜索、提示和四个程序，图 5–6 的电路及第 21–22 页图 7–8 的搜索笔记
- [arXiv v2 源包](https://arxiv.org/src/2611.18504v2)：表 I、II 和附录中原生表面码、两辅助比特 Reed–Muller 逻辑 H 和 gross 码制备的 build_circuit 程序，Figures 下的 storm_trajectory_ablation.pdf、tiers_small.pdf 和 circuit_storm.pdf，New_arxiv4.tex 中的笔记原文
- [arXiv:2308.07915v2](https://arxiv.org/pdf/2308.07915v2)：Bravyi 等表 3、式 (16) 与表 7，gross 码的校验矩阵与十二对逻辑算符
- [arXiv:2611.18504v1](https://arxiv.org/pdf/2611.18504v1)：第 6 页表 I、第 8 页表 II、第 10 页表 III，式 (1)、第 9 页图 3、第 11 页图 4、图 5、6a 与附录 B、D.4
- [arXiv v1 源包](https://arxiv.org/src/2611.18504v1)：表 I、II 的逐行参考值、两张矢量线路图、Figures/storm_trajectory.pdf 的线性刻度搜索轨迹与附录 D.4 的 build_circuit
- [arXiv:2505.20261v2](https://arxiv.org/pdf/2505.20261v2#page=7)：Kuehnke 等人图 3(a–c)，八比特立方码的三个逻辑 Hadamard 操作
- [2acfa82598e8d6c2ba1f60975aca60cf03d3114d](https://github.com/erkue/htlogicalgates/tree/2acfa82598e8d6c2ba1f60975aca60cf03d3114d)：examples 中图 3 的三个电路文件，src/htlogicalgates/resources 下的码定义与连接图
- [849341f5d7cf9051a721f5beb3bb4a6618e43e2a](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/circuits)：v1 表 I 的 7_3、19_4_0、25_0_1，以及与附录 M 对照的五比特 5_3_5.stim
- [Phys. Rev. X 15, 041012 (2025)](https://doi.org/10.1103/gqpr-dgz7)：Zen 等表 III 的目标生成子与逻辑 Z，附录 M 第二条、附录 S 的制备电路和图 9a 的测量编码门序
- [Scientific Reports 6, 19578 (2016)](https://doi.org/10.1038/srep19578)：Goto 的 Methods，七比特码的稳定子与逻辑算符
- [Scientific Reports 6, 19578 (2016)](https://www.nature.com/articles/srep19578/figures/1)：图 1c，八条线上的制备与验证顺序
- [npj Quantum Information (2026)](https://doi.org/10.1038/s41534-026-01362-4)：Colmenarez 等第 3 页的稳定子符号约定、图 2 和图 3 的幺正编码、第 6 页表 1 的门数与深度、第 7 页数据来源
- [Colmenarez 等正式版补充材料](https://static-content.springer.com/esm/art%3A10.1038%2Fs41534-026-01362-4/MediaObjects/41534_2026_1362_MOESM1_ESM.pdf)：图 S1–S5。图 S4 含逻辑加态的 ME 错误率曲线，未给出逻辑零态 ME 的逐门电路和反馈计时
- [Zenodo v1，2025-12-20，CC BY 4.0](https://doi.org/10.5281/zenodo.18014961)：Colmenárez Gómez 发布的 surface_code_encodings.zip，clean_circuits/rotated_surface_code 下的 measurement_encoding/Z 和 unitary_encoding_with_ancilla/Z
- [互联网档案馆 2026-12-08 快照](https://web.archive.org/web/20261208172153id_/https://zenodo.org/records/18014961/files/surface_code_encodings.zip)：原始压缩包。大小和 MD5 与 https://web.archive.org/web/20261208172152/https://zenodo.org/records/18014961 的 Zenodo 记录一致

## Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning

[论文](https://doi.org/10.1103/gqpr-dgz7) · `arxiv:2402.17761`

平台：二维网格 Surface-17 与全连接 Clifford 电路。距离 3 的五种码，以及距离 5 的 17 和 19 比特色码、25 比特表面码。。材料：正文摘录。收录：参考库。角色：method。

当前状态：**作者工程部分已运行**。表 I 的 20 组资源全部吻合，四项 Shor 态的容错结论依赖逻辑轴约定。图 13b 的 52 个可辨点与六条曲线的低噪声阶数均达到标准。图 13a 的 25 比特电路比图中标注少 1 个 CX。Steane 联合搜索的十次标准预算训练中，7 条探索门序达到原表资源用量，按作者最终选取规则入选 0/10。图 9b 的二次幂与两法排序复现，稳定子测量 20/20 点、flag 法 13/20 点达标，倍率为 4.302 对原文约 5。图 6 的七比特 Steane 码五条曲线全部 100 点达标，同等门数下强化学习电路较 Goto 略有改善。五比特码的 94 个可辨点全部达标，另 6 个基线点被遮挡。两种验证电路均有二阶低噪声标度。图 21 五比特逻辑 1 态的两种连通性共 75 个可辨点达标。网格多 4 个双比特门，20 个噪声点的条件逻辑错误率相对升幅为 1.95% 至 48.58%。图 21 七比特逻辑零态的两种布局共 54 个可辨值达标，另 26 个遮挡。仿真中网格条件逻辑错误率在低噪声 13 点较低，在高噪声 7 点较高。稳定子测量方法通过 20/20 点，flag 电路通过 13/20 点。两种方法均从双门故障开始出现逻辑失败。原模型的 flag 电路通过 13/20，稳定子测量通过 20/20，低噪声倍率 4.3023，原图约 5。作者文件 9_0 和 9_5 各通过 20/20 点，低噪声改善 5.286 倍，原文约 5 倍。只交换图 8e 两道门就得到相同曲线。8 份带标签电路均支持第 IV 节的逻辑轴，门数和报警辅助位数均与表 I 相同。8 种布局的双比特门数与报警位数全部吻合。22 份电路共注入 6,723 个单故障，按 CSS 判据漏报的有害故障为 0。得到原文的 49 个数据位、1 个逻辑位和码距 9，49 个状态稳定子全部符合。全连接电路新增两亿次抽样，40 点全部吻合。网格按图 8e 通过 24/28，作者另两份电路各通过 28/28。按图 8e，门错误率超过约 28.49% 时网格条件错误率才高于全连接。两类拟合各检查 171 个公共区间，均不能同时还原图例系数。仅两条五比特电路各自存在可行正权。每种码的全连接与网格电路均无法共用一组权重匹配两个面板。 144 类门序中有 48 类满足图 9b 判据，分属 5 条曲线。图 8e 印刷版仍为 13/20。 图 8e 门序仍为 13/20，稳定子基线 20/20。与图示门序比较 14 个备选，按 280 处校正后 12 条至少一处超过门槛。 65,536 张共同表中，只有原最低重量表达到 33/40 个图点。两条曲线的低噪声改善为 4.3023 倍，比图注约 5 倍低 0.6977 倍。 图 9a 的必要条件留下 60 张表。图 9b 联合搜索找到 384 个符合组合，涉及 48 类门序和 16 张表。 384 个兼容组合给出 73 组不同的曲线对。印刷组合不属于其中任何一组，flag 仍为 13/20，基线 20/20。 原图系数 2.98 和 15.1，严格低噪声范围 2.488889 至 2.844444 和 12.586667 至 13.724444。73 类中 0 类能用同一组 20 点权重解释两个印数。 原图系数 8.22 和 2.98，三个固定电路均不能共同解释。384 组候选中有 148 组可行。门序类 4 配 0xbb5e 恢复表时，两项差值均为 0。 原图为 15.1，印刷基线低噪极限 13.155556，差 −1.944444。印刷基线和 73 类候选在连续噪声区间内均低于舍入下沿 15.05。

运行记录：

- [Zen 图 21 七比特 Steane 逻辑零态在两种布局下的制备性能](results/zen-steane-connectivity-20261213/metrics.json)：图 21a 接受率 24/24 个可辨点、图 21b 条件逻辑错误率 30/30 个可辨点达标。两种布局的低噪声幂次均约为 2。网格在 20 个噪声点的接受率均低于全连接。 限制：26 个指标值因遮挡无法从原图读出。条件逻辑错误率能成对读取的 10 点中，6 个较低噪声点的布局排序与仿真相反。此次使用论文已发表的电路，独立搜索另列。
- [Zen 图 21 的五比特逻辑 1 态在两种连通性下的性能](results/zen-five-connectivity-20261212/metrics.json)：图 21a 接受率 35/35 个可辨点、图 21b 条件逻辑错误率 40/40 点达标。网格比全连接多 4 个双比特门，低噪声下两者的逻辑错误率均呈二阶。p ≈ 0.05135 时网格比全连接的条件错误率高 2.152 个百分点，原图约高 2.263。 限制：网格接受率有 5 个标记无法可靠分辨。附录所述约 25% 的增幅缺少噪声区间与平均方式。本项比较图 8b、8d 指定电路的性能，独立训练搜索另计。
- [Zen 等人图 6 的五比特逻辑负态制备与验证](results/zen-five-verification-20261211/metrics.json)：强化学习与 Chao–Reichardt 的两条接受率和两条条件逻辑错误率曲线共 80/80 点达标，无验证基线可辨的 14/14 点达标。20 点中强化学习电路的接受率均较高，前 17 点的条件错误率略高，最后 3 点较低。 限制：无验证基线有 6 个高噪声标记被遮挡。使用五比特码的唯一单比特最小重量恢复。比较的是作者已选电路的性能，交点只能从仿真估计。
- [Zen 等人图 6 的七比特 Steane 制备与验证](results/zen-steane-verification-20261211/metrics.json)：图 6c 接受率 40/40 点、图 6d 条件逻辑错误率 60/60 点达标。使用同样的 11 个 CX 和一个报警位，强化学习电路较 Goto 接受率略高且条件错误率略低。两种验证电路均为二阶，无验证为一阶。 限制：图面读数有重叠，作者未公开逐项解码表。使用七比特码的最小重量恢复。范围为已选电路的性能，图中的五比特码与独立电路搜索另计。
- [Zen 等人图 9b 的二维 Surface-17 容错制备](results/zen-surface17-20261211/metrics.json)：两法的误差均随门错误率的平方下降，flag 法在全部 20 点优于稳定子测量。稳定子法 20/20 点、flag 法 13/20 点达到原图精度。低噪声错误率比为 4.302，原文约 5，差 −0.698。 限制：图 9 实际使用的逐项解码表缺失。七个 flag 超差点均偏高，按接受数与最佳解码下界排查后原因仍未确定。本项评估已发表电路。
- [Zen 等人图 13 的距离 5 逻辑零态制备](results/zen-distance5-20261211/metrics.json)：图 13b 中 52 个可辨点均在预定容差内，六条曲线的低噪声阶数与原文相同。图 13a 的 25 比特电路为 54 个 CX，较图中标注的 55 个少 1 个。 限制：原图其余 8 个散点遮挡，作者的逐项解码表未取得。附录电路与图 13a 的一门差异待查。强化学习搜索、训练预算和其余任务尚待复现。
- [Zen 等人表 I 的距离 3 逻辑态制备](results/zen-table1-20261211/metrics.json)：附录 M 的两种方法、十个目标态均重现表 I 的双比特门数和报警辅助比特数。按表 I 同页定义，16/20 项同时通过理想态和单故障检查。采用第 IV 节的 Shor 例外，20/20 项通过，4,557 个故障中有害的 864 个均触发报警。 限制：Shor 的四项依赖原文两处不同的逻辑轴定义。此项重放作者选定的电路；Steane 联合搜索的独立重训另见 qec-zen-steane-search。
- [Zen 表 I 的全连接 Steane 逻辑零态独立电路搜索](results/zen-steane-search-20261211/ppo.json)：从空电路训练十个 PPO 智能体，标准预算共 1,000 万步。95 条提前结束的门序全部通过容错检查，7 条与表 I 同为 11 个双比特门、1 个报警辅助位。按作者的最终选取规则入选 0/10。 限制：使用附录 B 的标准预算并修正发布版故障映射和分母。原表该格的实际训练配置及逐种子成功率尚缺。训练中出现的电路仅作诊断。
- [图 9b 的故障阶数](results/zen-fault-orders-20261215/metrics.json)：稳定子测量方法通过 20/20 点，flag 电路通过 13/20 点。两种方法均从双门故障开始出现逻辑失败。 限制：低噪声倍率为 4.3023，低于原定 4.5 下限。缩减高阶失败仅为本地诊断。
- [Zen 等图 9b 的门噪声](results/zen-channels-20261215/metrics.json)：原模型的 flag 电路通过 13/20，稳定子测量通过 20/20，低噪声倍率 4.3023，原图约 5。 限制：没有一组同时满足点、斜率和倍率要求。
- [Zen 等图 9b 的二维网格电路](results/zen-grid-20261215/metrics.json)：作者文件 9_0 和 9_5 各通过 20/20 点，低噪声改善 5.286 倍，原文约 5 倍。只交换图 8e 两道门就得到相同曲线。 限制：图 8e 印刷门序仍为 13/20 点，改善 4.302 倍。尚不能确定作者作图所用文件。
- [Zen 表 I 的 Shor 码](results/zen-shor-20261215/metrics.json)：8 份带标签电路均支持第 IV 节的逻辑轴，门数和报警辅助位数均与表 I 相同。 限制：其余 10 份没有状态标签，论文两处轴定义仍冲突。
- [Zen 图 10 的八种布局](results/zen-layouts-20261215/metrics.json)：8 种布局的双比特门数与报警位数全部吻合。22 份电路共注入 6,723 个单故障，按 CSS 判据漏报的有害故障为 0。 限制：只验证给定电路，未复跑全部布局搜索。
- [Zen 图 24 的级联 Steane 电路](results/zen-concatenation-20261215/metrics.json)：得到原文的 49 个数据位、1 个逻辑位和码距 9，49 个状态稳定子全部符合。 限制：四故障内的零态恢复用到了额外三位报警块校验，假定末端测量理想。
- [Zen 图 21 的九比特逻辑零态](results/zen-surface-layouts-20261216/metrics.json)：全连接电路新增两亿次抽样，40 点全部吻合。网格按图 8e 通过 24/28，作者另两份电路各通过 28/28。按图 8e，门错误率超过约 28.49% 时网格条件错误率才高于全连接。 限制：另有 12 个网格标记难以辨认，四个超差点对一像素偏移敏感。原作图门序未确认。
- [Zen 图 21 的有限区间拟合](results/zen-fits-20261216/metrics.json)：两类拟合各检查 171 个公共区间，均不能同时还原图例系数。 限制：图 8e 仍有四点超差，作图电路、取点和权重未确定。
- [Zen 图 21 两个面板的拟合权重](results/zen-weights-20261216/metrics.json)：仅两条五比特电路各自存在可行正权。每种码的全连接与网格电路均无法共用一组权重匹配两个面板。 限制：可行权重不能确认原作的拟合步骤和电路。
- [Zen 图 9b Surface-17 查表规则核查与下界诊断](results/zen-surface17-lookup-20261217/metrics.json)：复核存档一致（flag 13/20、msmt 20/20、低噪声倍率 4.3023）；16 个综合征最低重量 X 代表奇偶唯一，任意 tie-break 及任意 4 位 Z 查表下界均无法解释 7 个超差点。 限制：纯标准库精确传播诊断；作者固定提交未公开图 9 逐项解码表，原未通过判定不变。
- [Zen 图 9b 八位查表与读出误码 Astra 复核](results/astra-zen-review-20261217/metrics.json)：独立复算与存档最大相对差 4.22e-15；八位最优查表使 flag 达 19/20，但两法同时最优倍率降至 3.8793；连续误码率下 p≈0.06952 仍至少超差 1.67e-5。 限制：事后假设检验，未找到原文式 (1) 逐字文本，维持部分复现。
- [Zen 图 9b 能确定哪种门序](results/zen-orders-20261217/metrics.json)：144 类门序中有 48 类满足图 9b 判据，分属 5 条曲线。图 8e 印刷版仍为 13/20。 限制：固定四个 H 和原门集。条件错误率与接受率不足以确定实际作图门序。
- [Zen 图 9b：原图预算能分辨哪些门序曲线](results/zen-distinguish-20261217/metrics.json)：图 8e 门序仍为 13/20，稳定子基线 20/20。与图示门序比较 14 个备选，按 280 处校正后 12 条至少一处超过门槛。 限制：仅为独立抽样假设下的预期分离，未取得作者的逐点计数，不能推断其实际门序。
- [图 9b 全部共同二元恢复表搜索（2026-12-17）](results/zen-recovery-space-20261217/metrics.json)：65,536 张共同表中，只有原最低重量表达到 33/40 个图点。两条曲线的低噪声改善为 4.3023 倍，比图注约 5 倍低 0.6977 倍。 限制：仅限两条印刷电路共用四位 Z 综合征查表。不能据此确定作者实际解码器。
- [Zen 图 9a、9b 恢复表与图 8e 门序联合搜索](results/zen-joint-recovery-20261218/metrics.json)：图 9a 的必要条件留下 60 张表。图 9b 联合搜索找到 384 个符合组合，涉及 48 类门序和 16 张表。 限制：印刷门序无合格表。最低重量表仍通过 13/20 个 flag 点，倍率 4.3023，低于下限 4.5。
- [Zen 图 9a、9b 全噪声区间曲线类别](results/zen-curve-classes-20261218/metrics.json)：384 个兼容组合给出 73 组不同的曲线对。印刷组合不属于其中任何一组，flag 仍为 13/20，基线 20/20。 限制：每个电路族内的接受率都相同。实际门序与恢复表仍未知。
- [Zen 图 9b 与图 21 的拟合系数能否同时成立](results/zen-coefficients-20261218/metrics.json)：原图系数 2.98 和 15.1，严格低噪声范围 2.488889 至 2.844444 和 12.586667 至 13.724444。73 类中 0 类能用同一组 20 点权重解释两个印数。 限制：仅限已枚举电路和给定噪声点。图 21b 的网格 flag 系数相同，另一条基线不同。
- [Zen 图 21a 与 21b/9b 网格系数的同线路联合拟合](results/zen-shared-fit-20261218/metrics.json)：原图系数 8.22 和 2.98，三个固定电路均不能共同解释。384 组候选中有 148 组可行。门序类 4 配 0xbb5e 恢复表时，两项差值均为 0。 限制：权重由目标反推。未取得作者实际拟合权重，图 9b 稳定子基线未参与图 21 拟合。
- [Zen 图 9b 稳定子基线连续区间上界](results/zen-all-p-20261218/metrics.json)：原图为 15.1，印刷基线低噪极限 13.155556，差 −1.944444。印刷基线和 73 类候选在连续噪声区间内均低于舍入下沿 15.05。 限制：使用已归档恢复表和固定二次形状下的非负拟合权重。训练和作者实际拟合选择仍未复现。

可复用源码：

- [Zen 等的容错逻辑态制备强化学习实现](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a)（作者源码；许可：MIT）：逐线比较公开候选电路与正式版附录 M、S 的门序，分别复算全连接候选与二维网格目录中的 7 条 Surface-17 电路，核对作者的错误重量计分。 Steane 联合搜索复用该提交的 PPO、Clifford 环境和选取规则。
- [Stim](https://github.com/quantumlib/Stim)（可借用工具；许可：Apache-2.0）：检查带符号的理想态，对表 I 电路逐门插错，并独立抽样核对图 6、图 9b、图 13 和图 21 的联合概率传播。

可实现部分：按附录 M、S 取电路，与作者发布的 Stim 文件核对。距离 3 电路可用表 III 带符号的目标态检查无故障输出，按第 V.A 节对每个门后故障计分。 对策略搜索可沿用作者 PPO，先用附录电路逐门对照环境得分，再从空电路训练、独立枚举候选的单门故障。

缺少的条件：第 IV 节和表 I 同页对 Shor 逻辑轴的定义冲突。图 13b 有 8 个散点遮挡，作者的逐项解码表未取得。附录电路与图 13a 的一门差异待查。Steane 联合搜索使用附录 B 标准预算，原表这一格的实际预算、逐种子成功率及最终权重缺失。其他态和连通布局的策略搜索尚待复现。图 9 的固定解码表未取得。图 6 的 Steane 码采用唯一的最小重量单 X 恢复，作者未公开该表的逐项内容。五比特码无验证基线的最后 6 个标记重叠，未找到原始作图数组。图 21a 的五比特码网格接受率有 5 个标记难以辨认，附录 O 未交代约 25% 所用的噪声点或平均方式。图 21 七比特结果有 26 个指标值被遮挡，未取得原始作图数组和拟合区间。低噪声倍率为 4.3023，低于原定 4.5 下限。缩减高阶失败仅为本地诊断。没有一组同时满足点、斜率和倍率要求。图 8e 印刷门序仍为 13/20 点，改善 4.302 倍。尚不能确定作者作图所用文件。其余 10 份没有状态标签，论文两处轴定义仍冲突。只验证给定电路，未复跑全部布局搜索。四故障内的零态恢复用到了额外三位报警块校验，假定末端测量理想。另有 12 个网格标记难以辨认，四个超差点对一像素偏移敏感。原作图门序未确认。图 8e 仍有四点超差，作图电路、取点和权重未确定。可行权重不能确认原作的拟合步骤和电路。

比较方式与限制：表 I 的 20 组资源全部吻合。按表 I 同页定义，16/20 项通过理想态与容错检查，采用第 IV 节的 Shor 例外则为 20/20。图 13b 中 52 个可辨点均在预定容差内，六条曲线的低噪声阶数与原文相同。图 13a 的 25 比特电路为 54 个 CX，较图中标注的 55 个少 1 个。Steane 联合搜索从空电路训练时找到 7 条通过容错检查的电路，各用 11 个双比特门和 1 个报警辅助位，与原表差值均为 0。按作者规则从最终策略生成电路，入选 0/10，最终资源差值无法计算。图 9b 的稳定子测量和 flag 法各有 20/20、13/20 点达到精度，低噪声错误率比 4.302，原文约 5，差 −0.698。图 6 的 Steane 接受率 40/40 点、条件逻辑错误率 60/60 点达到预定精度。p ≈ 0.094 时强化学习相对 Goto 的接受率优势原图约 1.81 个百分点，本次 1.74，条件错误率降幅原图约 0.40 个百分点，本次 0.23。图 6 的五比特码 94/94 个可辨点达标。p ≈ 0.05135 时强化学习相对手工电路的接受率优势原图约 18.65 个百分点，本次 18.63，条件错误率代价原图约 0.162 个百分点，本次 0.138。图 21 五比特码 75/75 个可辨点达标。p ≈ 0.05135 时网格的条件错误率较全连接高 2.152 个百分点，原图约高 2.263。图 8b、8d 双比特门数为 12、16，相差 4，与正文一致，附录 O 写多 5 个。图 21 七比特电路的接受率 24/24、条件逻辑错误率 30/30 个可辨点达标，两种布局均有二阶低噪声标度。网格在全部 20 点的接受率较低。条件逻辑错误率在 10 个原图可成对读取的点中有 6 个低噪声点的排序与仿真相反。 补查作者二维布局目录后，7 份电路中有 2 份通过 20/20 个报警法散点，低噪声倍率 5.286。图 8e 印刷门序的原结果不变。

来源与版本：

- [Phys. Rev. X 15, 041012 (2025)](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7)：第 II、IV、V.A、V.B、VI.B.1 节，式 (1)、(3)，表 I、III，图 6、8a–8e、9、13，附录 B、L、M、O（图 21a、21b）、P、S
- [arXiv:1705.02329](https://arxiv.org/pdf/1705.02329#page=7)：Chao 与 Reichardt 图 10a，Zen 图 6 五比特码的手工验证基线
- [849341f5d7cf9051a721f5beb3bb4a6618e43e2a](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a)：circuits/distance-5、verification-circuit-synthesis 和 integrated-ft-logical-state-preparation/fully-connected 中的候选电路；rlftqc/agents.py、ft_logical_state_preparation.py 和 envs/ft_logical_state_preparation_env.py

## Universal quantum computation with ideal Clifford gates and noisy ancillas

[论文](https://doi.org/10.1103/PhysRevA.71.022316) · `arxiv:quant-ph/0403025`

平台：理想 Clifford 操作与独立同分布的含噪辅助态。材料：正文摘录。收录：参考库。角色：method。

当前状态：**论文复现已核对**。按预印本 v2 独立仿真两套主协议。T 型五进一和 H 型十五进一的输入错误率阈值分别为 17.2673% 和 14.1480%。

运行记录：

- [Bravyi 与 Kitaev 图 2、图 3 的魔态蒸馏](results/bravyi-kitaev-20261213/metrics.json)：三条曲线共 300 个顶点和两条基线共 200 个顶点均在原图取整范围内。四条公式各 100 点的最大绝对差为 7.77×10⁻¹⁶。 限制：仅限理想 Clifford 操作与独立输入。第 3 页 H 型极化约 0.718，用未舍入的阈值换算为 0.717039。

可复用源码：

- [T-type-distillation](https://github.com/Naohnakazawa/T-type-distillation/blob/3c0ec959ab0f3f96a5613165d327f2e4ac138bb2/five_qubits_code_T_type_distillation.py)（独立示例；许可：Apache-2.0）：对照五比特码的四个稳定子与量子位次序。
- [magic-state-distillation-15to1](https://github.com/vishal1601-2005/magic-state-distillation-15to1/blob/ac1bda16bf4196f5769e8fb9fce3b1ba0780dab8/magic15/distill.py)（独立示例；许可：该提交未见明确许可）：调用 undetected_patterns 和 exact_round，核对接受串、逻辑错误和单轮概率。

可实现部分：按原文构造投影与解码，枚举每个输入串。用同版源包内的三条折线和两条对角线核对结果。

缺少的条件：两套主协议的仿真条件齐全。未确认作者代码。结尾提及的 11、17 比特码缺少具体构造，未计入。

比较方式与限制：各协议与自身不蒸馏的输入比较，分别核对成功率和成功后的错误率。仅限理想 Clifford 操作与独立输入。第 3 页 H 型极化约 0.718，用未舍入的阈值换算为 0.717039。

来源与版本：

- [arXiv:quant-ph/0403025v2，2004-12-16](https://arxiv.org/pdf/quant-ph/0403025v2)：第 3 页定理 2、3，第 V、VI 节图 2、图 3 与单轮公式，第 VII 节结论
- [arXiv v2 源包](https://arxiv.org/src/quant-ph/0403025v2)：final.tex 及 graph1.eps、graph2.eps、Fig3.eps 的原始坐标

## Magic state distillation with low overhead

[论文](https://doi.org/10.1103/PhysRevA.86.052329) · `arxiv:1209.2426`

平台：独立含噪魔态与理想 Clifford 操作。材料：正文摘录。收录：参考库。角色：method。

当前状态：**论文复现已核对**。表 I 的 28 个序列及 84 个数值、图 3 的 56 个点全部吻合。24 个目标成本下降，4 个持平。

运行记录：

- [Bravyi–Haah 魔态蒸馏的最小输入成本](results/bravyi-haah-20261214/metrics.json)：表 I 的 28 个序列及 84 个数值、图 3 的 56 个点全部吻合。24 个目标成本下降，4 个持平。 限制：按公开矩阵验证 49 位码，作者发现该矩阵的具体搜索过程未公开。成本采用原文大批量近似。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：生成 20 个 G(k)，复用十五进一投影并模拟 MEK 十进二电路。另按文献分类检查奇数长度不超过 47 的三重偶码。

缺少的条件：按公开矩阵验证 49 位码，作者发现该矩阵的具体搜索过程未公开。成本采用原文大批量近似。

比较方式与限制：基线仅用十五进一和 MEK。扩展库增加 20 个 G(k) 和 49 进一，以相同轮数上限和精度目标比较。

来源与版本：

- [arXiv:1209.2426v1，2012-09-11](https://arxiv.org/pdf/1209.2426v1)：第 V–VIII 节、表 I、图 3 和附录 B
- [arXiv v1 源包](https://arxiv.org/src/1209.2426v1)：magic.tex 的矩阵和表格、cost-delta.eps 的两组坐标

## Quantum Privacy Amplification and the Security of Quantum Cryptography over Noisy Channels

[论文](https://doi.org/10.1103/PhysRevLett.77.2818) · `arxiv:quant-ph/9604039`

平台：独立 Bell 对角态与理想双边操作。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 1 的 121 个点和图 2 的 11 个点均达标。最大绝对差分别为 0.00717 和 0.00353。A > 1/2 的 22,100 组百分比初值全部在 19 轮内收敛到指定精度。其中 8,006 组的 A 曾下降。双方固定十轮的留存率之比不超过 3.273340。初始保真度为 0.55、首次达到 0.90 时为 1049.24 倍。原文预期 A 大于 1/2 时收敛。104 个内点均在 10–536 轮达到误差 10⁻¹²，13 个边界对照均未达到。429 个内点全部收敛，其中 222 个曾短暂降低保真度。13 个 A=1/2 的输入均未越过分界面。近边界的 104 个输入与旧记录的轮数和留存率均一致。第三方 600 次试验中，六档条件保真度与公式的最大绝对差为 4.48×10⁻⁶。图 2 十轮重算 11/11 点通过。固定标签置换后，补充终段下的 15 组最优净率和轮数与 Dᴹ 一致。初始保真度趋近 0.5 时，同单位倍率为 0.652571。直接用图 2 纵坐标除以另一协议的留存率会多出 1024 倍。分离出 11 个轮数切换点。该规则下的倍率下界为 28,329 倍，排除约千倍窗口。目标为 0.90、0.94 时，留存率之比在 900 至 1,100 的区间长度分别占 4.31% 和 5.72%。A=0.75 时完全纠缠分数为 0.75，最大 CHSH 值为 1.88562。旋转后固定 Bell 态布居均为 0.25，先校正再纯化，十轮后分数接近 1。大池极限复现图 2 全部 11 点，最大差 0.003531。65,536 对、初始保真度 0.51 时，留存倍率约 0.467。图 2 的 11 点仍通过。联立两轮后，十轮留存之比不超过 178.523362，网格及边界细化最高约 10.489。图 2 的 11 点均达标。初始保真度从 0.50 到 0.55 时，全部整数池的倍率至多 793.425，比正文约千倍的中心值至少低 206.575。

运行记录：

- [Deutsch 等的十轮纠缠提纯](results/dejmps-20261214/metrics.json)：图 1 的 121 个点和图 2 的 11 个点均达标。最大绝对差分别为 0.00717 和 0.00353。 限制：正文约千倍的比较缺少确切初值和停止条件。两图只覆盖 B=C=D 的初值，未覆盖任意 Bell 分布的吸引域。
- [Deutsch 等的纠缠提纯吸引域](results/dejmps-basin-20261214/metrics.json)：A > 1/2 的 22,100 组百分比初值全部在 19 轮内收敛到指定精度。其中 8,006 组的 A 曾下降。 限制：有限网格不能证明连续区域上的结论，原文没有给出抽样与停止精度。
- [纠缠提纯的停止条件](results/dejmps-stopping-20261215/metrics.json)：双方固定十轮的留存率之比不超过 3.273340。初始保真度为 0.55、首次达到 0.90 时为 1049.24 倍。 限制：正文未说明“约千倍”的停止条件，不能用等保真度比较代替图 2 的固定轮数。
- [Deutsch 等的纯化收敛边界](results/dejmps-boundary-20261215/metrics.json)：原文预期 A 大于 1/2 时收敛。104 个内点均在 10–536 轮达到误差 10⁻¹²，13 个边界对照均未达到。 限制：有限点检查不能推广到连续全域，正文效率倍率的取点和停止条件仍缺。
- [Deutsch 等纠缠纯化式 (10) 的收敛条件](results/dejmps-convergence-20261215/metrics.json)：429 个内点全部收敛，其中 222 个曾短暂降低保真度。13 个 A=1/2 的输入均未越过分界面。近边界的 104 个输入与旧记录的轮数和留存率均一致。 限制：收敛性不能确定原文的效率倍率。
- [Deutsch 等的单轮提纯公式](results/dejmps-netqasm-20261215/metrics.json)：第三方 600 次试验中，六档条件保真度与公式的最大绝对差为 4.48×10⁻⁶。 限制：单轮记录未给出多轮效率比较的停止条件。
- [Deutsch 等的存留率和净产率](results/dejmps-breeding-20261215/metrics.json)：图 2 十轮重算 11/11 点通过。固定标签置换后，补充终段下的 15 组最优净率和轮数与 Dᴹ 一致。 限制：新增终段仅供比较。原文约千倍的初值和停止条件仍不明确。
- [Deutsch 等图 2 的十轮留存率](results/dejmps-units-20261215/metrics.json)：初始保真度趋近 0.5 时，同单位倍率为 0.652571。直接用图 2 纵坐标除以另一协议的留存率会多出 1024 倍。 限制：正文“约千倍”的比较条件仍不清楚，不能据此推测作者混用了单位。
- [Deutsch 提纯的同保真度比较](results/dejmps-matched-20261216/metrics.json)：分离出 11 个轮数切换点。该规则下的倍率下界为 28,329 倍，排除约千倍窗口。 限制：作者比较的停止规则仍未知。
- [Deutsch 协议的千倍留存率](results/dejmps-tolerance-20261216/metrics.json)：目标为 0.90、0.94 时，留存率之比在 900 至 1,100 的区间长度分别占 4.31% 和 5.72%。 限制：停止规则为本地设定，作者所指的约千倍条件仍未知。
- [Deutsch 式（11）和 CHSH 不等式](results/dejmps-chsh-20261216/metrics.json)：A=0.75 时完全纠缠分数为 0.75，最大 CHSH 值为 1.88562。旋转后固定 Bell 态布居均为 0.25，先校正再纯化，十轮后分数接近 1。 限制：见证满足原文存在性主张。正文所说约千倍的初值和停止条件仍未知。
- [Deutsch 等图 2 的有限输入与十轮效率](results/dejmps-finite-20261216/metrics.json)：大池极限复现图 2 全部 11 点，最大差 0.003531。65,536 对、初始保真度 0.51 时，留存倍率约 0.467。 限制：所测有限池不能解释初始保真度近 0.5 时的约千倍优势。
- [Deutsch 图 2 与十轮提纯效率的全域界](results/dejmps-bell-20261216/metrics.json)：图 2 的 11 点仍通过。联立两轮后，十轮留存之比不超过 178.523362，网格及边界细化最高约 10.489。 限制：任意调整 Bell 对角误差分配仍不能解释约千倍，正文的停止规则未确认。
- [Deutsch 图 2 与近边界的提纯倍率](results/dejmps-pools-20261216/metrics.json)：图 2 的 11 点均达标。初始保真度从 0.50 到 0.55 时，全部整数池的倍率至多 793.425，比正文约千倍的中心值至少低 206.575。 限制：连续区间上界只适用于双方固定十轮，原文的倍率比较条件仍不明确。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：独立计算接受分支与存留比例，按各自坐标轴标定原图。

缺少的条件：正文约千倍的比较缺少确切初值和停止条件。收敛性不能确定原文的效率倍率。单轮记录未给出多轮效率比较的停止条件。新增终段仅供比较。原文约千倍的初值和停止条件仍不明确。正文“约千倍”的比较条件仍不清楚，不能据此推测作者混用了单位。作者比较的停止规则仍未知。停止规则为本地设定，作者所指的约千倍条件仍未知。见证满足原文存在性主张。正文所说约千倍的初值和停止条件仍未知。所测有限池不能解释初始保真度近 0.5 时的约千倍优势。任意调整 Bell 对角误差分配仍不能解释约千倍，正文的停止规则未确认。连续区间上界只适用于双方固定十轮，原文的倍率比较条件仍不明确。

比较方式与限制：原图按固定轮数核对。另以 Bennett 等的标准递推比较不同停止条件，不用事后选择的保真度门槛判定倍率。有限网格不能证明连续区域上的结论，原文没有给出抽样与停止精度。

来源与版本：

- [arXiv:quant-ph/9604039v1，1996-04-30](https://arxiv.org/pdf/quant-ph/9604039v1)：第 5–9 页的递推、第 12–13 页图 1、2
- [arXiv v1 源包](https://arxiv.org/src/quant-ph/9604039v1)：图 1 网格与图 2 效率点
- [期刊勘误](https://doi.org/10.1103/PhysRevLett.80.2022)：正文

## Purification of Noisy Entanglement and Faithful Teleportation via Noisy Channels

[论文](https://doi.org/10.1103/PhysRevLett.76.722) · `arxiv:quant-ph/9511027`

平台：独立 Werner 对与理想双边操作。材料：正文摘录。收录：参考库。角色：method。

当前状态：**论文复现已核对**。图 1 的 114 个顶点全部在半线宽内，101 个公式采样点最大误差 1.14×10⁻¹⁵。阈值 0.810710375，勘误下界 5/9。

运行记录：

- [Bennett 等的纠缠纯化净产率](results/bbpssw-20261214/metrics.json)：101 个采样点上的公式均达标。图 1 有 113/114 个顶点在半线宽内。 限制：改进递推最左端超差。对数折线裁切可解释差异，未确认作者的采样与绘图程序。
- [图 1 的采样网格与对数裁切](results/bbpssw-grid-20261215/metrics.json)：折线解释了 DM 左端，D₀ 底边起点仍未匹配，重建共通过 113/114 个顶点。 限制：作者处理非正净率的方式未知，连续与折线两种判定分别保留。
- [Bennett 等纠缠纯化图 1 的对数边界](results/bbpssw-segments-20261215/metrics.json)：按推断的内点网格连线，114/114 个顶点与 110/110 个中点在半线宽内。按末位舍入有 113/114 个顶点达标。仅用 E 的步长独立细分时为 110/114。 限制：连线使用了原图内部横坐标，不能确认作者作图算法。连续模型仍为 113/114。
- [Bennett 等的单轮提纯](results/bbpssw-netqasm-20261215/metrics.json)：600 次第三方记录的六档成功后保真度均值与式 (7) 的最大绝对差为 7.382×10⁻⁶。 限制：单轮记录不能解决图 1 的端点差异。
- [Bennett 等图 1 的自适应采样](results/bbpssw-adaptive-20261215/metrics.json)：半线宽内 113/114，严格舍入 83/114。 限制：D₀ 底边仍超差，未取得作者绘图程序。
- [Bennett 等的纠缠纯化](results/bbpssw-domain-20261215/metrics.json)：图 1 的 114 个顶点全部在半线宽内，101 个公式采样点最大误差 1.14×10⁻¹⁵。阈值 0.810710375，勘误下界 5/9。 限制：沿用从 E 横坐标推断的步长，原绘图程序未知。连续解直接比较 113/114，折线严格舍入 78/114，另查中点 106/110。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：模拟双边门与测量，按勘误处理随机旋转，枚举切换至 breeding 的轮数。

缺少的条件：沿用从 E 横坐标推断的步长，原绘图程序未知。连续解直接比较 113/114，折线严格舍入 78/114，另查中点 106/110。

比较方式与限制：按最初顶点半线宽和解析式标准计入主仿真。原直接连续曲线、各次绘图诊断和额外中点判据单列。

来源与版本：

- [arXiv:quant-ph/9511027v2，1995-11-22](https://arxiv.org/pdf/quant-ph/9511027v2)：第 3–5 页式 (7)–(10) 和图 1
- [arXiv v2 源包](https://arxiv.org/src/quant-ph/9511027v2)：图 1 的四条折线
- [期刊勘误](https://doi.org/10.1103/PhysRevLett.78.2031)：正文

## Magic-state distillation with the four-qubit code

[论文](https://arxiv.org/abs/1204.4221) · `arxiv:1204.4221`

平台：理想 Clifford 操作和独立含错魔态。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 5、6 的 1,638 个顶点和图 7 的成本与切换点均符合原图。表 I 有 7/10 行完全符合。表 I 仍为 7/10 行达标，506 种规则最多通过 7 行。1,014 个目标区间中，648 段同成本，253 段有更省方案，113 段原图方案库没有可行解。图 7 的 16 段最优次序均与前次一致。84 个闭区间覆盖全部输入，每个输入至少有一个目标能用 AB 或 AAB 降低成本。输入为 1% 且目标取 AB 输出时，原库最低成本为 87.2316，AB 为 83.9855，节省 3.72%。精确模型图 5、6 共 1,638 点通过。首项解释表 I 误差列 10/10、整行 9/10。精确递推符合 15 个成本和 13 个切换点的定标区间。表 I 中 AA、AAA、AAAA 的误差与图 7 的细坐标不相容。270 种方案至多通过 7/10 行。AAAA 成本离 696.6 最近仍差 0.0516，容差 0.05。固定初始错误率 0.01 时有 7/10 行吻合。AAAA 成本 696.6651，表中 696.6，差 +0.0651。成本比为 9.39342，原文为 9.4。相关性不等式在整个 [0, 1/2] 上成立。图 8a 相邻电路的最大振幅差为 1.12×10⁻¹⁶ 以内。图 8b 取编码零态，第三电路与第二电路的正号概率均为 1/2，条件态保真度却只有 1/4。理想输入时图 4 接受率为 1，图 8b 第三幅为 0.25。其余三幅的十输入枚举与正文公式最大差 1.89×10⁻¹⁵。 图 4 恢复全部 44 项系数。换入图 8b 的第三幅后，输入错误率 1% 时单输出错误率从 0.09337% 升至 4.80396%。 修订后 1,024 种掩码均与图 4 相符，正文幂基系数最大差 1.14×10⁻¹²。p=0.01 单输出条件错误率为 0.00093370526127，差 +4.34×10⁻¹⁹。 52 种改线中只有 CZ(0,3) 改为 CZ(0,2) 同时满足两组等式。原印刷 U 的最大差 1.41421，修正后为 1.11×10⁻¹⁶。 图 4 单输出阈值为 0.0891682612，比正文 0.089 高 0.0001682612，在 ±0.0005 内。按印刷第三电路替代后，整个 0<p<1/2 均不能降低单输出错误率。 图 7 两种菜单的 13 个可见切换点都容许 p=0.01。表 I 的 AA 误差要求 p≤0.009881408，成本要求 p≥0.009955853，至少相差 0.000074445。 表 I 为 7×10⁻⁶，原分块按自身接受计算为 7.873909×10⁻⁶，差 +0.873909×10⁻⁶。两块同时接受概率 0.9865922。同一块内重接线 945 种均未进舍入窗。 表 I AA 原分块输出误差为 7.87391×10⁻⁶，比印数高 0.87391×10⁻⁶。9496 种配对中 72 种满足误差窗，三项同时满足为 0。 图 8b 印刷等式目标残差为 0，第三块全矩阵残差 1.414214。19 条线路中仅第 4 列改接 (0,2) 后六种比较均通过，最大残差约 1.11×10⁻¹⁶。 两列都四舍五入时表 I 相邻四格逐对相容 8/8。成本统一截断在两处各差至少 0.1，错误率统一截断在 BB 到 BBA 至少差 6×10⁻²⁴。

运行记录：

- [Meier 等的四比特码魔态蒸馏](results/mek-20261214/metrics.json)：图 5、6 的 1,638 个顶点和图 7 的成本与切换点均符合原图。表 I 有 7/10 行完全符合。 限制：表 I 的三行超差。放开操作顺序后有六段目标能进一步降低成本。
- [四比特码蒸馏表 I 的成本与错误率](results/mek-precision-20261215/metrics.json)：表 I 仍为 7/10 行达标，506 种规则最多通过 7 行。 限制：无中间舍入时，改变初始错误率无法同时修正成本和错误率。
- [Meier 等四比特码的蒸馏成本](results/mek-envelope-20261215/metrics.json)：1,014 个目标区间中，648 段同成本，253 段有更省方案，113 段原图方案库没有可行解。图 7 的 16 段最优次序均与前次一致。 限制：成本比较覆盖固定的 83 个输入，不能外推到连续输入。表 I 仍有三行超差。
- [Meier、Eastin 与 Knill 图 6 的连续输入](results/mek-continuum-20261215/metrics.json)：84 个闭区间覆盖全部输入，每个输入至少有一个目标能用 AB 或 AAB 降低成本。输入为 1% 且目标取 AB 输出时，原库最低成本为 87.2316，AB 为 83.9855，节省 3.72%。 限制：只比较固定方案库，不保证全局最优，表 I 仍有三行超差。
- [Meier 等表 I 的误差首项](results/mek-leading-20261215/metrics.json)：精确模型图 5、6 共 1,638 点通过。首项解释表 I 误差列 10/10、整行 9/10。 限制：AAAA 成本仍超差，首项不能解释原图，精确模型表 I 仍为 7/10。
- [Meier 等的图 7 和表 I](results/mek-switches-20261215/metrics.json)：精确递推符合 15 个成本和 13 个切换点的定标区间。表 I 中 AA、AAA、AAAA 的误差与图 7 的细坐标不相容。 限制：取决于定标误差假设。AAAA 的成本区间仍与表值相交，BAAA 的切换点在图外。
- [Meier 等表 I 的蒸馏成本](results/mek-truncation-20261215/metrics.json)：270 种方案至多通过 7/10 行。AAAA 成本离 696.6 最近仍差 0.0516，容差 0.05。 限制：两种截断方式均未解释整张表。
- [MEK 表 I 和图 7 的相邻轮次](results/mek-rounds-20261215/metrics.json)：固定初始错误率 0.01 时有 7/10 行吻合。AAAA 成本 696.6651，表中 696.6，差 +0.0651。 限制：放开首轮输入约束的构造能解释相邻递推，仍解释不了固定输入下的三行差异。
- [MEK 第 IV 节的分块蒸馏](results/mek-blocks-20261215/metrics.json)：成本比为 9.39342，原文为 9.4。相关性不等式在整个 [0, 1/2] 上成立。 限制：有限批次分析不改变表 I 三行超差。
- [MEK 图 8 的逻辑门和辅助位测量](results/mek-identities-20261216/metrics.json)：图 8a 相邻电路的最大振幅差为 1.12×10⁻¹⁶ 以内。图 8b 取编码零态，第三电路与第二电路的正号概率均为 1/2，条件态保真度却只有 1/4。 限制：仅将第三电路的 CZ 改接到控制位才恢复相邻等式。表 I 仍有三行超差。
- [MEK 图 8b 的实际筛选与图 4 的接受率](results/mek-postselection-20261216/metrics.json)：理想输入时图 4 接受率为 1，图 8b 第三幅为 0.25。其余三幅的十输入枚举与正文公式最大差 1.89×10⁻¹⁵。 限制：第三幅在实际筛选下仍不等价，表 I 的成本差异也保留。
- [MEK 印刷图8b第三电路的十输入对照](results/mek-printed-20261217/metrics.json)：图 4 恢复全部 44 项系数。换入图 8b 的第三幅后，输入错误率 1% 时单输出错误率从 0.09337% 升至 4.80396%。 限制：比较限于独立资源错误和理想内部门。不能断定作者实际用印刷第三幅作图。表 I 仍有三行超差。
- [MEK 图8b第三幅端点修订后的图4噪声曲线](results/mek-repaired-20261217/metrics.json)：修订后 1,024 种掩码均与图 4 相符，正文幂基系数最大差 1.14×10⁻¹²。p=0.01 单输出条件错误率为 0.00093370526127，差 +4.34×10⁻¹⁹。 限制：修订端点是本地假设。未修改印刷版本，作者实际使用的电路仍不明。
- [MEK 图 8b 第三电路的单端点穷举](results/mek-wiring-20261217/metrics.json)：52 种改线中只有 CZ(0,3) 改为 CZ(0,2) 同时满足两组等式。原印刷 U 的最大差 1.41421，修正后为 1.11×10⁻¹⁶。 限制：仅限理想门和同一列无冲突的单端点替换。原图第三幅仍不相等。
- [MEK 图 4 阈值与印刷图 8b 第三电路的固定点](results/mek-fixed-points-20261218/metrics.json)：图 4 单输出阈值为 0.0891682612，比正文 0.089 高 0.0001682612，在 ±0.0005 内。按印刷第三电路替代后，整个 0<p<1/2 均不能降低单输出错误率。 限制：只限已有独立 Y 错误枚举恢复出的有理系数。表 I 仍有三行超差，未知作者作图门序。
- [MEK 表 I 与图 7：共同初始错误率反演](results/mek-prefix-cost-20261218/metrics.json)：图 7 两种菜单的 13 个可见切换点都容许 p=0.01。表 I 的 AA 误差要求 p≤0.009881408，成本要求 p≥0.009955853，至少相差 0.000074445。 限制：表 I 的 AA、AAAA 各自行内已不相容。图 7 定标和表格舍入分开判断，作者作图程序未知。
- [MEK 第 IV 节分块兄弟输出的两轮联合仿真](results/mek-siblings-20261218/metrics.json)：表 I 为 7×10⁻⁶，原分块按自身接受计算为 7.873909×10⁻⁶，差 +0.873909×10⁻⁶。两块同时接受概率 0.9865922。同一块内重接线 945 种均未进舍入窗。 限制：两个子块按相同编号接收十个成功父例程的输出。联合分布无原文数值，重接线仅作诊断。
- [MEK 表 I：同块同源输入数量的影响](results/mek-partial-pairs-20261218/metrics.json)：表 I AA 原分块输出误差为 7.87391×10⁻⁶，比印数高 0.87391×10⁻⁶。9496 种配对中 72 种满足误差窗，三项同时满足为 0。 限制：同块接入同一例程的两输出违反引理 IV.1。成本按渐近利用率计算，未引入有限库存。
- [MEK 图 8b 第三块 CZ 端点能否唯一定位？](results/mek-cz-location-20261218/metrics.json)：图 8b 印刷等式目标残差为 0，第三块全矩阵残差 1.414214。19 条线路中仅第 4 列改接 (0,2) 后六种比较均通过，最大残差约 1.11×10⁻¹⁶。 限制：单门改接能定位差异，印刷等式仍不成立。表 I 成本和输出误差另有偏差。
- [MEK 表 I 的相邻成本和误差能否同时成立](results/mek-joint-bound-20261218/metrics.json)：两列都四舍五入时表 I 相邻四格逐对相容 8/8。成本统一截断在两处各差至少 0.1，错误率统一截断在 BB 到 BBA 至少差 6×10⁻²⁴。 限制：放宽前缀只用于排查。按共同初始错误率 0.01 仍为 7/10 行全符，作者显示规则未确定。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：枚举两种电路的错误模式，对照表 I 和图 5–7，再搜索所有不超过五轮的排列。

缺少的条件：表 I 的三行超差。放开操作顺序后有六段目标能进一步降低成本。无中间舍入时，改变初始错误率无法同时修正成本和错误率。只比较固定方案库，不保证全局最优，表 I 仍有三行超差。AAAA 成本仍超差，首项不能解释原图，精确模型表 I 仍为 7/10。取决于定标误差假设。AAAA 的成本区间仍与表值相交，BAAA 的切换点在图外。两种截断方式均未解释整张表。放开首轮输入约束的构造能解释相邻递推，仍解释不了固定输入下的三行差异。有限批次分析不改变表 I 三行超差。仅将第三电路的 CZ 改接到控制位才恢复相邻等式。表 I 仍有三行超差。第三幅在实际筛选下仍不等价，表 I 的成本差异也保留。

比较方式与限制：以不蒸馏和纯十五进一分别作阈值与成本基线，区分原图列出的序列和放开顺序的搜索。

来源与版本：

- [arXiv:1204.4221v1，2012-04-18](https://arxiv.org/pdf/1204.4221v1)：第 III–V 节，表 I 和图 4–7
- [arXiv v1 源包](https://arxiv.org/src/1204.4221v1)：图 5–7 的矢量原图

## Mixed State Entanglement and Quantum Error Correction

[论文](https://arxiv.org/abs/quant-ph/9604024) · `arxiv:quant-ph/9604024`

平台：独立 Bell 对、理想双侧操作与单向 hashing。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 7–9 的 731 个有效点均在半线宽内，单向 hashing 阈值为 0.810710375。表 1、2、4 共 80 项和附录 40 项全部吻合。F = 5/8 时 DM 净率为 0.004570055，高于原文下界 0.00457。图 18 电路与表 3 的 16 行完全吻合，原文矩阵有 2 行不符。四态平均成本 0.117618874 与解析式吻合。式 (89)、(90) 的 256 个错误对全部通过。随机搜索最短 31 步，补充精确搜索得到 9 步，按表 1 均能恢复 16 种输入。原矩阵有六对列违反交换关系。只有同时翻转第 2 列第 8、9 行才能在两格内恢复辛条件、吻合表 3 和图 18 的全部 1,024 个输入。正文写 0.117 ebit，精确最小均值为 0.117619，高 0.000619。四个态无法同时落在约定的印刷区间内。20,000 次搜索得到 9 个可行电路。最佳电路含 6 个 BXOR，表 1 恢复 16/16。论文报 11 步，按复合门计为 9 步，拆开为 11 步。图 18 纠正全部 16 种无错和单错输入，代入式 (77)–(78) 只纠正 14 种。单错空间的 1024 项交叉通道残差均为 0，90 种单位置噪声与参照的最大通道误差为 6.67×10⁻¹⁶ 以内。两份边缘的单态保真度均为 5/8。按标签保留的比例为 1/2，保真度为 1，与正文一致。五个位置各做一次 Hadamard 变换，原有的 360 个成功判定差异降为零，综合征和逻辑轴也全部吻合。16 个非零分支保留相同的逻辑 X，纠缠保真度为 0。补一次固定 X 后，信道与相干检查误差小于 10⁻¹²。 先减少 BXOR 可达原文的 11 步、6 个 BXOR，优先总成本则为 10 步、7 个 BXOR。两条电路均恢复全部 16 种输入。 两种方法分别找到 20 和 11 处轮数切换，图内 182 个顶点均符合原图。旧表轮数吻合 100/100，净率按未舍入值通过 84/100。 图 18 按表 1 恢复 256/256 组，纠缠保真度与 1 最大相差 4.44×10⁻¹⁶。式 (73) 的顺序只通过 96 组。 两套列各 256 对单错内积的两项最大残差均为 0。任取一位或两位都读不出逻辑信息，10 个三位子集均能分辨，码距为 3。 24 种共同 Clifford 换基下相对迹均为 0，共同相位相等要求绝对值为 2。表 3 配表 1 恢复 16/16，按式 73 为 6/16，少 10 种。 图 10 按原掩码测量 256 串，结果与正文点积相符 256/256。图 11 复原 256/256，最大保真度差 6.66×10⁻¹⁶。图注称 00,11,00,00 测得 1 后可保留，实算为 0。 图 14 至 16 按表 1 和表 3 恢复的 48 项纠缠保真度均达到目标 1，最大差 4.44×10⁻¹⁶。按式 (73) 每路只有 6/16 达到 1。 BDSW 原态 p=1/2 的 11 概率 1/8、条件保真度 1、每输入对产率 1/16，与原文差均为 0。全区间产率 p²/4，17 点全符。 论文最短为 11 步含 6 个 BXOR。无上限批 262144 次选出 14/6，差 +3/0。16 步截断批 2³¹ 次有 60 次恰为 11/6，选出 9/6，差 −2/0。73 个代表按表 1 均恢复 16/16。 式 (46) 的 9996 组差串与条件均未超界。五对四轮原界 0.0625，空掩码丢首对的最大值 0.05246196，差 −0.01003804，空时重抽为 0.04692082。 无错与单错应恢复 16 种。表 1 恢复 16 种，式 (73) 仅 6 种，差 −10。固定测量、独立 Werner 输入且 1/2 ≤ F < 1 时，表 1 达到逐综合征最优，式 (73) 严格较低。

运行记录：

- [Bennett 等的纠缠提纯与单向 hashing](results/bdsw-hashing-20261214/metrics.json)：图 7–9 的 731 个有效点均在半线宽内，单向 hashing 阈值为 0.810710375。表 1、2、4 共 80 项和附录 40 项全部吻合。F = 5/8 时 DM 净率为 0.004570055，高于原文下界 0.00457。 限制：生成纠缠为 0.117619，与正文 0.117 相差 0.000619，超过 0.0005。本次只做解析构造，四态数值优化另见 qec-bdsw-search。
- [Bennett 等的五对纠错电路](results/bdsw-five-20261214/metrics.json)：图 18 电路与表 3 的 16 行完全吻合，原文矩阵有 2 行不符。 限制：本次仅从图表和矩阵复算。式 (77) 与图 18 的差异尚无勘误确认。电路搜索另见 qec-bdsw-search。
- [Bennett 等的四态制备、五比特码字与纠错电路搜索](results/bdsw-search-20261214/metrics.json)：四态平均成本 0.117618874 与解析式吻合。式 (89)、(90) 的 256 个错误对全部通过。随机搜索最短 31 步，补充精确搜索得到 9 步，按表 1 均能恢复 16 种输入。 限制：四个态各比正文 0.117 高约 0.000619。原文未给优化细节、随机搜索预算和 11 步候选的门序。图 18 编码得到的两列与原文互换，式 (73) 与表 1 的 X、Z 对应顺序不同。
- [五对纠错的交换关系](results/bdsw-symplectic-20261215/metrics.json)：原矩阵有六对列违反交换关系。只有同时翻转第 2 列第 8、9 行才能在两格内恢复辛条件、吻合表 3 和图 18 的全部 1,024 个输入。 限制：改动只用于定位差异，未确认作者勘误，原矩阵仍为主对照。
- [Bennett 等的四态制备成本](results/bdsw-formation-20261215/metrics.json)：正文写 0.117 ebit，精确最小均值为 0.117619，高 0.000619。四个态无法同时落在约定的印刷区间内。 限制：截断可得到 0.117，原文是否截断未知。该下界限于单副本生成纠缠。
- [Bennett 等五对纠错协议](results/bdsw-random-20261215/metrics.json)：20,000 次搜索得到 9 个可行电路。最佳电路含 6 个 BXOR，表 1 恢复 16/16。论文报 11 步，按复合门计为 9 步，拆开为 11 步。 限制：原文的计数方式和随机搜索过程未确认。
- [BDSW 图 18 的五对纠错](results/bdsw-recovery-20261215/metrics.json)：图 18 纠正全部 16 种无错和单错输入，代入式 (77)–(78) 只纠正 14 种。 限制：码字换列不影响纠错能力，原文的标签差异仍在。
- [BDSW 图 19 的非对称噪声恢复](results/bdsw-coherent-20261215/metrics.json)：单错空间的 1024 项交叉通道残差均为 0，90 种单位置噪声与参照的最大通道误差为 6.67×10⁻¹⁶ 以内。 限制：单错空间的恒等恢复不能推广到任意双位置错误。
- [BDSW 图 12 的三方共享](results/bdsw-sharing-20261215/metrics.json)：两份边缘的单态保真度均为 5/8。按标签保留的比例为 1/2，保真度为 1，与正文一致。 限制：保留操作需要位置标签。式（48）的单向零产率依赖不可克隆定理，有限次模拟不能证明渐近上界。
- [BDSW 五对码的坐标和逻辑基](results/bdsw-frames-20261216/metrics.json)：五个位置各做一次 Hadamard 变换，原有的 360 个成功判定差异降为零，综合征和逻辑轴也全部吻合。 限制：印刷矩阵的两处差异和原文码字换列仍在。
- [BDSW 图 18 的逻辑列与相干恢复](results/bdsw-logical-20261216/metrics.json)：16 个非零分支保留相同的逻辑 X，纠缠保真度为 0。补一次固定 X 后，信道与相干检查误差小于 10⁻¹²。 限制：补充纠正不能消除固定标签下的 0.25 振幅差，原矩阵的两处偏差仍在。
- [BDSW 五对电路的拆分成本最优搜索](results/bdsw-cost-20261217/metrics.json)：先减少 BXOR 可达原文的 11 步、6 个 BXOR，优先总成本则为 10 步、7 个 BXOR。两条电路均恢复全部 16 种输入。 限制：拆分 XRx 是本地成本约定，作者未给出逐门序列和随机搜索过程。
- [BDSW 图 7–9：连续保真度切换边界](results/bdsw-switches-20261217/metrics.json)：两种方法分别找到 20 和 11 处轮数切换，图内 182 个顶点均符合原图。旧表轮数吻合 100/100，净率按未舍入值通过 84/100。 限制：切换位置为数值推算。旧表只存 12 位有效数字，按相同精度输出时 100 项净率均一致，保留原判据。
- [BDSW 双侧预共享辅助串振幅](results/bdsw-alice-20261218/metrics.json)：图 18 按表 1 恢复 256/256 组，纠缠保真度与 1 最大相差 4.44×10⁻¹⁶。式 (73) 的顺序只通过 96 组。 限制：a=0000 时印刷码字仍差 0.25。临时随机且未知的辅助串直接按读出恢复只有 76/256 组成功。
- [五位码的最小可分辨子系统](results/bdsw-subsystems-20261218/metrics.json)：两套列各 256 对单错内积的两项最大残差均为 0。任取一位或两位都读不出逻辑信息，10 个三位子集均能分辨，码距为 3。 限制：印刷逻辑列与电路固定列的最大振幅差仍为 0.25。
- [BDSW 表1、表3与逻辑基是否存在统一约定？](results/bdsw-conventions-20261218/metrics.json)：24 种共同 Clifford 换基下相对迹均为 0，共同相位相等要求绝对值为 2。表 3 配表 1 恢复 16/16，按式 73 为 6/16，少 10 种。 限制：固定原文门序和列标签。未确定作者使用的逻辑约定，式 77 的非辛问题仍在。
- [BDSW 图 10、11 的有限串奇偶测量与剩余态](results/bdsw-parity-20261218/metrics.json)：图 10 按原掩码测量 256 串，结果与正文点积相符 256/256。图 11 复原 256/256，最大保真度差 6.66×10⁻¹⁶。图注称 00,11,00,00 测得 1 后可保留，实算为 0。 限制：图 10 的例子和正文定义冲突。图 18 门序与矩阵差异仍保留，未判整篇达标。
- [BDSW 图 14 至 16 的五对逻辑传输](results/bdsw-five-link-20261218/metrics.json)：图 14 至 16 按表 1 和表 3 恢复的 48 项纠缠保真度均达到目标 1，最大差 4.44×10⁻¹⁶。按式 (73) 每路只有 6/16 达到 1。 限制：图 10 图注、式 (73)、(77) 至 (78)、(91) 至 (92) 的差异仍在。相干例是本地对照。
- [BDSW 非 Bell 对角态的单步直接提纯与反例](results/bdsw-direct-20261218/metrics.json)：BDSW 原态 p=1/2 的 11 概率 1/8、条件保真度 1、每输入对产率 1/16，与原文差均为 0。全区间产率 p²/4，17 点全符。 限制：先对角化的 11 概率 1/4、保真度 1/2。五对随机搜索缺原预算和门序，保留原文内部冲突。
- [BDSW 五对纠错的逐门随机搜索](results/bdsw-sequential-20261218/metrics.json)：论文最短为 11 步含 6 个 BXOR。无上限批 262144 次选出 14/6，差 +3/0。16 步截断批 2³¹ 次有 60 次恰为 11/6，选出 9/6，差 −2/0。73 个代表按表 1 均恢复 16/16。 限制：未公布作者的预算、分布、并列规则及 11/6 门序。截断批不代表无限步搜索，式 (73) 的反向标签只恢复 6 或 10 个输入。
- [BDSW 式 (46) 的多轮碰撞概率](results/bdsw-collisions-20261218/metrics.json)：式 (46) 的 9996 组差串与条件均未超界。五对四轮原界 0.0625，空掩码丢首对的最大值 0.05246196，差 −0.01003804，空时重抽为 0.04692082。 限制：空掩码处理是本地补充。图 10 图注、恢复顺序及码字仍有冲突，五对搜索缺作者预算和选优规则。
- [图 18 两种恢复的逻辑纠缠保真度](results/bdsw-optimal-recovery-20261218/metrics.json)：无错与单错应恢复 16 种。表 1 恢复 16 种，式 (73) 仅 6 种，差 −10。固定测量、独立 Werner 输入且 1/2 ≤ F < 1 时，表 1 达到逐综合征最优，式 (73) 严格较低。 限制：全区间上界是本地推导。恢复顺序的矛盾仍在，不能推定作者实际用法。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：对照 Bell 态门操作、含相位的旋转平均和纯态分解。以 Werner 对为输入，比对直接 hashing、标准递推和保留完整分布的改进递推。逐位比较表 3 和两种二元变换，穷举 1,024 个输入，检查恢复歧义和可逆性。数值最小化四态制备成本，按两种目标搜索五对纠错电路，逐码字、逐错误对核对恢复条件。

缺少的条件：四个态各比正文 0.117 高约 0.000619。原文未给优化细节、随机搜索预算和 11 步候选的门序。图 18 编码得到的两列与原文互换，式 (73) 与表 1 的 X、Z 对应顺序不同。式 (77) 与图 18 的差异尚无勘误确认。改动只用于定位差异，未确认作者勘误，原矩阵仍为主对照。截断可得到 0.117，原文是否截断未知。该下界限于单副本生成纠缠。原文的计数方式和随机搜索过程未确认。码字换列不影响纠错能力，原文的标签差异仍在。单错空间的恒等恢复不能推广到任意双位置错误。保留操作需要位置标签。式（48）的单向零产率依赖不可克隆定理，有限次模拟不能证明渐近上界。印刷矩阵的两处差异和原文码字换列仍在。补充纠正不能消除固定标签下的 0.25 振幅差，原矩阵的两处偏差仍在。

比较方式与限制：以直接 hashing 和标准递推为基线，分别比较投料后的净产率与五对电路的完整输出。独立比较四个态与正文数值。电路随机搜索与精确搜索分列，码空间与逻辑标签分列。

来源与版本：

- [arXiv:quant-ph/9604024v2，1996-08-08](https://arxiv.org/pdf/quant-ph/9604024v2)：第 10–11、16、19–20、24、27–32、37、42、54–55、57–64、67、72–75 页，图 7–9、16、18、表 1–4 和式 (27)、(30)、(31)、(48)、(73)–(75)、(77)–(79)、(89)–(92)、(99)–(103)
- [arXiv v2 源包](https://arxiv.org/src/quant-ph/9604024v2)：EPP30.tex 和图 7–9、18

## Quantum Channel Capacity of Very Noisy Channels

[论文](https://arxiv.org/abs/quant-ph/9706061) · `arxiv:quant-ph/9706061`

平台：独立退极化信道和单层、两层猫码。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。表 I 的 15 行和图 9 的 43 项全部吻合，内 5 外 5 阈值为 0.809438577。五比特以内穷举所得最低阈值为 0.809643912，来自五比特猫码。本地随机抽样命中 56 组中的 55 组，漏掉最低阈值组。表 I 的 15 项仍达标。内 3 外 5 的最近阈值为 0.810918641421，原文为 0.81112。图 8 的 1,259 个点中，按连续理论曲线、网格折线、保形插值计算，超出半线宽的点分别为 245、135 和 89 个。206 个实线锚点全部吻合。整数折线解释了全部 209 个低码率点，全图仍有 142/1,259 点超差，整数 PCHIP 有 94 点超差。绘图假设有 1,248/1,259 点吻合，其中实线 423 点全过。423 个实线点全部吻合。取整折线有 17 个虚线点超差，按实测统一节距断线后仅 478/836 个虚线点吻合。连续公式通过 1,014 点。贝塞尔曲线的 11 个超差点中，方端帽假设能解释 10 个，仍有 1 点超出半线宽 0.009985。五比特猫码的 1024 种错误均得到预期的综合征、相位与 Bell 标签。临界保真度为 0.809643912，表 I 为 0.80964。方端帽假设下，统一偏移把符合线宽的点从 1,258 增至 1,259 个。内 3 外 5 的五种分组都未达到原注释。另两组各有一种通过，均需保留全部重量。内 5 外 3 阈值为 0.809522，原文 0.80952。内 3 外 5 为 0.809748，原文 0.81112，差 −0.001372。完整信息下 5×3 和 5×5 均吻合。3×5 的阈值为 0.809748，比注 [36] 低 0.001372，逐块合并重量无法同时解释三项。 图 8 的 416 条完整短划中有 24 条即使计入取整误差也不足 4 个单位。统一方端帽解释不成立。 图 8 的最高产率码长从 5 变为 3 再到 1。两处交点与原图相差 +1.05×10⁻⁶、−1.76×10⁻⁶，均在半线宽内。 原文 3×5 阈值为 0.81112，按重量排序后删末位得到 0.811125707864，差 +0.000005707864，略超 0.000005。三种码长的两种漏位规则均超差。 3×5 原文 0.81112，最接近的重量排序合并为 0.811125707864，差 +0.000005707864。两种顺序下 66 项均超出 ±0.000005。

运行记录：

- [DiVincenzo、Shor 与 Smolin 的猫码阈值](results/cat-capacity-20261214/metrics.json)：表 I 的 15 行和图 9 的 43 项全部吻合，内 5 外 5 阈值为 0.809438577。 限制：注 [36] 内 3 外 5 的阈值超差。图 8 有 245/1,259 点在半线宽外。
- [五比特以内的稳定子码搜索与两种 15 比特码的物理计数](results/cat-search-20261214/metrics.json)：五比特以内穷举所得最低阈值为 0.809643912，来自五比特猫码。本地随机抽样命中 56 组中的 55 组，漏掉最低阈值组。 限制：原文未列搜索分布、预算、种子和取点。内 3 外 5 的阈值仍比注 [36] 低 0.001372095。
- [两层猫码的逻辑轴](results/cat-axes-20261215/metrics.json)：表 I 的 15 项仍达标。内 3 外 5 的最近阈值为 0.810918641421，原文为 0.81112。 限制：固定的逐块 Clifford 操作无法消除这个差距，未覆盖自适应操作。
- [DiVincenzo 等猫码图 8 的插值](results/cat-interpolation-20261215/metrics.json)：图 8 的 1,259 个点中，按连续理论曲线、网格折线、保形插值计算，超出半线宽的点分别为 245、135 和 89 个。 限制：作者绘图规则未知，插值仅供排查，原判定仍为 1,014/1,259。
- [DiVincenzo 等猫码图 8 的作图坐标](results/cat-strokes-20261215/metrics.json)：206 个实线锚点全部吻合。整数折线解释了全部 209 个低码率点，全图仍有 142/1,259 点超差，整数 PCHIP 有 94 点超差。 限制：原平滑方式和虚线轮廓未取得，注 36 的阈值差异仍在。
- [猫码图 8 的绘图插值](results/cat-bezier-20261215/metrics.json)：绘图假设有 1,248/1,259 点吻合，其中实线 423 点全过。 限制：虚线仍有 11 点超差，原连续模型维持 1,014/1,259。
- [DiVincenzo 等猫码图 8](results/cat-flatten-20261215/metrics.json)：423 个实线点全部吻合。取整折线有 17 个虚线点超差，按实测统一节距断线后仅 478/836 个虚线点吻合。 限制：仅改变这组折线的断线方式无法全过。作者作图规则仍未知。
- [猫码图 8 的虚线端点](results/cat-caps-20261215/metrics.json)：连续公式通过 1,014 点。贝塞尔曲线的 11 个超差点中，方端帽假设能解释 10 个，仍有 1 点超出半线宽 0.009985。 限制：端帽与取整规则未知，图 8 与两层猫码阈值仍有差异。
- [猫码图 7 的逐门仿真](results/cat-network-20261215/metrics.json)：五比特猫码的 1024 种错误均得到预期的综合征、相位与 Bell 标签。临界保真度为 0.809643912，表 I 为 0.80964。 限制：图 8 的曲线与注 [36] 中的两层阈值差异仍未解决。
- [DiVincenzo 等猫码图 8 的全图取整](results/cat-registration-20261216/metrics.json)：方端帽假设下，统一偏移把符合线宽的点从 1,258 增至 1,259 个。 限制：连续理论曲线仍为 1,014/1,259，原工作簿与取整方式未确认。
- [猫码注 36 的综合征分组](results/cat-flags-loss-20261216/metrics.json)：内 3 外 5 的五种分组都未达到原注释。另两组各有一种通过，均需保留全部重量。 限制：该类信息丢失也无法解释 3×5 的差异。
- [DiVincenzo 等图 7 与注 [36] 的两层猫码](results/cat-concatenated-20261216/metrics.json)：内 5 外 3 阈值为 0.809522，原文 0.80952。内 3 外 5 为 0.809748，原文 0.81112，差 −0.001372。 限制：两种层序的结果都与分层计算一致。内 3 外 5 和图 8 的偏差仍未解释。
- [猫码两层之间的综合征信息](results/cat-syndromes-20261216/metrics.json)：完整信息下 5×3 和 5×5 均吻合。3×5 的阈值为 0.809748，比注 [36] 低 0.001372，逐块合并重量无法同时解释三项。 限制：重量分组只涵盖这两种帧下的确定性逐块规则，图 8 的曲线差异仍在。
- [猫码图 8 的 24 条短划排除了统一方端帽解释](results/cat-corners-20261217/metrics.json)：图 8 的 416 条完整短划中有 24 条即使计入取整误差也不足 4 个单位。统一方端帽解释不成立。 限制：尚缺原始工作簿和绘图规则。原连续公式仍有 245/1,259 点超差。
- [图 8 正产率最高的块长从 5 变为 3，再变为 1](results/cat-envelope-20261218/metrics.json)：图 8 的最高产率码长从 5 变为 3 再到 1。两处交点与原图相差 +1.05×10⁻⁶、−1.76×10⁻⁶，均在半线宽内。 限制：七条线仍通过 1,014/1,259 个点。注 [36] 内 3 外 5 的阈值低 0.001372095。
- [外层综合征漏一位能解释注36的阈值差异吗？](results/cat-outer-flag-20261218/metrics.json)：原文 3×5 阈值为 0.81112，按重量排序后删末位得到 0.811125707864，差 +0.000005707864，略超 0.000005。三种码长的两种漏位规则均超差。 限制：两种规则只用于排查。没有依据认定作者实际丢失了记录，完整记录下的对照保持不变。
- [任意外层奇偶线性漏报能解释注 36 的阈值差异吗？](results/cat-outer-parity-20261218/metrics.json)：3×5 原文 0.81112，最接近的重量排序合并为 0.811125707864，差 +0.000005707864。两种顺序下 66 项均超出 ±0.000005。 限制：完整内层记录下的单维线性漏报仅作诊断，未找到作者采用此规则的依据。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：保留内层综合征，计算可达率与零率阈值，核对表 I、注 [36]、图 8 和图 9。按相同的信道和输入比较短稳定子码的阈值、条件熵和每比特传输率，并从物理错误复算注 [36]。

缺少的条件：注 [36] 内 3 外 5 的阈值超差。图 8 有 245/1,259 点在半线宽外。原文未列搜索分布、预算、种子和取点。固定的逐块 Clifford 操作无法消除这个差距，未覆盖自适应操作。作者绘图规则未知，插值仅供排查，原判定仍为 1,014/1,259。原平滑方式和虚线轮廓未取得，注 36 的阈值差异仍在。虚线仍有 11 点超差，原连续模型维持 1,014/1,259。仅改变这组折线的断线方式无法全过。作者作图规则仍未知。端帽与取整规则未知，图 8 与两层猫码阈值仍有差异。图 8 的曲线与注 [36] 中的两层阈值差异仍未解决。连续理论曲线仍为 1,014/1,259，原工作簿与取整方式未确认。该类信息丢失也无法解释 3×5 的差异。两种层序的结果都与分层计算一致。内 3 外 5 和图 8 的偏差仍未解释。重量分组只涵盖这两种帧下的确定性逐块规则，图 8 的曲线差异仍在。

比较方式与限制：以直接 hashing 为基线。报告可达率下界，分开比较临界保真度和固定输入保真度下的传输率。

来源与版本：

- [arXiv:quant-ph/9706061v3，1998-11-03](https://arxiv.org/pdf/quant-ph/9706061v3)：第 17–20、24、25、30、31 页，式 (38)–(43)、短码随机搜索、表 I、图 8、9 和注 [36]
- [arXiv v3 源包](https://arxiv.org/src/quant-ph/9706061v3)：表 I 与图 8、9 的矢量原图

## New lower bounds on the non-zero capacity of Pauli Channels

[论文](https://doi.org/10.1103/PhysRevA.78.062335) · `arxiv:0708.1597`

平台：三类独立同分布的 Pauli 信道。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。表 III 有 27/30 格达标。三类信道在 n=1…9 的最高阈值分别来自 n=5、7、1。 表 V 前五行中四行达标。外码长 51 时阈值为 6.37338273005%，图 2 的 81 点中 10 点达标。 表 VI 的八行阈值和散列基线均达标。扫描外码长 1 至 256，八组最优长度与原表一致。最高阈值为 11.274584341976%。 表 VII 双 Pauli 列前三行均达标。5 in 74 的阈值为 11.394252141218%，图 4 通过 2/50 点。 表 VII 阈值通过 7/9 格，表 VIII 物理熵通过 8/9 格。三个级联阈值都达标，独立翻转 5 in 77 的熵低了 6.11×10⁻⁹ 比特。 表 II 第 0 至 7 级通过 22/24 格。沿用 10 个阈值，补算 14 个。第 2 至 7 级的 18 格均达标。 表 IV 的 8 个阈值及 8 个最佳长度都达标。5 in 51 最高，为 6.373382730049%。 图 3 概览的五条线全部相容，放大图仅一条相容。散列线插值解释了约 34% 的偏移。 图 2、图 4 直接比较阈值仍为 10/81 和 2/50。平滑后两版各 131 个纵坐标全部吻合，图 2 峰位由 51 移至 52。 图 3 两版散列线的概览图均为 100/100，放大图均为 0/4。一个平滑示例能复原红线，但在相位翻转曲线的采样轴上有一处反例。 表 IV 八个阈值和八个最优长度均吻合。最优长度依次为 5、1、19、1、51、11、133、38，超过 160 的长度均不能改善结果。 图 5 的两条曲线各 100 个顶点均在半线宽内。红叉对应 149 位与 150 位追平，151 位追平 150 位的位置还要向右约 4.29 个图形坐标单位。 表 I 五比特完美码列 3/3 达标。5 in 5 列只有共同基线吻合，按完整级联首级为 48.77006531%，第二级介于 48.30% 和 48.42% 之间。 表 VII、VIII 的 Upper 行共 6/6 格通过。含前三行，已计算的四行中阈值通过 10/12 格，物理熵通过 11/12 格。 图 3 图注的两个交点均达标。单层 7 位为 11.210741017382%，两层 5 in 77 为 11.274584341976%。 图 1 的三条熵曲线通过 3/3 条，共 33/33 点在一个符号半径内且标准误不超过 0.005 比特。 表 II 第 8 至 10 级的九个阈值中，9/9 格与原文统计相容，7/9 格落在末位半单位内。 图 3 两条单层编码曲线在概览图各通过 100/100 点。在放大图各通过 0/6 点。最优长度在边缘翻转率 0.111809674490 处由 5 变为 7。 图 3 两条级联曲线在概览图各通过 100/100 点，放大图分别为 18/21 和 17/21。计入散列与单层码后，五条数据曲线合计为概览图 500/500，放大图 35/58。 无限长显式解四点通过。qZ=0.001 时，原式近似 500 位，最优为 1,101 位，允许的 qX 提高 0.03585 个百分点。 第 7 页双 Pauli 中心的逻辑熵为 0.999033098206 比特，低于原文上界 1.79×10⁻⁹ 比特。另测 48 个邻近点，均低于上界。 三种信道共抽取 32,256 棵完整级联树。码长明确的两项均未达到正文精度，双 Pauli 用 84 作近似码长。 648 个排列组合中有 16 个夹住原印数，两个代表均得到 49.669613846558%，比 49.66961385% 低约 3.44×10⁻⁹ 个百分点。 以正文精度计算，阈值增量比是 6.081，物理熵增量比是 6.592。以码长 84 近似的本地值分别为 6.038、6.545。 合成恢复 IIIXIY 与原文相同。16 个双比特串给出 8p−16p²，四点差均为零。两种解码对 4,096 个六位串全部一致。 4,096 组有限长度比较中，八行的最优码长与阈值均符合表 VI。5 in 77 算得 11.274584341976%，较原文高 1.98×10⁻⁹ 个百分点。 表 VII 三行均通过。1 至 512 的最优外码长仍为 74，阈值 11.394252141218%，较印数高 1.22×10⁻⁹ 个百分点。 结合已有 1 至 512 扫描，八行都未发现更优外码长。5 in 77 的阈值为 11.274584341976%，比表 VI 高 1.98×10⁻⁹ 个百分点。 直接模型 35/58 点在半线宽内，散列 0/4、单层 0/12、级联 35/42。事后平滑候选符合 58/58，能同时取整的有 53/58。 原文 11.28061%，追加批算得 11.28051347%，差 −0.00009653 个百分点。标准误 0.00002956、插值变化 0.00000088 个百分点，均达到正文精度。 第 6 页退极化下界为 6.376753%，本次 6.37671328%，差 −0.00003972 个百分点。标准误为 0.00002054 个百分点，较前次缩小约 10.9 倍。 双 Pauli 八级原文为 11.40030%，固定外码长 84 得 11.40036280%，差 +0.00006280 个百分点。标准误为 0.00004224 个百分点，按合并误差及插值判据通过。 表 III 无限长三列中 1/3 通过。独立翻转和双 Pauli 分别低 7.87×10⁻⁹ 和 6.21×10⁻⁹ 个百分点。160 亿至 240 亿之间任一整数码长可同时在三个印数窗口内夹根。 原文为 6.376753%，扩大批得到 6.37675807%，差 +0.00000507 个百分点。标准误 0.00000490 达到要求，插值变化 0.00001184 仍超过 0.000006 个百分点。

运行记录：

- [Fern 与 Whaley 表 III 的位翻转码阈值](results/fern-whaley-20261217/metrics.json)：表 III 有 27/30 格达标。三类信道在 n=1…9 的最高阈值分别来自 n=5、7、1。 限制：直接散列的退极化阈值和两个无限长阈值超差。尚未覆盖多层级联与蒙特卡洛结果。
- [Fern 与 Whaley，五位内码的退极化阈值](results/fern-depolarizing-20261217/metrics.json)：表 V 前五行中四行达标。外码长 51 时阈值为 6.37338273005%，图 2 的 81 点中 10 点达标。 限制：图 2 与表 V 在外码长 51 处不相容。未覆盖追加五比特完美码的蒙特卡洛。
- [Fern 与 Whaley，独立位相噪声下的级联码](results/fern-independent-20261217/metrics.json)：表 VI 的八行阈值和散列基线均达标。扫描外码长 1 至 256，八组最优长度与原表一致。最高阈值为 11.274584341976%。 限制：表 VI 未列搜索上限。本地最优性限于外码长度 1 至 256。
- [Fern 与 Whaley，双 Pauli 噪声下的级联码](results/fern-two-pauli-20261217/metrics.json)：表 VII 双 Pauli 列前三行均达标。5 in 74 的阈值为 11.394252141218%，图 4 通过 2/50 点。 限制：图 4 峰位一致，峰高与表 VII 相差约 18.83 个线宽。搜索范围限于外码长 51 至 100。
- [Fern 与 Whaley 的阈值和物理信道熵](results/fern-bounds-20261217/metrics.json)：表 VII 阈值通过 7/9 格，表 VIII 物理熵通过 8/9 格。三个级联阈值都达标，独立翻转 5 in 77 的熵低了 6.11×10⁻⁹ 比特。 限制：两表各限前三行。重新计算物理熵，沿用原有搜索范围。
- [Fern 与 Whaley 的五位码逐级阈值](results/fern-levels-20261217/metrics.json)：表 II 第 0 至 7 级通过 22/24 格。沿用 10 个阈值，补算 14 个。第 2 至 7 级的 18 格均达标。 限制：表 II 第 8 级起的蒙特卡洛与无穷层结果未纳入。
- [Fern 与 Whaley 表 IV 的最优退极化级联码](results/fern-optimal-20261217/metrics.json)：表 IV 的 8 个阈值及 8 个最佳长度都达标。5 in 51 最高，为 6.373382730049%。 限制：表 IV 未给搜索上限，结论限于外码长度 1 至 160。表注的直接散列和正文引用的 3 in 19 超差。
- [Fern 与 Whaley 图 3 的交点和邻近端点](results/fern-geometry-20261217/metrics.json)：图 3 概览的五条线全部相容，放大图仅一条相容。散列线插值解释了约 34% 的偏移。 限制：沿用表 VI 的三个根。图 3 对称线上的完整码长搜索及整条曲线未完成。
- [Fern 与 Whaley，图 2 和图 4 的整数阈值与绘图曲线](results/fern-smoothing-20261217/metrics.json)：图 2、图 4 直接比较阈值仍为 10/81 和 2/50。平滑后两版各 131 个纵坐标全部吻合，图 2 峰位由 51 移至 52。 限制：平滑仅解释绘图差异，作者命令和数据文件未取得。
- [Fern 与 Whaley，图 3 两个版本的散列边界](results/fern-hashing-20261217/metrics.json)：图 3 两版散列线的概览图均为 100/100，放大图均为 0/4。一个平滑示例能复原红线，但在相位翻转曲线的采样轴上有一处反例。 限制：只判定散列基线。未取得作者网格，作图假设不能替代编码曲线择优。
- [Fern 与 Whaley 表 IV 的全部正整数外码长](results/fern-outer-20261217/metrics.json)：表 IV 八个阈值和八个最优长度均吻合。最优长度依次为 5、1、19、1、51、11、133、38，超过 160 的长度均不能改善结果。 限制：结论限于表 IV 的八种内码及两层级联。表注直接散列仍差 −1.996159×10⁻⁶ 个百分点。其他噪声与更多级联需另算。
- [Fern 与 Whaley 图 5 的两条阈值曲线与 150 位分界](results/fern-envelope-20261217/metrics.json)：图 5 的两条曲线各 100 个顶点均在半线宽内。红叉对应 149 位与 150 位追平，151 位追平 150 位的位置还要向右约 4.29 个图形坐标单位。 限制：图 5 仅核对原图顶点和局部交换。若把图注理解为红叉右侧立即需要超过 150 位，存在反例。未取得作者的采样数据。
- [Fern 与 Whaley 表 I，X 错误占主导时的级联阈值](results/fern-dominant-20261217/metrics.json)：表 I 五比特完美码列 3/3 达标。5 in 5 列只有共同基线吻合，按完整级联首级为 48.77006531%，第二级介于 48.30% 和 48.42% 之间。 限制：表 I 未展开逐级码序，单层位翻转可解释第一级印数，两层仍超差。625 位报告上下界，未求精确根。
- [Fern 与 Whaley 表 VII、VIII 的噪声上界](results/fern-upper-20261217/metrics.json)：表 VII、VIII 的 Upper 行共 6/6 格通过。含前三行，已计算的四行中阈值通过 10/12 格，物理熵通过 11/12 格。 限制：Lower 行仅做原文印数的熵换算，未完成多级蒙特卡洛仿真。理论上界不表示已有编码达到。
- [Fern 与 Whaley 图 3 对称线上的两个编码交点](results/fern-crossing-20261217/metrics.json)：图 3 图注的两个交点均达标。单层 7 位为 11.210741017382%，两层 5 in 77 为 11.274584341976%。 限制：图 3 的编码曲线仅在对称线上完成全范围择优，整条曲线未覆盖。
- [Fern 与 Whaley 图 1 的五比特码自级联](results/fern-entropy-20261217/metrics.json)：图 1 的三条熵曲线通过 3/3 条，共 33/33 点在一个符号半径内且标准误不超过 0.005 比特。 限制：图 1 未公布抽样预算。只能比较有限级熵曲线，不能确定无穷级联阈值。
- [Fern 与 Whaley 表 II 追加五比特码后的三层阈值](results/fern-high-20261217/metrics.json)：表 II 第 8 至 10 级的九个阈值中，9/9 格与原文统计相容，7/9 格落在末位半单位内。 限制：表 II 的高层阈值只比较有限级。原文未给样本量，六格未明确给出标准误，统计相容与末位舍入分别列出。
- [Fern 与 Whaley 图 3 两条单层编码曲线](results/fern-single-20261217/metrics.json)：图 3 两条单层编码曲线在概览图各通过 100/100 点。在放大图各通过 0/6 点。最优长度在边缘翻转率 0.111809674490 处由 5 变为 7。 限制：放大图平滑后 12 点均在线宽内，但只有 9 点能精确取整到原坐标。作者的网格和作图命令未确认，两条级联曲线另计。
- [Fern 与 Whaley 图 3 的双层级联曲线及五条曲线汇总](results/fern-pair-20261217/metrics.json)：图 3 两条级联曲线在概览图各通过 100/100 点，放大图分别为 18/21 和 17/21。计入散列与单层码后，五条数据曲线合计为概览图 500/500，放大图 35/58。 限制：放大图的 7 个级联顶点超差。原网格平滑后概览图起点仍有偏差，另加单层候选能解释开头的偏移，但超出图注的级联搜索范围，未用于判定。
- [Fern 与 Whaley，低相位翻转率下的最佳位翻转码长](results/fern-smallq-20261217/metrics.json)：无限长显式解四点通过。qZ=0.001 时，原式近似 500 位，最优为 1,101 位，允许的 qX 提高 0.03585 个百分点。 限制：正文近似未给容差，单层解释下最优长度均超过原式的两倍。原文三元组的二阶系数与独立性不符。
- [Fern 与 Whaley，5 in 16 在双 Pauli 散列边界的逻辑熵](results/fern-hash16-20261217/metrics.json)：第 7 页双 Pauli 中心的逻辑熵为 0.999033098206 比特，低于原文上界 1.79×10⁻⁹ 比特。另测 48 个邻近点，均低于上界。 限制：邻域没有数值边界。仅核对有限格点，未证明整个邻域的上界和无穷级联。
- [Fern 与 Whaley 的多层级联下界](results/fern-lower-20261217/metrics.json)：三种信道共抽取 32,256 棵完整级联树。码长明确的两项均未达到正文精度，双 Pauli 用 84 作近似码长。 限制：双 Pauli 列只给约数。采样精度、插值变化和差值分开判断，原文采样预算未知。
- [Fern 与 Whaley 表 I 的逻辑轴排列诊断](results/fern-frames-20261217/metrics.json)：648 个排列组合中有 16 个夹住原印数，两个代表均得到 49.669613846558%，比 49.66961385% 低约 3.44×10⁻⁹ 个百分点。 限制：外码 B 和 P 各 8 个，F 没有命中。非原文指定排列，仍保留主比较 4/6。
- [Fern 与 Whaley 表 VII、VIII 的“6 倍”增益对照](results/fern-gain-20261217/metrics.json)：以正文精度计算，阈值增量比是 6.081，物理熵增量比是 6.592。以码长 84 近似的本地值分别为 6.038、6.545。 限制：仅作归档数据的派生比较。双 Pauli 的准确外码长和表中括号含义未明。
- [Fern–Whaley 第 4 页综合征两例](results/fern-syndrome-20261217/metrics.json)：合成恢复 IIIXIY 与原文相同。16 个双比特串给出 8p−16p²，四点差均为零。两种解码对 4,096 个六位串全部一致。 限制：范围限于两个解析例子。概率点和全枚举交叉比较由本地选取，不涉及表中阈值。
- [Fern 与 Whaley 表 VI：外码长扩展到 512](results/fern-outer-tail-20261217/metrics.json)：4,096 组有限长度比较中，八行的最优码长与阈值均符合表 VI。5 in 77 算得 11.274584341976%，较原文高 1.98×10⁻⁹ 个百分点。 限制：仅用双精度计算并估计级数余项，外码长大于 512 未排除。
- [Fern 与 Whaley 表 VII 双 Pauli 阈值：512 外码长复核](results/fern-two-tail-20261218/metrics.json)：表 VII 三行均通过。1 至 512 的最优外码长仍为 74，阈值 11.394252141218%，较印数高 1.22×10⁻⁹ 个百分点。 限制：没有排除 512 以上的长度。两层阈值不能确定追加五比特码后的多层下界，也未改变图 4 的逐点判定。
- [Fern–Whaley 表 VI 更长外码尾界](results/fern-independent-tail-20261218/metrics.json)：结合已有 1 至 512 扫描，八行都未发现更优外码长。5 in 77 的阈值为 11.274584341976%，比表 VI 高 1.98×10⁻⁹ 个百分点。 限制：只适用于表 VI 八行。解析界的起点与有限段按双精度核算，未全程定向舍入。
- [Fern 与 Whaley 图 3 放大图五条边界的两面板几何比较](results/fern-inset-grid-20261218/metrics.json)：直接模型 35/58 点在半线宽内，散列 0/4、单层 0/12、级联 35/42。事后平滑候选符合 58/58，能同时取整的有 53/58。 限制：平滑仅为几何诊断。仍有 23 个原模型偏差，作者绘图流程未确认。
- [Fern 与 Whaley 的独立 X、Z 噪声九层下界](results/fern-xz-depth-20261218/metrics.json)：原文 11.28061%，追加批算得 11.28051347%，差 −0.00009653 个百分点。标准误 0.00002956、插值变化 0.00000088 个百分点，均达到正文精度。 限制：固定印数处的熵比 1 高 3.16 个本地标准误。两次阈值估计在三倍合并标准误内。退极化精度和双 Pauli 外码长仍有缺口。
- [Fern 与 Whaley 第 6 页的退极化十层下界](results/fern-depol-depth-20261218/metrics.json)：第 6 页退极化下界为 6.376753%，本次 6.37671328%，差 −0.00003972 个百分点。标准误为 0.00002054 个百分点，较前次缩小约 10.9 倍。 限制：删组标准误和插值敏感度均超出原文的 0.000006 个百分点，未达标。
- [Fern 与 Whaley 的双 Pauli 八级阈值](results/fern-two-resampled-20261218/metrics.json)：双 Pauli 八级原文为 11.40030%，固定外码长 84 得 11.40036280%，差 +0.00006280 个百分点。标准误为 0.00004224 个百分点，按合并误差及插值判据通过。 限制：原文只写约 84。此项只判固定长度的数值，退极化十级精度仍不足。
- [Fern 与 Whaley 表 III 的三列能否用同一有限码长解释](results/fern-limit-20261218/metrics.json)：表 III 无限长三列中 1/3 通过。独立翻转和双 Pauli 分别低 7.87×10⁻⁹ 和 6.21×10⁻⁹ 个百分点。160 亿至 240 亿之间任一整数码长可同时在三个印数窗口内夹根。 限制：有限码长只作诊断。无法认定作者用过这些长度，原表仍为 27/30。
- [5 in 56 再接十层五比特码的退极化阈值](results/fern-depol-resampled-20261218/metrics.json)：原文为 6.376753%，扩大批得到 6.37675807%，差 +0.00000507 个百分点。标准误 0.00000490 达到要求，插值变化 0.00001184 仍超过 0.000006 个百分点。 限制：未达到整个阈值判据。两种插值共用端点，差值的标准误 0.00000610 个百分点，无法断定偏移仅来自曲率。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：对三类噪声逐码长求条件逻辑熵为一比特的根，另算无限码长临界值。 保留全部综合征，对照五位内码、不同外码长度的阈值和直接散列基线。 依次比较 1 至 8 位内码的最优相位翻转外码和直接散列基线。 五位内码接相位翻转外码，比较图 4 的 50 个整数点和表 VII 双 Pauli 列前三行。 从四份已有仿真中按信道选取阈值，计算同一阈值下的物理熵，比较表 VII、VIII 各前三行。 固定五位内码，逐级加倍相位外码长度，对照表 II 第 0 至 7 级。 按综合征平均条件熵，在外码长度 1 至 160 内逐行比较最佳长度与阈值。 读取两幅图的对称线交点，重算放大图各交点两侧的理论端点。 用两种噪声下各 100 个整数码阈值预测两版图的 Bézier 曲线。 按独立位与相位噪声的零散列率方程对照原图顶点，再用两版刻度检验绘图假设。 退极化信道下对表 IV 的八种位翻转内码计算带界的相干信息，检查全部正整数相位翻转外码长。 固定双 Pauli 信道的 Y 错误率，重算图 5 的散列基线和 2 至 150 位中最佳位翻转码的阈值，另查红叉两侧的最优长度。 按全部综合征计算五比特完美码的两级阈值及 5 in 5 首级阈值，给 625 位自级联定界，另查码序。 按式 (4) 求三种 Pauli 信道的上界，在同一未舍入根处计算物理熵。 在独立位相噪声的对称线上，按图注覆盖 1,500 个单层码和 1,752 个两层码，核对两个交点的阈值与最优码长。 对三种退极化概率，枚举前两级并抽样至第十级，逐点对照原文的平均逻辑条件熵。 以 5 in 64 为起点，逐层加入五比特完美码，比较第 8、9、10 级的三种噪声阈值与抽样误差。 逐点搜索 1 至 1,500 位的最优重复码，比较概览与放大图中的位翻转和相位翻转边界。 对两种级联方向逐顶点比较 1,752 个码长组合，按半线宽与原图对照。 固定 qZ，比较单层码的全部 1,500 个长度、散列基线、原文近似长度和无限长边界。 按物理熵等于一比特求双 Pauli 散列边界，用多项式分组求 5 in 16 的平均逻辑熵。

缺少的条件：直接散列的退极化阈值和两个无限长阈值超差。 图 2 与表 V 在外码长 51 处不相容。固定 5 in 64 之外的高层抽样仍有缺项。 表 VI 未列搜索上限。本地最优性限于外码长度 1 至 256。 图 4 峰位一致，峰高与表 VII 相差约 18.83 个线宽。搜索范围限于外码长 51 至 100。 表 VII、VIII 前三行沿用原有搜索范围。 表 II 尚缺无穷层结果。 表 IV 的 3 in 19 与同页正文的引用不符。 图 3 放大图仍有线段超差。 平滑仅解释绘图差异，作者命令和数据文件未取得。 只判定散列基线。未取得作者网格，作图假设不能替代编码曲线择优。 结论限于表 IV 的八种内码及两层级联。表注直接散列仍差 −1.996159×10⁻⁶ 个百分点。其他噪声与更多级联需另算。 图 5 仅核对原图顶点和局部交换。若把图注理解为红叉右侧立即需要超过 150 位，存在反例。未取得作者的采样数据。 表 I 未展开逐级码序，单层位翻转可解释第一级印数，两层原码序仍超差。按重量另设逻辑轴有相容解，原文未说明这种变换。625 位报告上下界，未求精确根。 Lower 行已做三种噪声的多级蒙特卡洛，未达到原文精度，双 Pauli 只有近似码长。理论上界不表示已有编码达到。 图 3 全范围择优已完成，放大图仍有差异。 图 1 未公布抽样预算。只能比较有限级熵曲线，不能确定无穷级联阈值。 表 II 的高层阈值只比较有限级。原文未给样本量，六格未明确给出标准误，统计相容与末位舍入分别列出。 放大图平滑后 12 点均在线宽内，但只有 9 点能精确取整到原坐标。作者的网格和作图命令未确认，两条级联曲线已单独比较。 放大图的 7 个级联顶点超差。原网格平滑后概览图起点仍有偏差，另加单层候选能解释开头的偏移，但超出图注的级联搜索范围，未用于判定。 正文近似未给容差，单层解释下最优长度均超过原式的两倍。原文三元组的二阶系数与独立性不符。 邻域没有数值边界。仅核对有限格点，未证明整个邻域的上界和无穷级联。

比较方式与限制：第 5 页表 III、第 7 页命题 3。判据与预算见随运行保存的 protocol.md。 第 5 页图 2、第 6 页表 V 前五行。 第 6 页表 VI 及独立噪声段。 第 7 页表 VII 双 Pauli 列及第 8 页图 4。 第 7 页表 VII 与表 VIII 的前三行。 第 4 页表 II 第 0 至 7 级。 第 5 页表 IV 及其正文引数。 第 8 页图 3 的交点及邻近端点。 v2、v3 第 5、8 页图 2 与图 4 的曲线及图框。 v2、v3 第 8 页图 3 的散列边界。 第 5 页表 IV 的全长度最优性。 第 9 页图 5、红叉和第 7 页关于最优长度的正文。 第 2 页表 I 及自级联定义。 第 7 页两表 Upper 行和第 9 页式 (4)。 第 8 页图 3 图注的对称线交点及搜索范围。 第 2 页图 1 及第 4 页抽样方法。 第 4 页表 II 第 8 至 10 级及抽样说明。 第 8 页图 3 单层码的概览和放大图。 第 8 页图 3 两层级联曲线。 第 6 页右栏小 qZ 近似和命题 3。 第 7 页双 Pauli 邻域的逻辑熵上界。

来源与版本：

- [arXiv:0708.1597v3，2008-10-08](https://arxiv.org/pdf/0708.1597v3)：第 5 页表 III、第 7 页命题 3、第 5 页图 2、第 6 页表 V 前五行、第 6 页表 VI 及独立噪声段、第 7 页表 VII 双 Pauli 列及第 8 页图 4、第 7 页表 VII 与表 VIII 的前三行、第 4 页表 II 第 0 至 7 级、第 5 页表 IV 及其正文引数、第 8 页图 3 的交点及邻近端点、v2、v3 第 5、8 页图 2 与图 4 的曲线及图框、v2、v3 第 8 页图 3 的散列边界、第 5 页表 IV 的全长度最优性、第 9 页图 5、红叉和第 7 页关于最优长度的正文、第 2 页表 I 及自级联定义、第 7 页两表 Upper 行和第 9 页式 (4)、第 8 页图 3 图注的对称线交点及搜索范围、第 2 页图 1 及第 4 页抽样方法、第 4 页表 II 第 8 至 10 级及抽样说明、第 8 页图 3 单层码的概览和放大图、第 8 页图 3 两层级联曲线、第 6 页右栏小 qZ 近似和命题 3、第 7 页双 Pauli 邻域的逻辑熵上界

## Generalized Performance of Concatenated Quantum Codes — A Dynamical Systems Approach

[论文](https://doi.org/10.1109/TAC.2006.871942) · `arxiv:quant-ph/0409084`

平台：七比特 CSS 码的级联量子信道。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。单位圆临界角 0.383571771 弧度与对应 b=0.927333872 达标。五项中通过两项。 ε=0.3 时第 14 级达到目标，但初始行平方和为 1.13027，违反式 (21)。300 个网格点均收敛，74 个初始 X 行可实现。 局部幂次为 3.999999999887，原文为 4。系数 6.147275747457 与公式吻合，比印数 6.14726 高 1.57×10⁻⁵。 第 10 页例子用精确根时，全部 0 < ε ≤ 0.3 均收敛到指定行。用印数 0.870807 时，ε=0.001 已收敛到全零。 25 位 x 和 15 位 z 在印数半个末位内，另两轴分别偏高 7.472×10⁻⁷、6.697×10⁻⁷。15 位对角阈值低 0.065776。 20 个有理区间箱和盘内反例把临界高度夹在 0.92733387157 到 0.92733387159，距原文至多 1.2843×10⁻⁷，达标。 式 (8) 的 162 个输入与精确合成最大相差 2.22×10⁻¹⁶。式 (10) 按印数计算时，144 个非零门噪声输入均不保迹。 54 组一般噪声输入的一阶近似最大相差 0.001859，加回交叉项后最大差 2.22×10⁻¹⁶。 逐层固定解码漏掉 81,000 个重量四错误。联合综合征在 1,089,526 个输入上没有逻辑冲突，符合原文定性结论。 第 10 页 X 行目标 [1,0,0,0]。四个物理输入在第 54、28、24、21 级达到容差，120 级最大差 1.11×10⁻¹⁶，相对恒等的平均保真度均为 0.5。 重量四共 17,161,956 串，逐层解码漏掉 287,091 串。联合码距算得 9，重量不超过四时无联合综合征逻辑冲突，与原文定性结论相符。 15 位与 25 位码共四个轴阈值通过两个。固定两轴错误率后改变 Y 分量，15 位码的逻辑恒等概率从 0.60199 变为 0.59780。 第 1 至 2 级相对第 120 级的最大宽度差由 3.72×10⁻⁴ 降到 1.47×10⁻¹¹。一级闭式与迭代最大差 2.07×10⁻¹⁴。 原文临界角 0.383572 rad，完整矩阵递推为 0.383571771271 rad，差 −2.29×10⁻⁷ rad。八个角度三层展开最大差 3.33×10⁻¹⁶。 7 个角度共 448 个恢复项与测量分支一致，单项及总信道最大系数差均为 4.44×10⁻¹⁶，低于 2×10⁻¹²。 四个阻尼强度共 968 组双分量与原文递推差值在 10⁻¹² 内。γ=0.18 时 X、Z 轴为 0.905539，超过轴临界值 0.870807 约 0.034732，规范信道收敛到恒等。 第五节 B 的四轴阈值仍有 2/4 在半个末位内。完整信道算得 15 位与 25 位临界总错误率为 0.112176 和 0.062844，符合原文优劣方向。 等幅四阶系数 6.14727575 比印值 6.14726 高 0.00001575。三个分量仅一个非零时系数为 2.04909192，四个方向的六阶残差均随幅度减半而减小。

运行记录：

- [Fern 等的七比特码收敛边界](results/fern-css-20261217/metrics.json)：单位圆临界角 0.383571771 弧度与对应 b=0.927333872 达标。五项中通过两项。 限制：轴上临界值、导数和一阶系数超差。原文中间精度未确认，未覆盖四分量迭代或其他码。
- [Fern 等，七比特 CSS 码的四分量收敛](results/fern-row-20261217/metrics.json)：ε=0.3 时第 14 级达到目标，但初始行平方和为 1.13027，违反式 (21)。300 个网格点均收敛，74 个初始 X 行可实现。 限制：四分量例子仅复现数学收敛，有限网格没有证明全区间收敛。
- [Fern 等，七比特 CSS 码临界偏移的四次方规律](results/fern-quartic-20261217/metrics.json)：局部幂次为 3.999999999887，原文为 4。系数 6.147275747457 与公式吻合，比印数 6.14726 高 1.57×10⁻⁵。 限制：只计算三个小分量初值相等的方向。印数不能直接作为确保收敛的系数。
- [Fern 四分量例子的全区间收敛证明](results/fern-interval-20261217/metrics.json)：第 10 页例子用精确根时，全部 0 < ε ≤ 0.3 均收敛到指定行。用印数 0.870807 时，ε=0.001 已收敛到全零。 限制：只证明同模扰动下的单行数学迭代。物理可实现的初态范围更小，临界值和一阶系数的印数差异仍在。
- [Fern 广义 Shor 码复算](results/fern-generalized-20261217/metrics.json)：25 位 x 和 15 位 z 在印数半个末位内，另两轴分别偏高 7.472×10⁻⁷、6.697×10⁻⁷。15 位对角阈值低 0.065776。 限制：四个印数均与截断相容，作者取整方式不明。九位展开式对应反向复合。
- [Fern 七比特 CSS 映射的圆盘帽](results/fern-disk-20261217/metrics.json)：20 个有理区间箱和盘内反例把临界高度夹在 0.92733387157 到 0.92733387159，距原文至多 1.2843×10⁻⁷，达标。 限制：该结论针对二分量数学映射，未断言所有点对应物理信道，轴根等印数仍超差。
- [Fern 等第 IV.A 节的含噪门如何合成](results/fern-gates-20261217/metrics.json)：式 (8) 的 162 个输入与精确合成最大相差 2.22×10⁻¹⁶。式 (10) 按印数计算时，144 个非零门噪声输入均不保迹。 限制：限于保持最大混合态的中间通道及本地三位码网格。原文未列同一组数值。
- [Fern §IV.B 一般噪声：直接矩阵对照](results/fern-general-noise-20261217/metrics.json)：54 组一般噪声输入的一阶近似最大相差 0.001859，加回交叉项后最大差 2.22×10⁻¹⁶。 限制：论文给出一般公式，振幅阻尼和网格为本地选择。范围限于这些通道。
- [Fern 等距离 3 码自级联的重量 4 纠错结论](results/fern-distance-20261217/metrics.json)：逐层固定解码漏掉 81,000 个重量四错误。联合综合征在 1,089,526 个输入上没有逻辑冲突，符合原文定性结论。 限制：原文没有指定实例和计数。使用本地五位完美码，无测量错误。
- [七比特码的 X 行收敛后，信道输出什么？](results/fern-physical-row-20261217/metrics.json)：第 10 页 X 行目标 [1,0,0,0]。四个物理输入在第 54、28、24、21 级达到容差，120 级最大差 1.11×10⁻¹⁶，相对恒等的平均保真度均为 0.5。 限制：测量制备信道为本地构造。另两点初始 Choi 有负本征值，只保留代数结果。
- [Steane 码两级自级联的重量四错误](results/fern-steane-distance-20261217/metrics.json)：重量四共 17,161,956 串，逐层解码漏掉 287,091 串。联合码距算得 9，重量不超过四时无联合综合征逻辑冲突，与原文定性结论相符。 限制：原文没有报告个数。此处固定七位 CSS 码并独立恢复 X 和 Z，未引入测量噪声。
- [Fern §V.B 广义 Shor 码的完整 Pauli 信道](results/fern-css-channel-20261217/metrics.json)：15 位与 25 位码共四个轴阈值通过两个。固定两轴错误率后改变 Y 分量，15 位码的逻辑恒等概率从 0.60199 变为 0.59780。 限制：联合概率与保真度为本地补充，论文只列出临界轴值。
- [Fern 七位 CSS 码 VI.A.1 收敛区域的逐 b 对照](results/fern-css-region-20261218/metrics.json)：第 1 至 2 级相对第 120 级的最大宽度差由 3.72×10⁻⁴ 降到 1.47×10⁻¹¹。一级闭式与迭代最大差 2.07×10⁻¹⁴。 限制：数学圆盘内的有限网格不能证明全域连通性。轴临界值较原文高 5.21×10⁻⁷，略超半末位。
- [Fern 七比特 CSS 码的物理 X 旋转信道](results/fern-css-rotation-20261218/metrics.json)：原文临界角 0.383572 rad，完整矩阵递推为 0.383571771271 rad，差 −2.29×10⁻⁷ rad。八个角度三层展开最大差 3.33×10⁻¹⁶。 限制：限于 X 旋转及其级联信道，有限层检查未证明无限层极限。轴阈值仍超差。
- [Fern §VII 七位 CSS 码的综合征逻辑操作](results/fern-css-branches-20261218/metrics.json)：7 个角度共 448 个恢复项与测量分支一致，单项及总信道最大系数差均为 4.44×10⁻¹⁶，低于 2×10⁻¹²。 限制：只覆盖物理 X 旋转。印数上下各移 10⁻⁷ 弧度未跨临界点。
- [Fern 命题 6.3：非幺正仿射信道的规范形与 Steane 逐层检验](results/fern-canonical-20261218/metrics.json)：四个阻尼强度共 968 组双分量与原文递推差值在 10⁻¹² 内。γ=0.18 时 X、Z 轴为 0.905539，超过轴临界值 0.870807 约 0.034732，规范信道收敛到恒等。 限制：振幅阻尼和旋转是本地检验输入。原文未列这四个通道的数值，不能据此证明一般命题。
- [Fern、Kempe 等广义 Shor 码的完整 Pauli 信道递推](results/fern-shor-channel-20261218/metrics.json)：第五节 B 的四轴阈值仍有 2/4 在半个末位内。完整信道算得 15 位与 25 位临界总错误率为 0.112176 和 0.062844，符合原文优劣方向。 限制：25 位 z 和 15 位 x 超出 5×10⁻⁷。Y 系数及临界点两侧完整输出为补充计算。
- [七比特 CSS 码的四阶临界偏移如何随方向改变](results/fern-css-signs-20261218/metrics.json)：等幅四阶系数 6.14727575 比印值 6.14726 高 0.00001575。三个分量仅一个非零时系数为 2.04909192，四个方向的六阶残差均随幅度减半而减小。 限制：等幅印数超出半末位。数学行向量的局部边界不能外推到物理信道。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：按原文二分量映射迭代，比较对角输入与单位圆边界的临界值。 对照原文的四分量迭代，区分数学收敛与初始信道能否实现。 对九个扰动分别求四分量映射的临界初值，核对幂次、首项系数及边界两侧的收敛。

缺少的条件：轴上临界值、导数和一阶系数超差。原文中间精度未确认，V.B 广义 Shor 码四轴中两轴超差，截断解释未确认。 四分量同模例子已证明数学收敛，超过物理可实现范围的初态不能当作信道。 只计算三个小分量初值相等的方向。印数不能直接作为确保收敛的系数。

比较方式与限制：第 9–10 页，定理 5.12 附近的数值与第 VI.A.1 节。判据与预算见随运行保存的 protocol.md。 第 9–10 页 V.D.2 节四分量映射与式 (21)。 第 10 页左栏四阶偏移和系数近似。

来源与版本：

- [arXiv:quant-ph/0409084v2，2006-03-15](https://arxiv.org/pdf/quant-ph/0409084v2)：第 9–10 页，定理 5.12 附近的数值与第 VI.A.1 节、第 9–10 页 V.D.2 节四分量映射与式 (21)、第 10 页左栏四阶偏移和系数近似

## Degenerate Quantum Codes for Pauli Channels

[论文](https://doi.org/10.1103/PhysRevLett.98.030501) · `arxiv:quant-ph/0604107`

平台：退极化信道与两层重复码。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。图 2 两族重复码的 44 个折点、正文两个约数和三条基线中的两条达标。扫描范围内最高阈值分别位于外码长 19 和 16。 三位、五位内码的唯一最优外码长分别是 19、51。五位内码从 16 到 51 的阈值连续上升，超过正文推测的约 25。三条水平线按五位小数绘图可解释原图位置。 图 1 的散列线通过 766/766。最优速率按图注通过 348/766，按正文方向通过 766/766，后者阈值 0.29517072。 相位翻转率 0.001 时，条件熵最低的码长为 155，每位速率最高的码长为 25。最大速率 0.003009，原文渐近式在该点为 0.0071485。 总错误率 0.227091 时散列率为 3.3072×10⁻⁶，后续级联码可达 4.7210×10⁻⁶，提升 1.4138×10⁻⁶ 比特/物理位。 796 项中 784 项吻合。印刷降解矩阵两处符号与消元不同，Choi 矩阵相符。六点负子块及奇点核检验均支持不可降解。 总错误率 0.227091 时，5 in 14 首次超过散列率，5 in 27 最高，差 +2.01275×10⁻⁵ 比特/物理位。 两条基线的数值交点为 0.22708357027 和 0.22749510650。区间内 257 个样点均超过两条基线，散列零点处高 2.33654×10⁻⁵ 比特/物理位。 正文方向 32 次切换，从 1 依次升至 33，阈值 0.2951707204，比约 0.295 高 0.0001707204。按图注字面比值始终为 1。 正文方向的最优码长仍为 33，阈值 0.295170720410，较约 0.295 高 0.000170720410。次优 32 低 1.71×10⁻⁶。 正文方向 m=33 的阈值 0.295170720410，比图注约值高 0.00017072。四层下界排除了 m≥129 超过原有最优值的可能。 qz 为 0.01、0.005 时，原文近似尺度 1/qz 为 100、200，最高零速率根的码长为 107、217，分别多 7、17。对应 qx 为 0.3659485051、0.4045399139。 qz 为 0.01、0.005 时，原文近似尺度为 100、200，最佳码长为 107、217，差 +7、+17。已排除所有更长码，较小的尾段起点比为 1.058018。 图 1 正文方向 Z 码与交换物理轴后的 X 码各通过 766/766 点，阈值 0.29517072，比图注高 0.00017072。字面方向 Z 码仅 348/766。 图 1 正文方向阈值 0.29517072，比图注约 0.295 高 0.00017072。766 点中 510 点唯一确定码长，解释全线至少需 10 种。 第 2 页联合概率原式的 3838 个非零整数系数与逐串枚举完全一致。三信道 1524 项数值比较的最大差为 1.39×10⁻¹⁶。

运行记录：

- [Smith 与 Smolin 图 2 的零速率阈值](results/smith-smolin-20261217/metrics.json)：图 2 两族重复码的 44 个折点、正文两个约数和三条基线中的两条达标。扫描范围内最高阈值分别位于外码长 19 和 16。 限制：单层五比特码基线超差。该线与 5 in 1 的原图容差区间不相交。图 1 未复现。
- [Smith 与 Smolin，图 2 外码长与正文推测](results/smith-outer-20261217/metrics.json)：三位、五位内码的唯一最优外码长分别是 19、51。五位内码从 16 到 51 的阈值连续上升，超过正文推测的约 25。三条水平线按五位小数绘图可解释原图位置。 限制：只适用于固定的两层重复码族。图 2 单层五位码基线仍超差，作者作图精度未知。图 1 未计入。
- [Smith 与 Smolin 图 1：非对称独立错误率](results/smith-rates-20261217/metrics.json)：图 1 的散列线通过 766/766。最优速率按图注通过 348/766，按正文方向通过 766/766，后者阈值 0.29517072。 限制：图注和正文的错误率比值方向不同。未确定作者如何估算长度 36，图 2 的基线偏差另列。
- [Smith–Smolin 近纯翻转渐近速率](results/smith-asymptotic-20261217/metrics.json)：相位翻转率 0.001 时，条件熵最低的码长为 155，每位速率最高的码长为 25。最大速率 0.003009，原文渐近式在该点为 0.0071485。 限制：有限扫描无原文数值容差。渐近推导限于固定散列点，不判定沿其他路径的最优零率阈值。
- [Smith–Smolin 双 Pauli 容量猜测：5 in 74 码检验](results/smith-two-pauli-20261217/metrics.json)：总错误率 0.227091 时散列率为 3.3072×10⁻⁶，后续级联码可达 4.7210×10⁻⁶，提升 1.4138×10⁻⁶ 比特/物理位。 限制：用后续构造检验早期容量猜测。原文搜索的码长不详，未求精确容量。
- [Smith 与 Smolin 第 4 页双 Pauli 通道的可降解性](results/smith-choi-20261217/metrics.json)：796 项中 784 项吻合。印刷降解矩阵两处符号与消元不同，Choi 矩阵相符。六点负子块及奇点核检验均支持不可降解。 限制：七点数值核对和原式分析限于双 Pauli 通道，不判断容量。
- [Smith–Smolin 双 Pauli 信道：5 in m 最佳速率](results/smith-best-rate-20261217/metrics.json)：总错误率 0.227091 时，5 in 14 首次超过散列率，5 in 27 最高，差 +2.01275×10⁻⁵ 比特/物理位。 限制：后续码族的有限扫描，原文未列搜索范围，不能据此推断最优容量。
- [Smith–Smolin 双 Pauli 信道：5 in 27 优势区间](results/smith-window-20261217/metrics.json)：两条基线的数值交点为 0.22708357027 和 0.22749510650。区间内 257 个样点均超过两条基线，散列零点处高 2.33654×10⁻⁵ 比特/物理位。 限制：原文无该码长的区间。结果只限固定构造和数值搜索，无法排除比网格更窄的分支。
- [Smith 与 Smolin 图 1 的最优长度切换](results/smith-transitions-20261217/metrics.json)：正文方向 32 次切换，从 1 依次升至 33，阈值 0.2951707204，比约 0.295 高 0.0001707204。按图注字面比值始终为 1。 限制：图注未给切换坐标，只有趋势可比。扫描限于 m≤33 和总错率不超过 0.30。
- [Smith 与 Smolin 图 1：m≤128 的有限长度最优性](results/smith-lengths-20261218/metrics.json)：正文方向的最优码长仍为 33，阈值 0.295170720410，较约 0.295 高 0.000170720410。次优 32 低 1.71×10⁻⁶。 限制：按图注字面方向最优长度为 1，阈值 0.273589529372。结论仅限 m≤128、p≤0.3。
- [Smith 与 Smolin 图 1 的四层长度界](results/smith-length-bound-20261218/metrics.json)：正文方向 m=33 的阈值 0.295170720410，比图注约值高 0.00017072。四层下界排除了 m≥129 超过原有最优值的可能。 限制：限于 p≤0.3 的重复码模型。图注字面方向最优仍为 m=1，m=33 只得 0.24602324。
- [Smith–Smolin 固定 qz 路径的零速率最佳码长](results/smith-biased-zero-20261218/metrics.json)：qz 为 0.01、0.005 时，原文近似尺度 1/qz 为 100、200，最高零速率根的码长为 107、217，分别多 7、17。对应 qx 为 0.3659485051、0.4045399139。 限制：具体路径和码长范围是本地选择。未证明全局最优或渐近规律，图 1 轴向差异不变。
- [Smith 与 Smolin 在两条固定相位噪声路径上的最佳码长](results/smith-biased-tail-20261218/metrics.json)：qz 为 0.01、0.005 时，原文近似尺度为 100、200，最佳码长为 107、217，差 +7、+17。已排除所有更长码，较小的尾段起点比为 1.058018。 限制：两条固定 qz 路径是本地选择，不能确定渐近规律或解释图 1 的轴向差异。
- [Smith 与 Smolin 图 1：X/Z 重复码基与物理噪声轴](results/smith-dual-axes-20261218/metrics.json)：图 1 正文方向 Z 码与交换物理轴后的 X 码各通过 766/766 点，阈值 0.29517072，比图注高 0.00017072。字面方向 Z 码仅 348/766。 限制：交换物理噪声与码基才能保留联合分布，不能以改名消除正文和图注的冲突。
- [Smith 与 Smolin 图 1 的原始 best 曲线的码长可辨性](results/smith-plot-lengths-20261218/metrics.json)：图 1 正文方向阈值 0.29517072，比图注约 0.295 高 0.00017072。766 点中 510 点唯一确定码长，解释全线至少需 10 种。 限制：图注字面方向有 418 个无解点。线宽无法唯一识别最优阈值处的码长，最少覆盖数仅作诊断。
- [Smith–Smolin `CatCodeProbs` 任意 Pauli 联合分布](results/smith-joint-law-20261218/metrics.json)：第 2 页联合概率原式的 3838 个非零整数系数与逐串枚举完全一致。三信道 1524 项数值比较的最大差为 1.39×10⁻¹⁶。 限制：图 2 的基线和拼接搜索仍按原判定。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：在相同物理信道下比较两组级联重复码与散列、单层和双层三条基线。 以独立退极化噪声计算图 2 两类重复码的最优外码长，对有限段逐项定界，再排除更长码。

缺少的条件：图 1 图注写 qz/qx=9。保持 Z 重复码并将比值反转后才符合图示最优速率曲线。图 2 的单层五比特码基线超差，作者作图精度未知。

比较方式与限制：第 2 页式 (5)–(6)、第 3 页图 2 及相邻正文。判据与预算见随运行保存的 protocol.md。 第 3 页图 2、正文的 5 in 25 推测与源图三条基线。

来源与版本：

- [arXiv:quant-ph/0604107v2，2006-12-23](https://arxiv.org/pdf/quant-ph/0604107v2)：第 2 页式 (5)–(6)、第 3 页图 2 及相邻正文、第 3 页图 2、正文的 5 in 25 推测与源图三条基线

## Exact Performance of Concatenated Quantum Codes

[论文](https://doi.org/10.1103/PhysRevA.66.032304) · `arxiv:quant-ph/0206061`

平台：对称退极化信道与四种级联码。材料：正文摘录。收录：参考库。角色：method。

当前状态：**论文复现已核对**。四种级联码的存储时间和阈值通过表 I 全部 10 项，正文的最低阶估计和低估比例通过 8 项。 图 3 至 6 的 14 条曲线共 16,414 点全部通过，最大绝对差为 0.00024845。独立枚举得到四个二阶系数，与原文完全相同。

运行记录：

- [Rahn 等，级联码的存储阈值](results/rahn-20261217/metrics.json)：四种级联码的存储时间和阈值通过表 I 全部 10 项，正文的最低阶估计和低估比例通过 8 项。 限制：未核对全部有限层曲线。二阶系数来自原文。
- [Rahn 等，有限层级联码与不动点](results/rahn-curves-20261217/metrics.json)：图 3 至 6 的 14 条曲线共 16,414 点全部通过，最大绝对差为 0.00024845。独立枚举得到四个二阶系数，与原文完全相同。 限制：整篇判断另计 qec-rahn 的表 I 和正文低阶估计。曲线的原值来自原图整数坐标。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：解码映射的不动点给出四种码的存储时间和总错误概率阈值，再比较最低阶估计。 对照三位位翻转码、Shor 码和未编码信道，检查四层级联与单层映射的交点。

缺少的条件：未找到作者计算脚本。复算直接采用论文映射，原图折点有整数取整误差。

比较方式与限制：式 (38)–(46) 给出有限层信道和临界点。分别比较未编码基线、四种级联码和二阶近似。判据见两份运行协议。

来源与版本：

- [arXiv:quant-ph/0206061v1，2002-06-11](https://arxiv.org/pdf/quant-ph/0206061v1)：第 7–11 页，式 (38)–(46)、图 3 至 6、表 I 和最低阶估计
- [arXiv v1 源包](https://arxiv.org/src/quant-ph/0206061v1)：图 3 至 6 的四份 MATLAB EPS

## Quantum Error-Correcting Codes Need Not Completely Reveal the Error Syndrome

[论文](https://doi.org/10.48550/arXiv.quant-ph/9604006) · `arxiv:quant-ph/9604006`

平台：独立 Werner 态与双边异或。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。表 II 通过 9/14 项。块长 5 的阈值最低，为 0.809643912。图 3 的七条曲线共通过 609/832 点。表 II 表注成立。所有 k≥15 的阈值均高于直接散列的 0.810710375085。k=15 为 0.810918641421，高出 0.000208266336。 表 I 的 16 种双边异或均吻合。四对分块的临界保真度为 0.810104953684，原文 0.8101。 普通样条精确命中 320 点，限幅并在半整数向下取整时命中 380 点。原图产率仍为 609/832。 从正产率开始时覆盖 305/409 个虚线中点，借用实线图外起点后覆盖 409/409，最大最近距离 1.58114 个坐标单位。 以 Φ⁺ 为参照时，第二侧取复共轭或转到单态再转回，四个输入的保真度与 g 最大相差 1.34×10⁻¹⁵ 以内。两侧直接同向旋转使理想输入的保真度降至 1/3。 图注右端自上而下 k=1…7。在原图共用位置 x=2031 和解析右端均吻合。两处最高产率切换的横坐标差约 +1.05×10⁻⁶、−1.76×10⁻⁶。 连续根与表 II 相符 9/14。三组区间中固定轮数最多相符 12/14，按熵或产率残差首次停机均最多 11/14。 图 3 扩展到 40 后仍由 5、3、1 依次最高，两处交点与原图相差约 +1.05×10⁻⁶、−1.76×10⁻⁶。块长至少 41 时产率严格低于图框。 零产率阈值命中 9/14 行。每对或每块共用一个正下限时各最多解释 11/14 行，均缺 k=6、9、14。 14 行中 9 行夹住连续根，k=6、8、9、11、13 排除四位小数舍入解释。k=6 的印数 0.8100，计算 0.809912830608，差 −0.000087169。 表 II 连续根 9/14 达标。五种固定步长的共同相位最多解释 12/14 行，仍差 2 行。EPS 一步最多解释 9 行。 表 II 连续根仍为 9/14。统一等距网格最多解释 13/14，取步长 0.0000496 时一组最优解在第 5 行得 0.8096587，比原文 0.8096 高 0.0000587。

运行记录：

- [Shor 与 Smolin，分块纯化的保真度阈值](results/shor-smolin-20261217/metrics.json)：表 II 通过 9/14 项。块长 5 的阈值最低，为 0.809643912。图 3 的七条曲线共通过 609/832 点。 限制：5 个阈值超差，统一向上取整也不能还原全表。原始工作簿未确认，图 3 仍有 223 点超差。
- [Shor 与 Smolin 表 II 未列块长的零产率阈值](results/shor-tail-20261217/metrics.json)：表 II 表注成立。所有 k≥15 的阈值均高于直接散列的 0.810710375085。k=15 为 0.810918641421，高出 0.000208266336。 限制：只判断零产率阈值的顺序。未列块长没有原文逐项数值，原表五行和图 3 的超差仍保留。
- [Shor 与 Smolin 的双边异或和条件态](results/shor-branches-20261217/metrics.json)：表 I 的 16 种双边异或均吻合。四对分块的临界保真度为 0.810104953684，原文 0.8101。 限制：式 (6) 两个分子和式 (7) 三个右矢与振幅结果不符。图 3 仍有 223 点超差。
- [Shor–Smolin 图 3 后续实线折点诊断](results/shor-spline-20261217/metrics.json)：普通样条精确命中 320 点，限幅并在半整数向下取整时命中 380 点。原图产率仍为 609/832。 限制：额外量化到 1/32 后命中 381 点，但属事后假设。未取得原作图程序，虚线未纳入本次诊断。
- [Shor 与 Smolin 图 3 的 409 个虚线中点](results/shor-dashes-20261217/metrics.json)：从正产率开始时覆盖 305/409 个虚线中点，借用实线图外起点后覆盖 409/409，最大最近距离 1.58114 个坐标单位。 限制：图外起点属于几何假设，作者工作簿未取得。按同横坐标的产率比较仍为 609/832。
- [Shor–Smolin 式 (9)：Φ⁺ 基底下的随机双边旋转](results/shor-twirl-20261217/metrics.json)：以 Φ⁺ 为参照时，第二侧取复共轭或转到单态再转回，四个输入的保真度与 g 最大相差 1.34×10⁻¹⁵ 以内。两侧直接同向旋转使理想输入的保真度降至 1/3。 限制：原文未说明第二侧表示。构造态只检验转换约定，表 II 和图 3 的差异保留。
- [Shor 与 Smolin：第 13 页图 3 曲线次序与交叉](results/shor-order-20261217/metrics.json)：图注右端自上而下 k=1…7。在原图共用位置 x=2031 和解析右端均吻合。两处最高产率切换的横坐标差约 +1.05×10⁻⁶、−1.76×10⁻⁶。 限制：七条曲线共找到 16 个可见变号交点，未排除相切。虚线在右边框没有采样，逐点通过数仍为 609/832。
- [Shor–Smolin 表 II：共同二分停机诊断](results/shor-bisection-20261217/metrics.json)：连续根与表 II 相符 9/14。三组区间中固定轮数最多相符 12/14，按熵或产率残差首次停机均最多 11/14。 限制：数值规则仅用于排查，未确认作者采用的算法。
- [Shor 与 Smolin 图 3：扩展块长的最优产率](results/shor-envelope-20261218/metrics.json)：图 3 扩展到 40 后仍由 5、3、1 依次最高，两处交点与原图相差约 +1.05×10⁻⁶、−1.76×10⁻⁶。块长至少 41 时产率严格低于图框。 限制：前 40 个块长的端点比较是双精度数值结果。图 3 原有逐点比较仍为 609/832。
- [Shor–Smolin 表 II：共同最小可辨产率](results/shor-yield-floor-20261218/metrics.json)：零产率阈值命中 9/14 行。每对或每块共用一个正下限时各最多解释 11/14 行，均缺 k=6、9、14。 限制：原文没有说明是否设过正下限，保留零产率判定。
- [Shor–Smolin 表 II 舍入窗与图 3 零点对照](results/shor-rate-brackets-20261218/metrics.json)：14 行中 9 行夹住连续根，k=6、8、9、11、13 排除四位小数舍入解释。k=6 的印数 0.8100，计算 0.809912830608，差 −0.000087169。 限制：图 3 的零点顺序吻合。图框内首点有纵向差异，缺少作者采样和作图规则。
- [Shor–Smolin 表 II 共同格点相位](results/shor-grid-phase-20261218/metrics.json)：表 II 连续根 9/14 达标。五种固定步长的共同相位最多解释 12/14 行，仍差 2 行。EPS 一步最多解释 9 行。 限制：只按存档根和五种步长判断，未确认作者网格。图 3 仍为 609/832。
- [Shor 与 Smolin 表 II 最多有 13 行能共用同一等距网格](results/shor-grid-conflict-20261218/metrics.json)：表 II 连续根仍为 9/14。统一等距网格最多解释 13/14，取步长 0.0000496 时一组最优解在第 5 行得 0.8096587，比原文 0.8096 高 0.0000587。 限制：七行即可排除全表，任意六行均存在可行网格。只排除一种取点解释，作者算法仍未知，图 3 仍为 609/832。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：按双边异或的完整读数求条件熵，比较各块长与直接散列。对长块分别估计振幅不确定性与相位信息，按奇偶递推。

缺少的条件：表 II 有 5 个阈值超差，统一向上取整也不能还原全表。原始工作簿未确认，图 3 仍有 223 点超差。表注只比较阈值，未列块长没有原文逐项数值。

比较方式与限制：第 4–5、7、11 和 13 页，表 I、表 II 及其表注和图 3。判据与预算见随运行保存的 protocol.md。

来源与版本：

- [arXiv:quant-ph/9604006v2，1996-04-12](https://arxiv.org/pdf/quant-ph/9604006v2)：第 4–5、7、11 和 13 页，表 I、表 II 及其表注和图 3

## Correctable noise of quantum error correcting codes under adaptive concatenation

[论文](https://doi.org/10.1103/PhysRevA.77.010301) · `arxiv:quant-ph/0703258`

平台：五比特完美码与七比特 Steane 码。材料：正文摘录。收录：参考库。角色：method。

当前状态：**参考实现已运行**。表 III、IV 的前三级通过 10/12 格，第一和第二层全部 8 格通过。表 III 第 0 层两码共享的物理熵阈值为 6.309654164%，低于原文 6.30965616%。 表 III、IV 的四个未优化基线中三个达标。表 IV 五比特码算得 7.14780026554%，比原表高约 1.55439×10⁻⁸ 个百分点。 第 VIII 节正文 40 项对照的差值均为零。两层优化将后两个分量从 x 提高到 (3x−x³)/2。 表 III 五比特码第三级为 6.298509244812%，原表 6.29850925%，低 5.1878164×10⁻⁹ 个百分点，略超差。 首轮五比特码九个高层阈值中，四个点估计与印数相差不超过 0.0005 个百分点。九个阈值的三倍标准误均超过该限值。 四级全部达标。第三级 10.9599601207%，原文 10.960(0)%，差 −0.0000398793 个百分点。 第 4、5 级达标。第 6、7 级分别比原文括号前的数高 0.000698 和 0.000983 个百分点。 表 IV 两级独立重算与原文相差 +4.45×10⁻⁹ 和 −1.10×10⁻⁹ 个百分点。10.963% 与两个物理熵印数相容。 第 0、1、2 级的临界物理熵为 1、0.993617898、0.993114689 比特。二级距原文 0.993 高 0.000114689 比特。 五比特码表 III、IV 的九格独立复算已完成 9 格，5 格同时满足差值和精度要求。表 IV 第 7 级算得 10.95074790%，差 +0.00074790 个百分点。 第一版特殊码 6/8 格达标。表 IV 第三级为 11.25155076919%，原文 11.25155077%，差 −8.09×10⁻¹⁰ 个百分点。 按原判据五比特码通过 5/9 格，Steane 码通过 2/4 格。若把括号解释成下一位，13 格的三倍标准误区间都与舍入区间相交，但只有 5 个点估计落在其中。 74,448,896 棵树，5 格抽样精度均达标。第 5、6、7 级原文均取 6.270%，实算 6.27002038%、6.27042163%、6.27026970%，均通过。第 3、4 级高出 0.00091948、0.00065960 个百分点。 4,063,232 棵树得到 0.99319848 至 0.99335431 比特，比原文约 0.993 高 0.00019848 至 0.00035431。五级的差值及三倍标准误均小于 0.0005 比特。 表 III、IV 的 32 个有限级单元按原容差通过 21 格，分别为 10/16、11/16。18 个括号格按原判据为 10/18。 表 III、IV 的 40 格中 36 格有可比值，24 格符合原判据。其中有限级 21/32，非自适应 3/4。补录 Steane 第三级的 10.960(0)% 后，有限级括号格为 11/19。 表 III、IV 两码优劣方向符合 14/14，有限级减非自适应阈值方向符合 28/28。表 IV 第 2 级五比特减 Steane 原差 −0.00955199，本地 −0.0095519933，偏差 −3.31×10⁻⁹ 个百分点。

运行记录：

- [Fern，自适应级联的临界噪声](results/fern-adaptive-20261217/metrics.json)：表 III、IV 的前三级通过 10/12 格，第一和第二层全部 8 格通过。表 III 第 0 层两码共享的物理熵阈值为 6.309654164%，低于原文 6.30965616%。 限制：未复算高层蒙特卡洛、无穷级联和未优化基线。表 III 物理熵基线超差。
- [Fern，非自适应级联的四项基线](results/fern-unoptimized-20261217/metrics.json)：表 III、IV 的四个未优化基线中三个达标。表 IV 五比特码算得 7.14780026554%，比原表高约 1.55439×10⁻⁸ 个百分点。 限制：表 IV 五比特码的原文取整区间整体仍收敛到恒等信道，差异原因未确认。
- [Jesse Fern 的双比特码与两层恢复](results/fern-recovery-20261217/metrics.json)：第 VIII 节正文 40 项对照的差值均为零。两层优化将后两个分量从 x 提高到 (3x−x³)/2。 限制：第 4 页 Δ 左式中的恢复标签与指定综合征不符，在所用特例下数值相同。
- [Fern 表 III 五比特码第三级的临界噪声](results/fern-third-20261217/metrics.json)：表 III 五比特码第三级为 6.298509244812%，原表 6.29850925%，低 5.1878164×10⁻⁹ 个百分点，略超差。 限制：第三级印数的舍入区间可排除。双重舍入和有限精度二分均可解释末位，作者实际算法未确认。
- [Jesse Fern 表 III、IV 的五比特码高层阈值](results/fern-five-mc-20261217/metrics.json)：五比特码九个高层阈值中，四个点估计与印数相差不超过 0.0005 个百分点。九个阈值的三倍标准误均超过该限值。 限制：单著未明确括号含义。删组采用插值根。仅限五比特码的有限层，不含无穷层外推。
- [Fern 表 IV 的 [[7,1,3]] 单轴阈值](results/fern-steane-bits-20261217/metrics.json)：四级全部达标。第三级 10.9599601207%，原文 10.960(0)%，差 −0.0000398793 个百分点。 限制：每点枚举 82479160 个代表。夹根半宽约 0.000001 个百分点，双精度求熵，未作区间算术证明。
- [Fern 表 IV 的 Steane 码第 4 至 7 级](results/fern-steane-high-20261217/metrics.json)：第 4、5 级达标。第 6、7 级分别比原文括号前的数高 0.000698 和 0.000983 个百分点。 限制：共 12 个独立批次，批内三点共享随机数。三倍标准误单独判断，不保证整个区间在容差内。
- [Fern 的 Steane 码，纯相位噪声与独立翻转的熵](results/fern-phase-20261217/metrics.json)：表 IV 两级独立重算与原文相差 +4.45×10⁻⁹ 和 −1.10×10⁻⁹ 个百分点。10.963% 与两个物理熵印数相容。 限制：仅检验印数相容和两级条件熵。无穷级联阈值未独立求出。
- [Fern 五比特码的双 Pauli 阈值](results/fern-five-two-20261217/metrics.json)：第 0、1、2 级的临界物理熵为 1、0.993617898、0.993114689 比特。二级距原文 0.993 高 0.000114689 比特。 限制：原文未列该噪声的逐级阈值。半个末位只作参照，二级结果不能确定极限。
- [Fern 五比特码的高层阈值精度复算](results/fern-five-cells-20261217/metrics.json)：五比特码表 III、IV 的九格独立复算已完成 9 格，5 格同时满足差值和精度要求。表 IV 第 7 级算得 10.95074790%，差 +0.00074790 个百分点。 限制：使用本地预设预算，括号含义未确认。只判断完成抽样的有限层，不外推极限。
- [Fern 第一版的特殊码与表 III 的括号](results/fern-special-v1-20261217/metrics.json)：第一版特殊码 6/8 格达标。表 IV 第三级为 11.25155076919%，原文 11.25155077%，差 −8.09×10⁻¹⁰ 个百分点。 限制：限第一版特殊码。后两版没有该列，第四级起码序改变。
- [Jesse Fern 表 III、IV 括号印数：共同读法对照](results/fern-bracket-digits-20261218/metrics.json)：按原判据五比特码通过 5/9 格，Steane 码通过 2/4 格。若把括号解释成下一位，13 格的三倍标准误区间都与舍入区间相交，但只有 5 个点估计落在其中。 限制：括号含义未获作者确认，原判据合计仍为 7/13。
- [Jesse Fern 表 III 七位 Steane 码第 3 至 7 级](results/fern-steane-joint-20261218/metrics.json)：74,448,896 棵树，5 格抽样精度均达标。第 5、6、7 级原文均取 6.270%，实算 6.27002038%、6.27042163%、6.27026970%，均通过。第 3、4 级高出 0.00091948、0.00065960 个百分点。 限制：第 3、4 级点值超差。括号含义未确认，未推断无穷级，未重判表 IV。
- [Jesse Fern 第 IX 节五位码双 Pauli 高层阈值](results/fern-two-depths-20261218/metrics.json)：4,063,232 棵树得到 0.99319848 至 0.99335431 比特，比原文约 0.993 高 0.00019848 至 0.00035431。五级的差值及三倍标准误均小于 0.0005 比特。 限制：原文给的是极限近似值。第 3 至 7 级只判断有限深度，未推断无穷级。
- [Jesse Fern 表 III、IV 两码第 0 至 7 级共同印数对照](results/fern-table-joint-20261218/metrics.json)：表 III、IV 的 32 个有限级单元按原容差通过 21 格，分别为 10/16、11/16。18 个括号格按原判据为 10/18。 限制：两种拼接括号的读法均与近似同时区间相交，无法确认作者规则。保留原印数判据，不外推极限。
- [Jesse Fern 表 III、IV 的括号和非自适应行](results/fern-table-print-20261218/metrics.json)：表 III、IV 的 40 格中 36 格有可比值，24 格符合原判据。其中有限级 21/32，非自适应 3/4。补录 Steane 第三级的 10.960(0)% 后，有限级括号格为 11/19。 限制：四个无穷级未复现。无法从本地真根反推作者怎样处理抽样值。
- [Jesse Fern 表 III、IV：两码阈值差与有限级增益](results/fern-code-gap-20261218/metrics.json)：表 III、IV 两码优劣方向符合 14/14，有限级减非自适应阈值方向符合 28/28。表 IV 第 2 级五比特减 Steane 原差 −0.00955199，本地 −0.0095519933，偏差 −3.31×10⁻⁹ 个百分点。 限制：同向不改变原表 36 个可比较值中 24 个达标的结论。四个无穷级缺收敛误差界。

可复用源码：

- 现有材料中尚未确认对应源码；下列工具建议仍需选定版本和验证，不表示作者提供了实现。

可实现部分：比较两种 Pauli 信道下物理熵和按综合征加权的逻辑熵达到一比特的临界噪声。 按完整三轴映射复算五比特码与七比特码的非自适应级联边界。 枚举有序 Pauli 错误和综合征，核对表 I、II 及两层恢复的各分支与总映射。 按退极化噪声完成三级五比特码的全部综合征求和，另用整数下界判断末位偏差。

缺少的条件：独立复算后，五比特码高层九格均满足抽样精度要求。表 III 第 7 级与表 IV 第 4、6、7 级的点估计超差。表 IV 七比特码已算至第七级。第六、七级超差，括号含义未确认。表 III 七比特码高层和无穷级联仍缺。表 III 物理熵基线超差。 表 IV 五比特码的原文取整区间整体仍收敛到恒等信道，差异原因未确认。 第 4 页 Δ 左式中的恢复标签与指定综合征不符，在所用特例下数值相同。 第三级印数的舍入区间可排除。双重舍入和有限精度二分均可解释末位，作者实际算法未确认。

比较方式与限制：第 3–5 页，表 III、IV 与第 IX 节。判据与预算见随运行保存的 protocol.md。 第 4 页表 III、IV 的 Unoptimized 行及第 5 页说明。 第 3–4 页第 VIII 节表 I、II 与恢复优化例子。 第 4 页表 III 五比特码第三级及第 IX 节。

来源与版本：

- [arXiv:quant-ph/0703258v3，2008-02-27](https://arxiv.org/pdf/quant-ph/0703258v3)：第 3–5 页，表 III、IV 与第 IX 节、第 4 页表 III、IV 的 Unoptimized 行及第 5 页说明、第 3–4 页第 VIII 节表 I、II 与恢复优化例子、第 4 页表 III 五比特码第三级及第 IX 节
