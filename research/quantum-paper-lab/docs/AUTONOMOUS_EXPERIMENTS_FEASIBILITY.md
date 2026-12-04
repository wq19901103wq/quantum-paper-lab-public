# 自动实验论文的仿真课题筛选

[自动实验总览](AUTONOMOUS_EXPERIMENTS.md) · [跨专题方法选择](METHOD_SELECTION.md) · [知识库](KNOWLEDGE_BASE.md)

原筛选优先选择 **k-agents 合成实验结果判断基准**，它有明确的非硬件任务、生成器、判断方法和比较对象；目前因用户暂时无法配置模型授权，评估暂缓。用户转向其他论文后，本轮推进 **自旋全自动调参的作者数据离线分析**，已完成 chevron 示例、指定振荡拟合与全部归档计时。**DRL 主动测量仍暂缓**，需补数据对应关系、分类器与策略资源。这些任务的主指标都不是量子态保真度。

更新日期为 **2026-11-06**，依据正式正文、已取得的补充材料、固定提交源码及实际运行。A 的作者合成输入已生成，模型判断未执行，[本批实验报告](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md)保留论文数字、输入统计与原选型。B 已完成本批作者数据重算，正式表映射和计时差异仍保留，详见[离线重算报告](../directions/control/SPIN_TUNING_COMPARISON.md)；C 仍只完成资料筛选。

![怎样判断一个自动实验课题可以复算到哪里？ 从原文拆出可比任务，结果判断、振荡拟合或寻找目标区 → 盘点输入，区分合成生成器、已归档测量和策略所需观测 → 对照基线与主指标，查分类器、作者标签、计时和任务预算 → 确定本次能做的部分，分别记录输入生成、归档重算与待补条件。](assets/guide-autonomous-experiments-feasibility.svg)

## 三个课题的选择

| 课题与建议 | 原文中可以对齐的任务 | 主指标与比较对象 | 当前材料与主要缺项 |
| --- | --- | --- | --- |
| **A 评估暂缓：k-agents 合成实验结果判断** | Fig. 3、补充 Note 3.3 的四类合成结果；属于模拟数据上的模块基准 | 成功/失败判断 accuracy；Fitting only、Visual 与 Combined，视觉分 zero/few-shot | 合成输入保留；用户暂时无法配置模型访问，未取得 accuracy |
| **B 本批离线分析完成：自旋调参 Rabi 与计时** | 作者实测数据上的共振定位、重复/替代振荡拟合、全部归档运行计时 | 沿原指标对照 Notebook 与正式版；拟合失败、正式表映射及计时差异单列 | 本批重算已完成；ED5 器件仿真模型与参数仍未确认，不能标完整仿真复现 |
| **C 暂缓：DRL 与随机策略的原图回放** | 已测电流图上的离线寻目标任务；属于作者数据回放 | 测量块数 N 的中位数及 10%/90% 分位数；同采集、分类及停止规则下比较 DRL 和随机策略 | 仓库有四个 dataMap 文件，但未确认它们与原文/训练图的对应；CNN、论文策略 checkpoint、选模及测试配置尚未齐全 |

若希望做有明确生成模型的非硬件复现，选 **A**；若希望先获得可解释、无需生成式模型服务的数据分析成果，选 **B**。只有在关键输入补齐后，**C** 才适合进入正式比较。排序依据是当前材料与可对齐范围，不是三种方法的性能排名。

## A 为什么优先做 k-agents

### 模拟模型与输入输出

论文研究如何判断一次实验是否成功。作者刻意构造了“数值拟合能给结果，但结果未必可信”的平衡样本，再比较不同判断方式。[K1，Fig. 3；K2，Note 3.3]

| 合成任务 | 输入与成败含义 | 可以回答的问题 |
| --- | --- | --- |
| Rabi 振荡 | 时间序列拟合报告与傅里叶谱；是否有显著振荡峰 | 模型能否识别噪声主导、拟合仍返回参数的情况 |
| Resonator spectroscopy | 共振谱及拟合；是否有可信的峰/谷特征 | 是否把噪声中的拟合结果误当成共振 |
| GMM 读出 | IQ 散点、聚类拟合；是否恰有两个主要分布，允许少量高能态泄漏 | 是否能区别少量泄漏与第三个主要簇 |
| DRAG 标定 | 两组扫描点及直线拟合；交点与趋势是否可信 | 是否把很嘈杂的数据中仍能算出的交点当成有效校准 |

LeeQ 论文版提供 `HighLevelSimulationSetup`、两个 `VirtualTransmon`、四能级静态布居配置，以及四类实验的 `run_simulated`。它按具体实验生成响应、噪声与读出数据，不是完整芯片校准链的端到端动力学复现。应复用实际生成调用链，不能仅凭配置字段名推断某个物理参数已经作用于样本。[K3，`simulated_setup.py`、`benchmarks.py`及基础实验类]

