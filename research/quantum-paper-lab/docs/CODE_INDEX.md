# 代码目录

由 `scripts/render_code_index.py` 从实际签名和注释生成；修改源码后重新生成。

[文档导航](README.md) · [公共接口与架构](ARCHITECTURE.md)

![从研究方向、模块签名和实验脚本查到运行结果](assets/guide-code-index.svg)

| 范围 | 脚本数 | 入口 |
| --- | ---: | --- |
| 总仓库 | 8 | 本页下方 |
| 原子重排 | 122 | [代码目录](../directions/rearrangement/CODE_INDEX.md) |
| 成像、光镊生成与读出 | 71 | [代码目录](../directions/imaging-readout/CODE_INDEX.md) |
| 实验控制与自动优化 | 351 | [代码目录](../directions/control/CODE_INDEX.md) |
| 纠错与神经解码 | 492 | [代码目录](../directions/qec/CODE_INDEX.md) |
| 编译与调度 | 20 | [代码目录](../directions/compilation/CODE_INDEX.md) |

共 1064 个自有脚本。以下说明来自源码注释；生成目录不运行算法。

## [catalog_io.py](../scripts/catalog_io.py)

为文档与看板共用论文、源码和运行记录，只依赖 Python 标准库。

从原文档生成器迁移读取逻辑，保留原有引用和运行状态检查。
不会抓取、运行实验或更改文件。

### `load_catalog()`

返回 (papers, projects, runs) 并校验唯一 ID、关联、方向和结果路径。

只接受仓库内部结果文件；统一运行器要求 passed、退出码 0 和匹配的 ID。
standalone 的 passed 只确认脚本内部完成；evaluation_pending 还要求
明确退出码 0，表示输入生成完成、模型评估尚未完成。
outside_tolerance 表示完成对照后超差，指标文件也须明确记录 passed=false。
论文复现必须提供版本、拆分、协议、报告值、观测值与剩余差异；
本函数不会判断结论真伪。

## [export_dashboard.py](../scripts/export_dashboard.py)

Export reviewed implementation states to the existing dashboard, without fetching papers.

### `exports(dashboard)`

将研究清单转换为看板的源码、论文关联、实现状态与知识库四份 JSON。

输入 dashboard 为现有站点目录，返回 {目标路径: 字典}；不写文件。
沿用现有类别；知识库展示相对路径与自有源码，隐藏本机绝对路径。

### `main()`

写入四份看板数据，或用 --check 检查一致性；不联网抓取、计费或部署。

## [export_knowledge.py](../scripts/export_knowledge.py)

Build the dashboard's searchable research map from existing documents and catalogs.

Only reads owned text files and explicitly linked result artifacts. Does not run
experiments, fetch sources, or package datasets, checkpoints and dependencies.

### `clean(value)`

Keep repository-relative references, omit workstation-only absolute paths.

### `thread_overview(knowledge)`

从脉络文档和阅读脉络专题构建九条线：编号、线名、问题、分组与锚点条目。

线名与问题取自文档标题行，分组取自总览图 subgraph，锚点来自
reading-threads 专题关系，entry id 与看板条目对齐。

### `build_knowledge()`



### `build_knowledge.add(kind, key, title, summary='', **rest)`



### `build_knowledge.connect(a, b, reason)`



### `build_knowledge.relative(path)`



### `build_knowledge.resolve(owner, href)`



### `build_knowledge.read_file(path, kind='file', key=None, title=None, summary='', topics=None, category=None)`



## [find_papers.py](../scripts/find_papers.py)

从 AI × 量子书目按问题、题名或稳定 ID 查找原文、笔记与关联运行。

### `anchor(heading)`



### `normalize(value)`



### `variant_pattern(form)`

生成可紧贴中文、能区分完整英文词的术语匹配式。

### `tokens(value, *, query=False)`

书目保留原词以便部分匹配。问句里同一术语只计一次。

### `catalog(name)`



### `by_id(rows)`



### `run_material(run, experiments)`

从指定运行取出指标文件、运行记录及已登记的脚本入口。

### `bibliography_records(knowledge, papers)`

