# Kimble 资料目录与来源快照

原始目录获取日期：2026-11-11；文件状态更新：2026-12-04。[专题导读](../../docs/KIMBLE_LAB.md)、[完整书目](../../docs/KIMBLE_BIBLIOGRAPHY.md)和[代码与资料](../../docs/KIMBLE_RESOURCES.md)提供可读入口。本目录提供合并书目、资料出处和[逐条全文清单](FULLTEXT_STATUS.md)。`fulltext/` 是本地阅读缓存，已排除 Git 跟踪；GitHub 不分发整批 PDF、视频或第三方软件副本。

![怎样从 Kimble 的资料目录找到对应来源？ 先确定出版记录，按同一作品的题名与版本匹配 → 分为「书目和文件，作者目录、旧实验室目录与全文清单」和「配套材料，数据记录、视频或代码的独立来源」两路 → 回到目标材料，确认它对应的论文、版本和可读范围。](figures/readme.svg)

## 覆盖范围

- Caltech 作者 feed：255 条，1973-12 至 2020-11-24，185 article、65 book_section、4 monograph、1 teaching_resource。
- 旧实验室 XML：85 个条目，含同一研究的不同版本。对照作者 feed 后补出两篇 1997 年 Journal of Modern Optics 文章，合并书目共 257 条。
- 学位论文不在收录范围内，原导师目录快照已移出本目录及知识索引。
- 2026-11-11 的作者记录 API 快照：50 条取得，含 107 个文件条目；205 条返回 HTTP 429。文件元数据获取成功不等于已逐个下载文件。
- CaltechDATA：三条记录，各含一份电影；不是完整数值或原始实验数据集。
- 作者代码：trajectory_julia；保存固定提交身份和静态阅读范围，未运行。作者身份出处见[代码说明](../../docs/KIMBLE_RESOURCES.md#作者轨迹代码)。

这是指定来源在获取日的目录覆盖，不是全球完整性证明。官方作者目录之外可能还有尚未归档的研究论文、讲义和软件；后续年份的搜索命中若只是引用 Kimble，也不能算他的新论文。

2026-11-19 的近期查漏结合官方作者目录、arXiv 作者检索和候选出版社页面，未确认新增记录；详细范围见[阅读索引](../../docs/KIMBLE_READING_INDEX.md#为什么近期论文看起来少)。下表列出获取日对应的原始来源，旧实验室 XML 本次未能重新取得。

## 文件与出处

| 本地文件 | 原始来源及说明 |
| --- | --- |
| [FULLTEXT_STATUS.md](FULLTEXT_STATUS.md) / [fulltext-status.json](fulltext-status.json) | 2026-12-04 逐条文件清单：来源、版本、主文件/补充/勘误分类、大小与哈希、阅读范围和未取得记录；保留旧快照原样 |
| combined.json（公开版未附） / combined.bib（公开版未附） | [官方作者 feed](https://feeds.library.caltech.edu/people/Kimble-H-J/)；原始书目与摘要，未改写字段 |
| publications_newest.xml（公开版未附） | [旧实验室出版清单](https://www.its.caltech.edu/~qoptics/publications_newest.xml)，原样保存 |
| extra-single-photon.json（公开版未附） | [Crossref 10.1080/09500349708231869](https://api.crossref.org/works/10.1080/09500349708231869)，用于确认旧站新增记录的题名、作者与发表信息 |
| extra-state-transfer.json（公开版未附） | [Crossref 10.1080/09500349708231842](https://api.crossref.org/works/10.1080/09500349708231842)，同上；作者次序与旧站有差异，未擅自消除 |
| extra-publications.bib（公开版未附） | 根据上述两份 Crossref 结果生成的增补 BibTeX；不是官方作者 feed 的一部分 |
| [publications.json](publications.json) | 257 条合并书目，保留来源名和稳定记录 ID；省略摘要，原摘要仍在快照中 |
| author-files.json（公开版未附） | 50 条 `/api/records/{id}` 返回中的文件、版本、rights 与 related_identifiers；另保留全部 255 次获取状态 |
| data-records.json（公开版未附） | 两条 CaltechDATA 搜索 API 结果及光镊电影公开 HTML 的 `data-record` 元数据；后者直接 API 返回 403，公开页面仍可读 |
| manifest.json（公开版未附） | 获取日期、覆盖计数、原始快照 URL 与 SHA-256、代码固定提交、阅读范围和缺项 |

原始 API/HTML 临时副本留在工作区 `tmp/kimble-20261111/`，本批阅读缓存位于 `tmp/kimble-reading/`，不作为文档的唯一来源。外部代码和 PDF 的链接始终指向官方记录或固定提交。索引不需要复制整个临时目录，也不把临时缓存当作可以重新分发的资料包。

## 合并和版本规则

先按 DOI 和官方记录 ID 对照，再检查标题差异；例如 quasi-1D 与 quasi-one-dimensional 是同一篇 Green 函数论文，不新增记录。不同 DOI 的会议稿和期刊稿分别保留，不能按相同标题直接删重。旧站选择性辐射的预印本与期刊条目也不另外制造一项研究成果。

两篇补入记录为 DOI `10.1080/09500349708231869` 与 `10.1080/09500349708231842`。后者在 Crossref 和旧站的 Kimble/Mabuchi 作者顺序不同，书目说明差异并按 Crossref 展示；Optica 2020 的 feed 作者姓名形式“Baptiste, J.-B.”也保留待核。原始快照不因人工展示而被改写。

文档只登记背景材料，不修改 `catalog/papers.json`、`catalog/runs.json` 或已有论文完成情况。新增来源从 `catalog/knowledge.json` 进入，精确运行结果仍回到原目录。
