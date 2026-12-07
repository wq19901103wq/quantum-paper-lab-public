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
