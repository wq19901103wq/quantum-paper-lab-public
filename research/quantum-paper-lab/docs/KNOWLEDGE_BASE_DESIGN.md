# 五个公开知识库怎样构建，我们可以借用什么

这个方向有哪些论文？某个数在哪张图？算法代码在哪，实际跑了什么？三个问题分别需要书目、原文位置和运行记录。对本库最值得先做的是让一句中文问题直接落到其中一个位置。Kimble 专题已有可用的[按问题找原文](KIMBLE_READING_INDEX.md#按问题找原文)入口。

![收录时按 DOI、作者与题名识别论文，分别关联原文图表和实现运行。提问时按中文现象或方法找到论文，再按所需答案走对应分支。](assets/knowledge-retrieval-path.svg)

## 五家各自怎样把资料变得可查

| 知识库 | 一条记录怎样建立、维护和被找到 | 本项目可以用在哪里 |
| --- | --- | --- |
| OpenAlex | 汇集 Crossref、DataCite、机构库等来源，将匹配的记录归到同一项学术成果（Work）。一个 Work 可有多个发表或存放位置，正式发表处和推荐的开放获取处可以不同。[构建过程](https://help.openalex.org/data/how-its-built/) · [记录匹配](https://help.openalex.org/data/works/matching/) · [版本与位置](https://help.openalex.org/data/locations/) | 扩充 AI × 量子书目时，沿已收论文的参考文献和被引论文找候选。用 DOI、arXiv ID、作者与题名查重，打开候选文件确认它与正式版的关系。多个下载地址仍共用同一论文 ID。 |
| Error Correction Zoo | 每个量子码用单独的 YAML 条目描述。贡献者在 PR 中修改并预览页面。稳定的 `code_id`、别名以及可带说明的上下位、近缘关系，使读者能从一个码找到相邻的码。[数据仓库](https://github.com/errorcorrectionzoo/eczoo_data/blob/main/README.md) · [条目模板](https://github.com/errorcorrectionzoo/eczoo_data/blob/main/template.yml) · [表面码实例](https://errorcorrectionzoo.org/c/surface) | 沿用知识索引里的 `aliases` 和 `relations[].reason`。优先给容易混淆的论文补一句关系说明，如“这篇报告实测光子关联，另一篇用多能级模型解释它”。同一作者或相近题名也能据此分开。 |
| Context7 | 项目从代码仓库提供文档，可用配置指定采集或排除的目录。客户端先把库名解析到库 ID，再带着具体问题查询文档。已知 ID 时可直接查询。[文档接入](https://context7.com/docs/adding-libraries) · [查询接口](https://context7.com/docs/resources/all-clients) | 借用两步检索顺序。先用“光子阻塞”“扣背景”等词定位论文身份，再返回对应图号、章节或文件。Context7 说明会跳过主要用非英语写成的文档，我们把这两步放在本库的中文阅读索引里。 |
| PennyLane Demos | 一个演示目录放讲解与可执行示例 `demo.py`、描述和分类 `metadata.json`，按需声明依赖。贡献者可本地构建，同一示例可发布为网页、Notebook 和可下载的代码。[目录与构建说明](https://github.com/PennyLaneAI/demos/blob/master/CONTRIBUTING.md) | 有实现的论文从条目直达脚本，并解释脚本完成哪一步。例如中性原子解码条目对应[离线重算脚本](../directions/qec/scripts/neutral_atom_decode.py)，输入来自作者公开的权重与归档数据。教学算例也注明用途。 |
| OpenML | Task 固定要解决的问题、输入数据和评估方式，监督学习任务可指定训练和测试划分。一次 Run 把具体算法实现（Flow）及配置连到 Task，并可提交预测和指标，供他人在同一任务下比较。[任务定义](https://docs.openml.org/concepts/tasks/) · [运行记录](https://docs.openml.org/concepts/runs/) | 读结果时沿实验 ID 到具体运行。以 `qec-neutral-atom-decoding` 为例，报告列出四轮存储、码距、每轮逻辑错误率、作者权重与缓存的 MLE 对照。更换模型、重新采样或更改训练预算时另列条件。[本地比较报告](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md) |

这套查找方式也已接入 [AI × 量子书目](AI_QUANTUM_PAPERS.md#按问题找材料)。例如问中性原子图 2d 的逻辑错误率，先由书目 ID 找到那篇架构论文，再分别打开正式版图表对照和作者数据的离线推理脚本。问超导芯片识别重味喷注，同一入口会给出预印本摘要与已读范围。查询逻辑和阅读表共用同一组条目。[查询脚本](../scripts/find_papers.py)

## 同一个纠错问题，五家的内容各能回答哪一段

“中性原子丢失后，把丢失标记交给解码器，每轮逻辑错误率会怎样变化？我能从哪里看到原图和算法？”这个问题涵盖好几类知识。下面逐家打开一个公开条目或接口，用同一个问题检视其内容。OpenML 采用鸢尾花分类作为记录格式的对照。比较范围是表中样例。

| 知识库和实际查看的内容 | 能据此回答什么 | 在我们的库里怎样接下去 |
| --- | --- | --- |
| **OpenAlex** 的 Bluvstein 论文记录把正式 DOI、PMC、PubMed 和 arXiv:2506.20661 列在同一 Work 下，并列出它引用的 134 项成果的 ID。[作品记录](https://openalex.org/W4416075932) · [结构化记录](https://api.openalex.org/works/https://doi.org/10.1038/s41586-025-09848-5) | 从预印本能认出正式版，也能沿参考表继续找论文。 | 输入[早期预印本](https://arxiv.org/abs/2506.20661v1)的编号、旧题名或正式 DOI，均可查到同一条书目。实验数值链接到正式版图 2d，复算链接到使用作者归档的运行。[正式版图 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/#Fig2) · [图 2d 对照](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md#fig-2d-与正式论文逐项对照) |
| **Error Correction Zoo** 的表面码条目解释为何解码要用多轮综合征，列出码族的上位和近缘关系。[表面码的 Decoding、Parents、Cousins](https://errorcorrectionzoo.org/c/surface) | 读者能先弄清码和测量记录之间的关系。要判断实验里何时发现丢失，还需看读出协议。 | 专题用同一空位可能来自不同轮次的例子，解释读出信息的边界，再连到使用该信息的方法。[丢失标记的含义](NEUTRAL_ATOM_DECODING.md#同一个最终丢失标记为什么不够) |
| **Context7** 的 Stim 页面返回带上游文件出处的指令片段，例如 `MY !5` 反转记录值，`MY(0.01) 5` 令测量记录以 1% 概率翻转。[指令片段](https://context7.com/quantumlib/stim) · [Stim 门指令原文](https://github.com/quantumlib/Stim/blob/main/doc/gates.md) | 可以查明一条测量指令到底向记录里写了什么。中性原子数据中第三种取值的物理含义要查作者的编码说明。 | 给“网络怎样读入丢失”同时提供输入含义、原图和论文版本。Staples 等的图 2a 给出了三值测量的双轨编码。[原文图 2a](https://arxiv.org/pdf/2611.34891v1#page=4) |
| **PennyLane Demos** 的表面码教程画出码距 5 的旋转表面码、数据与辅助比特、X/Z 稳定子和综合征提取电路。同一目录可查代码和参考文献。[教程](https://pennylane.ai/qml/demos/intro_to_surface_code) · [教程源码及元数据](https://github.com/PennyLaneAI/demos/tree/master/demonstrations_v2/intro_to_surface_code) | 可以沿图看懂哪一组测量产生一个稳定子结果。实验中利用丢失信息能改善多少，需要另看同批数据的基线。 | 方法图旁放输入、输出与可比较的运行。中性原子专题的图从同一批四轮测量分别连到传统解码和神经网络，再连到混合结果。[方法图与实验条件](NEUTRAL_ATOM_DECODING.md) |
| **OpenML** 的 Task 59 指定数据集 61、目标 `class`、分层十折划分、准确率，还规定输出含 `row_id` 和预测值。[鸢尾花分类任务](https://www.openml.org/t/59) · [任务字段](https://www.openml.org/api/v1/json/task/59) | 可以判断两个算法是否在相同任务和测试划分上比较。这个样例提供的是分类任务的记录方式。 | 比较解码器时保留码距、轮数、测试记录与每轮逻辑错误率的汇总规则。通过运行 ID 打开输入和脚本，才能解释同一模型在两种汇总方式下的差别。[作者归档的离线重算](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md) |

沿这条路径回到原问题，Bluvstein 等的作者归档提供了一个可以直接核对的比较。在同一批码距 5、四轮存储的数据上，混合解码器忽略丢失标记时，每轮逻辑错误率为 **1.6147%**，利用标记时为 **0.6228%**。两值来自归档 Notebook 的同一组输出。正式版图 2d、作者归档与本地重算均可分别打开。[归档原数与汇总顺序](NEUTRAL_ATOM_DECODING.md#早期作者-notebook-保留的基线数值) · [正式版图 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC12727508/#Fig2) · [重算脚本](../directions/qec/scripts/neutral_atom_decode.py)

## 从源文件到可查询的条目

五家选择的基本单位不同。要解决同一论文有几个版本的问题，可以顺着 OpenAlex 的一行看。想让读者从一段讲解找到运行所用的代码，可以顺着 PennyLane 的一行看。

```mermaid
flowchart LR
    OA["OpenAlex · 多处来源记录"] --> OM["匹配、合并到 Work ID"] --> OW["同一论文的发表与存放位置"]
    EZ["Error Correction Zoo · 每个码一份 YAML"] --> ER["码 ID、关系说明、参考文献"] --> EW["码条目与关系图"]
    C7["Context7 · 库名和问题"] --> CI["解析到库 ID，再带问题查片段"] --> CW["指令示例与上游文件"]
    PL["PennyLane · demo.py 与元数据"] --> PB["Sphinx 构建、打包"] --> PW["图文教程、Notebook 与源码"]
    ML["OpenML · 任务 ID"] --> MT["取数据、目标列和测试划分"] --> MW["同一任务下的算法运行"]
```

| 知识库 | 顺着代码能看到怎样的构建过程 | 对本库的取舍 |
| --- | --- | --- |
| OpenAlex | 入队记录按 DOI、PMID、规范化题名统计批内冲突。遇到可能冲突的记录，逐条处理并提交。合并已判定为同一成果的 Work 时，旧 ID 留下去向，来源记录改指目标 Work。Bluvstein 那篇由一个 Work 连到四处收录位置。[分配代码](https://github.com/ourresearch/openalex-guts/blob/8b0e87d0589abb75e03b66dbc7e6b6a00896688f/scripts/queue_record_assign_work.py#L33-L76) · [合并代码](https://github.com/ourresearch/openalex-guts/blob/8b0e87d0589abb75e03b66dbc7e6b6a00896688f/merge/merge_work.py#L55-L83) · [实际记录](https://api.openalex.org/works/W4416075932) | 同一篇从多个问法、多个地址被找到，候选只占一个位置。原图链接仍保留各自版本。 |
| Error Correction Zoo | 表面码的 YAML 同时写了解码适用条件、文献、上位码 ID 和关系说明。例如它解释了为何表面码的 CSS 稳定子构造可推广到高维流形。构建任务读取数据，在独立的站点生成器目录运行 `yarn buildall`，复用文献与关系图缓存。[解码段](https://github.com/errorcorrectionzoo/eczoo_data/blob/1cbdc38c28fd32079c0177b7b591fecd5d2d8127/codes/quantum/qubits/stabilizer/topological/surface/2d_surface/surface.yml#L123-L130) · [关系及说明](https://github.com/errorcorrectionzoo/eczoo_data/blob/1cbdc38c28fd32079c0177b7b591fecd5d2d8127/codes/quantum/qubits/stabilizer/topological/surface/2d_surface/surface.yml#L194-L201) · [站点构建](https://github.com/errorcorrectionzoo/eczoo_data/blob/1cbdc38c28fd32079c0177b7b591fecd5d2d8127/.github/workflows/build-and-deploy-site.yml#L139-L144) | 本库的专题成员写明“这篇回答哪一步”。检索可以按这句话选论文，读者可沿旁边的图号核对。 |
| Context7 | 客户端先带库名和问题调用 `/v2/libs/search`，再带选定的库 ID 和同一问题调用 `/v2/context`，还可指定版本。Stim 页返回的测量示例可追到上游 `doc/gates.md`。公开客户端能说明请求顺序，服务端的分段和排序仍需其他资料才能确认。[查库](https://github.com/upstash/context7/blob/fc8cf8b2331e83072a0562f3a4854ba57a027170/packages/mcp/src/lib/api.ts#L166-L190) · [取片段](https://github.com/upstash/context7/blob/fc8cf8b2331e83072a0562f3a4854ba57a027170/packages/mcp/src/lib/api.ts#L588-L609) · [Stim 条目](https://context7.com/quantumlib/stim) | 回答“哪篇”后还要回答“在哪里”。返回论文 ID、对应原图或章节、版本链接，让 AI 继续读原段落。 |
| PennyLane Demos | 表面码教程的 `metadata.json` 登记分类、参考文献和相关教程。`demo.py` 把码格、稳定子、综合征提取电路按阅读顺序配图。打包代码提取 Sphinx 生成的正文，连同图、Notebook、源代码和依赖一起分发。[教程元数据](https://github.com/PennyLaneAI/demos/blob/c38f8d3ecf8a2108f108e612c04e6e4f1fbff82d/demonstrations_v2/intro_to_surface_code/metadata.json) · [三张图的出处](https://github.com/PennyLaneAI/demos/blob/c38f8d3ecf8a2108f108e612c04e6e4f1fbff82d/demonstrations_v2/intro_to_surface_code/demo.py#L31-L70) · [打包代码](https://github.com/PennyLaneAI/demos/blob/c38f8d3ecf8a2108f108e612c04e6e4f1fbff82d/lib/demo/lib/demo.py#L404-L447) | 在方法图上交代输入、操作与输出；有实现的步骤直接连脚本。教程演示和论文复现分别标明完成范围。 |
| OpenML | Task 59 把数据集 61、目标列、十折分层划分和准确率固定为同一个任务。Python 客户端 `get_task(59, download_splits=True)` 先取任务，再按其中的 ID 取数据和划分。两个算法的预测可对回同一折、同一行。[任务原始字段](https://www.openml.org/api/v1/json/task/59) · [客户端实现](https://github.com/openml/openml-python/blob/ccb524473f91b22a66b8680df569736161ff7b0d/openml/tasks/functions.py#L159-L209) | 对照两篇解码论文时，把数据来自哪台器件、用多少轮、指标如何计数留在运行记录。检索入口用 ID 引到该记录。 |

### 为什么从两种码的页面都能找到对方？

在 Error Correction Zoo 的旋转表面码条目里，贡献者填了别名 `Checkerboard code`，还用图注解释方格内部的稳定子作用于四个比特，边界上的作用于两个。另一个字段 `parents` 指向 `surface`，说明怎样从表面码晶格构造旋转表面码，并指到一篇参考文献的图 8。同一条目里，别名供检索，图注解释这个码，关系说明解释为什么能从另一个码找到它。[条目与图注](https://github.com/errorcorrectionzoo/eczoo_data/blob/1cbdc38c28fd32079c0177b7b591fecd5d2d8127/codes/quantum/qubits/stabilizer/topological/surface/2d_surface/rotated_surface/rotated_surface.yml#L6-L30) · [关系与引用](https://github.com/errorcorrectionzoo/eczoo_data/blob/1cbdc38c28fd32079c0177b7b591fecd5d2d8127/codes/quantum/qubits/stabilizer/topological/surface/2d_surface/rotated_surface/rotated_surface.yml#L69-L72)

```mermaid
flowchart LR
    A["贡献者在旋转表面码条目写入上位码、理由和出处"] --> B["旋转表面码页 · Parents"]
    A --> C["构建时按 code_id 生成反向关系 parent_of"]
    C --> D["表面码页 · Children"]
    B --> E["打开表面码"]
    D --> F["打开旋转表面码"]
```

构建时，数据模型把 `parents` 映射为另一端的 `parent_of`，页面生成器读取子码的名称和同一份关系说明。打开表面码页的 **Children**，可以看到旋转表面码和那条指向图 8 的说明；点进去，在 **Parents** 下就能返回。维护者只需在旋转表面码一侧更新这段说明。[数据模型](https://github.com/errorcorrectionzoo/eczoo_sitegen/blob/0dda221c28a76d963fbb39c6f9e7266256c0fc8c/eczoodb/schemas/code.yml#L25-L30) · [生成子码列表](https://github.com/errorcorrectionzoo/eczoo_sitegen/blob/0dda221c28a76d963fbb39c6f9e7266256c0fc8c/eczoodb/render_code_hierarchy.js#L51-L64) · [表面码页](https://errorcorrectionzoo.org/c/surface) · [旋转表面码页](https://errorcorrectionzoo.org/c/rotated_surface)

**在我们的论文库里试同一种查法。** 从研究目录运行下面两条命令。第一条查丢失解码论文引用了谁，第二条从中性原子架构论文反查谁引用了它。

```sh
python3 scripts/find_papers.py 'arxiv:2611.34891' --limit 1
python3 scripts/find_papers.py 'doi:10.1038/s41586-025-09848-5' --limit 1
```

第一条结果的 `citations` 包含中性原子架构论文。第二条的 `cited_by` 列出库内已核对的三篇，其中一篇正是出发的丢失解码论文。两端共用预印本第 8 页参考文献 [50] 的定位。要回答“网络如何表示丢失”，应从第一条结果的 `question_route.reading_url` 打开第 4 页图 2a。这样，AI 可以顺着引用发现另一篇论文，也能找到支持具体答案的那张图。[引用关系的实现](../scripts/find_papers.py#L124-L138) · [第 8 页参考文献](https://arxiv.org/pdf/2611.34891v1#page=8) · [第 4 页图 2a](https://arxiv.org/pdf/2611.34891v1#page=4)

七比特逻辑零态的例子沿用了 Zoo 的写法。Zen 图 5 和 Lahiri 表 I 都引用 Goto，前者沿用他的编码段来搜索验证线路，后者逐个检查他图 1(c) 里的单故障。在引用方保存被引论文的稳定 ID、这句话和图表位置，就能从 Goto 反查两种用法。书目里的箭头和双向查询共用这三条引用记录。[线路之间的关系图](AI_QUANTUM_PAPERS.md#七比特逻辑零态只用一个辅助比特够吗未触发警报的单故障还能纠正吗) · [Zen 图 5](https://arxiv.org/pdf/2402.17761v1#page=10) · [Lahiri 表 I](https://arxiv.org/html/2611.18504v1#S2.T1)

### 同一句话里有两个研究目标时

多查一次怎样写进程序，可以对照 LlamaIndex 的查询合并组件。它保留原问，可让模型生成补充问法，每条都执行检索，再合并结果。可选的一种合并方法按节点哈希认出同一段材料，再累计它在各张结果表里的倒数排名。五家知识库解决的是资料如何组织，这个组件解决的是怎样查同一批资料。[生成补充问法](https://github.com/run-llama/llama_index/blob/abf5e30743f8c2c46fce69c9a935091e10423fb9/llama-index-core/llama_index/core/retrievers/fusion_retriever.py#L83-L111) · [执行各查询](https://github.com/run-llama/llama_index/blob/abf5e30743f8c2c46fce69c9a935091e10423fb9/llama-index-core/llama_index/core/retrievers/fusion_retriever.py#L265-L299) · [按排名合并](https://github.com/run-llama/llama_index/blob/abf5e30743f8c2c46fce69c9a935091e10423fb9/llama-index-core/llama_index/core/retrievers/fusion_retriever.py#L113-L149)

```mermaid
flowchart LR
    Q["读者问：超导腔能制备指定态，也能延长寿命吗？"] --> A["按对象和目标查：振子＋制备"]
    Q --> B["按对象和目标查：振子＋寿命"]
    A --> C["制备仿真 · 图 5"]
    B --> D["存储实验 · 图 3d"]
    C --> E["每个目标优先留一篇，按论文 ID 合并"]
    D --> E
    Q --> F["原句也做书目检索"]
    F --> E
```

本库在机器索引的 `search_goal_groups` 维护对象、目标和中英文问法，`paper_questions.members` 维护各篇的贡献、原图位置和链接。补查时把这两处连起来，按书目的稳定 ID 去重。这样新增问法只需改索引，也能复用以前读论文时找到的图。目前覆盖振子制备与存储、量子点粗调与自旋振荡两组。实际测试中，先给每个目标留一个位置，才让超导腔实验进入前三；联网作答的收益还要看模型自己能否找到那篇论文。[机器索引](../catalog/knowledge.json) · [检索实现](../scripts/find_papers.py) · [三组联网答卷的逐篇对照](RESEARCH_PRACTICE.md#自动补查后联网-gpt-少漏了论文吗)

## 用光子阻塞检验这套做法

假设有人问“单个原子造成光子阻塞时，扣背景前后的零延迟关联怎么比较？”只从开放获取链接取文件，会遇到一个真实的歧义。OpenAlex 将 Nature 实验条目连到 `quant-ph/0507065`。Caltech 也在同一条记录下列出这份 PDF。打开论文，引言把实验列为作者此前发表的工作，本文给出理论模型。[OpenAlex 实验条目](https://openalex.org/W2140322314) · [Caltech 馆藏](https://authors.library.caltech.edu/records/ev7p1-k4c06) · [理论稿](https://arxiv.org/abs/quant-ph/0507065)

| 想找什么 | 可直接引用的位置 | 在知识库中如何辨认 |
| --- | --- | --- |
| 零延迟关联的实测值、扣背景的影响 | [实验笔记第 4 节](kimble/blockade-experiment-2005.md#4-主要结果与参照)并排列出两种处理，[Nature Fig. 3a](https://www.nature.com/articles/nature03804/figures/3)展示扣背景后的数据 | 实验论文有 DOI，期刊提供图和图注。全文清单按实际保存的文件标记为 `supplement_only`。 |
| 补充计算用了哪些假设 | [实验补充材料](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content)的 Fig. 1、Fig. 2 | 这份文件与实验共用来源 ID，角色为 `supplement`。 |
| 多能级理论如何得到光子关联 | [理论笔记第 2 节](kimble/blockade-theory-2005.md#2-方法与直觉)及[理论稿 §III、§V](https://arxiv.org/abs/quant-ph/0507065) | 理论稿有独立来源 ID。实验馆藏下的同一稿件在本库标作 `different_paper`。 |

用新旧两版 Agent 指南中的查询试了四个词。旧版只有“量子跳跃”返回了预期来源。改后“扣背景”直达实验，“按钮式传态”直达述评，“量子跳跃”仍能找到 1985 年的方案。“光子阻塞”返回四项，包含各自带解读路径的实验与理论稿。这四个词来自本次整理的案例，尚无全库检索命中率或耗时测量。

## 按什么顺序采用

1. **先缩短答案路径。** 本次先在 Kimble 阅读索引补了三个常见问题，并给相邻的实验和理论条目写明中文检索理由。以后遇到“搜到了论文，还要翻许久”的提问，就把实际用到的图、页或段落补进对应专题。在评价改动时，用同一批问句比较首次命中正确来源的比例，并记录找错版本的例子。
2. **再补有意义的覆盖。** 从已有论文的引用关系找候选，能从原文或摘要说清任务和方法，就把来源与实际阅读范围登记到逐篇书目。随后按需要补全文、解读和实现。读论文数量看[书目](AI_QUANTUM_PAPERS.md)，问哪些论文有代码看[实现登记](../PAPERS.md)。
3. **先给常被问到的算法接通代码和结果。** 直接复用现有论文、项目、实验和运行 ID，在读者入口连到作者版本、本地脚本和比较报告。运行数值仍从原结果里读。第一次优先处理“找不到脚本”或“无法判断结果能否相比”的条目。[代码目录](CODE_INDEX.md) · [Agent 指南](AGENT_GUIDE.md)

这套做法也用于[自动实验、量子纠错与神经解码的内容盘点](CORE_TOPIC_COVERAGE.md)。例如，从自旋调参论文的参考文献可以追到双器件实验，并查到作者如何判定调参成功。

我们也用同一个 GPT 试了这条查找路径。四道量子纠错题，直接离线答时仅给出了 AlphaQubit 约 6% 的相对降幅和部分实验限制。提供三篇论文共用的笔记后，前三道都答全了。第四道追问同一张表的另一行，两个联网组都查到了。[对照结果、测试条件与四组原答](GPT_QEC_COMPARISON.md)
