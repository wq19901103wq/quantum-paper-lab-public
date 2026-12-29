# AI × 量子计算逐篇书目

本专题共 140 篇。其中 109 篇直接研究 AI 与量子计算的交叉问题，包括 97 篇用 AI 研究量子问题、12 篇研究量子机器学习。其余 31 篇提供传统算法、实验平台或相邻研究的参照。本专题中有 45 篇进入[实现登记表](../PAPERS.md)，可查代码和运行进展。

按研究任务浏览，每篇列出方法、原文和阅读范围。有本地解读或实现对照时，可从条目直接打开。

## 按问题找材料

用自己的问法查整份书目。从研究目录运行下面的命令，会返回包含出处和阅读范围的 JSON。

```sh
python3 scripts/find_papers.py '中性原子图 2d 的错误率用哪个脚本重算？'
```

![从中文问题定位论文，再沿图表、实现或运行记录查找回答材料。](assets/knowledge-retrieval-path.svg)

### 一次提问读多篇论文

同一个问题可能需要几种实验来回答。每组按阅读顺序列出论文，末栏链接到原图表及解释结果所需的方法段。AI 作答时可用 [`--for-answer` 合并原问与补查材料](AGENT_GUIDE.md#从检索到作答)。

#### 解码能否在下一次纠错反馈前完成？

![连续纠错轮是否积压，和单次解码能否赶上反馈，各自怎样计时？](assets/guide-neutral-atom-realtime-decoding.svg)

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Caune 等 · 条件门](https://www.nature.com/articles/s41467-026-73331-6) | 九轮测量结束后，从最后一次读出到执行条件物理 X 门用时 9.6 μs，其中解码用时 6.5 μs。 | [图 4](https://www.nature.com/articles/s41467-026-73331-6#Fig4) |
| [Google Quantum AI · 连续纠错轮](https://pmc.ncbi.nlm.nih.gov/articles/PMC11864966/) | Willow 在码距 5、每轮 1.1 μs 下持续解码至一百万轮。软件收到末轮数据后，平均 63 ± 17 μs 返回结果。实验未执行条件门。 | [图 4 与 Real-time decoding](https://www.nature.com/articles/s41586-024-08449-y#Fig4) |
| [Wang 等 · GPU 推理](https://arxiv.org/abs/2611.15104) | 将模拟综合征注入中性原子控制系统，一次 GPU 前向处理完整的多轮记录。图中计时只覆盖解码计算，实际读出到条件门的总耗时仍待测量。 | [预印本图 4b，第 5 页](https://arxiv.org/pdf/2611.15104v1#page=5) |

#### 强化学习怎样用测量反馈控制量子振子？

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Sivak 等 · 态制备仿真](https://doi.org/10.1103/physrevx.12.011059) | 在有时长和误差的 SNAP 门模型中制备三光子福克态，比较开环策略与根据测量结果选择动作的反馈策略。 | [预印本图 5，第 9 页](https://arxiv.org/pdf/2104.14539v1#page=9) |
| [Sivak 等 · 超导腔纠错实验](https://doi.org/10.1038/s41586-023-05782-6) | 用实验测得的奖励调节 45 个纠错参数，再比较 GKP 逻辑比特与同腔物理比特的寿命。这里的任务是保护量子信息。 | [预印本图 3d，第 4 页](https://arxiv.org/pdf/2211.09116v1#page=4) |

#### 换一台量子点器件，自动调参能做到哪一步？

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Moon 等 · 两台器件的粗调](https://www.nature.com/articles/s41467-020-17835-9) | 在两台同栅极设计的器件上分别读取电流并重新搜索，两台都找到了双量子点工作区。 | [图 5 与 Device tuning](https://www.nature.com/articles/s41467-020-17835-9#Fig5) |
| [Schuff 等 · 单台器件的全流程](https://www.nature.com/articles/s41928-025-01562-4) | 在同一器件上重复运行 13 次，10 次获得 Rabi 振荡。粗调之后能否在另一台器件上自动走完全程，仍缺跨器件实验。 | [Performance 与表 1](https://www.nature.com/articles/s41928-025-01562-4#Tab1) |

#### 解码器换一颗芯片还能用吗？

[阅读完整对照](../docs/QEC_CHIP_TRANSFER.md)

![四篇论文怎样从训练走到测试：Kingston 换链，QAdapt 从仿真到 Willow，两颗 Willow 各自微调，以及 Fez 和 Phoenix 的预测 AUC。](assets/qec-chip-transfer.svg)

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Stein 等 · 同芯片换链](https://doi.org/10.1103/ftdh-t3yg) | Kingston 参与训练。一周后在新比特链上，码距和轮数均为 11，Z 基 FiLM 每次实验失败率为 0.879%，改进匹配为 6.52%。固定记录另换校准图可分离输入校准的影响。 | [正式版表 V、VI](https://harvest.aps.org/v2/journals/articles/10.1103/ftdh-t3yg/fulltext#page=15) |
| [Miao 等 · 仿真直接迁到实机](https://arxiv.org/abs/2607.28422v3) | 纯仿真训练后冻结，直接解 Willow。10 轮时多噪声续训相对基础模型的等效每轮率下降 19.44%（三个码距等权），其中码距 5 的改善区间跨零。 | [预印本 v3 补表 S3](https://arxiv.org/html/2607.28422v3#A5.T3) |
| [Google Quantum AI · 两颗芯片各自微调](https://pmc.ncbi.nlm.nih.gov/articles/PMC11864966/) | 在目标实验各自微调后，72 比特码距 5 离线神经解码为 (0.269 ± 0.008)%/轮，105 比特码距 7 为 (0.143 ± 0.003)%/轮。两数相减混入了码距与适配条件。 | [正式版图 4d（72 比特）](https://www.nature.com/articles/s41586-024-08449-y#Fig4) |
| [Spain · 跨芯片预测](https://doi.org/10.5281/zenodo.22673884) | 作者摘要报告零样本测试的预测 AUC，Fez 为 0.700，Phoenix 为 0.587。这能比较区分能力，纠错后的逻辑失败率仍待测。 | [固定版本作者摘要](https://zenodo.org/records/22673884#:~:text=IBM%20Fez) |

#### 纠错模型在新数据上的表现怎样？

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Schwartzman-Nowik 等 · 模拟与芯片的两种划分](https://arxiv.org/abs/2611.06605) | 图 5 用 100 万次模拟记录建模，另用 400 万次解码。图 6 在 Willow 上报告码距 7 的每轮错误率从 0.209% 降到 0.180%，没有说明芯片记录的独立测试划分。 | [图 5、6 与第 IV 节](https://arxiv.org/html/2611.06605v1#S4.F5) |
| [Bausch 等 · 同一芯片上没参与训练的测量](https://www.nature.com/articles/s41586-024-08148-8) | Sycamore 每个设置按奇偶测量分两折。在码距 5 上，AlphaQubit 的每轮逻辑错误率为 2.748%，张量网络为 2.915%。 | [图 3b–c 与 Methods](https://www.nature.com/articles/s41586-024-08148-8#Fig3) |
| [Yan 等 · 测试时降低物理噪声率](https://arxiv.org/abs/2605.12046) | 码距 5 的 SI1000 仿真，基础率从训练的 0.004 降到 0.002，TCN 固定权重的每次失败率为 0.28%，微调为 0.27%，MWPM 为 0.39%。 | [附录 E.4 表 20](https://arxiv.org/html/2605.12046v1#A5.T20) |

#### 不同纠错论文的逻辑错误率可以直接比吗？

[阅读完整对照](../docs/QEC_ERROR_RATE_COMPARISON.md)

![同一批 Sycamore 测量能对照码距或解码器；中性原子四轮换算和颜色码每次解码失败分别在本实验内比较。](assets/qec-error-rate-comparison.svg)

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Google Quantum AI · 扩大码距](https://arxiv.org/html/2207.06431v1) | 固定张量网络解码器，Sycamore 码距 3 四区平均 3.028%/轮，码距 5 为 2.914%/轮，相对低约 3.77%。这是 AlphaQubit 后来使用的同一批公开测量。 | [正式版图 3a–b](https://www.nature.com/articles/s41586-022-05434-1#Fig3) |
| [Bausch 等 · 固定码距更换解码器](https://www.nature.com/articles/s41586-024-08148-8) | 同一批 Sycamore 码距 5 测量，在论文自己的评估中，张量网络 2.915%/轮，AlphaQubit 2.748%/轮。差 0.167 个百分点，相对低约 5.73%。 | [正式版图 3b–c 与 Methods](https://www.nature.com/articles/s41586-024-08148-8#Fig3) |
| [Bluvstein 等 · 四轮中性原子存储](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) | 码距 5 混合解码器的 (0.62 ± 0.03)%/轮来自含丢失标记的四轮末读出换算。与 Sycamore 的 2.748%/轮在平台、输入和估计方法上均有差异，无法从两数判定解码器优劣。 | [正式版图 2d 与 Methods](https://www.nature.com/articles/s41586-025-09848-5#Fig2) |
| [Zenati 与 Nachmani · 每次解码的失败率](https://arxiv.org/html/2512.08914v2) | 码距 5 颜色码仿真中物理错误率为 2% 时，每次解码的失败率约为 SAQ 17.6%、QECCT 20.6%、MWPM 28.9%。三者可在图内比较，无法据此换算成实测每轮率。 | [预印本 v2 图 6b](https://arxiv.org/html/2512.08914v2#S5.F6.sf2) |

#### 神经解码在什么条件下能降低错误率？

![从要比较的条件选原图。训练数据是否来自目标芯片看 AlphaQubit 图 3，训练前后哪类失败改变看 Liu 与 Poulin 图 2，同一噪声下换比较对象看 SAQ 图 6b。](assets/neural-decoding-error-conditions.svg)

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [AlphaQubit · 目标芯片上的微调](https://www.nature.com/articles/s41586-024-08148-8) | Sycamore 码距 5 的表面码存储实验中，只用相同噪声先验预训练，AlphaQubit 与张量网络在误差范围内相当。用芯片数据微调后，20 个模型集成的每轮逻辑错误率为 2.748%，张量网络为 2.915%，相对低约 5.7%。 | [图 3b–c](https://www.nature.com/articles/s41586-024-08148-8#Fig3) |
| [Liu 与 Poulin · 训练置信传播权重](https://doi.org/10.1103/PhysRevLett.122.200501) | 边长 8 的环面码仿真中，综合征测量无误，每个比特独立发生 X、Z 错误的概率各为 1%。训练同一张图上的置信传播权重后，总失败率从约 7% 降到 0.008%，但校验全过仍留下逻辑错误的样本占比从约 0.00013% 升到 0.0024%。 | [预印本图 2a、b、d，第 3 页](https://arxiv.org/pdf/1811.07835v2#page=3) |
| [SAQ · 同一电路噪声下更换基线](https://arxiv.org/html/2512.08914v2) | 码距 5 的颜色码仿真中，电路物理错误率为 2% 时，图上每次解码的逻辑失败率约为 SAQ 17.6%、QECCT 20.6%、最小权完美匹配（MWPM）28.9%。以各基线为分母，SAQ 分别低约 14.6% 和 39.1%。 | [预印本图 6b](https://arxiv.org/html/2512.08914v2#S5.F6.sf2) |

#### 制备铷原子凝聚体要做多少次实验，蒸发冷却优化的轮数能跨论文比较吗？

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Wigley 等 · 交叉光偶极阱](https://doi.org/10.1038/srep25890) | 16 个参数。共用 20 次初始评估后，高斯过程再用约 10 次收敛，单纯形法从头约 145 次找到凝聚体。每组设置实做两遍取均值。论文没有单列首次见凝聚到最优的间隔。 | [图 2 及第 4 页正文；每点评估次数见第 2 页](https://arxiv.org/pdf/1507.04964v2#page=3) |
| [Barker 等 · 四极磁阱与 TOP 阱](https://doi.org/10.1088/2632-2153/ab6432) | 计入各自 70 次训练，高斯过程第 84 次见凝聚、再 33 次达到报告的最佳点；神经网络第 145 次见凝聚、再 42 次达最佳点。单独用差分进化第 156 次见凝聚，在时限内未收敛。 | [图 3、第 4.1 节与第 10 页脚注](https://arxiv.org/pdf/1908.08495v2#page=10) |

#### 中性原子阵列的暗图能判断每格有没有原子吗？几篇论文的准确率能直接比吗？

[阅读完整对照](../docs/GPT_LOW_CLUE_COMPARISON.md)

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Bae 等 · 实拍单帧占据](https://arxiv.org/abs/2611.30421) | 3×3 镱阵列的 4 ms 图像上，逐格正确率由 93.68% 提至 96.25%。若把低置信判断标成擦除，还要同时看保留率与保留位点的错误率。 | [表 C1；擦除见图 5、式 (10)](https://arxiv.org/html/2611.30421v1#A3.T1) |
| [Winklmann 等 · 已知真值的仿真](https://arxiv.org/abs/2409.16856) | 在同一批模拟图上分别以空位和占据位为分母，比较各算法的误报率与漏报率。 | [图 11](https://arxiv.org/html/2409.16856v1#S5.F11) |
| [Zhou 等 · 重复测量估计亮态比例](https://journals.aps.org/prl/abstract/10.1103/y222-kfxl) | 每个 Rabi 点重复 200 次。6 ms 曝光的 98.87% 衡量所得布居与 200 ms 参考布居的接近程度。 | [图 3(a–b)](https://arxiv.org/html/2512.20919v1#Sx2.F3) |

#### 七比特逻辑零态只用一个辅助比特够吗？未触发警报的单故障还能纠正吗？

箭头从引用方指向被引用的论文。

```mermaid
flowchart TD
    p0["Zen 等 · 强化学习设计线路"]
    p1["Lahiri 与 Marquardt · 枚举单故障"]
    p2["Goto · 手工参照线路"]
    p0 -->|"沿用 Goto 的编码段，用强化学习搜索验证段"| p2
    p1 -->|"枚举 Zen 作者代码中 7_3 线路的单故障"| p0
    p1 -->|"枚举 Goto 图 1(c) 手工线路的单故障"| p2
```

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Zen 等 · 强化学习设计线路](https://doi.org/10.1103/gqpr-dgz7) | 全连接时，联合搜索得到 1 个旗标辅助比特、11 个双比特门的制备线路。图 7a 画出线路，7e、f 给出接受率和逻辑错误率的噪声仿真。 | [v1 图 7a、e、f，第 12 页](https://arxiv.org/pdf/2402.17761v1#page=12) |
| [Lahiri 与 Marquardt · 枚举单故障](https://arxiv.org/abs/2611.18504) | 表 I 的七比特全连接对照中，Goto 和 Zen 的线路各用 1 辅助、11 个双比特门，作者新生成的两条各用 3 辅助，分别为 17、15 门。对该逻辑零态，四行均有 silent₁ = 0，即在枚举的电路级 Pauli 单故障中，未报警且留下不可纠正残差的故障数为零。 | [v1 表 I，[[7,1,3]] 的四行](https://arxiv.org/html/2611.18504v1#S2.T1) |
| [Goto · 手工参照线路](https://www.nature.com/articles/srep19578) | 图 1(c) 在已有的 8 个 CNOT 编码门后，用 1 个辅助比特和 3 个 CNOT 做验证。可对照图中的测量位置，分清后来的搜索沿用了哪段线路。 | [正式版图 1(c)](https://www.nature.com/articles/srep19578/figures/1#Fig1) |

#### 跨码块解码器能用在更宽、更深的逻辑电路上吗？

| 先读哪篇 | 这篇能回答什么 | 原文位置 |
| --- | --- | --- |
| [Bonilla Ataides 等 · 时空尺寸](https://doi.org/10.1103/vjn1-mbxl) | Steane 码簇态只有近邻 CZ 门。图 3b 横轴为空间、纵轴为时间。训练最多 10 × 10，在 p = 0.01 下测到 20 × 20，即 400 个时空格点。色标是局域稳定子期望值与 1 的绝对偏差，插图另画逻辑错误率随噪声强度的变化。由此能看到空间和时间方向的外推，同时运行的逻辑比特数不能用两轴相乘得到。 | [v1 图 3b，第 6 页](https://arxiv.org/pdf/2509.11370v1#page=6) |
| [Guang 等 · 码块数与电路深度](https://arxiv.org/abs/2611.31607) | Duet 每个码距单独训练。末次训练各半来自两类电路。基准 I 的训练用 2–4 块和 4、6、8 层，测试中的 12、16 层超出该家族的训练深度。基准 II 的训练用 4 块和 2–20 层。基准 I 的独立测试重抽电路和噪声，基准 II 在相同电路上重抽噪声。两项都未测第 5 个码块。表 I 按相同样本上基线的失败数归一，表 II 的 (a) 用对方已发表错误率推算期望失败数，(b) 限于有精确最大似然结果的样本。 | [v1 表 I、II，第 8 页](https://arxiv.org/pdf/2611.31607v1#page=8) · [末次训练配比，第 5 页](https://arxiv.org/pdf/2611.31607v1#page=5) · [两套测试如何取样与图 3，第 7 页](https://arxiv.org/pdf/2611.31607v1#page=7) |
| [Zhou 等 · 36 层是否在训练外](https://doi.org/10.1038/s43588-025-00897-4) | MCCD 图 5a、b 在 d = 3、5 的表面码上画出 Type II 镜像电路的逻辑准确率，横轴深度到 36 层。5c、d 画单条综合征轨迹的解码耗时。在 5c 的码距 3、深度 4 处，BP-OSD 的点略低于 MCCD，更深处 MCCD 较快。方法节列训练深度 4、8、12、16、20，数据说明又将 4–36 层列为训练数据。可确认测过 36 层，能否算训练外仍有冲突。 | [正式版图 5，第 5 页](https://inspirehep.net/files/7f80e39b09363c1482a2227185d0477a#page=5) · [方法，第 6 页](https://inspirehep.net/files/7f80e39b09363c1482a2227185d0477a#page=6) · [数据说明，第 8 页](https://inspirehep.net/files/7f80e39b09363c1482a2227185d0477a#page=8) |

### 按单篇论文找图表和运行

点章节看比较条件，点脚本或指标看对应运行。末列留空的问题可直接从阅读材料回答。
更多任务与题名见下方分组。[Agent 查询说明](AGENT_GUIDE.md#找-ai-与量子计算论文)

| 想回答的问题 | 先读哪里 | 对应的本地运行 |
| --- | --- | --- |
| AlphaQubit 在哪些码距上用了芯片实测数据？更大码距的数据从哪里来？ | [真实实验和模拟扩展分别比较](../docs/NEURAL_DECODING_ALPHAQUBIT.md#真实实验和模拟扩展分别比较) · [原文](https://www.nature.com/articles/s41586-024-08148-8) |  |
| 冷原子磁光阱（MOT）的强化学习仿真中，作者发布的代码和论文正文有哪些差异？ | [正文与发布代码不一致之处](../directions/control/COLD_ATOM_COMPARISON.md#正文与发布代码不一致之处) · [原文](https://www.nature.com/articles/s41467-024-52775-8) | [MOT 原预算 DDPG 完整训练](../directions/control/results/mot-full-20261102/metrics.json) · [脚本](../directions/control/scripts/run_mot.py) · [运行记录](../directions/control/results/mot-full-20261102/run.json) |
| 里德堡门把一个基态转移得很好，怎样检查整个量子门的保真度？ | [基态目标与完整门指标](../directions/control/RYDBERG_CONTROL_COMPARISON.md#基态目标与完整门指标) · [原文](https://arxiv.org/abs/2605.04628) | [里德堡训练目标与完整逻辑通道分析](../directions/control/results/rydberg-gate-objective-20261029/metrics.json) · [脚本](../directions/control/scripts/run_rydberg_gate_objective.py) · [运行记录](../directions/control/results/rydberg-gate-objective-20261029/run.json) |
| PPO 搬原子时，按最大概率选动作和按概率抽样，重排成功率差多少？ | [实际结果](../directions/rearrangement/PPO_METHOD_COMPARISON.md#实际结果) · [原文](https://arxiv.org/abs/2401.04893) | [PPO 四组方法与原文对照](../directions/rearrangement/results/ppo-method-20261027/metrics.json) · [脚本](../directions/rearrangement/scripts/run_ppo_method_comparison.py) · [运行记录](../directions/rearrangement/results/ppo-method-20261027/run.json) |
| 连续测量估参时，神经网络怎样分开两种不确定性，又怎样检查校准？ | [不确定性分解与校准已完成](../directions/imaging-readout/ENSEMBLE_COMPARISON.md#不确定性分解与校准已完成) · [原文](https://doi.org/10.1088/1361-6455/aeb055) | [集成不确定性分解与PIT校准](../directions/imaging-readout/results/ensemble-uncertainty-20261102/metrics.json) · [脚本](../directions/imaging-readout/scripts/ensemble_author_uncertainty.py) · [运行记录](../directions/imaging-readout/results/ensemble-uncertainty-20261102/run.json) |
| RLIonS 离子搬运步数和 SAT 最优解的差距，是怎么从作者的归档表算出来的？ | [归档重算结果](../directions/compilation/RLIONS_COMPARISON.md#归档重算结果) · [原文](https://doi.org/10.1103/b7ck-8wh4) | [RLIonS 作者归档结果表重算](../directions/compilation/results/rlions-author-table-20261102/metrics.json) · [脚本](../directions/compilation/scripts/rlions_author_table.py) · [运行记录](../directions/compilation/results/rlions-author-table-20261102/run.json) |
| 测量反馈训练的 GHZ 保真度卡在 50%，怎么判断策略是不是只保住了初态？ | [50% 保真度不表示完成了一半 GHZ 制备](../docs/MEASUREMENT_FEEDBACK_GHZ.md#50-保真度不表示完成了一半-ghz-制备) · [原文](https://doi.org/10.1088/0256-307x/43/11/110602) | [GHZ4 从训练早期保持反馈探索](../directions/control/results/measurement-ghz4-early-exploration-20261104/final-comparison/comparison.json) · [脚本](../directions/control/scripts/run_measurement_feedback.py) · [运行记录](../directions/control/results/measurement-ghz4-early-exploration-20261104/floor03/run.json) |
| 用脉冲神经网络做量子态层析，文中给的能耗是实测还是估算？ | [原文](https://link.springer.com/article/10.1007/s10489-026-07546-x) · 本次核对出版社正式摘要，尚未逐节阅读全文 |  |
| 图 6 增广探测器错误模型时，Willow 的芯片记录有单独留出吗？ | [怎样读图 6 的芯片结果](../docs/QEC_ON_NEW_DATA.md#怎样读图-6-的芯片结果) · [原文图表](https://arxiv.org/pdf/2611.06605v1#page=13) |  |
| 哪篇实验在超导量子处理器上端到端训练模型，识别重味喷注？ | [原文](https://arxiv.org/abs/2611.16607) · 依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 |  |
| Lahiri 与 Marquardt 表 I 的 silent₁ 如何统计七比特制备中未报警的单故障？ | [打开原文图表](https://arxiv.org/pdf/2611.18504v2#page=6) · 选读 v1 表 I–III、图 3–5、6a、式 (1)、(3) 和附录 B、D.4，以及 v2 表 I–III、图 2–8、式 (2)–(3) 和附录 B、D。按图 3a 和图 4 对齐搜索代数、选优顺序与模型分档，按图 7–8 核对笔记。用 Bravyi 等式 (16) 与表 7 定义 gross 码的独立逻辑基。表 I 的 CSS 计算基态只查 X 残差，五比特完美码查完整 Pauli。silent₁ 统计未报警且残差超重的单故障种类。表 II 的 Reed–Muller 逻辑 H 分别查 X、Z 分量，距离二立方码查零综合征的静默逻辑错误。表 III 双向转换查联合 Pauli 重量 |  |
| Rapids 在码距 19 每微秒能收一轮综合征，单片和双片 FPGA 多久给出逻辑判决？ | [解码器每微秒收一轮，多久出判决？](../docs/GPT_NEW_QUESTIONS.md#解码器每微秒收一轮多久出判决) · [原文图表](https://arxiv.org/pdf/2611.26447v1#page=10) |  |
| 中性原子智能体校准的日志一条算什么，能据此算出省了多少人工工时吗？ | [校准日志能说明省了多少人力吗？](../docs/GPT_NEW_QUESTIONS.md#校准日志能说明省了多少人力吗) · [原文图表](https://arxiv.org/pdf/2611.36787v1#page=5) |  |
| 中性原子丢失后，怎样用作者数据重算图 2d 的每轮逻辑错误率？ | [Fig. 2d 与正式论文逐项对照](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md#fig-2d-与正式论文逐项对照) · [原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) | [中性原子作者权重解码重算](../directions/qec/results/neutral-atom-decoding-20261101-r2/metrics.json) · [脚本](../directions/qec/scripts/neutral_atom_decode.py) · [运行记录](../directions/qec/results/neutral-atom-decoding-20261101-r2/run.json) |
| 换一台器件，自动调参还有效吗？ | [两台器件的粗调结果](../docs/CROSS_DEVICE_DOT_TUNING.md#两台器件的粗调结果) · [原文图表](https://www.nature.com/articles/s41467-020-17835-9.pdf#page=6) |  |
| 用大模型把自然语言实验计划翻译成量子实验步骤，作者代码和评估入口在哪？ | [6. 作者代码与复现路径](../docs/K_AGENTS_LAB_AUTOMATION.md#6-作者代码与复现路径) · [原文](https://doi.org/10.1016/j.patter.2025.101372) |  |
| 用强化学习少扫几个栅压点就能找到量子点偏压三角形，论文跟哪些扫描方法比过？ | [3. 训练、实验与基线](../docs/ACTIVE_QUANTUM_MEASUREMENT.md#3-训练实验与基线) · [原文](https://www.nature.com/articles/s41534-021-00434-x) |  |
| Willow 的离线神经解码准确率和实时延迟来自同一个解码器吗？ | [4. 公开实验怎样报告这些条件](../docs/NEUTRAL_ATOM_REALTIME_DECODING.md#4-公开实验怎样报告这些条件) · [原文](https://pmc.ncbi.nlm.nih.gov/articles/PMC11864966/) |  |
| 怎样自动调磁光阱的磁场和激光，让冷原子团的光学深度更大？ | [打开原文图表](https://arxiv.org/pdf/1805.00654v1#page=4) · 图 1 画出探测与优化回路。图 2 对照人工压缩时序、网络找到的时序与两种方案的光学深度 |  |
| 每做一次超冷原子实验，高斯过程怎样决定下一条蒸发冷却曲线？ | [打开原文图表](https://arxiv.org/pdf/1507.04964v2#page=3) · 图 1 说明实验如何向学习器返回代价。图 2 展示 16 参数蒸发曲线优化，标明 Nelder–Mead 初始采样和随后学习器的作用。选读第 2 页的重复制备规则和第 4 页对图 2 收敛轮数的说明 |  |
| 制备量子气体时，差分进化、高斯过程和神经网络调蒸发冷却的结果怎样比较？ | [打开原文图表](https://arxiv.org/pdf/1908.08495v2#page=9) · 图 1 给出实验反馈回路。图 3 在四极阱与 TOP 阱蒸发阶段比较三种方法，插图列出所得凝聚体的原子数和温度。选读第 4.1 节与第 10 页脚注，区分训练序列、首次出现凝聚成分和优化收敛 |  |
| 怎样用高斯过程调铥原子的蒸发冷却，再从密度分布看出已经形成凝聚体？ | [打开原文图表](https://arxiv.org/pdf/2003.00346v1#page=6) · 图 1 说明高斯过程如何选择蒸发参数。图 2a 给出原子云图像、双峰拟合和热成分，可用来判读玻色–爱因斯坦凝聚 |  |
| 辅助比特以前几轮的测量结果，怎样用来调整 GKP 振子的下一轮纠错？ | [打开原文图表](https://arxiv.org/pdf/2312.07391v2#page=2) · 图 1、2 说明辅助比特测量、网络记忆与后续纠错门的顺序。图 3 比较逻辑态寿命。引用这篇论文的 Transformer 工作使用了早期题名，两版共用 arXiv:2312.07391。第 5、6 页参考文献 [3]、[54] 分别指向超导腔纠错实验和控制仿真 |  |
| 控制器只看测量记录，怎样学会选量子门和测量来保护未知的逻辑态？ | [打开原文图表](https://harvest.aps.org/v2/journals/articles/10.1103/PhysRevX.8.031084/fulltext#page=4) · 正式版图 1 给出存储任务、可选控制和测量。图 2 对照训练时可见量子演化的网络与实际策略所用的循环网络 |  |
| 连续弱测量下，强化学习能让量子倒立摆稳定多久，又怎样评价振子冷却？ | [打开原文图表](https://arxiv.org/pdf/1910.09200v4#page=3) · 图 1 定义稳定与冷却任务，图 2 给出四次势下的波函数、控制效果和比较结果。正文讨论线性二次高斯控制（LQG）的适用条件 |  |
| 在超导量子比特上用 FPGA 做实时复位，初始化错误率和平均反馈轮数怎样权衡？ | [打开原文图表](https://arxiv.org/pdf/2210.16715v1#page=4) · 选读作者 v1 的图 2、3。图 2 给出决策回路，图 3d 画出初始化错误率随平均循环次数的变化。第 13 页参考文献 [30] 引用振子态制备仿真 |  |
| 无序自旋系统加一个线性读出，怎样学会计时和预测 NARMA 输出？ | [打开原文图表](https://arxiv.org/pdf/1602.08159v2#page=6) · 图 1 说明输入、储备池与线性读出的连接。图 4a、b 对照六量子比特模型在计时任务和 NARMA 任务上的预测与目标。第 II、III、IV 节给出读出、自旋模型和容量公式。图 5 三栏已逐点对照 |  |
| 多个小型量子储备池接收同一输入，合并读出能提高记忆容量吗？ | [打开原文图表](https://arxiv.org/pdf/1803.04574v1#page=7) · 图 1 说明如何共享输入并合并观测。图 3 比较不同复用数下的记忆函数与容量，图 5 比较 NARMA 预测误差 |  |
| 里德堡原子阵列怎样模拟兴奋和抑制节点，并学会区分两路有噪声的刺激？ | [打开原文图表](https://harvest.aps.org/v2/journals/articles/10.1103/PRXQuantum.3.030325/fulltext#page=9) · 正式版图 5 说明抑制节点的编码，图 6 对照两路刺激强度差与选择概率。图中的里德堡储备池结果来自数值模拟 |  |
| 中性原子发生丢失时，神经解码器怎样利用逻辑传态时读出的丢失标记？ | [打开原文图表](https://arxiv.org/pdf/2509.11370v1#page=5) · v1 图 1 给出跨逻辑门的解码结构。图 2 在含丢失的 [[15,1,3]] 码传态电路上做数值比较。中性原子设备的实验结果见引用该文的架构论文。另读图 3b 的时空坐标、色标及训练区域 |  |
| 遗传算法为氢化锂基态找到的六比特里德堡电路，对应什么激光脉冲？ | [打开原文图表](https://arxiv.org/pdf/2407.09308v1#page=8) · 图 1 是搜索流程。图 8、9 将核间距 1.5 Å 时 LiH 的六比特电路与实现它的激光脉冲一一对照。第 12 页参考文献 [15] 引用 Lu 等的量子学习研究 |  |
| 用八个里德堡原子区分手写数字 3 和 8，加入噪声后测试准确率怎样变化？ | [打开原文图表](https://arxiv.org/pdf/2401.02940v1#page=8) · 图 2 画出数模混合电路。图 4、5 给出八比特手写数字分类流程，以及各电路深度和演化时间下的无噪训练、无噪测试与有噪测试准确率。作者报告在演化时间约 0.25 微秒的最优区域，加入所建模的噪声后，测试准确率与无噪结果相差约一个百分点以内 |  |
| 从量子比特相干衰减曲线反推噪声谱，LSTM 和 δ 函数近似的误差怎样比较？ | [打开原文图表](https://arxiv.org/pdf/2005.01144v1#page=5) · 图 2 给出 LSTM 的输入与输出。图 3 比较三类噪声谱在留出样本上的预测误差分布，并给出两种方法的预测谱实例。同页表 I 中，洛伦兹谱的平均误差分别为神经网络 0.39%、δ 函数近似 28.4% |  |
| 模拟制备三光子福克态时，SNAP 门有误差，测量反馈比开环控制能改善多少？ | [打开原文图表](https://arxiv.org/pdf/2104.14539v1#page=9) · 图 1 说明测量、控制器与奖励的关系。图 5 模拟有限时长 SNAP 门制备三光子福克态，先将按理想门训练的开环方案用于有限时长门，再与直接在有限时长门下训练的测量反馈策略比较。参考文献 [47] 给出作者代码 |  |
| 超导腔 GKP 纠错后的逻辑比特寿命超过哪种物理编码，增益是多少？ | [打开原文图表](https://arxiv.org/pdf/2211.09116v1#page=4) · 图 2 说明实验怎样给纠错参数打分。图 3d 从平均信道保真度的衰减比较 GKP 逻辑比特、腔内物理比特与辅助比特。第 9 页参考文献 [41] 引用团队此前的控制仿真 |  |
| 量子比特连通性受限时，怎样比较强化学习找到的容错逻辑态制备电路的接受率和逻辑错误率？ | [打开原文图表](https://arxiv.org/pdf/2402.17761v1#page=12) · 选读 v1 图 5a、c、d（分步搜索与 Goto 线路对照）、表 I（门数与辅助比特）和图 7。图 7a–d 画出全连接、Sycamore 和 IBMQ Tokyo 连通性约束下找到的电路。图 7e、f 比较这些电路在模拟噪声下的接受率与逻辑错误率。参考文献 [96] 给出作者代码 |  |
| 存在单光子和双光子损失时，强化学习找到的自治纠错编码与二项式编码的保真度怎样比较？ | [打开原文图表](https://arxiv.org/pdf/2511.12482v1#page=7) · 图 4 说明两阶段训练。图 5c 比较 GRL、此前的 RL 编码、二项式编码、T4C 编码和盈亏平衡参照的保真度，分别画出单光子损失与含双光子损失的结果。参考文献 [53] 给出作者代码 |  |
| 表面码的丢失标记怎样输入三维卷积网络，和丢失感知 MLE 相比，码块逻辑错误率怎样？ | [打开原文图表](https://arxiv.org/pdf/2611.34891v1#page=4) · 预印本图 2a–b 与方法段。双轨编码区分测量结果和丢失，固定丢失错误占比 λ=0.98 时将网络与 envelope MLE、envelope matching 比较 |  |
| 纠错轮数增加时，GPU 解码一整段综合征记录要多久？相机曝光后的各段延迟在哪里看？ | [打开原文图表](https://arxiv.org/pdf/2611.15104v1#page=5) · 预印本图 2、图 4 和表 I。相机读出与控制链路经过实测，图 4 的输入为模拟综合征。图 4b 在物理错误率 0.5% 下报告完整记录的一次 GPU 前向耗时，表 I 列出曝光后的分段延迟 |  |
| Duet 怎样在横向 CNOT 门两侧交换特征，再把各层的逻辑翻转预测合并？ | [打开原文图表](https://arxiv.org/pdf/2611.31607v1#page=5) · 预印本图 2 的跨码块特征交换、逐层输出与 soft XOR，图 3 的模拟基准及第 14 页的作者代码说明。另读第 5 页的训练配比、第 6–7 页的测试划分及第 8 页表 I、II 的比较分母 |  |
| 相位翻转占主导时，表面码要多加几个数据比特？噪声集中在两个格面又该加在哪里？ | [三种噪声下怎样加比特](../docs/NOISE_ADAPTED_SURFACE_CODES.md#三种噪声下怎样加比特) · [原文图表](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/#page=8) |  |
| 训练置信传播的权重能少解错多少？为什么综合征清零后仍有逻辑错误？ | [同一码和噪声下少错多少](../docs/NEURAL_BELIEF_PROPAGATION.md#同一码和噪声下少错多少) · [原文图表](https://arxiv.org/pdf/1811.07835v2#page=3) |  |
| Kingston 重校准一周后的新链上，FiLM 和匹配各错多少？ | [Kingston 换了比特链和校准后还准吗？](../docs/QEC_CHIP_TRANSFER.md#kingston-换了比特链和校准后还准吗) · [原文图表](https://harvest.aps.org/v2/journals/articles/10.1103/ftdh-t3yg/fulltext#page=15) |  |
| QAdapt 在 Willow 十轮实测中，哪个码距的改善区间包含零？ | [只用仿真训练，直接解 Willow 会怎样？](../docs/QEC_CHIP_TRANSFER.md#只用仿真训练直接解-willow-会怎样) · [原文图表](https://arxiv.org/pdf/2607.28422v3#page=14) |  |
| NV 色心 Ramsey 校准偏差和 pODMR 误报怎样重算？ | [从原始评分重算图 3 和图 4](../directions/control/NV_SENSING_COMPARISON.md#从原始评分重算图-3-和图-4) · [原文](https://arxiv.org/abs/2607.25145) | [NV 量子传感智能体的 Ramsey 与 pODMR 基准离线重算](../directions/control/results/nv-sensing-20261210/metrics.json) · [脚本](../directions/control/scripts/analyze_nv_sensing.py) · [运行记录](../directions/control/results/nv-sensing-20261210/run.json) |
| 量子干涉分类器的二阶映射能把 Iris 第 2、3 类的错误率降到零吗？ | [所有划分上的平均错误率](../directions/control/SCHULD_POPULATION_COMPARISON.md#所有划分上的平均错误率) · [原文图表](https://iopscience.iop.org/article/10.1209/0295-5075/119/60002/pdf#page=5) | [Schuld 等表 2 的二阶映射与所有随机划分的平均错误率](../directions/control/results/schuld-population-20261223/metrics.json) · [脚本](../directions/control/scripts/schuld_population.py) · [运行记录](../directions/control/results/schuld-population-20261223/run.json) |
| 重复编码五次后，串行和并行量子模型都能稳定拟合五阶目标吗？ | [重复次数与末步误差](../directions/control/SCHULD_ENCODING_COMPARISON.md#重复次数与末步误差) · [原文图表](https://arxiv.org/pdf/2008.08605v2#page=6) | [Schuld 等的重复编码与量子模型频谱](../directions/control/results/schuld-encoding-20261227/metrics.json) · [脚本](../directions/control/scripts/schuld_encoding_compare.py) · [运行记录](../directions/control/results/schuld-encoding-20261227/run.json) |
| 一个量子感知机能分辨十字图案和反色附近的哪些输入？ | [八个图案的测量结果](../directions/control/TACCHINO_PERCEPTRON_COMPARISON.md#八个图案的测量结果) · [原文图表](https://arxiv.org/pdf/1811.02266v1#page=6) | [Tacchino 等 v1 的量子感知机与二值图案识别](../directions/control/results/tacchino-perceptron-20261227/metrics.json) · [脚本](../directions/control/scripts/tacchino_perceptron.py) · [运行记录](../directions/control/results/tacchino-perceptron-20261227/run.json) |
| PyTheus 设计的光子门可以等到电路末端再做符合筛选吗？ | [哪些电路可以在末端筛选](../directions/control/NONLOCAL_GATES_COMPARISON.md#哪些电路可以在末端筛选) · [原文图表](https://arxiv.org/pdf/2511.04648v1#page=2) | [Arlt 等的非局域光子门与延后符合计数](../directions/control/results/nonlocal-gates-20261228/metrics.json) · [脚本](../directions/control/scripts/nonlocal_gates.py) · [运行记录](../directions/control/results/nonlocal-gates-20261228/run.json) |
| 重复码把检测事件按轮输入，能否赶上最小权完美匹配？ | [码距与多数类预测](../directions/qec/REPETITION_NEURAL_COMPARISON.md#码距与多数类预测) · [原文图表](https://ijsrcse.isroset.org/index.php/j/article/download/914/677/1747#page=6) | [重复码的神经解码与最小权完美匹配](../directions/qec/results/repetition-neural-20261229/metrics.json) · [脚本](../directions/qec/scripts/repetition_report.py) · [运行记录](../directions/qec/results/repetition-neural-20261229/run.json) |
| 只把低置信度的综合征交给匹配，能以约 6% 的转交量达到 99.81% 准确率吗？ | [同一批样本改变转交阈值](../directions/qec/CONFIDENCE_GATE_COMPARISON.md#同一批样本改变转交阈值) · [原文图表](https://arxiv.org/pdf/2607.05814v2#page=12) | [旋转表面码按置信度转交匹配解码](../directions/qec/results/confidence-gate-20261229/metrics.json) · [脚本](../directions/qec/scripts/gate_run.py) · [运行记录](../directions/qec/results/confidence-gate-20261229/run.json) |
| 加冗余校验后，18 轮神经译码能胜过优化基线和匹配吗？ | [二、训练后能否用更少的迭代胜过基线](../directions/qec/MIAO_BP4_COMPARISON.md#二训练后能否用更少的迭代胜过基线) · [原文图表](https://arxiv.org/pdf/2308.08208v2#page=10) | [冗余校验与四元神经置信传播解码](../directions/qec/results/miao-20261229/metrics.json) · [脚本](../directions/qec/scripts/miao/run.py) · [运行记录](../directions/qec/results/miao-20261229/run.json) |
| 魔态蒸馏能容忍多大的输入错误？ | [定量对照](../directions/qec/BRAVYI_KITAEV_COMPARISON.md#定量对照) · [原文图表](https://arxiv.org/pdf/quant-ph/0403025v2#page=3) | [Bravyi 与 Kitaev 图 2、图 3 的魔态蒸馏](../directions/qec/results/bravyi-kitaev-20261213/metrics.json) · [脚本](../directions/qec/scripts/bravyi_kitaev_compare.py) |
| Snowflake 逐轮解码的 timestep 能换算成硬件延迟吗？ | [5. 运行成本与前置开销](../directions/qec/SNOWFLAKE_COMPARISON.md#5-运行成本与前置开销) · [原文](https://arxiv.org/html/2406.01701v3) | [Snowflake 逐轮解码与 FM(UF) 小网格对照](../directions/qec/results/snowflake-stream-20261101/metrics.json) · [脚本](../directions/qec/scripts/snowflake_stream.py) · [运行记录](../directions/qec/results/snowflake-stream-20261101/run.json) |

## 沿参考文献找论文

左栏是查找的起点。点击右栏的参考文献编号可查看引用所在页，点击作者或题名可打开被引论文。

| 从哪篇论文出发 | 它引用了哪些已收录论文 |
| --- | --- |
| [Learning high-accuracy error decoding for quantum processors](https://www.nature.com/articles/s41586-024-08148-8) | [〔4〕](https://www.nature.com/articles/s41586-024-08148-8#ref-CR4) [Suppressing quantum errors by scaling a surface code logical qubit](https://www.nature.com/articles/s41586-022-05434-1) |
| [Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning](https://arxiv.org/abs/2605.04628) | [〔28〕](https://arxiv.org/pdf/2605.04628v1#page=14) [Aleix Llenas](https://arxiv.org/pdf/2407.09308v1) · [〔38〕](https://arxiv.org/pdf/2605.04628v1#page=14) [V. V. Sivak](https://arxiv.org/pdf/2104.14539v1) · [〔39〕](https://arxiv.org/pdf/2605.04628v1#page=14) [Remmy Zen](https://arxiv.org/pdf/2402.17761v1) · [〔42〕](https://arxiv.org/pdf/2605.04628v1#page=14) [David F. Wise](https://arxiv.org/pdf/2005.01144v1) · [〔55〕](https://arxiv.org/pdf/2605.04628v1#page=15) [Yue Yin](https://arxiv.org/pdf/2511.12482v1) · [〔88〕](https://arxiv.org/pdf/2605.04628v1#page=16) [Kevin Reuer](https://arxiv.org/pdf/2210.16715v1) |
| [Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments](https://arxiv.org/abs/2312.13397) | [〔25〕](https://arxiv.org/pdf/2312.13397v1#page=20) [Aaron D. Tranter](https://arxiv.org/pdf/1805.00654v1) · [〔28〕](https://arxiv.org/pdf/2312.13397v1#page=20) [P. B. Wigley](https://arxiv.org/pdf/1507.04964v2) · [〔30〕](https://arxiv.org/pdf/2312.13397v1#page=21) [Adam J. Barker](https://arxiv.org/pdf/1908.08495v2) · [〔31〕](https://arxiv.org/pdf/2312.13397v1#page=21) [E. T. Davletov](https://arxiv.org/pdf/2003.00346v1) |
| [Agentic AI for Discovering Fault-Tolerant Quantum Circuits](https://arxiv.org/abs/2611.18504) | [〔13〕](https://arxiv.org/html/2611.18504v1#bib.bib13) [Remmy Zen](https://arxiv.org/pdf/2402.17761v1)（枚举 Zen 作者代码中 7_3 线路的单故障，见[v1 表 I，7_3 行](https://arxiv.org/html/2611.18504v1#S2.T1)） · [〔45〕](https://arxiv.org/html/2611.18504v1#bib.bib45) [Hayato Goto](https://www.nature.com/articles/srep19578)（枚举 Goto 图 1(c) 手工线路的单故障，见[v1 表 I，Fig. 1c 行](https://arxiv.org/html/2611.18504v1#S2.T1)） |
| [Topological Quantum Reservoir Computing](https://arxiv.org/abs/2611.24013) | [〔10〕](https://arxiv.org/pdf/2611.24013v1#page=6) [Keisuke Fujii](https://arxiv.org/pdf/1602.08159v2) · [〔11〕](https://arxiv.org/pdf/2611.24013v1#page=6) [Kohei Nakajima](https://arxiv.org/pdf/1803.04574v1) · [〔21〕](https://arxiv.org/pdf/2611.24013v1#page=6) [Rodrigo Araiza Bravo](https://harvest.aps.org/v2/journals/articles/10.1103/PRXQuantum.3.030325/fulltext) |
| [A fault-tolerant neutral-atom architecture for universal quantum computation](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) | [〔50〕](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/#CR50) [J. Pablo Bonilla Ataides](https://arxiv.org/pdf/2509.11370v1) |
| [Quantum feedback control with a transformer neural network architecture](https://arxiv.org/html/2411.19253v2) | [〔2〕](https://arxiv.org/pdf/2411.19253v2#page=5) [Matteo Puviani](https://arxiv.org/pdf/2312.07391v2) · [〔5〕](https://arxiv.org/pdf/2411.19253v2#page=6) [Thomas Fösel](https://harvest.aps.org/v2/journals/articles/10.1103/PhysRevX.8.031084/fulltext) · [〔6〕](https://arxiv.org/pdf/2411.19253v2#page=6) [Zhikang T. Wang](https://arxiv.org/pdf/1910.09200v4) · [〔8〕](https://arxiv.org/pdf/2411.19253v2#page=6) [Kevin Reuer](https://arxiv.org/pdf/2210.16715v1) |
| [SAQ: Stabilizer-Aware Quantum Error Correction Decoder](https://arxiv.org/html/2512.08914v2) | [〔arXiv:2512.08914v2 第 13 页，Liu 与 Poulin（2019）〕](https://arxiv.org/pdf/2512.08914v2#page=13) [Ye-Hua Liu](https://arxiv.org/pdf/1811.07835v2) |
| [Fully autonomous tuning of a spin qubit](https://www.nature.com/articles/s41928-025-01562-4) | [〔21〕](https://www.nature.com/articles/s41928-025-01562-4#ref-CR21) [H. Moon](https://www.nature.com/articles/s41467-020-17835-9.pdf) |
| [Non-Markovian feedback for optimized quantum error correction](https://doi.org/10.1103/PhysRevLett.134.020601) | [〔3〕](https://arxiv.org/pdf/2312.07391v2#page=5) [V. V. Sivak](https://arxiv.org/pdf/2211.09116v1) · [〔54〕](https://arxiv.org/pdf/2312.07391v2#page=6) [V. V. Sivak](https://arxiv.org/pdf/2104.14539v1) |
| [Realizing a deep reinforcement learning agent for real-time quantum feedback](https://doi.org/10.1038/s41467-023-42901-3) | [〔30〕](https://arxiv.org/pdf/2210.16715v1#page=13) [V. V. Sivak](https://arxiv.org/pdf/2104.14539v1) |
| [Neural Decoders for Universal Quantum Algorithms](https://doi.org/10.1103/vjn1-mbxl) | [〔29〕](https://arxiv.org/pdf/2509.11370v1#page=8) [A fault-tolerant neutral-atom architecture for universal quantum computation](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) · [〔53〕](https://arxiv.org/pdf/2509.11370v1#page=9) [Leveraging Qubit Loss Detection in Fault-Tolerant Quantum Algorithms](https://doi.org/10.1103/ycwc-3myc) |
| [Digital-analog quantum genetic algorithm using Rydberg-atom arrays](https://doi.org/10.1103/physreva.110.042603) | [〔15〕](https://arxiv.org/pdf/2407.09308v1#page=12) [Jonathan Z Lu](https://arxiv.org/pdf/2401.02940v1) |
| [Real-time quantum error correction beyond break-even](https://doi.org/10.1038/s41586-023-05782-6) | [〔41〕](https://arxiv.org/pdf/2211.09116v1#page=9) [V. V. Sivak](https://arxiv.org/pdf/2104.14539v1) |
| [Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning](https://doi.org/10.1103/gqpr-dgz7) | [〔32〕](https://arxiv.org/pdf/2402.17761v1#page=16) [Hayato Goto](https://www.nature.com/articles/srep19578)（沿用 Goto 的编码段，用强化学习搜索验证段，见[v1 图 5a、c、d](https://arxiv.org/pdf/2402.17761v1#page=10)） · [〔47〕](https://arxiv.org/pdf/2402.17761v1#page=17) [Hendrik Poulsen Nautrup](https://quantum-journal.org/papers/q-2019-12-16-215/pdf/) |
| [Neural-Network Decoders for Qubit Loss](https://arxiv.org/abs/2611.34891) | [〔15〕](https://arxiv.org/pdf/2611.34891v1#page=7) [Leveraging Qubit Loss Detection in Fault-Tolerant Quantum Algorithms](https://doi.org/10.1103/ycwc-3myc) · [〔44〕](https://arxiv.org/pdf/2611.34891v1#page=8) [J. Pablo Bonilla Ataides](https://arxiv.org/pdf/2509.11370v1) · [〔50〕](https://arxiv.org/pdf/2611.34891v1#page=8) [A fault-tolerant neutral-atom architecture for universal quantum computation](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) |
| [An Architecture for Real-Time Quantum Error Correction with Neutral Atoms](https://arxiv.org/abs/2611.15104) | [〔44〕](https://arxiv.org/pdf/2611.15104v1#page=9) [A fault-tolerant neutral-atom architecture for universal quantum computation](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/) |
| [Neural Decoding of Logical Clifford Circuits with Transversal Gates](https://arxiv.org/abs/2611.31607) | [〔10〕](https://arxiv.org/pdf/2611.31607v1#page=28) [J. Pablo Bonilla Ataides](https://arxiv.org/pdf/2509.11370v1) |
| [QAdapt: Noise-Adaptive Neural Pre-Decoding for Surface-Code Quantum Error Correction](https://arxiv.org/abs/2607.28422v3) | [〔10〕](https://arxiv.org/html/2607.28422v3#bib.bib10) [Quantum error correction below the surface code threshold](https://pmc.ncbi.nlm.nih.gov/articles/PMC11864966/) |

## AI × 量子计算论文（109 篇）

### 神经解码

- [Learning high-accuracy error decoding for quantum processors](https://www.nature.com/articles/s41586-024-08148-8)。AlphaQubit 用循环 Transformer 从表面码测量记录预测逻辑错误。Sycamore 处理器的数据与更大码距的模拟要分开比较。
  材料范围：正文摘录 · `alphaqubit` · [实现登记](../directions/qec/PAPERS.md#learning-high-accuracy-error-decoding-for-quantum-processors) · [AlphaQubit 仿真实现对照](../directions/qec/ALPHAQUBIT_COMPARISON.md) · [AlphaQubit 神经解码精读](NEURAL_DECODING_ALPHAQUBIT.md) · [换一批数据，量子纠错模型还能解准吗？](QEC_ON_NEW_DATA.md) · [不同纠错论文的逻辑错误率可以直接比吗？](QEC_ERROR_RATE_COMPARISON.md)

- [Rethink the Role of Neural Decoders in Quantum Error Correction](https://arxiv.org/abs/2605.12046)。用相同噪声和码距比较神经解码器与匹配算法，可用于选择训练和评估基线。
  材料范围：正文摘录 · `arxiv:2605.12046` · [实现登记](../directions/qec/PAPERS.md#rethink-the-role-of-neural-decoders-in-quantum-error-correction) · [神经解码器软件基准：作者实现与历史结果](../directions/qec/NEURAL_DECODERS_COMPARISON.md) · [换一批数据，量子纠错模型还能解准吗？](QEC_ON_NEW_DATA.md) · [五篇量子计算与 AI 论文的核心结论复核](AI_REVIEW_20261221.md)

- [Efficient and Universal Neural-Network Decoder for Stabilizer-Based Quantum Error Correction](https://arxiv.org/abs/2502.19971)。GraphQEC 把稳定子综合征表示成图，研究跨码的图神经网络解码。
  材料范围：正文摘录 · `arxiv:2502.19971` · [实现登记](../directions/qec/PAPERS.md#efficient-and-universal-neural-network-decoder-for-stabilizer-based-quantum-error-correction) · [GraphQEC 作者网络与 BP+OSD](../directions/qec/GRAPHQEC_COMPARISON.md) · [五篇量子计算与 AI 论文的核心结论复核](AI_REVIEW_20261221.md)

- [ADAPTIVE REINFORCEMENT LEARNING FOR QUANTUM ERROR CORRECTION UNDER NON-STATIONARY NOISE: A CONTINUAL/META-RL FRAMEWORK FOR DRIFT-ROBUST DECODING](https://doi.org/10.34218/ijcet_17_05_007)。用持续学习和元强化学习在非平稳噪声下调节解码策略，结论限于所评估的模拟。
  材料范围：正文摘录 · `doi:10.34218/ijcet_17_05_007` · [实现登记](../directions/qec/PAPERS.md#adaptive-reinforcement-learning-for-quantum-error-correction-under-non-stationary-noise-a-continualmeta-rl-framework-for-drift-robust-decoding) · [持续/元 RL 解码条件与平稳基线](../directions/qec/ADAPTIVE_RL_COMPARISON.md) · 相关任务：噪声与纠错

- [A unified framework for calibration, decoding and resource-aware processing in hybrid quantum–classical machine learning](https://doi.org/10.1098/rsos.260812)。QCOP 联合校准、分层综合征解码与观测量压缩。公开演示中的 CNN/GRU 未训练，不能用其错误率验证论文结果。
  材料范围：正文摘录 · `doi:10.1098/rsos.260812` · [实现登记](../directions/qec/PAPERS.md#a-unified-framework-for-calibration-decoding-and-resource-aware-processing-in-hybrid-quantumclassical-machine-learning) · 相关任务：噪声与纠错

- [Scalable neural decoders for practical real-time quantum error correction](https://www.nature.com/articles/s41534-026-01403-y)。Mamba 状态空间模型用于实时解码，与 Transformer 比较。Sycamore 存储实验的数据和计入解码延迟的模拟分别评估。
  材料范围：本次核对出版社正式摘要，尚未逐节阅读全文 · `doi:10.1038/s41534-026-01403-y`

- [Fast and accurate neural triage decoding of ultra-high-rate quantum LDPC codes](https://arxiv.org/abs/2610.40490)。用综合征一致性分配计算量，神经消息传递先处理局部错误，再按需迭代修复高码率 qLDPC 码。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2610.40490`

- [Discovering correlated error mechanisms: data-driven augmentation of detector error models improving decoding](https://arxiv.org/abs/2611.06605)。从探测事件的相关统计学习遗漏的错误机制，补充探测器错误模型 DEM，改善下游解码先验。
  材料范围：预印本 v1 第 II.D、III.C–E、IV.A–B 节、图 5、6 及附录 C 选读。图 5 将建模与模拟解码数据分开；图 6 为芯片实测，未列出拟合与解码样本的独立划分 · `arxiv:2611.06605` · [换一批数据，量子纠错模型还能解准吗？](QEC_ON_NEW_DATA.md) · 相关任务：噪声与纠错

- [Machine-learning decoders for fusion-based quantum computing in real time](https://arxiv.org/abs/2611.13630)。在基于光子融合的量子计算中研究机器学习解码与实时处理。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.13630`

- [Decomposing neural decoders: an exactly-anchored benchmark for quantum error correction](https://doi.org/10.1088/2058-9565/aebd16)。用精确最大似然解码标定可达参照，比较 MLP、匹配等解码器。论文里的 ML 指最大似然。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `doi:10.1088/2058-9565/aebd16`

- [Scaling classical hardware for accurate real-time quantum error correction](https://arxiv.org/abs/2611.26447)。Rapids 在 FPGA 上做流式实时神经解码，比较延迟、准确率与实现规模。
  材料范围：选读 v1 图 1e–f、扩展数据表 1 与 FPGA 和片间链路方法。分别记录每轮时间、缓冲与判决延迟，计时止于解码器输出 · `arxiv:2611.26447` · [遇到还没整理过的问题，知识库能帮联网 GPT 多答对多少？](GPT_NEW_QUESTIONS.md)

- [Scaling Laws for Neural Quantum Error Decoding](https://arxiv.org/abs/2612.02250)。研究物理噪声和码结构对循环神经网络 RNN 解码器容量的影响，据此选择候选网络宽度。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2612.02250`

- [SAQ: Stabilizer-Aware Quantum Error Correction Decoder](https://arxiv.org/html/2512.08914v2)。SAQ 用双流 Transformer 预测错误并用稳定子约束的 CPND 后处理。
  材料范围：正文§3–6、附录A部分、B关键算法及D–F。双流Transformer、逻辑类与CPND，Fig.5 code-capacity阈值、Fig.6电路噪声及Table1时间；训练样本总量描述不自洽，计时batch与后处理范围未明确 · `saq-decoder-v2` · [SAQ 神经解码：用逻辑类别和约束修正组织学习](NEURAL_DECODING_SAQ.md) · [不同纠错论文的逻辑错误率可以直接比吗？](QEC_ERROR_RATE_COMPARISON.md)

- [Quantum error correction below the surface code threshold](https://pmc.ncbi.nlm.nih.gov/articles/PMC11864966/)。Willow 表面码存储将离线神经解码与匹配算法对照。实时路径使用另一套解码器，不能把离线准确率与实时延迟合并。
  材料范围：Real-time decoding 与 Fig. 4；用于区分流式处理、软件响应与未实施的反馈，不作为中性原子同任务基线。 正文及 Fig. 1、4 区分离线神经解码与实时解码。 正式版图 1、4d 与补充材料 Neural Network Decoder Details 核对两颗 Willow 各自的微调、码距和奇偶实测留出 · `surface-code-realtime-google` · [解码器换一颗芯片还能用吗？](QEC_CHIP_TRANSFER.md) · [中性原子实时解码的适用条件](NEUTRAL_ATOM_REALTIME_DECODING.md) · 引用出处：[《QAdapt: Noise-Adaptive Neural Pre-Decoding for Surface-Code Quantum Error Correction》预印本 v3 参考文献 〔10〕](https://arxiv.org/html/2607.28422v3#bib.bib10) · 相关任务：噪声与纠错

- [Neural Decoding of Logical Clifford Circuits with Transversal Gates](https://arxiv.org/abs/2611.31607)。Guang 等用 Duet 解码通用逻辑 Clifford 电路，在横向门连接的码块之间传递特征，按层预测并合并逻辑翻转。两组基准使用模拟数据。
  材料范围：预印本图 2 的跨码块特征交换、逐层输出与 soft XOR，图 3 的模拟基准及第 14 页的作者代码说明。另读第 5 页的训练配比、第 6–7 页的测试划分及第 8 页表 I、II 的比较分母 · `arxiv:2611.31607` · [中性原子神经解码的适用条件](NEUTRAL_ATOM_DECODING.md) · [作者代码 · Duet](https://github.com/a85tract/Duet/tree/d651a0408bc4b025ce646eadb1d7025cd6460c11)

- [Neural Belief-Propagation Decoders for Quantum Error-Correcting Codes](https://doi.org/10.1103/PhysRevLett.122.200501)。在环面码上比较普通置信传播 BP 与可学习权重的 NBP。训练消息权重后，解码失败率降低多少？残余综合征非零的有标记失败大幅减少，但校验全过却恢复到错误逻辑态的无标记失败在 L=8 时上升。量子简并性允许相差稳定子的不同恢复。图 5 给出自行车码 bicycle 和超图乘积码的对照。
  材料范围：预印本 v2 第 2–4 页图 1、2、5 及式 4–6、8。图 2a–d 在相同边长和噪声下比较 BP 与 NBP 的总失败、仍有校验未通过的失败、等价恢复和未检出的逻辑错误。图 5 比较两种高码率量子 LDPC 码 · `arxiv:1811.07835` · [训练置信传播的权重，能少解错多少？](NEURAL_BELIEF_PROPAGATION.md) · 引用出处：[《SAQ: Stabilizer-Aware Quantum Error Correction Decoder》arXiv:2512.08914v2 第 13 页，Liu 与 Poulin（2019）](https://arxiv.org/pdf/2512.08914v2#page=13)

- [Calibration-conditioned featurewise linear modulation decoders for low-latency decoding of quantum error correction evaluated on IBM repetition-code experiments](https://doi.org/10.1103/ftdh-t3yg)。用 IBM 芯片校准量调节神经重复码解码器，在 Kingston 新链上比较 FiLM、普通 CNN 与改进匹配。
  材料范围：期刊正式版第 IV.A、IV.C 节与表 V–IX。核对三台设备的训练数据、Kingston 一周后的新链、两种测量基的每次实验失败率和错配校准的消融 · `arxiv:2601.16123` · 早期预印本 · [Calibration-Conditioned FiLM Decoders for Low-Latency Decoding of Quantum Error Correction Evaluated on IBM Repetition-Code Experiments](https://arxiv.org/abs/2601.16123) · [解码器换一颗芯片还能用吗？](QEC_CHIP_TRANSFER.md) · 相关任务：噪声与纠错

- [QAdapt: Noise-Adaptive Neural Pre-Decoding for Surface-Code Quantum Error Correction](https://arxiv.org/abs/2607.28422v3)。仿真中训练适应多种噪声的神经预解码器，冻结后用匹配完成恢复，在 Willow 实测上逐码距对照。
  材料范围：预印本 v3 的训练和外部测试方法、图 5、附录 E 补表 S3。核对仿真训练、目标实测不微调、10/30/50 轮的固定权重测试与按码距分组的配对区间 · `arxiv:2607.28422` · [解码器换一颗芯片还能用吗？](QEC_CHIP_TRANSFER.md) · 相关任务：噪声与纠错

- [Learning to decode logical circuits](https://doi.org/10.1038/s43588-025-00897-4)。Zhou 等用 MCCD 解码含横向 CNOT 的逻辑电路，在模拟的镜像电路上比较不同深度的逻辑准确率与耗时。
  材料范围：正式版图 5、方法节和数据说明。图 5a、b 画含纠缠门的镜像电路在不同深度下的逻辑准确率。方法节和数据说明对训练深度的记载不同 · `arxiv:2504.16999`

- [Neural Syndrome Decoding Versus Minimum-Weight Matching: A Controlled Benchmark for Quantum Repetition Codes](https://ijsrcse.isroset.org/index.php/j/article/view/914)。按五轮重复码重训 MLP、LSTM、Transformer，对照匹配和常数预测，比较码距、输入表示、样本量、噪声偏移和单线程耗时。
  材料范围：全文 · `ijsrcse:914` · [实现登记](../directions/qec/PAPERS.md#neural-syndrome-decoding-versus-minimum-weight-matching-a-controlled-benchmark-for-quantum-repetition-codes) · [重复码的神经解码与最小权完美匹配](../directions/qec/REPETITION_NEURAL_COMPARISON.md)

- [Latency-Constrained Hardware-Aware Quantum Error Correction Co-Design with Adaptive Confidence-Gated Neural Decoding for the Rotated Surface Code](https://arxiv.org/abs/2607.05814v2)。用作者训练器在旋转表面码上训练 43 个模型。比较五档阈值、五个码距、六档噪声、八种批量及独立测试和教师一致率。
  材料范围：正文摘录 · `arxiv:2607.05814` · [实现登记](../directions/qec/PAPERS.md#latency-constrained-hardware-aware-quantum-error-correction-co-design-with-adaptive-confidence-gated-neural-decoding-for-the-rotated-surface-code) · [旋转表面码按置信度转交匹配解码](../directions/qec/CONFIDENCE_GATE_COMPARISON.md)

- [Quaternary Neural Belief Propagation Decoding of Quantum LDPC Codes with Overcomplete Check Matrices](https://doi.org/10.1109/ACCESS.2025.3539475)。按 2025 期刊版图 6–10 对照四种 GB 码和四种环面码。重训 9 个模型，复测作者 d=8 权重，比较整帧匹配和简并成功比例。
  材料范围：全文 · `arxiv:2308.08208` · [实现登记](../directions/qec/PAPERS.md#quaternary-neural-belief-propagation-decoding-of-quantum-ldpc-codes-with-overcomplete-check-matrices) · [冗余校验与四元神经置信传播解码](../directions/qec/MIAO_BP4_COMPARISON.md)

### 冷原子优化器

- [Reinforcement learning in cold atom experiments](https://www.nature.com/articles/s41467-024-52775-8)。用强化学习调节磁光阱（MOT）实验控制量，比较策略在冷原子实验中的表现。
  材料范围：正文摘录 · `https://www.nature.com/articles/s41467-024-52775-8` · [实现登记](../directions/control/PAPERS.md#reinforcement-learning-in-cold-atom-experiments) · [MOT 作者仿真与 DDPG 移植](../directions/control/COLD_ATOM_COMPARISON.md) · [磁光阱突变反馈与转冷时机](../directions/control/MOT_PAIRED_COMPARISON.md) · 相关任务：量子控制

- [Magnetic field regression using artificial neural networks for cold atom experiments](https://arxiv.org/abs/2305.18822)。用人工神经网络回归估计冷原子实验中的磁场，检索词包括磁场补偿和 ANN。
  材料范围：全文 · `arxiv:2305.18822` · [实现登记](../directions/control/PAPERS.md#magnetic-field-regression-using-artificial-neural-networks-for-cold-atom-experiments) · [静态磁场回归实现条件](../directions/control/MAGNETIC_REGRESSION_COMPARISON.md) · 相关任务：量子表征与态层析

- [Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments](https://arxiv.org/abs/2312.13397)。在冷原子实验中比较多种机器学习优化器，可查实验预算、目标及传统优化参照。
  材料范围：正文摘录 · `arxiv:2312.13397` · [实现登记](../directions/control/PAPERS.md#review-and-experimental-benchmarking-of-machine-learning-algorithms-for-efficient-optimization-of-cold-atom-experiments) · [冷原子优化器：论文与本地带噪对照](../directions/control/OPTIMIZER_BENCHMARK_COMPARISON.md) · 相关任务：AI 自动实验

- [Multiparameter optimisation of a magneto-optical trap using deep learning](https://doi.org/10.1038/s41467-018-06847-1)。Tranter 等用多个神经网络预测磁光阱压缩参数，以探测光透射为反馈，寻找高光学深度的原子团。实验将所得时序与人工调参作了比较。
  材料范围：图 1 画出探测与优化回路。图 2 对照人工压缩时序、网络找到的时序与两种方案的光学深度 · `arxiv:1805.00654` · 引用出处：[《Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments》arXiv:2312.13397v1 参考文献 〔25〕](https://arxiv.org/pdf/2312.13397v1#page=20)

- [Fast machine-learning online optimization of ultra-cold-atom experiments](https://doi.org/10.1038/srep25890)。Wigley 等把蒸发冷却装置当作黑箱。高斯过程根据各轮实验测得的代价和不确定度，选择下一组制备凝聚体的参数。
  材料范围：图 1 说明实验如何向学习器返回代价。图 2 展示 16 参数蒸发曲线优化，标明 Nelder–Mead 初始采样和随后学习器的作用。选读第 2 页的重复制备规则和第 4 页对图 2 收敛轮数的说明 · `arxiv:1507.04964` · [两篇蒸发冷却论文的实验轮数能直接比吗？](GPT_CROSS_PAPER_COMPARISON.md) · 引用出处：[《Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments》arXiv:2312.13397v1 参考文献 〔28〕](https://arxiv.org/pdf/2312.13397v1#page=20)

- [Applying machine learning optimization methods to the production of a quantum gas](https://doi.org/10.1088/2632-2153/ab6432)。Barker 等在同一套量子气体装置上比较三种优化器。读者可以对照各轮实验的代价，以及用各方法找到的参数制备出的凝聚体。
  材料范围：图 1 给出实验反馈回路。图 3 在四极阱与 TOP 阱蒸发阶段比较三种方法，插图列出所得凝聚体的原子数和温度。选读第 4.1 节与第 10 页脚注，区分训练序列、首次出现凝聚成分和优化收敛 · `arxiv:1908.08495` · [两篇蒸发冷却论文的实验轮数能直接比吗？](GPT_CROSS_PAPER_COMPARISON.md) · 引用出处：[《Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments》arXiv:2312.13397v1 参考文献 〔30〕](https://arxiv.org/pdf/2312.13397v1#page=21)

- [Machine Learning for Achieving Bose-Einstein Condensation of Thulium Atoms](https://doi.org/10.1103/PhysRevA.102.011302)。Davletov 等用高斯过程选择铥原子蒸发冷却的光束参数。冷却后的密度剖面同时出现热云和凝聚体成分。
  材料范围：图 1 说明高斯过程如何选择蒸发参数。图 2a 给出原子云图像、双峰拟合和热成分，可用来判读玻色–爱因斯坦凝聚 · `arxiv:2003.00346` · 引用出处：[《Review and experimental benchmarking of machine learning algorithms for efficient optimization of cold atom experiments》arXiv:2312.13397v1 参考文献 〔31〕](https://arxiv.org/pdf/2312.13397v1#page=21)

### 成像与读出

- [Creation of a tweezer array for cold atoms utilizing a generative neural network](https://arxiv.org/abs/2401.06014)。用生成神经网络求空间光调制器的相位全息图，产生冷原子光镊阵列。
  材料范围：正文摘录 · `arxiv:2401.06014` · [实现登记](../directions/imaging-readout/PAPERS.md#creation-of-a-tweezer-array-for-cold-atoms-utilizing-a-generative-neural-network) · [AI 全息图生成：参考实现、口径与原文对照](../directions/rearrangement/HOLOGRAM_AI_COMPARISON.md) · 相关任务：原子重排

- [Neural-Network-Assisted Bayesian Qubit Readout at the Single-Photon Level for Scalable Atomic Quantum Processors](https://journals.aps.org/prl/abstract/10.1103/y222-kfxl)。把神经网络与贝叶斯判别结合，从少量探测光子推断原子量子比特状态。
  材料范围：全文 · `https://journals.aps.org/prl/abstract/10.1103/y222-kfxl` · [实现登记](../directions/imaging-readout/PAPERS.md#neural-network-assisted-bayesian-qubit-readout-at-the-single-photon-level-for-scalable-atomic-quantum-processors) · [神经网络辅助贝叶斯读出](../directions/imaging-readout/BAYESIAN_READOUT_COMPARISON.md) · [原子阵列拍得很暗，联网 GPT 会漏掉哪些论文？](GPT_LOW_CLUE_COMPARISON.md)

- [Qubit Readout Discrimination through Fuzzy Clustering](https://doi.org/10.1145/3847660)。用模糊聚类判别量子比特读出信号，比较聚类中心和数据标注条件。
  材料范围：仅摘要 · `doi:10.1145/3847660` · [实现登记](../directions/imaging-readout/PAPERS.md#qubit-readout-discrimination-through-fuzzy-clustering) · [模糊聚类读出实现条件](../directions/imaging-readout/FUZZY_READOUT_COMPARISON.md)

- [Quantum Data Processing Unit for Neutral-Atom Quantum Computers](https://arxiv.org/abs/2611.17652)。QDPU 在 FPGA 上做中性原子占据与重排。匹配滤波读出、学习式 qLDPC 内核和 GraphMP 排序各有自己的时延口径。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.17652` · 相关任务：神经解码、原子重排

- [Compute Before You Digitize: ADC-less Mixed-Signal Processing for Scalable Cryogenic Qubit Readout](https://arxiv.org/abs/2611.23448)。DIRAC 为低温量子比特读出联合训练匹配滤波器和神经网络，结合混合信号处理比较读出保真度与能耗。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.23448`

- [Confidence-Aware Discriminative Readout of Neutral-Atom Arrays](https://arxiv.org/abs/2611.30421)。用逻辑回归判别中性原子占据，利用置信度控制误报并研究擦除与阵列组装。
  材料范围：已读 v1 的图 4、表 C1–C2、附录 B.3 与图 5、式 (10)，核对低光子数下的逐格判别和擦除后的残余错误 · `arxiv:2611.30421` · [原子阵列拍得很暗，联网 GPT 会漏掉哪些论文？](GPT_LOW_CLUE_COMPARISON.md) · 相关任务：原子重排

- [Data-driven signal-idler discrimination for faster qubit readout with a traveling-wave parametric amplifier](https://arxiv.org/abs/2611.39023)。把 signal 与 idler 两路读出联合做四维线性判别分析 LDA，比较达到给定保真度所需积分时间。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.39023`

### 里德堡控制

- [Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning](https://arxiv.org/abs/2605.04628)。增量更新的深度强化学习优化里德堡门脉冲，原文门保真度与本地约束见对照。
  材料范围：正文摘录 · `arxiv:2605.04628` · [实现登记](../directions/control/PAPERS.md#intelligent-optimal-control-of-rydberg-gates-with-incremental-update-deep-reinforcement-learning) · [里德堡 CNOT：IU/TU 参考实现与论文对照](../directions/control/RYDBERG_CONTROL_COMPARISON.md) · 相关任务：量子控制

- [Digital-analog quantum genetic algorithm using Rydberg-atom arrays](https://doi.org/10.1103/physreva.110.042603)。Llenas 与 Lamata 在里德堡阵列模拟器上用遗传算法选择局域量子门和全局驱动，寻找能估算分子基态能量的电路。
  材料范围：图 1 是搜索流程。图 8、9 将核间距 1.5 Å 时 LiH 的六比特电路与实现它的激光脉冲一一对照。第 12 页参考文献 [15] 引用 Lu 等的量子学习研究 · `arxiv:2407.09308` · 引用出处：[《Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning》arXiv:2605.04628v1 参考文献 〔28〕](https://arxiv.org/pdf/2605.04628v1#page=14) · 相关任务：编译

### 量子控制

- [Deep Reinforcement Learning for Individual Atomic Control and Cooling](https://arxiv.org/abs/2606.30765)。深度强化学习从连续监测的腔透射信号选择反馈动作，使腔中的单原子运动冷却。
  材料范围：正文摘录 · `arxiv:2606.30765` · [实现登记](../directions/control/PAPERS.md#deep-reinforcement-learning-for-individual-atomic-control-and-cooling) · [单原子腔冷却作者仿真对照](../directions/control/CAVITY_COMPARISON.md)

- [Neural-network-based design and implementation of fast and robust quantum gates](https://doi.org/10.1103/4zzl-qbsf)。用连续时间神经网络设计快速、抗扰的量子门控制脉冲。
  材料范围：正文摘录 · `doi:10.1103/4zzl-qbsf` · [实现登记](../directions/control/PAPERS.md#neural-network-based-design-and-implementation-of-fast-and-robust-quantum-gates) · [鲁棒量子门两能级训练](../directions/control/ROBUST_GATE_COMPARISON.md) · [神经脉冲的连续抗失谐区间](../directions/control/ROBUST_QUTRIT_COMPARISON.md)

- [Resource‐Aware Quantum Control Under Noise: Deterministic Protocols and Deep Reinforcement Learning](https://doi.org/10.1002/qute.70483)。在噪声与控制资源限制下比较深度强化学习和确定性控制协议。
  材料范围：仅摘要 · `doi:10.1002/qute.70483` · [实现登记](../directions/control/PAPERS.md#resourceaware-quantum-control-under-noise-deterministic-protocols-and-deep-reinforcement-learning) · [资源约束量子控制实现条件](../directions/control/RESOURCE_AWARE_COMPARISON.md)

- [Fast machine learning for quantum control of microwave qudits on edge hardware](https://doi.org/10.1007/s42484-026-00455-9)。神经网络快速预测微波多能级 qudit 控制参数，区分推理时延与实现量子门的效果。
  材料范围：预印本全文 · `doi:10.1007/s42484-026-00455-9` · [实现登记](../directions/control/PAPERS.md#fast-machine-learning-for-quantum-control-of-microwave-qudits-on-edge-hardware) · [微波 qudit SNAP 控制对照](../directions/control/QUDIT_SNAP_COMPARISON.md) · [Sanders 初版的五专家教师、蒸馏与量化](../directions/control/SNAP_STUDENT_COMPARISON.md) · [Sanders 初版的 SNAP 门误差与量化位宽](../directions/control/SNAP_SEEDS_COMPARISON.md)

- [High-fidelity quantum gate learning via physics-informed neural networks](https://arxiv.org/abs/2611.03851)。用物理信息神经网络 PINN 学习高保真量子门的控制脉冲。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.03851`

- [High-precision measurement of level leakage via intelligent coherent control](https://arxiv.org/abs/2611.15031)。用深度 Q 网络 DQN 选择相干控制脉冲，测量量子系统向计算子空间外的泄漏。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.15031` · 相关任务：量子表征与态层析

- [Hybrid Remez-Chebyshev FFNN-VMC framework for adiabatic gauge potentials](https://arxiv.org/abs/2612.01471)。反绝热态制备将 Remez–Chebyshev 滤波与神经量子态结合，研究泄漏界、近似误差和有限尺寸测试。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2612.01471`

### 原子重排

- [AI-Enabled Rapid Assembly of Thousands of Defect-Free Neutral Atom Arrays with Constant-time-overhead](https://arxiv.org/abs/2412.14647)。AI 全息计算配合并行搬运组装中性原子阵列，分别看计算开销与实验搬运时间。
  材料范围：正文摘录 · `arxiv:2412.14647` · [实现登记](../directions/rearrangement/PAPERS.md#ai-enabled-rapid-assembly-of-thousands-of-defect-free-neutral-atom-arrays-with-constant-time-overhead) · [AI 全息图生成：参考实现、口径与原文对照](../directions/rearrangement/HOLOGRAM_AI_COMPARISON.md) · 相关任务：成像与读出

- [Towards Real-Time Neutral Atom Array Assembly via Unsupervised Hologram Generation and Path Optimization](https://ojs.aaai.org/index.php/AAAI/article/view/39967)。Fourier U-Net 无监督生成全息图，并与路径优化结合组装目标原子阵列。
  材料范围：正文摘录 · `https://ojs.aaai.org/index.php/AAAI/article/view/39967` · [实现登记](../directions/rearrangement/PAPERS.md#towards-real-time-neutral-atom-array-assembly-via-unsupervised-hologram-generation-and-path-optimization) · [AAAI 2026：两阶段原子匹配](../directions/rearrangement/MINIMAX_COMPARISON.md) · [生成网络光镊阵列实现条件](../directions/imaging-readout/UNET_TWEEZERS_COMPARISON.md) · 相关任务：成像与读出

- [An Algorithm for Fast Assembling Large-Scale Defect-Free Atom Arrays](https://arxiv.org/abs/2604.08669)。用图神经网络 GNN 与拍卖指派算法为大规模原子阵列规划搬运。
  材料范围：正文摘录 · `arxiv:2604.08669` · [实现登记](../directions/rearrangement/PAPERS.md#an-algorithm-for-fast-assembling-large-scale-defect-free-atom-arrays) · [大规模快速组装实现条件](../directions/rearrangement/FAST_ASSEMBLY_COMPARISON.md)

- [Machine learning-enhanced optical tweezers for defect-free rearrangement](https://arxiv.org/abs/2401.04893)。训练 PPO 强化学习策略决定光镊原子重排动作，按初始占据和目标阵列评估。
  材料范围：正文摘录 · `arxiv:2401.04893` · [实现登记](../directions/rearrangement/PAPERS.md#machine-learning-enhanced-optical-tweezers-for-defect-free-rearrangement) · [PPO 方法与原文结果对照](../directions/rearrangement/PPO_METHOD_COMPARISON.md) · [50 位点 PPO 与均匀随机策略的搬运对照](../directions/rearrangement/PPO_POLICY_COMPARISON.md)

- [Rearrangement of Single Atoms by Solving Assignment Problems via Convolutional Neural Network](https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1)。卷积神经网络 CNN 学习原子到目标格点的指派，关联移动距离及指派可行性。
  材料范围：正文摘录 · `https://inspirehep.net/files/27f467c317b229764f23aa7a84dcbae1` · [实现登记](../directions/rearrangement/PAPERS.md#rearrangement-of-single-atoms-by-solving-assignment-problems-via-convolutional-neural-network) · [CNN 分配：参考实现、口径与原文对照](../directions/rearrangement/CNN_COMPARISON.md)

### 噪声与纠错

- [Reinforcement learning control of quantum error correction](https://www.nature.com/articles/s41586-026-10759-2)。在 Willow 纠错任务中用强化学习调校物理控制及解码参数。另有静态和漂移两种表面码控制仿真。解码器调参与神经解码是两类任务。
  材料范围：正文摘录 · `arxiv:2511.08493` · [实现登记](../directions/control/PAPERS.md#reinforcement-learning-control-of-quantum-error-correction) · [强化学习控制量子纠错时，跟踪漂移的收益能抵消探索代价吗？](../directions/qec/SIVAK_STIM_COMPARISON.md) · [RL 控制量子纠错：Qiskit 固定熵系数的漂移对照](../directions/qec/QEC_RL_STEERING_COMPARISON.md) · [强化学习控制量子纠错时，码距增大会拖慢学习吗？](../directions/qec/SIVAK_SCALING_COMPARISON.md) · [强化学习能否跨过表面码阈值，码距增大后还学得一样快吗？](../directions/qec/SIVAK_STATIC_COMPARISON.md) · [图 5b、5c 的独立仿真能重现哪些结果？](../directions/qec/SIVAK_THRESHOLD_COMPARISON.md) · [每门控制量固定时，图 5c 的学习速度随码距变化吗？](../directions/qec/SIVAK_SPEED_COMPARISON.md) · [换一组门灵敏度后，图 5c 的规模效应还在吗？](../directions/qec/SIVAK_SIZE_COMPARISON.md) · [局部电路相近时，更大的纠错系统学得慢吗？](../directions/qec/SIVAK_PRECISION_COMPARISON.md) · [图 5c 的规模效应对训练种子和理想参照有多敏感？](../directions/qec/SIVAK_SEEDS_COMPARISON.md) · [图 5c 的三个相近码距学得一样快吗？](../directions/qec/SIVAK_MATCHED_COMPARISON.md) · [图 5c 中理想参照与差分端点对规模比较的影响](../directions/qec/SIVAK_ENDPOINTS_COMPARISON.md) · [图 5c 的学习速度差异能和测量波动分开吗？](../directions/qec/SIVAK_DISPERSION_COMPARISON.md) · [图 5c 局部电路相同的门学得一样快吗？](../directions/qec/SIVAK_EMBEDDED_COMPARISON.md) · [Sivak 图 5c 的逐码距学习速度排序](../directions/qec/SIVAK_SPEED_ORDER_COMPARISON.md) · 相关任务：神经解码

- [Real-time noise adaptive quantum error correction by multi-agent learning](https://doi.org/10.1088/2058-9565/aebdc4)。用多智能体强化学习发现编码、综合征和恢复策略，结合 bandit 选择应对噪声漂移。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `doi:10.1088/2058-9565/aebdc4`

- [Reinforcement Learning Control of Information Erasure in Quantum Error Correction](https://arxiv.org/abs/2611.38575)。PPO 学习何时测综合征、擦除信息和执行纠错，在逻辑错误与热力学代价间取舍。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.38575`

- [Real-time quantum error correction beyond break-even](https://doi.org/10.1038/s41586-023-05782-6)。Sivak 等在超导腔实验中用近端策略优化（PPO）根据测得的奖励调节 45 个纠错参数。以同一腔内用零光子和单光子福克态编码的未纠错比特为参照，测得相干增益 2.27 ± 0.07。
  材料范围：图 2 说明实验怎样给纠错参数打分。图 3d 从平均信道保真度的衰减比较 GKP 逻辑比特、腔内物理比特与辅助比特。第 9 页参考文献 [41] 引用团队此前的控制仿真 · `arxiv:2211.09116` · [作者代码 · quantum-control-rl](https://github.com/v-sivak/quantum-control-rl/tree/5e66a08f7cd52ce78bfcb938915aabdaddbdbb2a) · 引用出处：[《Non-Markovian feedback for optimized quantum error correction》arXiv:2312.07391v2 参考文献 〔3〕](https://arxiv.org/pdf/2312.07391v2#page=5) · 相关任务：测量反馈与 GHZ

- [Discovering autonomous quantum error correction via deep reinforcement learning](https://doi.org/10.1103/rgy3-z928)。Yin 等在玻色振子模型中用两阶段课程学习训练 PPO，搜索码字和纠错算符。在含双光子损失的模型中找到由四光子和七光子福克态构成的编码。
  材料范围：图 4 说明两阶段训练。图 5c 比较 GRL、此前的 RL 编码、二项式编码、T4C 编码和盈亏平衡参照的保真度，分别画出单光子损失与含双光子损失的结果。参考文献 [53] 给出作者代码 · `arxiv:2511.12482` · [作者代码 · GRLcode](https://github.com/astarrf/GRLcode/tree/61a489281f8cfc1367625a07e121a50fb6cab169) · 引用出处：[《Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning》arXiv:2605.04628v1 参考文献 〔55〕](https://arxiv.org/pdf/2605.04628v1#page=15)

- [Optimizing Quantum Error Correction Codes with Reinforcement Learning](https://quantum-journal.org/papers/q-2019-12-16-215/)。表面码遇到偏置噪声，强化学习怎样改晶格才能用更少的数据比特达到目标逻辑错误率？比较相位翻转占主导、X/Z 等强和局部噪声热点。拆顶点增加 X 稳定子以检测 Z 错误，两个相邻格面易错时就近补 Z 检查。随机加比特与学习选位置的开销见图 6。
  材料范围：正式版图 2–3、6–9、11，第 5.1、5.2、6.1 节与附录 D 表 1。图 6a 比较同一 18 比特起点下随机与训练后达到目标所需的额外数据比特，均值约 20 与 5，图 7 的个例加了 4 个。图 9 画出两个缺陷格面附近的 Z 检查。图 11 对照已知擦除位置和普通 Z 翻转 · `arxiv:1812.08451` · [噪声变了，表面码的比特应该加在哪里？](NOISE_ADAPTED_SURFACE_CODES.md) · 引用出处：[《Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning》arXiv:2402.17761v1 参考文献 〔47〕](https://arxiv.org/pdf/2402.17761v1#page=17)

### 量子表征与态层析

- [Quantum parameter estimation with uncertainty quantification from continuous measurement data using neural network ensembles](https://doi.org/10.1088/1361-6455/aeb055)。用神经网络深度集成从连续测量记录估计量子系统参数，同时估计预测不确定性。
  材料范围：正文摘录 · `doi:10.1088/1361-6455/aeb055` · [实现登记](../directions/imaging-readout/PAPERS.md#quantum-parameter-estimation-with-uncertainty-quantification-from-continuous-measurement-data-using-neural-network-ensembles) · [连续测量集成估计对照](../directions/imaging-readout/ENSEMBLE_COMPARISON.md) · [五篇量子计算与 AI 论文的核心结论复核](AI_REVIEW_20261221.md) · 相关任务：测量反馈与 GHZ

- [Born-rule physics-informed spiking neural networks for shot-noise-aware quantum state tomography](https://link.springer.com/article/10.1007/s10489-026-07546-x)。BR-PISNN 按 Born 规则把每次测量建模为 Bernoulli 脉冲，用物理约束脉冲神经网络做量子态层析。在 2–5 比特上评估，能耗为运算模型估算。
  材料范围：本次核对出版社正式摘要，尚未逐节阅读全文 · `doi:10.1007/s10489-026-07546-x`

- [Experimental Observation of Error-Resilience Phase Transition on Superconducting Quantum Processor](https://arxiv.org/abs/2610.38148)。在 IBM 处理器的随机编码实验中，用高斯过程回归联合拟合三个序参量的有限尺寸标度，估计抗噪相变点。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2610.38148` · 相关任务：噪声与纠错

- [Adaptive Hamiltonian Identification via Quantum Reinforcement Learning under Non-Stationary Dynamics](https://arxiv.org/abs/2611.26241)。用带 GRU 记忆的量子强化学习跟踪漂移的哈密顿量参数，与量子图循环网络比较。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.26241`

- [Theory-Informed Quantum Error Mitigation for Shor Order Finding with Fourier Neural Operators](https://arxiv.org/abs/2611.32923)。用傅里叶神经算子 FNO 校正量子电路含噪输出分布，以分布误差和阶查找结果评估。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.32923`

- [Stationary points of sliced $\mathcal W_1$ tomography with neural quantum states: finite and infinite width for networks of Gaussian units with trainable centers](https://arxiv.org/abs/2611.40603)。用可训练中心的高斯神经量子态研究连续变量层析，分析切片 Wasserstein 损失的驻点与有限宽度误差。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.40603`

- [Measurement-Aligned Neural Quantum Tomography: Phase Identifiability and Structured-State Reconstruction](https://arxiv.org/abs/2611.41061)。用局部 Pauli 测量拟合神经量子态并识别 GHZ 相位，同时比较利用结构先验的直接估计。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.41061`

- [Scalable parameter estimation of open quantum systems using encoder-decoder architectures](https://arxiv.org/abs/2612.03352)。用编码器–解码器从稀疏动力学时间序列估计开放量子系统的哈密顿量与耗散参数。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2612.03352`

- [Using Deep Learning to Understand and Mitigate the Qubit Noise Environment](https://doi.org/10.1103/prxquantum.2.010316)。Wise 等训练长短期记忆网络（LSTM），由动态解耦下的相干衰减曲线估计噪声功率谱，并在留出的模拟样本上与 δ 函数近似比较。
  材料范围：图 2 给出 LSTM 的输入与输出。图 3 比较三类噪声谱在留出样本上的预测误差分布，并给出两种方法的预测谱实例。同页表 I 中，洛伦兹谱的平均误差分别为神经网络 0.39%、δ 函数近似 28.4% · `arxiv:2005.01144` · 引用出处：[《Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning》arXiv:2605.04628v1 参考文献 〔42〕](https://arxiv.org/pdf/2605.04628v1#page=14) · 相关任务：噪声与纠错

### 编译

- [Reinforcement learning for ion shuttling on trapped-ion quantum computers](https://doi.org/10.1103/b7ck-8wh4)。RLIonS 用强化学习为离子阱量子计算机安排离子输运。
  材料范围：正文摘录 · `doi:10.1103/b7ck-8wh4` · [实现登记](../directions/compilation/PAPERS.md#reinforcement-learning-for-ion-shuttling-on-trapped-ion-quantum-computers) · [RLIonS 作者结果表重算](../directions/compilation/RLIONS_COMPARISON.md) · 相关任务：量子控制

- [Reinforcement learning for adaptive composition of quantum circuit optimisation passes](https://doi.org/10.1088/2632-2153/aeb2a2)。用强化学习按输入电路选择编译优化 pass 的执行顺序。
  材料范围：正文摘录 · `doi:10.1088/2632-2153/aeb2a2` · [实现登记](../directions/compilation/PAPERS.md#reinforcement-learning-for-adaptive-composition-of-quantum-circuit-optimisation-passes) · [自适应量子电路编译：论文与参考实现](../directions/compilation/ADAPTIVE_COMPILATION_COMPARISON.md)

- [Qubrio: High-Performance Quantum Compilation via Multi-Agent LLM Collaboration](https://arxiv.org/abs/2611.02269)。Qubrio 让多个大语言模型智能体协作搜索量子电路编译方案。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.02269`

- [Agentic AI for Discovering Fault-Tolerant Quantum Circuits](https://arxiv.org/abs/2611.18504)。用智能体生成制备容错逻辑态的程序，并枚举故障。七比特逻辑零态的对照同时包括手工线路、强化学习线路和本文生成的线路。
  材料范围：选读 v1 表 I–III、图 3–5、6a、式 (1)、(3) 和附录 B、D.4，以及 v2 表 I–III、图 2–8、式 (2)–(3) 和附录 B、D。按图 3a 和图 4 对齐搜索代数、选优顺序与模型分档，按图 7–8 核对笔记。用 Bravyi 等式 (16) 与表 7 定义 gross 码的独立逻辑基。表 I 的 CSS 计算基态只查 X 残差，五比特完美码查完整 Pauli。silent₁ 统计未报警且残差超重的单故障种类。表 II 的 Reed–Muller 逻辑 H 分别查 X、Z 分量，距离二立方码查零综合征的静默逻辑错误。表 III 双向转换查联合 Pauli 重量 · `arxiv:2611.18504` · [Lahiri 与 Marquardt 表 III 的双向纠错码转换](../directions/qec/LAHIRI_CODE_SWITCH_COMPARISON.md) · [Lahiri 与 Marquardt 的工具搜索和容错电路](../directions/qec/LAHIRI_TOOLS_COMPARISON.md) · 相关任务：噪声与纠错

- [CREST: A Hardware-Aware GNN-Based Framework for High-Fidelity and Robust Superconducting Quantum Compilation](https://arxiv.org/abs/2611.24886)。CREST 用图神经网络 GNN 结合校准数据，为电路选择超导处理器上的执行区域。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.24886`

- [Reducing RSA-2048 Factoring Resources Below One Billion Toffolis via LLM-Driven Verifiable Quantum Compilation](https://arxiv.org/abs/2611.31158)。让大语言模型辅助生成量子算术电路，配合独立验证与资源计数评估编译结果。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.31158`

- [Multimodal Generative Quantum Circuit Optimization with Verifier-Guided Reinforcement Learning](https://arxiv.org/abs/2611.35822)。用验证器引导强化学习优化量子电路，分别看等价性、门数及课程学习的泛化范围。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.35822`

- [Curriculum Learning-Based Agent for Approximate Quantum State Preparation](https://arxiv.org/abs/2612.05973)。用课程学习和 PPO 逐门构造近似态制备电路，在目标保真度和门数之间取舍。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2612.05973` · 相关任务：量子控制

- [Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning](https://doi.org/10.1103/gqpr-dgz7)。Zen 等用强化学习在稳定子仿真中搜索带旗标辅助比特的逻辑态制备电路，分别指定全连接和二维芯片布局允许的量子门。
  材料范围：选读 v1 图 5a、c、d（分步搜索与 Goto 线路对照）、表 I（门数与辅助比特）和图 7。图 7a–d 画出全连接、Sycamore 和 IBMQ Tokyo 连通性约束下找到的电路。图 7e、f 比较这些电路在模拟噪声下的接受率与逻辑错误率。参考文献 [96] 给出作者代码 · `arxiv:2402.17761` · [Zen 图 21 七比特 Steane 码的连通性对照](../directions/qec/ZEN_STEANE_CONNECTIVITY_COMPARISON.md) · [五篇量子计算与 AI 论文的核心结论复核](AI_REVIEW_20261221.md) · [作者代码 · rlftqc](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a) · 引用出处：[《Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning》arXiv:2605.04628v1 参考文献 〔39〕](https://arxiv.org/pdf/2605.04628v1#page=14) · 引用出处：[《Agentic AI for Discovering Fault-Tolerant Quantum Circuits》arXiv:2611.18504v1 参考文献 〔13〕](https://arxiv.org/html/2611.18504v1#bib.bib13)（枚举 Zen 作者代码中 7_3 线路的单故障，见[v1 表 I，7_3 行](https://arxiv.org/html/2611.18504v1#S2.T1)） · 相关任务：噪声与纠错

### 测量反馈与 GHZ

- [Experiment-compatible measurement-feedback quantum state preparation with reinforcement learning](https://doi.org/10.1088/0256-307x/43/11/110602)。用 PPO 根据连续测量结果选择反馈动作，研究 GHZ 和 Bose–Hubbard 态制备。
  材料范围：全文与补充材料 · `doi:10.1088/0256-307x/43/11/110602` · [实现登记](../directions/control/PAPERS.md#experiment-compatible-measurement-feedback-quantum-state-preparation-with-reinforcement-learning) · [测量反馈态制备对照](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md) · [测量反馈与 GHZ：初态停滞的机制与限制](MEASUREMENT_FEEDBACK_GHZ.md) · [GHZ4 固定恢复策略的读数历史](../directions/control/GHZ_HISTORY_COMPARISON.md) · [Nie 等图 3a 的循环 PPO 反馈对照](../directions/control/GHZ_POLICY_COMPARISON.md) · 相关任务：量子控制

- [Quantum feedback control with a transformer neural network architecture](https://arxiv.org/html/2411.19253v2)。Transformer 根据测量历史选择量子反馈动作，含非马尔可夫环境和多体任务。
  材料范围：正文及附录A–E相关内容：TLS监督反馈、非马尔可夫历史、多体IR-DT，Fig.2/3及Tables 1/2。v1不含同样的多体任务；训练数据需索取，任务预算与公开脚本尚未完整对应 · `transformer-feedback-v2` · [Transformer 测量反馈：学习控制历史，也要分清训练目标](TRANSFORMER_FEEDBACK.md) · 相关任务：量子控制

- [Preparing Quantum States by Measurement-feedback Control with Bayesian Optimization](https://arxiv.org/abs/2212.02336v2)。Wu、Yao、Zhang 用贝叶斯优化选测量与反馈算符参数，制备 Bose–Hubbard 低能态。本地报告记录了固定反馈参照及参数扫描。
  材料范围：核对 v2 摘要和已有测量反馈对照报告。报告中的固定反馈和扫描未复现原文的贝叶斯优化预算 · `arxiv:2212.02336` · [测量反馈态制备对照](../directions/control/MEASUREMENT_FEEDBACK_COMPARISON.md) · 相关任务：量子控制

- [Non-Markovian feedback for optimized quantum error correction](https://doi.org/10.1103/PhysRevLett.134.020601)。Puviani 等让循环神经网络记住历次辅助比特读数，给出后续 GKP 纠错门的参数，在有耗散的腔振子模型中评估逻辑态寿命。
  材料范围：图 1、2 说明辅助比特测量、网络记忆与后续纠错门的顺序。图 3 比较逻辑态寿命。引用这篇论文的 Transformer 工作使用了早期题名，两版共用 arXiv:2312.07391。第 5、6 页参考文献 [3]、[54] 分别指向超导腔纠错实验和控制仿真 · `arxiv:2312.07391` · 引用出处：[《Quantum feedback control with a transformer neural network architecture》arXiv:2411.19253v2 参考文献 〔2〕](https://arxiv.org/pdf/2411.19253v2#page=5) · 相关任务：噪声与纠错

- [Reinforcement Learning with Neural Networks for Quantum Feedback](https://doi.org/10.1103/PhysRevX.8.031084)。Fösel 等在小规模量子存储模型上用可恢复的量子信息构造奖励。先让能看模拟状态的网络学习策略，再让循环网络根据测量记录选择操作。
  材料范围：正式版图 1 给出存储任务、可选控制和测量。图 2 对照训练时可见量子演化的网络与实际策略所用的循环网络 · `arxiv:1802.05267` · 引用出处：[《Quantum feedback control with a transformer neural network architecture》arXiv:2411.19253v2 参考文献 〔5〕](https://arxiv.org/pdf/2411.19253v2#page=6) · 相关任务：噪声与纠错

- [Deep Reinforcement Learning Control of Quantum Cartpoles](https://doi.org/10.1103/PhysRevLett.125.100401)。Wang 等模拟连续位置测量下的量子倒立摆与振子，比较深度强化学习和反馈控制基线。稳定任务看失稳前的时间，冷却任务看平均激发数。
  材料范围：图 1 定义稳定与冷却任务，图 2 给出四次势下的波函数、控制效果和比较结果。正文讨论线性二次高斯控制（LQG）的适用条件 · `arxiv:1910.09200` · 引用出处：[《Quantum feedback control with a transformer neural network architecture》arXiv:2411.19253v2 参考文献 〔6〕](https://arxiv.org/pdf/2411.19253v2#page=6) · 相关任务：量子控制

- [Realizing a deep reinforcement learning agent for real-time quantum feedback](https://doi.org/10.1038/s41467-023-42901-3)。Reuer 等让 FPGA 上的强化学习策略根据超导量子比特的读出选择操作或停止。实验将初始化错误率和平均循环次数与固定阈值策略作对照。
  材料范围：选读作者 v1 的图 2、3。图 2 给出决策回路，图 3d 画出初始化错误率随平均循环次数的变化。第 13 页参考文献 [30] 引用振子态制备仿真 · `arxiv:2210.16715` · 引用出处：[《Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning》arXiv:2605.04628v1 参考文献 〔88〕](https://arxiv.org/pdf/2605.04628v1#page=16) · 引用出处：[《Quantum feedback control with a transformer neural network architecture》arXiv:2411.19253v2 参考文献 〔8〕](https://arxiv.org/pdf/2411.19253v2#page=6) · 相关任务：量子控制

- [Model-Free Quantum Control with Reinforcement Learning](https://doi.org/10.1103/physrevx.12.011059)。Sivak 等用强化学习训练控制器，根据辅助比特的测量结果选择下一步操作，在振子模拟中制备目标量子态。
  材料范围：图 1 说明测量、控制器与奖励的关系。图 5 模拟有限时长 SNAP 门制备三光子福克态，先将按理想门训练的开环方案用于有限时长门，再与直接在有限时长门下训练的测量反馈策略比较。参考文献 [47] 给出作者代码 · `arxiv:2104.14539` · [作者代码 · quantum-control-rl](https://github.com/v-sivak/quantum-control-rl/tree/5e66a08f7cd52ce78bfcb938915aabdaddbdbb2a) · 引用出处：[《Intelligent Optimal Control of Rydberg Gates with Incremental-Update Deep Reinforcement Learning》arXiv:2605.04628v1 参考文献 〔38〕](https://arxiv.org/pdf/2605.04628v1#page=14) · 引用出处：[《Non-Markovian feedback for optimized quantum error correction》arXiv:2312.07391v2 参考文献 〔54〕](https://arxiv.org/pdf/2312.07391v2#page=6) · 引用出处：[《Realizing a deep reinforcement learning agent for real-time quantum feedback》arXiv:2210.16715v1 参考文献 〔30〕](https://arxiv.org/pdf/2210.16715v1#page=13) · 引用出处：[《Real-time quantum error correction beyond break-even》arXiv:2211.09116v1 参考文献 〔41〕](https://arxiv.org/pdf/2211.09116v1#page=9) · 相关任务：量子控制

### AI 自动实验

- [Collaborative AI agents for autonomous experimental research with solid-state quantum spins](https://arxiv.org/abs/2610.40589)。多个 AI 智能体在固态量子自旋实验中协作，选择实验、解释测量并修改后续协议。
  材料范围：作者仓库 docs/paper.md、README、running.md 与两个离线 dry-run 场景；论文正文未取得全文。机制：PI 拒绝整批、manager 修订/重设计、设计先于采集、漂移后修订协议 · `arxiv:2610.40589` · [自动实验论文的仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md)

- [AI Scientist Discovered Robust Quantum Control](https://arxiv.org/abs/2611.21765)。QORA 多智能体在金刚石 NV 自旋系综上搜索与校准鲁棒脉冲序列，通过实验测量相干时间。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.21765` · 相关任务：量子控制

- [Cqlib: A High-Performance Software Stack for Quantum Computing](https://arxiv.org/abs/2611.29983)。Cqlib 的 Skills 和 MCP 接口支持智能体生成量子程序、调用后端并按结果迭代。软件栈基准与智能体效果要分别解读。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.29983` · 相关任务：编译

- [Agent-Based Autonomous Calibration and Control of a Neutral-Atom Quantum Processor](https://arxiv.org/abs/2611.36787)。智能体参与中性原子处理器的校准与控制，覆盖单比特门、里德堡光束对准和双比特门优化。
  材料范围：选读 v1 正文第 4–5 页、图 3b 与补充材料 S3–S4。图中按智能体执行计数，作者讨论了缺少人工操作计时对照的限制 · `arxiv:2611.36787` · [遇到还没整理过的问题，知识库能帮联网 GPT 多答对多少？](GPT_NEW_QUESTIONS.md) · 相关任务：里德堡控制

- [qibocal-mcp: connecting LLM agents to an open-source calibration framework for superconducting qubits](https://arxiv.org/abs/2612.01515)。qibocal-mcp 让 LLM 智能体调用超导量子比特校准流程，记录操作员监督下的重校和故障诊断案例。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2612.01515`

- [Fully autonomous tuning of a spin qubit](https://www.nature.com/articles/s41928-025-01562-4)。全自动自旋量子比特调参，用候选搜索树、贝叶斯优化和 CNN 从器件测量推进到 Rabi 振荡。
  材料范围：正式版方法、性能、讨论、Table 1 与 Extended Data Fig. 5；正式版与 arXiv:2402.03931 首版分开。另读 PMC13035472 全文及附件列表，仅列补充 PDF，未列独立 Source Data。对照归档的指定拟合及全部计时，保留正式表行与 GUID、补测选择和计时边界未对齐的部分。ED5 上排仿真、下排实测；仍未找到对应生成模型、完整参数和原始数组。Rabi 振荡不是门保真度 · `autonomous-spin-tuning-paper` · [自旋量子比特全自动调参：从零栅压到 Rabi 振荡](AUTONOMOUS_SPIN_TUNING.md) · [作者代码 · fully-autonomous-tuning：作者多阶段调参流水线](https://github.com/oxquantum-repo/fully-autonomous-tuning/tree/ea95449327b9e1843d349753211549865055b3e9) · 相关任务：冷原子优化器

- [Machine learning enables completely automatic tuning of a quantum device faster than human experts](https://www.nature.com/articles/s41467-020-17835-9)。跨器件自动调参如何复用同一套算法？换一块芯片，重新测量栅压与电流，用高斯过程找导通边界，经库仑峰和蜂窝图筛选完成双量子点粗调。第二台器件有一个栅极漏电，固定 V6 后用七个栅压搜索。
  材料范围：期刊正式版图 2–5、7、Device tuning 及数据与代码说明。图 5 对两台同栅极设计器件估计取得双量子点电流图的期望耗时，后验中位数分别为 2.8 和 1.1 小时。补表 1 给出每台五次运行的计时与三人判图计数 · `arxiv:2001.02589` · [换一台器件，自动调参还有效吗？](CROSS_DEVICE_DOT_TUNING.md) · [作者代码 · Tuning_old · 原实验主脚本](https://github.com/oxquantum-repo/Tuning_old/blob/v1.0.1/test_sampling_gpc.py) · [作者代码 · AutoDot · 重构版与模拟器件示例](https://github.com/oxquantum-repo/AutoDot/tree/v1.0.1) · 引用出处：[《Fully autonomous tuning of a spin qubit》正式版参考文献 〔21〕](https://www.nature.com/articles/s41928-025-01562-4#ref-CR21)

- [Automating quantum computing laboratory experiments with an agent-based AI framework](https://doi.org/10.1016/j.patter.2025.101372)。k-agents 用语言模型智能体把自然语言实验计划转换为可执行的量子实验步骤并判断结果。
  材料范围：通过正式 PDF 与 Europe PMC XML 阅读正文。翻译 AST 基准、合成图判断与真实设备演示分别解释；GHZ 演示不是本地连续测量反馈任务。未调用模型 API · `k-agents-paper` · [k-agents：用已有实验能力组织自动实验](K_AGENTS_LAB_AUTOMATION.md) · [作者代码 · k_agents：Patterns 论文归档执行器](https://github.com/EvoEvolver/k_agents/tree/50f7bf603906b785a3053dda090d18dd709ae8da) · [作者代码 · LeeQ：Patterns 论文归档与自动实验基准](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497)

- [Deep reinforcement learning for efficient measurement of quantum devices](https://www.nature.com/articles/s41534-021-00434-x)。深度强化学习决定量子点栅压图的下一个采样位置，以较少测量寻找偏压三角形。
  材料范围：正文 pp. 1–8、Fig. 1–5；区分在线设备实验和原测量图离线回放，分位数与块数不能改写为置信区间和时间。未取得补充全文或重算图表 · `active-quantum-measurement-paper` · [DRL 主动测量：用较少采集找到量子点目标区域](ACTIVE_QUANTUM_MEASUREMENT.md) · [作者代码 · drl_for_quantum_measurement：作者主动测量实现](https://github.com/oxquantum-repo/drl_for_quantum_measurement/tree/a02a8f3a7c5b40458f440a63355932409c66921c) · 相关任务：成像与读出

- [Agentic AI for Scientific Reasoning in Autonomous Quantum Sensing Experiments](https://arxiv.org/abs/2607.25145)。Isogawa 等用 NV 色心实验中的五个 Ramsey 检查点和 96 条 pODMR 谱评估校准偏差与共振误报。
  材料范围：全文与补充材料 · `arxiv:2607.25145` · [实现登记](../directions/control/PAPERS.md#agentic-ai-for-scientific-reasoning-in-autonomous-quantum-sensing-experiments) · [NV 量子传感智能体能发现校准偏差，也能认出没有共振的谱吗？](../directions/control/NV_SENSING_COMPARISON.md)

- [Automated Discovery of Non-local Photonic Gates](https://arxiv.org/abs/2511.04648v1)。用 PyTheus 和独立枚举计算图 1–4 的传态、交换、受控加法和三光子门，检验延后筛选的适用条件。
  材料范围：预印本全文 · `arxiv:2511.04648` · [实现登记](../directions/control/PAPERS.md#automated-discovery-of-non-local-photonic-gates) · [Arlt 等的非局域光子门与延后符合计数](../directions/control/NONLOCAL_GATES_COMPARISON.md)

### 量子机器学习

![单量子比特分类示意。输入和可调角度控制测得 1 的概率，按阈值给出预测。](assets/quantum-classification.svg)

图中是一个教学算例。训练时可以用带标签的样本调整 θ，预测时固定 θ。下列论文还涉及生成、校准、时序与分割，各篇的任务和材料范围见条目。

- [Beauty and charm jet identification with end-to-end training on a superconducting quantum processor](https://arxiv.org/abs/2611.16607)。在超导处理器上端到端训练量子模型识别重味喷注，用于查量子机器学习的分类应用。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.16607`

- [Generative Models using Multi-layer Quantum Extreme Learning Machines](https://arxiv.org/abs/2611.20139)。用多层量子极限学习机（quantum extreme learning machine）构造生成模型。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.20139`

- [Restoring quantum neural network trainability through reusable calibration](https://arxiv.org/abs/2611.21748)。用可复用的参考电路校准恢复含噪量子神经网络 QNN 的可训练性，比较特征、导数和分类效果。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.21748`

- [Topological Quantum Reservoir Computing](https://arxiv.org/abs/2611.24013)。拓扑量子储备池计算（quantum reservoir computing）利用可访问的边界存储处理时间序列。
  材料范围：已读摘要与 v1 第 6 页参考文献 [10]、[11]、[21]。方法与结果的归类依据摘要 · `arxiv:2611.24013`

- [Quantum-Enhanced RainNet: A Hybrid Quantum-Classical Framework for Pixel-Level Segmentation of Hourly Heavy-Rainfall Events](https://arxiv.org/abs/2612.00839)。RainNet 结合量子和经典模块做强降雨像素分割，区分模拟评估与量子处理器推理。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2612.00839`

- [Harnessing Disordered-Ensemble Quantum Dynamics for Machine Learning](https://doi.org/10.1103/PhysRevApplied.8.024030)。Fujii 与 Nakajima 将输入逐步写入一个自旋，从多体动力学中取得可观测量，仅训练线性读出，在数值模拟中完成计时与非线性时序任务。
  材料范围：图 1 说明输入、储备池与线性读出的连接。图 4a、b 对照六量子比特模型在计时任务和 NARMA 任务上的预测与目标。第 II、III、IV 节给出读出、自旋模型和容量公式。图 5 三栏已逐点对照 · `arxiv:1602.08159` · [Fujii 与 Nakajima 图 5 的短时记忆、奇偶校验与总容量](../directions/control/FUJII_RESERVOIR_COMPARISON.md) · [五篇量子计算与 AI 论文的核心结论复核](AI_REVIEW_20261221.md) · 引用出处：[《Topological Quantum Reservoir Computing》arXiv:2611.24013v1 参考文献 〔10〕](https://arxiv.org/pdf/2611.24013v1#page=6)

- [Boosting computational power through spatial multiplexing in quantum reservoir computing](https://doi.org/10.1103/PhysRevApplied.11.034021)。Nakajima 等模拟多个独立自旋储备池，把各池的观测量交给同一个线性读出。空间复用让作者可以比较储备池数量、记忆容量和预测误差。
  材料范围：图 1 说明如何共享输入并合并观测。图 3 比较不同复用数下的记忆函数与容量，图 5 比较 NARMA 预测误差 · `arxiv:1803.04574` · 引用出处：[《Topological Quantum Reservoir Computing》arXiv:2611.24013v1 参考文献 〔11〕](https://arxiv.org/pdf/2611.24013v1#page=6)

- [Quantum Reservoir Computing Using Arrays of Rydberg Atoms](https://doi.org/10.1103/PRXQuantum.3.030325)。Araiza Bravo 等用里德堡原子阵列表示循环网络的节点与耦合，数值研究如何整合有噪声的输入，在两种刺激之间作选择。
  材料范围：正式版图 5 说明抑制节点的编码，图 6 对照两路刺激强度差与选择概率。图中的里德堡储备池结果来自数值模拟 · `arxiv:2111.10956` · 引用出处：[《Topological Quantum Reservoir Computing》arXiv:2611.24013v1 参考文献 〔21〕](https://arxiv.org/pdf/2611.24013v1#page=6)

- [Digital–analog quantum learning on Rydberg atom arrays](https://doi.org/10.1088/2058-9565/ad9177)。Lu 等模拟里德堡阵列，把局域数字门与全局模拟演化结合，用于手写数字分类和量子相边界识别。
  材料范围：图 2 画出数模混合电路。图 4、5 给出八比特手写数字分类流程，以及各电路深度和演化时间下的无噪训练、无噪测试与有噪测试准确率。作者报告在演化时间约 0.25 微秒的最优区域，加入所建模的噪声后，测试准确率与无噪结果相差约一个百分点以内 · `arxiv:2401.02940` · 引用出处：[《Digital-analog quantum genetic algorithm using Rydberg-atom arrays》arXiv:2407.09308v1 参考文献 〔15〕](https://arxiv.org/pdf/2407.09308v1#page=12) · 相关任务：里德堡控制

- [Implementing a distance-based classifier with a quantum interference circuit](https://doi.org/10.1209/0295-5075/119/60002)。用干涉后的条件概率分类，比较 Iris 和同心圆在二阶特征映射前后的错误率。
  材料范围：正文摘录 · `arxiv:1703.10793` · [实现登记](../directions/control/PAPERS.md#implementing-a-distance-based-classifier-with-a-quantum-interference-circuit) · [Schuld 等表 2 的二阶映射与所有随机划分的平均错误率](../directions/control/SCHULD_POPULATION_COMPARISON.md) · [Schuld 等的量子干涉分类器与 Iris 二阶映射](../directions/control/SCHULD_IRIS_COMPARISON.md) · [Schuld 等人的量子干涉分类器仿真](comparisons/quantum-interference-classifier/README.md)

- [The effect of data encoding on the expressive power of variational quantum machine learning models](https://doi.org/10.1103/PhysRevA.103.032430)。用傅里叶频谱分析变分量子模型的数据编码与表达能力，比较串行和并行拟合。
  材料范围：预印本全文 · `schuld-encoding-2021` · [实现登记](../directions/control/PAPERS.md#the-effect-of-data-encoding-on-the-expressive-power-of-variational-quantum-machine-learning-models) · [Schuld 等的重复编码与量子模型频谱](../directions/control/SCHULD_ENCODING_COMPARISON.md)

- [An Artificial Neuron Implemented on an Actual Quantum Processor](https://arxiv.org/abs/1811.02266v1)。用量子感知机识别二值图案，检验反色对称性与十字分类范围。
  材料范围：预印本全文 · `arxiv:1811.02266` · [实现登记](../directions/control/PAPERS.md#an-artificial-neuron-implemented-on-an-actual-quantum-processor) · [Tacchino 等的量子感知机与二值图案分类](../directions/control/TACCHINO_PERCEPTRON_COMPARISON.md)

### 中性原子解码

- [A fault-tolerant neutral-atom architecture for universal quantum computation](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/)。在中性原子逻辑存储实验中用综合征和原子丢失信息判断逻辑错误。作者归档支持在同批四轮记录上比较混合解码器保留与忽略丢失标记的每轮逻辑错误率。
  材料范围：正文摘录 · `doi:10.1038/s41586-025-09848-5` · [实现登记](../directions/qec/PAPERS.md#a-fault-tolerant-neutral-atom-architecture-for-universal-quantum-computation) · 早期预印本 · [Architectural mechanisms of a universal fault-tolerant quantum computer](https://arxiv.org/abs/2506.20661v1) · [中性原子解码：作者结果重算与轮数仿真](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md) · [中性原子神经解码的适用条件](NEUTRAL_ATOM_DECODING.md) · [不同纠错论文的逻辑错误率可以直接比吗？](QEC_ERROR_RATE_COMPARISON.md) · 引用出处：[《Neural Decoders for Universal Quantum Algorithms》arXiv:2509.11370v1 参考文献 〔29〕](https://arxiv.org/pdf/2509.11370v1#page=8) · 引用出处：[《Neural-Network Decoders for Qubit Loss》arXiv:2611.34891v1 参考文献 〔50〕](https://arxiv.org/pdf/2611.34891v1#page=8) · 引用出处：[《An Architecture for Real-Time Quantum Error Correction with Neutral Atoms》arXiv:2611.15104v1 参考文献 〔44〕](https://arxiv.org/pdf/2611.15104v1#page=9) · 相关任务：神经解码

- [Neural Decoders for Universal Quantum Algorithms](https://doi.org/10.1103/vjn1-mbxl)。Bonilla Ataides 等用模块化注意力网络处理逻辑门传播的综合征关联。论文比较有、无丢失信息时的解码表现，并关联中性原子容错架构实验。
  材料范围：v1 图 1 给出跨逻辑门的解码结构。图 2 在含丢失的 [[15,1,3]] 码传态电路上做数值比较。中性原子设备的实验结果见引用该文的架构论文。另读图 3b 的时空坐标、色标及训练区域 · `arxiv:2509.11370` · 引用出处：[《A fault-tolerant neutral-atom architecture for universal quantum computation》Nature 正式版参考文献 〔50〕](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/#CR50) · 引用出处：[《Neural-Network Decoders for Qubit Loss》arXiv:2611.34891v1 参考文献 〔44〕](https://arxiv.org/pdf/2611.34891v1#page=8) · 引用出处：[《Neural Decoding of Logical Clifford Circuits with Transversal Gates》arXiv:2611.31607v1 参考文献 〔10〕](https://arxiv.org/pdf/2611.31607v1#page=28) · 相关任务：神经解码

- [Neural-Network Decoders for Qubit Loss](https://arxiv.org/abs/2611.34891)。Staples 等在含 Pauli 错误与里德堡门丢失的模拟电路上训练三维卷积解码器，利用三值测量与噪声参数预测逻辑翻转。
  材料范围：预印本图 2a–b 与方法段。双轨编码区分测量结果和丢失，固定丢失错误占比 λ=0.98 时将网络与 envelope MLE、envelope matching 比较 · `arxiv:2611.34891` · [中性原子神经解码的适用条件](NEUTRAL_ATOM_DECODING.md) · 相关任务：神经解码

- [An Architecture for Real-Time Quantum Error Correction with Neutral Atoms](https://arxiv.org/abs/2611.15104)。Wang 等将电路级模拟综合征注入中性原子控制链路，比较循环 Transformer 和 MWPM 的逻辑错误率，并测量 GPU 处理完整记录的耗时。
  材料范围：预印本图 2、图 4 和表 I。相机读出与控制链路经过实测，图 4 的输入为模拟综合征。图 4b 在物理错误率 0.5% 下报告完整记录的一次 GPU 前向耗时，表 I 列出曝光后的分段延迟 · `arxiv:2611.15104` · [中性原子神经解码的适用条件](NEUTRAL_ATOM_DECODING.md) · 相关任务：神经解码

## 量子论文的基线与相邻研究（31 篇）

### 成像与读出的参照文献

- [Deep learning for optical tweezers](https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013)。光镊中的深度学习综述，覆盖粒子检测、追踪和操控，适合查相邻领域的方法。
  材料范围：正文摘录 · `https://onlinelibrary.wiley.com/doi/10.1515/nanoph-2024-0013` · [实现登记](../directions/imaging-readout/PAPERS.md#deep-learning-for-optical-tweezers) · 相关任务：原子重排

- [Comparison of Atom Detection Algorithms for Neutral Atom Quantum Computing](https://arxiv.org/abs/2409.16856)。对照点扩散函数 PSF 拟合等原子占据检测方法，适合给学习式读出选择传统基线。
  材料范围：正文摘录 · `arxiv:2409.16856` · [实现登记](../directions/imaging-readout/PAPERS.md#comparison-of-atom-detection-algorithms-for-neutral-atom-quantum-computing) · [原子检测算法对比：本地模拟实现与原文对照](../directions/imaging-readout/ATOM_DETECTION_COMPARISON.md) · [原子阵列拍得很暗，联网 GPT 会漏掉哪些论文？](GPT_LOW_CLUE_COMPARISON.md)

- [Efficient Image Reconstruction Architecture for Neutral Atom Quantum Computing](https://arxiv.org/abs/2603.03149)。FPGA 图像重建架构提供中性原子读出的硬件时序与投影计算参照。
  材料范围：正文摘录 · `arxiv:2603.03149` · [实现登记](../directions/imaging-readout/PAPERS.md#efficient-image-reconstruction-architecture-for-neutral-atom-quantum-computing) · [作者 HLS 图像重建功能对照](../directions/imaging-readout/FPGA_PROJECTION_COMPARISON.md)

### 噪声与纠错的参照文献

- [Universal quantum computation with ideal Clifford gates and noisy ancillas](https://doi.org/10.1103/PhysRevA.71.022316)。用理想 Clifford 操作对含噪辅助态做魔态蒸馏（magic state distillation），提供五进一与十五进一的成功率、条件错误率和阈值参照。
  材料范围：正文摘录 · `arxiv:quant-ph/0403025` · [实现登记](../directions/qec/PAPERS.md#universal-quantum-computation-with-ideal-clifford-gates-and-noisy-ancillas) · [魔态蒸馏能容忍多大的输入错误？](../directions/qec/BRAVYI_KITAEV_COMPARISON.md)

- [Adaptive error management for fault-tolerant quantum computing across hardware-level suppression, system-level diagnosis, and real-time decoding](https://doi.org/10.1007/s44464-026-00050-8)。自适应误差管理综述串联硬件抑制、诊断和实时解码，涉及神经解码的时延要求。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `doi:10.1007/s44464-026-00050-8` · 相关任务：神经解码

- [Adaptive Quantum Error Detection and Correction Architecture for Scalable Fault-Tolerant Quantum Computing Systems](https://doi.org/10.62311/nesx/rp2nov-23112026)。按截止时间在解码器间路由，以既有神经解码结果举例，端到端性能仍待实验。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `doi:10.62311/nesx/rp2nov-23112026` · 相关任务：神经解码

- [Parallel window decoding enables scalable fault tolerant quantum computation](https://pmc.ncbi.nlm.nih.gov/articles/PMC10624853/)。并行滑窗解码给出实时系统的分窗和拼接方法，适合比较吞吐和边界处理。
  材料范围：Europe PMC全文XML中的Sliding window decoding、Parallel window decoding、Fig.3–4和Data availability。已取得正文，未读取全部补充材料；作者列出的Stim电路和数据归档10.5281/zenodo.8422904未取得，未取得完整解码实现或重跑 · `parallel-window-decoding` · [逐轮解码方案及中性原子适用条件](NEUTRAL_ATOM_STREAMING_DECODING.md)

- [Demonstrating real-time and low-latency quantum error correction with superconducting qubits](https://www.nature.com/articles/s41467-026-73331-6)。超导纠错使用 FPGA 解码与条件物理门，可查实时反馈时延的测量起止点。
  材料范围：正式版图 4 及相邻正文给出九轮测量后从末次读出到条件物理 X 门的计时。Discussion 和 Data availability 已读公开片段。Zenodo 13961129 的电路与数据尚未读取 · `low-latency-feedback-caune` · [中性原子实时解码的适用条件](NEUTRAL_ATOM_REALTIME_DECODING.md) · 相关任务：测量反馈与 GHZ

- [Suppressing quantum errors by scaling a surface code logical qubit](https://arxiv.org/html/2207.06431v1)。Sycamore 表面码存储实验。正式版图 3 比较码距 3 和 5 的每轮逻辑错误率，AlphaQubit 随后使用同一批测量比较解码器。预印本补图 S11 可查综合征提取的邻接次序。
  材料范围：Nature 正式版图 3a–b、图注及相邻结果段，核对张量网络解码下两个码距的每轮逻辑错误率、拟合轮次和四区域平均。另读预印本 Fig. S11 的四层邻接次序和末端测量，用于中性原子 ED8a 所引 ref. 131 的 Stim 次序对照 · `surface-code-scaling-google-2023` · [中性原子神经解码的适用条件](NEUTRAL_ATOM_DECODING.md) · [不同纠错论文的逻辑错误率可以直接比吗？](QEC_ERROR_RATE_COMPARISON.md) · 引用出处：[《Learning high-accuracy error decoding for quantum processors》Nature 正式版参考文献 〔4〕](https://www.nature.com/articles/s41586-024-08148-8#ref-CR4)

- [Minimizing resource overheads for fault-tolerant preparation of encoded states of the Steane code](https://www.nature.com/articles/srep19578)。给出 Steane 码逻辑零态的手工制备线路。后来的学习型方法用它比较辅助比特、双比特门数与单故障容错。
  材料范围：选读正式版图 1(c) 及其推导。编码采用 Paetznick 与 Reichardt 的 8 个 CNOT，Goto 增加 1 个辅助比特和 3 个 CNOT 来验证七比特逻辑零态 · `doi:10.1038/srep19578` · 引用出处：[《Agentic AI for Discovering Fault-Tolerant Quantum Circuits》arXiv:2611.18504v1 参考文献 〔45〕](https://arxiv.org/html/2611.18504v1#bib.bib45)（枚举 Goto 图 1(c) 手工线路的单故障，见[v1 表 I，Fig. 1c 行](https://arxiv.org/html/2611.18504v1#S2.T1)） · 引用出处：[《Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning》arXiv:2402.17761v1 参考文献 〔32〕](https://arxiv.org/pdf/2402.17761v1#page=16)（沿用 Goto 的编码段，用强化学习搜索验证段，见[v1 图 5a、c、d](https://arxiv.org/pdf/2402.17761v1#page=10)） · 相关任务：编译

### 中性原子的参照文献

- [Logical quantum processor based on reconfigurable atom arrays](https://www.nature.com/articles/s41586-023-06927-3)。可重构中性原子阵列上的逻辑处理器，为容错操作、原子移动及读出提供平台背景。
  材料范围：正文摘录 · `https://www.nature.com/articles/s41586-023-06927-3` · [实现登记](../directions/qec/PAPERS.md#logical-quantum-processor-based-on-reconfigurable-atom-arrays) · [中性原子逻辑处理器实验精读](NEUTRAL_ATOM_LOGICAL_EXPERIMENT.md) · 相关任务：噪声与纠错

- [Advances in Quantum Technology: A Comprehensive Survey of Hardware Platforms, Quantum Algorithms, Error Correction, Cryptography, and Emerging Applications Across the Quantum Computing Ecosystem](https://doi.org/10.1922/comdem.v3i6s.18925)。量子计算平台、算法及纠错的综合综述，可按硬件和应用追溯背景资料。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `doi:10.1922/comdem.v3i6s.18925` · 相关任务：噪声与纠错

### 原子重排的参照文献

- [AtomFlow: An End-to-End FPGA-Based Control Architecture for Neutral Atom Quantum Computers](https://arxiv.org/abs/2607.11490)。AtomFlow 用 FPGA 串接中性原子控制流程，可对照占据检测与重排的系统开销。
  材料范围：正文摘录 · `arxiv:2607.11490` · [实现登记](../directions/rearrangement/PAPERS.md#atomflow-an-end-to-end-fpga-based-control-architecture-for-neutral-atom-quantum-computers) · [AtomFlow作者控制器功能仿真](../directions/rearrangement/ATOMFLOW_COMPARISON.md)

- [Accelerating the Assembly of Defect-Free Atomic Arrays with Maximum Parallelisms](https://doi.org/10.1103/PhysRevApplied.19.054032)。通过最大化并行搬运加速无缺陷阵列组装，为学习式重排提供传统规划对照。
  材料范围：正文摘录 · `https://doi.org/10.1103/PhysRevApplied.19.054032` · [实现登记](../directions/rearrangement/PAPERS.md#accelerating-the-assembly-of-defect-free-atomic-arrays-with-maximum-parallelisms) · [Tetris：第三方实现、并行位移与原文对照](../directions/rearrangement/TETRIS_COMPARISON.md)

- [Design of an FPGA-Based Neutral Atom Rearrangement Accelerator for Quantum Computing](https://arxiv.org/abs/2411.12401)。FPGA 中性原子重排加速器，用于对照路径规划和调度的硬件开销。
  材料范围：正文摘录 · `arxiv:2411.12401` · [实现登记](../directions/rearrangement/PAPERS.md#design-of-an-fpga-based-neutral-atom-rearrangement-accelerator-for-quantum-computing) · [QRM 象限重排功能与失败诊断](../directions/rearrangement/QRM_COMPARISON.md)

- [Rapid parallel atomic array assembly method via reduced path-planning algorithm](https://opg.optica.org/oe/fulltext.cfm?uri=oe-33-24-50034)。用精简路径规划进行并行原子阵列组装，可对照原文搬运步骤与规划策略。
  材料范围：正文摘录 · `https://opg.optica.org/oe/fulltext.cfm` · [实现登记](../directions/rearrangement/PAPERS.md#rapid-parallel-atomic-array-assembly-method-via-reduced-path-planning-algorithm) · [PPM：参考实现、并行调度约定与原文对照](../directions/rearrangement/PPM_COMPARISON.md)

- [atommovr: An open-source simulation framework for rearrangement in atomic arrays](https://doi.org/10.22331/q-2026-07-29-2177)。atommovr 在相同仿真框架下比较传统原子重排算法、损耗与搬运时序。
  材料范围：正文摘录 · `arxiv:2508.02670` · [实现登记](../directions/rearrangement/PAPERS.md#atommovr-an-open-source-simulation-framework-for-rearrangement-in-atomic-arrays) · [atommovr 图 5d、5e 的双物种重排成功率和搬运时间](../directions/rearrangement/ATOMMOVR_FIG5DE_COMPARISON.md) · [atommovr：把重排策略放进相同的时间与损耗模型](ATOMMOVR_REARRANGEMENT.md) · [atommovr 图 4：损耗条件下的原子重排对照](../directions/rearrangement/ATOMMOVR_COMPARISON.md)

- [Low-latency FPGA-based electronic control system for fast preparation of defect-free atom arrays](https://arxiv.org/html/2607.08687v1)。FPGA 触发原子阵列搬运，给出占据检测结束到波形启动的电子响应时间。
  材料范围：选择性阅读 II–V、Fig. 2/4/5、Table 1：占据检测完成信号到 AWG 重排启动信号的实测电子响应；采用 real-value counts 模式，不含曝光、搬运与冷却，不是 QEC 解码时间。未来估计与其他模式未作实测替代；未确认作者固件或逐次原始时延样本公开入口 · `neutral-atom-fpga-rearrangement-latency` · [中性原子丢失信息的实际到达时间与等待损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) · 相关任务：成像与读出

### AI 自动实验的参照文献

- [Neuro-Symbolic Quantum Intelligence for Autonomous Scientific Discovery](https://doi.org/10.62311/nesx/rp3oct-30102026)。神经符号科学发现架构把假设生成、量子或量子启发搜索与贝叶斯实验选择连接起来；文中示例采用假设输入。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `doi:10.62311/nesx/rp3oct-30102026`

- [An AI scientist for autonomous quantum microscopy of magnetic minerals](https://arxiv.org/abs/2611.36672)。AI 科学家使用量子显微镜测量磁性矿物，提供自动量子传感实验的相邻案例。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.36672` · 相关任务：量子表征与态层析

### 量子控制的参照文献

- [Feedback Control and Neural-Network-Based Prediction of Quantum Entanglement in Fano-mirror cavity optomechanics](https://arxiv.org/abs/2611.15516)。用神经网络预测腔光力学系统的纠缠，结合反馈控制研究 Fano 镜系统。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.15516` · 相关任务：腔 QED 与单光子

- [Quantum Control](https://arxiv.org/abs/2611.16117)。量子控制综述，可按动力学模型、目标及控制协议寻找方法背景。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.16117`

### 编译的参照文献

- [Fermionic and bosonic synthesis with optimal resource cost](https://arxiv.org/abs/2611.36465)。给出费米和玻色系统态制备与酉综合的非高斯门资源界，可用作特定资源模型下的理论参照。
  材料范围：依据观察站保存的原论文摘要归类；全文、数据与实现情况需另查 · `arxiv:2611.36465`

### 腔 QED 与单光子的参照文献

- [Neural network modeling of many-body super- and sub-radiant dynamics](https://arxiv.org/abs/2605.04640)。用神经网络模拟多体超辐射与亚辐射动力学，可查量子光学的神经变分方法及 jVMC 实现。
  材料范围：通读 v1 正文、End Matter .1–.2、Supplement S1–S3 及图注；实际查看 Figs. 1–3，其他原图未逐幅查看。jVMC 通用库许可为 MIT，论文专用完整工程、固定提交、逐图配置与数组未确认。S4 疑似排版缺项保留待核；未训练或仿真 · `related-neural-radiance-2026` · [2026 用神经网络计算多体超辐射与亚辐射动力学](kimble/related-neural-radiance-2026.md)

### 中性原子解码的参照文献

- [Leveraging Qubit Loss Detection in Fault-Tolerant Quantum Algorithms](https://doi.org/10.1103/ycwc-3myc)。在丢失发生时刻未知时构造候选错误模型和解码先验，可对照丢失感知神经解码。
  材料范围：既有摘要及 Appendix A 摘录；适配研究补读 arXiv v3 §2、Appendix B.1/B.2 的生命周期、候选丢失时刻、门取消、superchecks 与条件超图近似，未逐段对照正式版。HTML 页头日期与版本页不一致，以 v3 标识来源；完整作者实现尚未取得并确认 · `loss-detection-algorithms` · [晚到丢失标记对逐轮解码的影响](../directions/qec/DELAYED_LOSS_COMPARISON.md) · 引用出处：[《Neural Decoders for Universal Quantum Algorithms》arXiv:2509.11370v1 参考文献 〔53〕](https://arxiv.org/pdf/2509.11370v1#page=9) · 引用出处：[《Neural-Network Decoders for Qubit Loss》arXiv:2611.34891v1 参考文献 〔15〕](https://arxiv.org/pdf/2611.34891v1#page=7)

- [Repeated Ancilla Reuse for Logical Computation on a Neutral Atom Quantum Computer](https://doi.org/10.1103/v7ny-fg31)。辅助原子复用实验报告中途测量、成像与再冷却的时序和损耗。
  材料范围：选择性阅读 arXiv:2506.09936v1 正文 Fig. 1 及 Appendix B/D/E：成像、冷却、光泵、识别/移动编程和完整 MCM 循环损耗及保留时序的对照。另补 Section VI、Fig. 5：补充储备原子与等时空闲的相干性对照，区分逐位置拟合再平均和全阵列先平均后拟合。全循环物理损耗、contrast 与本地逻辑等待通道分别解释；不是丢失 herald 到达分布 · `neutral-atom-ancilla-reuse` · [中性原子丢失信息的实际到达时间与等待损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) · 相关任务：成像与读出

- [Logical qubits with erasure conversion using metastable neutral atoms](https://arxiv.org/html/2506.13724v2)。用亚稳态中性原子研究擦除转换与条件控制，理解解码器何时能得到丢失标记。
  材料范围：选择性阅读 Results、Methods 的 Experimental implementation、Real-time AOD waveform generation、相关噪声模型与 Data Availability。区分擦除曝光、曝光后反馈时序预留和存储实验；预留不等于实测尾部延迟。作者声明的图数据入口 https://doi.org/10.5281/zenodo.19491381 本次未成功取得文件列表，未确认包含逐次延迟样本或定制固件 · `neutral-atom-erasure-feedback` · [中性原子丢失信息的实际到达时间与等待损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md)

- [High-fidelity gates with mid-circuit erasure conversion in a metastable neutral atom qubit](https://arxiv.org/html/2305.05493v1)。量子门中的中途擦除转换，提供检测、衰变与有效等待时间的物理背景。
  材料范围：选择性阅读 v1 的 Fig. 2/4 附近正文与 Methods：等待 里德堡态布居衰变、擦除检测及健康 qubit 衰变概率估计，另有曝光后清除步骤。数值取自 v1，未逐项核对正式版；不是完整电子反馈时延或逻辑错误率。本次未取得作者代码或数据归档 · `metastable-erasure-conversion` · [中性原子丢失信息的实际到达时间与等待损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) · 相关任务：里德堡控制

### 神经解码的参照文献

- [Snowflake: A Distributed Streaming Decoder](https://arxiv.org/html/2406.01701v3)。Snowflake 是分布式流式纠错解码算法，可用于选择神经解码器的传统低延迟参照。
  材料范围：介绍、§2.5 forward、§3 frugal、§4、§5.1–5.2、Appendix A/D/E 的相关算法、噪声与边界段落；非逐页完整精读。已沿原模型与 FM(UF) 运行两码距小网格，未重现全图；timestep 不是墙钟或硬件时间 · `snowflake-paper` · [Snowflake 逐轮解码与 FM(UF) 对照](../directions/qec/SNOWFLAKE_COMPARISON.md) · [作者代码 · localuf Snowflake streaming decoder](https://github.com/timchan0/localuf/tree/daf81a10ed5d201c0bcaf6a1d5cdc6563a06b96c) · 相关任务：噪声与纠错

- [Predictive Transferability and Physical Sensitivity of History-Conditioned Quantum Error Representations](https://doi.org/10.5281/zenodo.22673884)。从综合征时间史预测错误，提供跨芯片 AUC 参照。摘要未给端到端解码失败率。
  材料范围：仅核到 DataCite 登记的作者摘要。Fez 和 Phoenix 的零样本迁移指标为预测 AUC。训练源芯片、事件标签、区间和纠错后的逻辑失败率待核 · `doi:10.5281/zenodo.22673884` · [解码器换一颗芯片还能用吗？](QEC_CHIP_TRANSFER.md)

### 测量反馈与 GHZ的参照文献

- [Rapid Cavity-Based Mid-Circuit Measurement and Feedforward in a Neutral Atom Array](https://arxiv.org/html/2606.24869v2)。腔辅助中途读出与前馈实验，可查探测、计算等待和条件动作的时序。
  材料范围：选择性阅读正文测量反馈时序与 Fig. 2：探测、处理/编程等待及 shielding/feedforward 对照。为态读出反馈实验，不提供本地模型所需的准确丢失 herald 到达分布或有效逻辑存储率 · `neutral-atom-cavity-feedforward` · [中性原子丢失信息的实际到达时间与等待损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md) · 相关任务：成像与读出