### 指标、基线与结果选取

主指标沿用 **判断正确数 / 判断记录数**。按实验类别、模型与判断方式分别保留分子分母，再按作者汇总脚本给出整体 accuracy。原文的对照为：

- **Fitting only**：模型读取程序生成的拟合报告后判断。
- **Visual zero-shot / few-shot**：只根据图像判断，few-shot 另提供成功/失败示例。
- **Combined zero-shot / few-shot**：结合图像判断报告与拟合报告。

**Fitting only 仍使用语言模型，不是纯数值阈值规则。** 补充材料的定义与 `get_partial_ai_inspection_results` 调用一致。若另加纯规则判别器，只能列为本地扩展，不能替换这条原文基线。[K2；K3，`experiments.py`]

这里没有 LLM 微调或训练 checkpoint 选择。应固定生成设置、提示词、示例图、模型/服务标识及重试规则，报告整批结果；不能挑准确率最好的一次。作者 Notebook 由文件名中的 success/failure 形成标签，比较最终汇总的 `success`，按实际加载行数计算 accuracy。已有行内的空值或缺少 `success`（数据表已有该列时）计错，但整条方法缺失不会补为错误；方法对象为 `null` 会报错，非法 JSON 文件会被跳过。应另列完成、缺失和执行失败数，不能用较小分母冒充完整预算。Fitting 记录合并 zero/few-shot 分支，必须保留来源，不能把多种判断报告当成更多独立合成样本。[K3，`Inspection_benchmark_summary.ipynb`，cells 0、3、5、7、8，从 0 编号]

