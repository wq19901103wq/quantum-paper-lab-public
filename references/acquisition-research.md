# 论文获取方案调研

调研日期：2026-10-23。证据范围为公开 README、仓库目录及下列获取/排序源代码；未安装第三方项目，未验证它们在本研究方向的实际推荐效果。

![从已知论文出发，如何发现下一批可读材料？ 已有兴趣清单，用种子论文标出相关主题 → 扩展检索来源，用分类订阅和论文元数据发现候选 → 去重与排序，对应预印本和正式版并记录相关依据 → 核对可读材料，保留原文入口，再判断是否值得精读。](figures/acquisition-research.svg)

## 当前优先级

- 用户明确：获取论文是核心。先解决覆盖、相关性和可读材料获取。
- 研究重点：AI 用于量子自动实验/校准、量子纠错与神经解码；结合参考库关注中性原子、重排、成像读出和实验平台相关工作。
- 初始参考文献已整理到 `papers.json`，作为兴趣种子和回溯检查材料。

## 值得参考的项目

| 项目 | 已核对的能力 | 对本项目的价值与边界 |
| --- | --- | --- |
| [PaperRadar](https://github.com/zcz718/paperradar) | arXiv、Semantic Scholar，以及 Crossref/OpenAlex/CORE 等来源适配；关键词初筛后可由运行它的 agent 按研究描述重排 | 获取层最值得优先参考。无 agent 的定时运行会退回关键词排序；OpenAlex/CORE 等有配置条件。仍须评估量子领域覆盖 |
| [zotero-arxiv-daily](https://github.com/TideDra/zotero-arxiv-daily) | 从 Zotero 有摘要的收藏文献构建兴趣库；本地语义编码候选与种子摘要，按收藏新近程度加权排序；来源包括 arXiv 等预印本 | 适合参考论文驱动的新论文发现。若直接用现有项目需先把参考库导入 Zotero；其他生物/化学源对本方向价值有限，期刊覆盖仍需补充 |
| [PaperFlow](https://github.com/OpenRaiser/PaperFlow) | 从文字/PDF 等建立画像；README 描述 arXiv/OpenReview/期刊获取、个性化推荐和阅读反馈；已查看 arXiv 获取实现 | 适合参考兴趣画像与反馈闭环。是首个公开版本，真实推荐需要语义编码配置，默认 mock/hash 演示不能证明推荐质量；未逐一验证期刊来源 |
| [arxiv-sanity-lite](https://github.com/karpathy/arxiv-sanity-lite) | 给论文打标签，用摘要 TF-IDF 特征和 SVM 推荐同类新论文 | 可作为简单基线；量子分类覆盖需调整，缺少多来源获取 |
| [quantum-ai-radar](https://github.com/Neetx/quantum-ai-radar) | 量子与 AI 趋势、报告及来源清单，包含 QEC、AI-for-quantum hardware、实验自动化 | 可补充领域来源与追踪对象；仓库主要是内容和运行规程，尚未验证为可直接部署的推荐服务，其广泛 QML 内容也需筛选 |

补充领域来源：[QEC arXiv Daily](https://www.siddhant-singh.com/qecarxiv/) 是人工选取 QEC 论文、AI 编写简报的资料库，可搜索并下载数据。适合作为纠错方向的查漏材料；不能据此声称覆盖自动实验或已存在可用的每日邮件服务。

## 建议的获取结构

1. **新论文获取**：以 arXiv 为首要预印本源，覆盖 `quant-ph`、`physics.atom-ph`、`physics.optics`、`cond-mat.quant-gas`；以针对量子应用的查询补充 `cs.LG`/`cs.AI`，避免全量计算机科学分类压过物理文献。
2. **期刊与元数据补全**：Crossref/OpenAlex/Semantic Scholar 用于检索期刊记录、补充 DOI/作者/开放版本。Nature、Nature Physics、npj Quantum Information、Quantum、PRL、PRX Quantum 等列为需要评估覆盖的期刊目标；尚未实现自动接入。
3. **沿参考文献扩展**：用种子论文的引用、被引和作者相关工作扩展候选，补足标题不含显式 AI 关键词的论文。关联检索和语义相似度需要分别保留来源说明。
4. **分方向排序**：自动实验/校准、QEC/神经解码、中性原子与实验平台分别排序。保留核心交叉研究与相关背景工作的标记，避免少数方向被混合画像淹没。
5. **内容获取**：保存题名、摘要、作者、时间、DOI/arXiv ID、原始链接及开放 PDF/HTML 入口；下载成功、仅摘要、全文不可用分别记录。检索到 DOI 不等于取得全文。
6. **去重和时间管理**：合并 arXiv 与正式发表版本；区分首次发表、版本更新、索引/DOI 注册时间与本系统发现时间。

筛选需理解论文解决的实际问题：AI 用于量子实验、解码和控制，与量子算法用于经典机器学习应明确标记；真实实验、模拟和纯理论同样应分别标记。相关性排序不能单凭量子/AI 两个词或引用量。

## 已确认的实现细节

- [Zotero 本地相似度](https://github.com/TideDra/zotero-arxiv-daily/blob/main/src/zotero_arxiv_daily/reranker/local.py)：SentenceTransformer 编码候选与种子摘要，再计算相似度。
- [Zotero 排序](https://github.com/TideDra/zotero-arxiv-daily/blob/main/src/zotero_arxiv_daily/reranker/base.py)：按种子收藏日期排序，用位置衰减权重加权相似度。这不是逐主题覆盖保证。
- [Zotero 获取流程](https://github.com/TideDra/zotero-arxiv-daily/blob/main/src/zotero_arxiv_daily/executor.py)：排除缺少摘要的收藏记录，可按收藏夹路径选取兴趣库。
- [PaperRadar 获取编排](https://github.com/zcz718/paperradar/blob/main/scripts/search_papers.py)：确有额外来源注册和统一结果处理代码。
- [PaperRadar Crossref 适配](https://github.com/zcz718/paperradar/blob/main/scripts/sources/search_crossref.py)：实际请求按 DOI `created` 日期过滤，区别于部分注释中的 indexed 描述。DOI 创建时间仍不是论文首次发表时间，且 Crossref 记录可能缺摘要。
- [PaperFlow arXiv 获取](https://github.com/OpenRaiser/PaperFlow/blob/main/skills/arxiv-fetcher/scripts/fetch_arxiv.py)：有分类/API 查询及列表页解析实现。README 的广泛来源声明不等于本次已逐源实测。

## 获取能力的验收建议

- 把现有参考论文区分为核心目标、相关背景、综述/论文等类型；它们不是天然均衡的评测集。
- 回溯已知论文发表时间，检查获取层是否能找回，记录每条漏检来自来源覆盖、查询、日期窗口还是筛选规则。
- 用留出的参考论文检查推荐，避免把同一篇种子直接作为找回成功；同时人工检查一段固定时间内的新候选。
- 分别报告每个方向的获取数量、人工判断相关的比例、种子回溯召回、重复率、摘要/PDF 可用率与来源失败情况。
- 用同一候选集比较现有规则排序、语义种子匹配和按研究描述重排，再决定采用的排序方案。

当前代码仍是 arXiv 获取与规则筛选初版。先前一次最新 RSS 公告批次取回 95 篇、筛中 0 篇，仅说明那次公告批次及当前规则的结果，不能推断一周内没有相关论文。已完成的离线规则测试也不能替代多来源获取与真实相关性的验收。