按书目 ID 连接来源、解读和运行，给有明确出处的问题附上具体章节。

### `publication_ids(text)`

取文中的 DOI 和 arXiv 编号，同一预印本的不同版本共享书目 ID。

### `identifiers(record)`

索引题名、稳定 ID、来源网址及对应的 DOI 和 arXiv 编号。

### `alternatives(terms)`

把同一概念的不同写法合成一个匹配式。

### `thread_index(knowledge, records)`

从阅读脉络专题解析九条线：reason 前缀按编号分组，问题取自脉络文档标题。

锚点与书目条目重叠时沿用书目登记（bibliography_records 已去重）；
每条线的检索命中只返回该线锚点，不改变普通查询的排序。

### `question_index(knowledge)`

命中每一列概念才归入一组。论文按阅读顺序排列，点名的作者或平台优先。

### `class PaperSearch()`

为两份交叉书目建立本地查询索引。

### `PaperSearch.__init__(self)`



### `PaperSearch.matching_threads(self, query)`

按书目或转述命中某条脉络线，返回对应线索锚点。

编号或完整线名总是可信；线名核心词只有在查询接近该线
（或本身就是核心词）时才命中，避免长提问顺带说到主题
就被拽进某条线。

### `PaperSearch.find(self, query, limit=None, *, for_answer=False)`

先查题名、任务、编号和已知专题。普通提问按需拆分研究目标，再返回相关论文。

### `PaperSearch.find_goals(self, query, limit, *, for_answer=False)`

分别检索同一对象的多个目标。作答时保留各目标前几篇的并集。

### `PaperSearch.answer_materials(self, query, followups=(), limit=None)`

保留原问和各次补查的候选，逐篇带上研究目标和原图出处。

### `PaperSearch.rank(self, query, scope=None)`

按问句与书目描述的匹配程度排序，可用论文 ID 集合限定检索范围。

### `main()`



## [render_catalog.py](../scripts/render_catalog.py)

Validate recorded integrations and render the paper and direction indexes.

### `bibliography(papers)`



### `documents()`

读取并校验清单，返回 {Markdown路径: 内容}；总表与五方向文档共用一份状态。

### `main()`

生成逐篇文档；--check 仅比较内容并在过期时退出，不运行任何算法。

## [render_code_index.py](../scripts/render_code_index.py)

从自有 Python 脚本静态生成代码目录，无需安装五个方向的科学计算依赖。

生成总索引与各子仓库 CODE_INDEX.md，方便从说明直接找到源码。
只读取 scripts/*.py，不导入模块，不遍历上游、结果、环境或测试目录。

### `interfaces(nodes, prefix='')`

按源码顺序递归列出类、函数、方法和嵌套函数，返回 (限定名, AST节点)。

### `module_document(path, link)`

解析一个脚本并返回包含源码链接、签名与注释的 Markdown 段落。

link 是相对生成文档的源码路径。签名来自 AST；注释直接取自 docstring。
缺少注释的接口仍列出签名，生成目录不承担代码质量检查。

### `documents(root=ROOT)`

返回总索引与五个方向代码目录的 {Path: 内容}，不写入文件。

从当前 checkout 的 scripts 目录读取；各子仓库的源码链接可独立使用。

### `main()`

写入总仓库和各方向的代码目录。

## [render_figure_page.py](../scripts/render_figure_page.py)

把回答引用的 PDF 图页渲染成整页 PNG，保留面板、图例与图注。

### `main()`



## [run_experiment.py](../scripts/run_experiment.py)

Run a pinned integration and preserve its command, environment, log and result.

Use --list to see entries. Each direction owns its Python environment and code.
Upstream repositories are kept outside the published source tree, never copied.

### `git(path, *args)`

在指定仓库运行只读 Git 子命令，返回去掉首尾空白的文本；命令失败直接抛错。

### `main()`

解析实验 ID 与新输出目录，校验上游版本并运行子进程。

超时单位为秒；成功需退出码为 0 且 metrics.json 存在。写入命令、环境、
日志和代码哈希到 run.json；passed 仅表示接入完成，不代表论文复现。