本批共振的成功标签与拟合失败提示存在冲突，但拟合文字不会改写评分标签；失败提示进入 Fitting/Combined，未进入 Visual。具体输入路径、条件敏感度与缺失处理见[实验报告](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md#作者评分如何处理标签和缺失)。模型尚未评估，不能把输入冲突当成已经测得的准确率下降。

### 预算与源码差异

| 条件 | 原文或固定源码所示 | 对复现范围的影响 |
| --- | --- | --- |
| 样本预算 | 补充 Note 3.3：每类 100 成功、100 失败，四类合计 800 个案例；CLI 与 `run_all.sh` 默认每种配置仅 20 次，即四类×两标签×20＝160 个配置索引/模型 | 默认命令只覆盖较小预算，不能称完整论文基准；`shots` 在这里是迭代数，不是量子测量次数 |
| 随机生成 | `run_benchmarks` 对索引 i 设置 `np.random.seed(i)`；zero-shot 与 few-shot 分别实例化实验 | 尚不能认定两分支使用逐像素相同的图。沿作者流程保存输入；若改成共享同一批图，另列配对扩展 |
| 模型 | OpenAI inspection 使用的 `chatgpt-4o-latest` 已于 2026-02-17 退役；另有 `claude-3-opus-20240229`、`gemini/gemini-1.5-pro` | 本批选定 `gpt-4o-2024-11-20`，沿重建依赖的分工以固定版 GPT-4o mini 条件修复 JSON；账户最近探测返回 401，仍未恢复访问。只能称同任务替换模型实验，不能恢复论文当时权重；期限、参数与费用假设见实验报告 |
| Llama 对照 | 文本为 Replicate Llama-3-70B，视觉为 LLaVA-v1.6-34B，关闭 few-shot | 不是单一模型，也不是已经具备的全本地免 API 方案；不能强行补齐其 few-shot 柱 |
| 依赖与原始输出 | 作者多项依赖未锁版本；本地已固定可运行环境并记录源码提交，所读论文版树未见完整 `result/*.json` | 本地环境不是作者锁文件；Notebook 已存输出不能证明完整 800 案例预算，不能当本地重算结果 |

原文不同任务还给出了当时每样本 token 用量，但没有当前服务价格与失败重试总量；不能把论文中某次 siZZle 搜索“不足 US$5”的费用套给这个基准。本课题主要资源是合成数据生成、绘图与外部模型推理，不涉及训练大模型。本批输入生成耗时见[运行记录](../directions/control/results/k-agents-synthetic-20261105/run.json)，不含安装与检索；峰值内存未记录，模型调用尚未发生。

Fig. 3B 的 GPT-4o 对照为 Fitting 54.4%、Combined few/zero-shot 90.6%/81.9%、Visual few/zero-shot 96.9%/80.0%。完整模型表见[实验报告](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md#与论文-fig-3-的对照)。作者 Notebook 缓存有 3,360 行，未取得原始分组文件，图中真实分母仍待确认；这些是论文参考值，不是本批 accuracy。

代码固定为 k_agents `50f7bf6` 和 LeeQ `8494783`。k_agents 所读文件树未见 LICENSE/COPYING/NOTICE；LeeQ 的 `LICENSE` 为 BSD-3-Clause，而 `pyproject.toml` 声明 MIT，二者不一致。保留原声明，后续复用时应明确许可范围。[K3–K4]

### 怎样才算完成

这个课题的交付应是**四类合成任务在明确模型范围内的完整预算结果**：原生成规则、对应的原文判断方式、全部输出与失败记录，以及逐类/整体 accuracy 对照。只做一个模型，称该模型的局部复现；覆盖原文模型和对应设置后，才讨论完整 Fig. 3。历史模型无法恢复时，直接报告同任务、替换模型的结果和限制，不宣称完全同条件。

图中没有取得机器可读精确值的地方，应另标读图范围，不能把作者 Notebook 缓存小数默认当作正文原始值。此任务完成也仅支持“实验结果判断模块”，不能推成整个自动实验系统或 GHZ 制备已复现。

一个更小的旁项是 **指令到实验类的 AST 翻译基准**。作者脚本含 8 类实验的 80 条指令、目标类与检查器，原文比较 k-agents 与 RAG。它属于软件基准，只检查实验类与调用结构，不验证参数物理正确性或实际效果，因此不作为本次物理仿真的首选。[K1，Fig. 2；K2，Note 3.1；K3，`exp_recall/embedding_search_benchmarking.py`]

## B 自旋调参适合做哪些离线分析

原论文是 Ge–Si 空穴双量子点上的多阶段调参：从零栅压起步，经 GP/BO、分类、候选排序和回溯，最终得到 Rabi 振荡。正式版报告 13 次运行中 10 次成功；成功耗时均值 38 h、中位 34 h，失败也保留在统计中。论文没有已确认可一一对应这些完整运行的端到端仿真目标，也没有同条件人工全流程基线。[S1，Performance、Table 1]

原筛选题目是 **“用作者数据重算 Rabi chevron 分析与对应拟合”**。第一批完成固定共振定位示例；追加批次沿作者规则完成 13 组重复振荡、2 组指定替代拟合与全部 13 次运行的计时。Zenodo 17745220 归档 `FullyAutonomousTuningData.zip` 为 **314,431,765 bytes**，MD5 为 `b6f4305ef279f841d9a7489d0ca702bd`；实际下载一致，读取数据库和指定归档状态。共振定位与作者缓存相同，实际采样轴单列；重复拟合中的两项无限误差保留，替代拟合不覆盖失败。成功计时与缓存一致但不同于正式正文；Table 1 的频率、栅压、耗时映射尚未恢复。详细差值见重算报告，未靠接近论文数值选样。[S2–S3]

| 条件 | 本批离线任务与结论范围 |
| --- | --- |
| 模型与方法 | 使用作者实测电流/chevron 数据和原分析、拟合规则；不运行 mock 代替真实数据 |
| 指标与参照 | Rabi 频率及拟合误差、归档运行耗时；固定 Notebook 与正式版分开对照。Table 1 频率不是保真度，逐行映射仍缺 |
| 预算与选择 | 原固定 cell、初值及平滑规则，不新增训练或搜索初值；补测和两组替代拟合单列 |
| 完成范围 | 指定拟合与全部归档计时已重算；成功/失败标签继承作者清单。正式表与归档差异未解，不算 Table 1 或完整仿真复现 |
| 资源限制 | 约 314 MB 下载；本轮数据库约 62.5 MB，使用独立 Python 3.11 环境，实际分析耗时见运行文件，不套用设备运行的小时数 |

这能研究“代理指标与最终 Rabi 是否一致、失败停在哪一阶段”，但仅凭已有轨迹不能证明换一个搜索方法会更好。mock 中的带噪 Lorentzian 和衰减余弦用于流程演示；部分 MindFoundry 优化还依赖外部服务，均不属于上述离线题目的完成条件。

2026-11-06 补查正式全文附件、补充 S5、当前作者代码和最新 Zenodo 版本后，**可复现范围仍是上述离线分析**。S5 给出了 chevron/重复振荡的测量设置，但未找到 ED5 上排器件响应的生成模型、完整参数和对应数组。PMC 附件未列独立 Source Data，作者主分支和最新归档与本地相同；OPX 波形模拟、mock 和拟合公式不能自行补成原图生成模型。ED5 同条件仿真及正式 Table 1 映射仍未完成，不以缺少设备解释该结论；具体查找范围和缺项见[重算报告](../directions/control/SPIN_TUNING_COMPARISON.md)。本轮未新增拟合、计时或训练。[S1–S3]

## C 主动测量为何暂缓

论文有明确的离线回放目标：在已测电流图上，根据 18 维局部统计选择六种移动动作，由预分类与 CNN 判断目标。应保持图、起点、稀疏采样、高分辨测量触发、CNN 阈值与停止预算相同，只替换策略来比较 DRL 与随机方法。[M1，Methods、Fig. 4–5]

离线区域 II 的原指标为 **DRL 17 (2,31) 块，随机 30 (3,101) 块**，括号为 10%/90% 分位数；在线的 32/85 块属于另一组实验。测量块数不能直接乘单块中位时间得到整次耗时，也不能用在线数字作离线成绩目标。[M1]

当前障碍是配套输入与配置，而不是缺少实验设备：

- 仓库实际含 `QDE/Data/dataMap1.p` 至 `dataMap4.p`；但训练入口引用四个 `rotated_T4_scan_data_*`，二者与论文区域的对应关系尚未确认，不能说“完全没有公开数据”。
- 训练和离线环境引用 `bias_triangle_binary_classifier.h5`；所读文件树未见所需 CNN 文件及对应论文策略 checkpoint。自行训练分类器会同时改变停止规则，无法直接归因于控制策略。
- 正文为 **10,000 episodes**，脚本实际为 **9,000**，另有 10,100 的旧注释。可见 gamma 0.5、MaxStep 300、seed 1、学习率 2.3e−6，但最终策略选取规则、完整测试次数与起点设置未齐。
- 原补充全文仍未取得；正文数据声明为 reasonable request。本轮没有联系作者或把未知配置补成默认值。[M1–M2]

若取得上述资源，课题可先复用作者权重完成同图回放，再单列原预算重训。完成应给出每个起点的块数、失败/预算截断记录、原分位数与同条件随机比较；使用不同图、分类器或自造电流模型只能算本地扩展。作者所述历史 CPU 训练时间不作为当前本机耗时承诺。

## 来源与阅读范围

下列链接为持久来源。k-agents/LeeQ 的合成输入生成已运行，模型判断暂缓；自旋 Rabi 分析与全部归档计时已离线重算；DRL 源码仍为静态阅读。细节和研究联系可继续读三篇精读。

- **K1**：[*Automating quantum computing laboratory experiments with an agent-based AI framework*](https://pmc.ncbi.nlm.nih.gov/articles/PMC12546452/)，Patterns 6(10), 101372 (2025)，DOI 10.1016/j.patter.2025.101372，Fig. 2–3。
- **K2**：[正式版 Document S1](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12546452/supplementaryFiles)，包内 `mmc1.pdf`，Notes 1–3，尤其 Note 3.3。
- **K3**：[LeeQ 固定提交](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497)，重点 [inspection 目录](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497/benchmark/inspection)：生成配置、模拟 setup、判断调用、CLI、批处理与汇总 Notebook；另读 exp_recall、依赖声明和基础实验的模拟入口。
- **K4**：[k_agents 固定提交](https://github.com/EvoEvolver/k_agents/tree/50f7bf603906b785a3053dda090d18dd709ae8da)，论文归档 [Zenodo 16622431](https://zenodo.org/records/16622431)；[完整精读](K_AGENTS_LAB_AUTOMATION.md)。
- **S1**：[*Fully autonomous tuning of a spin qubit*](https://www.nature.com/articles/s41928-025-01562-4)，Nature Electronics 9, 304–313 (2026)，DOI 10.1038/s41928-025-01562-4；采用正式版 Table 1、Performance 和 ED5，补充重点 S4/S5；另查 [PMC 全文附件](https://pmc.ncbi.nlm.nih.gov/articles/PMC13035472/)。代码和数据的当前版本查询记录见重算报告。
- **S2**：[作者固定代码](https://github.com/oxquantum-repo/fully-autonomous-tuning/tree/ea95449327b9e1843d349753211549865055b3e9)，原样执行 Rabi Notebook cell 1–2，追加按拟合与计时 Notebook 直接调用作者函数；完整流水线与 mock 仍为静态阅读。
- **S3**：[Zenodo 17745220](https://zenodo.org/records/17745220)及[公开元数据](https://zenodo.org/api/records/17745220)，归档已下载并核对，读取数据库及指定归档状态，已完成报告所列拟合与计时；[完整精读](AUTONOMOUS_SPIN_TUNING.md)及[重算报告](../directions/control/SPIN_TUNING_COMPARISON.md)。
- **M1**：[*Deep reinforcement learning for efficient measurement of quantum devices*](https://www.nature.com/articles/s41534-021-00434-x)，npj Quantum Information 7, 100 (2021)，DOI 10.1038/s41534-021-00434-x，正文及 Fig. 4–5；补充全文未取得。
- **M2**：[作者固定代码](https://github.com/oxquantum-repo/drl_for_quantum_measurement/tree/a02a8f3a7c5b40458f440a63355932409c66921c)，文件树、训练入口及二维/离线环境；未加载 dataMap 或运行模型；[完整精读](ACTIVE_QUANTUM_MEASUREMENT.md)。
