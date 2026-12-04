# k-agents：用已有实验能力组织自动实验

[自动实验总览](AUTONOMOUS_EXPERIMENTS.md) · [仿真课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md) · [方法选择](METHOD_SELECTION.md) · [知识库](KNOWLEDGE_BASE.md)

Shuxiang Cao、Zijian Zhang 等，**Automating quantum computing laboratory experiments with an agent-based AI framework**，Patterns **6(10), 101372 (2025)**，2025-09-23 在线发表，卷期日期 2025-10-10，DOI [10.1016/j.patter.2025.101372](https://doi.org/10.1016/j.patter.2025.101372)。预印本 [arXiv:2412.07978](https://arxiv.org/abs/2412.07978) 使用过 *Agents for self-driving laboratories applied to quantum computing* 的标题；本页采用正式版，未逐版比较。

更新日期：2026-11-05。已读正式正文、补充 Document S1 的 Notes 1–3，以及 k_agents/LeeQ 的论文归档提交中部分执行与基准代码。Notes 4–6 的完整日志及硬件细节未系统阅读。已沿作者代码完成四类合成输入生成，并选定固定版 GPT-4o 替代主模型；账户访问尚未确认，模型判断未执行，accuracy 未取得。批次结果、Fig. 3 数字、拟合异常与模型选型见[合成任务实验](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md)。

![一句实验要求怎样变成后续实验决定？ 给出实验任务，从自然语言目标定位可用实验类 → 专家流程选择步骤，根据上下文安排测量、拟合或下一阶段 → 执行实验代码，产生数据、图像与拟合结果 → 解释结果，结合判断和停止条件，决定后续操作。](assets/guide-k-agents-lab-automation.svg)

## 1. 问题与背景

实验室往往已有频谱、Rabi、Ramsey、读出标定等程序，难点是根据当前目标选对实验、填入参数、理解拟合和图像，再决定下一步。k-agents 将这些既有实验能力接到语言模型，使研究者可以用自然语言描述任务。[S1，Introduction、Fig. 1]

这项工作的核心是**实验流程编排**。LLM 选择并调用已有实验类，实际脉冲和采集仍由 LeeQ 等底层代码执行；不能理解成语言模型从零发明所有物理控制。

## 2. 方法与直觉

| 环节 | 输入 → 输出 | 人提供的知识 |
| --- | --- | --- |
| 实验调用翻译 | 自然语言要求 → 候选实验类及调用代码 | 实验类 `run` 的 docstring、参数与功能说明 |
| 流程翻译 | Markdown 流程 → 带条件转移的阶段 | Background、Steps、Results 及顺序、分支说明 |
| 结果判断 | 拟合报告/图片 → 成功、失败与解释 | `text_inspection`、`visual_inspection` 的规则和示例图 |
| 执行与转移 | 当前阶段、判断报告和计数 → 下一阶段、参数修改 | 成功/失败条件、重试与停止规则 |

执行器维护状态机；判断代理给出报告后，再决定跳到哪个阶段、是否重试以及如何修改参数。知识注入以描述、示例和规则为主，作者没有为这一框架微调 LLM。[S1，Methods、Fig. 1–3；S2，Notes 1–2；S3，`stage_execution.py`、`stage_transition.py`]

这个分工的直觉是：让模型解释目标和观测，让成熟实验程序执行确定的操作。效果取决于实验接口、判断规则和专家知识是否足够明确，而不只取决于模型名称。

## 3. 实验、预算与基线

**代码翻译基准。** 正文 Fig. 2 用 80 条人工指令，涉及 8 种实验，在 17 个实验翻译代理中选择，比较 k-agents 与标准 RAG。通过 AST 检查是否选对实验类、调用格式是否有效；这没有测量代码运行后的物理效果。图中区间采用 Wilson 方法。[S1，Fig. 2；S2，Note 3.1]

补充材料说明初始召回 2 个候选，没有有效候选时每次增加 2 个；RAG 对照也召回 2 个。各模型使用 `text-embedding-3-large`。另有约 11k tokens 的长上下文对照，其描述重复方式与召回数不同；不能把该对照的数字替代正文 97%。[S2，Notes 3.1–3.2]

**结果判断基准。** 补充 Note 3.3 为四类实验分别生成 100 个成功、100 个失败的合成案例，比较 Fitting only、Visual 与 Combined，视觉条件分 zero/few-shot。Fitting only 由模型阅读程序生成的拟合报告后判断，**不是纯数值阈值规则**；`get_partial_ai_inspection_results` 的调用与此一致。案例特意包含拟合难以判断的情况，不代表自然部署时的成功/失败比例。[S1，Fig. 3；S2，Note 3.3；S4，`inspection/experiments.py`]

**设备演示。** 在 16-transmon 芯片上选取三个相邻量子比特。单比特流程先人为扰动已经校准的参数，再进行频率、幅度、DRAG 校准和 randomized benchmarking；不是从未知裸芯片开始。两比特 siZZle 参数搜索向两个建议代理注入专家规则，用 Hamiltonian tomography 判断是否得到需要的相互作用。[S1，Fig. 4–5]

## 4. 结果与成立条件

| 原文结果 | 对应任务 | 结论边界 |
| --- | --- | --- |
| GPT-4o 翻译准确率约 **97%** | Fig. 2 的指令、实验选择和 AST 调用检查 | 不是端到端硬件实验成功率，也不是门保真度 |
| GPT-4o Visual few-shot **96.9%**，Combined few-shot **90.6%**，Fitting only **54.4%** | Fig. 3B 的合成结果判断 accuracy | 作者图中标注；不是本机结果。完整模型对照、缓存值与分母限制见[实验报告](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md#与论文-fig-3-的对照) |
| siZZle 搜索运行 **3 h**，上限 **100 次实验、20 个频率** | 找到频率 **4726 MHz**、幅度 **0.3049** 的一组参数；Fig. 5 | 幅度是控制参数单位，不能自行写成 V；一次搜索不能估计批量成功率 |
| **1,373,207 input tokens**（含图）、**168,039 output tokens**，当时 **不足 US$5** | 上述 3 h 两比特搜索；Discussion | 是当时的 LLM 调用费用，不包含仪器、接口开发、知识整理和实验准备 |
| 单比特校准、两比特搜索及三比特 GHZ/tomography 演示 | 在已有实验基础设施上完成不同任务 | 展示框架可用；不是本地连续测量反馈 GHZ 的同条件研究 |

Fig. 5 的背景隔夜扫描图未提供给代理，不能把整幅扫描当作它的输入。作者同时承认，判断一次结果需数秒，比熟练人类或传统规则自动化慢；因此论文支持灵活组织实验，不支持“所有流程都更快”的结论。[S1，Fig. 5、Discussion]

## 5. 局限与仍需明确的条件

输入接口、专家流程、判断规则与示例本身就是方法的一部分。若缺少正确的停止条件，生成的调用完全合法也可能反复做无效实验；合成图判断准确也未必保证长期运行可靠。

本轮材料没有建立具有充分重复次数的硬件端到端成功率。代码翻译、图像判断、一次调参和最终量子态是不同层次的结果，不能用局部基准补齐全流程统计。跨平台迁移所需接口与知识整理成本也未被上述 token 费用覆盖。

## 6. 作者代码与复现路径

使用论文 Data and code availability 对应的 **Patterns 归档**，而不把当前默认分支当成论文配置：

| 项目与固定版本 | 本轮阅读范围 | 复用条件 |
| --- | --- | --- |
| [k_agents，`50f7bf6`](https://github.com/EvoEvolver/k_agents/tree/50f7bf603906b785a3053dda090d18dd709ae8da)，[Zenodo 16622431](https://zenodo.org/records/16622431) | README、pyproject、执行器与阶段转移；已运行 inspection 提示构造，拦截真实模型调用 | 所读归档文件树未见 LICENSE/COPYING/NOTICE，不能推定 MIT 许可 |
| [LeeQ，`8494783`](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497)，[Zenodo 16622693](https://zenodo.org/records/16622693) | 翻译基准；inspection 生成器、setup、判断、汇总；已运行四类基础实验模拟与绘图 | `LICENSE` 为 BSD-3-Clause，`pyproject.toml` 声明 MIT，需保留此冲突；本地兼容环境已记录，仍非作者锁文件，模型评估待执行 |

LeeQ 论文版 `benchmark/exp_recall/embedding_search_benchmarking.py` 设置 temperature 0.2、初始召回 2、`shots=4`，模型列表包含固定的 `gpt-4o-2024-08-06`。而 `benchmark/inspection/run_benchmarks.py` 的 OpenAI 配置使用 `chatgpt-4o-latest`，默认 `shots=20`。后者帮助文字明确是迭代次数，**不是量子实验测量 shots，也不能直接当作补充材料每类 200 个案例的完整预算**。[S4]

所以既不能说“完全没有模型版本”，也不能说“所有配置都已固定”。当前默认分支的 README 又改变了默认模型，进一步说明重跑前应回到论文归档。

进一步的[课题筛选](AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md#预算与源码差异)确认：`run_all.sh` 也使用每配置 20 次，即每模型 160 个配置索引，原文则是四类合计 800 个案例；zero/few-shot 分别实例化实验，不能推定图像逐像素相同。所读树未见完整原始 `result/*.json`，汇总 Notebook 的缓存输出不能替代完整预算结果。多项依赖未锁定，Llama 对照仍通过 Replicate 调用文本与视觉模型，尚无已验证的全本地路径。

本项目不要求硬件复现。可对齐的非硬件任务包括指令翻译 AST 基准与合成图判断；本次仅启动后者，已按每类每标签 100 个索引生成并保留两个分支，未执行模型判断。作者使用的 `chatgpt-4o-latest` 已退役，本批选定 OpenAI 官方 `gpt-4o-2024-11-20`，保留重建依赖中 GPT-4o mini 的 JSON 修复分工并固定版本。账户最近探测仍为认证失败，选型不能当成已可调用；模型期限及差异见[接口说明](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md#替代模型与接口条件)。更换模型后只能报告同任务替换模型实验。没有确认与全部设备演示一一对应的端到端仿真目标。

沿已有输入进一步确认，共振生成标签与拟合失败提示的冲突只进入 Fitting/Combined，Visual 不接收该失败提示；尚未证明标签错误或实际准确率受损。作者评分始终比较文件名标签与最终汇总的 `success`，分母是实际加载行数，整条方法缺失不会自动补错。因此保留原标签与全部输入，并将完成数、缺失及异常子集单列。具体规则和影响范围见[实验报告](../directions/control/K_AGENTS_SYNTHETIC_COMPARISON.md#作者评分如何处理标签和缺失)。[S4，`Inspection_benchmark_summary.ipynb` cells 0、3、5、7、8；`inspection/experiments.py`]

## 7. 与现有研究的联系

与[全自动自旋调参](AUTONOMOUS_SPIN_TUNING.md)并读，可比较“用语言组织已有步骤”与“将领域规则写成多阶段搜索”各自负责什么。与[主动测量](ACTIVE_QUANTUM_MEASUREMENT.md)并读，则能分开流程选取与下一测量位置的决策。

对现有知识库，最可借鉴的是把实验功能、输入输出、失败条件和结果位置写清楚，让人和 Agent 都能沿接口找到合适工具。对[GHZ 停滞](MEASUREMENT_FEEDBACK_GHZ.md)，这篇没有提供同模型的新解法；三比特 GHZ 演示不应被用来否定或解释本地训练结果。

## 来源

- **S1**：[正式版](https://doi.org/10.1016/j.patter.2025.101372)、[PMC 正文](https://pmc.ncbi.nlm.nih.gov/articles/PMC12546452/)、[Oxford 正式 PDF](https://ora.ox.ac.uk/objects/uuid:c8288eec-5253-4d77-8574-048e4442c803/files/rv979v539x)。本轮通过正式 PDF 与 [Europe PMC XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12546452/fullTextXML) 阅读。
- **S2**：正式版 Document S1，Notes 1–3；[Europe PMC 补充文件包](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12546452/supplementaryFiles)中的 `mmc1.pdf`。
- **S3**：[k_agents Patterns 代码](https://github.com/EvoEvolver/k_agents/tree/50f7bf603906b785a3053dda090d18dd709ae8da)及上述 Zenodo 归档。
- **S4**：[LeeQ Patterns 基准目录](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497/benchmark)及上述归档；inspection 合成输入已在本机生成，模型评估未完成。汇总 Notebook 的数值仍属作者缓存输出。
