# Kimble 原文文件获取清单

更新：2026-12-04。[阅读索引](../../docs/KIMBLE_READING_INDEX.md) · [书目](../../docs/KIMBLE_BIBLIOGRAPHY.md) · [逐文件 JSON](fulltext-status.json)

257 条书目；1989–2020 年 218 条为本批获取范围，39 条早期背景不在本批。main 表示该出版条目的匹配主文件（含期刊、会议、章节），不保证全部版本已齐，不代表已读或可再分发。

## 当前数量

| 项目 | 数量 |
| --- | ---: |
| 已保存匹配主文件的出版记录 | 185 |
| 单列的勘误记录 | 1 |
| 仅有补充，缺正文 | 1 |
| 尚无匹配主文件 | 31 |
| 未列入本批获取的早期背景记录 | 39 |

共保存 308 个文件条目，按 SHA-256 去重为 306 份：主文件 281 个、独立补充 23 个、勘误 3 个、误关联的另一篇论文 1 个。主文件记录按原书目类型分为：149 条 article、32 条 book_section、3 条 monograph、1 条 teaching_resource。

同一论文的预印本和正式版不增加论文数；会议摘要和章节不改称期刊论文。PDF 页数包括出版封面等附页。已保存不等于全部版本完整，也不等于已阅读。原书目现有 40 篇笔记（33 篇正文通读、7 篇选读）；相关团队另有 22 篇，不纳入此下载清单。

## 12 月 4 日续补

- 新增 2009 年 [Neoclassical Light – An Assessment of the Voyage into Hilbert Space](https://doi.org/10.1088/1742-6596/196/1/012015) 的 IOP 正式全文：9 页 PDF，含 1 页出版封面与 8 页正文；题名、作者及 DOI 相符。仅确认取得，尚未通读，不增加阅读笔记数。
- 重试 29 个尚缺正文的出版社 PDF 入口，均返回 HTML 或访问限制。实验室旧站的 [出版列表 XML](https://www.its.caltech.edu/~qoptics/publications_newest.xml) 仍可访问；2017 展望与 2005 光子阻塞实验的分享链接本次均返回空响应。
- 剔除三个不完整或不匹配候选：2017 同题组会幻灯片、2005 远程纠缠论文（误候选为 2004 综述）、大学保存的太赫兹论文 PDF（仅夹带 2017 展望首页）。这些文件不计入目标主文件。
- 大学教学页、书籍库与 ResearchGate 的候选入口分别遇到访问验证、登录页和 HTTP 403；具体 URL 与结果保留在 JSON 的 attempts。这里记录本次尝试范围，不表示已穷尽所有公开副本。

## 此前修正与补齐

- 合并 11 月 30 日初始获取、12 月 3 日失败重试和已有阅读缓存，逐文件保留来源、页数、大小与 SHA-256；扫描文件的官方校验和与题名检查方式单列。
- 三份 PNAS SI 改归补充；ncomms5343.pdf 为 2014 年量子真空力俘获正文；纳米光纤阱勘误与研究正文分开。
- 2005 年 Nature 光子阻塞实验正文仍缺。0507065.pdf 是另一篇理论文献；nature03804-s1.pdf 已保存但未读，不能算实验正文到手。
- 补入 1998 传态、2000 原子腔显微镜和 2009 四光模论文已有公开副本；外部来源与官方存档分别标注。
- 重试补回微球腔 QED、1995 条件相移等缺失条目；保留预印本题名和页内日期与版本标记不一致的情况。

## 待补主文件

| 年份 | 原书目题名 | 当前情况 |
| --- | --- | --- |
| 2017-01 | [Quantum optics, what next?](https://authors.library.caltech.edu/records/rzyx2-f9q44) | 尚无匹配主文件；article |
| 2005-08-19 | [Comment on "Quantum State Transfer Between Matter and Light"](https://authors.library.caltech.edu/records/tywfb-83968) | 尚无匹配主文件；article |
| 2005-07-07 | [Photon blockade in an optical cavity with one trapped atom](https://authors.library.caltech.edu/records/ev7p1-k4c06) | 仅有补充，缺正文；article |
| 2004-10 | [Quantum Information Processing in Cavity-QED](https://authors.library.caltech.edu/records/dn0ef-kxm68) | 尚无匹配主文件；article |
| 2004-06-17 | [Quantum physics:  Push-button teleportation](https://authors.library.caltech.edu/records/vpd8r-7tm37) | 尚无匹配主文件；article |
| 2003 | [Teleportation of Continuous Quantum Variables](https://authors.library.caltech.edu/records/9yb58-0v867) | 尚无匹配主文件；book_section |
| 2003 | [Leonard Mandel Symposium](https://authors.library.caltech.edu/records/9mt9p-85x62) | 尚无匹配主文件；book_section |
| 2003 | [Experimental Realization of Continuous Variable Teleportation](https://authors.library.caltech.edu/records/s4q6m-rak30) | 尚无匹配主文件；book_section |
| 2003 | [Dynamics of single-atom, single-photon trapping in cavity QED](https://authors.library.caltech.edu/records/anvka-het62) | 尚无匹配主文件；book_section |
| 2003 | [Cavity QED with Strong Coupling — Toward the Deterministic Control of Quantum Dynamics](https://authors.library.caltech.edu/records/gj63n-xy918) | 尚无匹配主文件；book_section |
| 2003 | [A Thumb-Nail Sketch of the Career of Professor Leonard Mandel](https://authors.library.caltech.edu/records/2v25r-ty056) | 尚无匹配主文件；book_section |
| 2000 | [Teleporting an Atomic Wavepacket](https://authors.library.caltech.edu/records/9qv73-2zx70) | 尚无匹配主文件；book_section |
| 2000 | [Quantum Networks for Distributed Quantum Information Processing](https://authors.library.caltech.edu/records/q2b1f-3vk31) | 尚无匹配主文件；book_section |
| 2000 | [Dense Coding for Continuous Variables](https://authors.library.caltech.edu/records/wg0at-dgk67) | 尚无匹配主文件；book_section |
| 1999 | [Quantum Teleportation](https://authors.library.caltech.edu/records/hpxsa-btx06) | 尚无匹配主文件；book_section |
| 1999 | [Physical Implementations for Quantum Communication in Quantum Networks](https://authors.library.caltech.edu/records/qw0qz-05a96) | 尚无匹配主文件；book_section |
| 1999 | [Cavity QED — where's the Q?](https://authors.library.caltech.edu/records/gt8tz-31r10) | 尚无匹配主文件；book_section |
| 1997-12-15 | [Non-classical light 20 years later: an assessment of the voyage into Hilbert space](https://authors.library.caltech.edu/records/7mg6n-8yr73) | 尚无匹配主文件；article |
| 1997-11 | [Deterministic generation of a bit-stream of single-photon pulses](https://doi.org/10.1080/09500349708231869) | 尚无匹配主文件；article |
| 1997-10 | [Quantum state transfer in a quantum network: A quantum-optical implementation](https://doi.org/10.1080/09500349708231842) | 尚无匹配主文件；article |
| 1996 | [Optical Cavity QED](https://authors.library.caltech.edu/records/tvsy1-17t42) | 尚无匹配主文件；book_section |
| 1996 | [Nonclassical excitation for atoms in a squeezed vacuum](https://authors.library.caltech.edu/records/dk8kv-5pk32) | 尚无匹配主文件；book_section |
| 1996 | [Flying Qubits in Cavity QED](https://authors.library.caltech.edu/records/zb2bj-xx417) | 尚无匹配主文件；book_section |
| 1996 | [Cavity Quantum Electrodynamics with a Capital Q](https://authors.library.caltech.edu/records/cd46p-ery14) | 尚无匹配主文件；book_section |
| 1993 | [Quantum electrodynamics in an optical cavity](https://authors.library.caltech.edu/records/gkbpw-xhz03) | 尚无匹配主文件；book_section |
| 1993 | [Fock state superpositions in cavity QED with dark atoms](https://authors.library.caltech.edu/records/ypf73-kdv61) | 尚无匹配主文件；book_section |
| 1992-09 | [Realization of the Einstein-Podolsky-Rosen paradox for continuous variables in nondegenerate parametric amplification](https://authors.library.caltech.edu/records/0ejft-zsy08) | 尚无匹配主文件；article |
| 1992-09 | [Atomic spectroscopy with squeezed light for sensitivity beyond the vacuum-state limit](https://authors.library.caltech.edu/records/q9v2b-s9z44) | 尚无匹配主文件；article |
| 1990 | [Squeezed state generation and nonclassical correlations in nondegenerate parametric down conversion](https://authors.library.caltech.edu/records/hm9s3-dg720) | 尚无匹配主文件；book_section |
| 1990 | [Absorptive optical bistability in two-state atoms](https://authors.library.caltech.edu/records/wv63d-m6d28) | 尚无匹配主文件；book_section |
| 1989 | [Quantum Fluctuations in Optical Measurements](https://authors.library.caltech.edu/records/fdngm-tnt29) | 尚无匹配主文件；book_section |
| 1989 | [Dissipative Quantum Dynamics in Cavity Quantum Electrodynamics](https://authors.library.caltech.edu/records/t35r0-tsk87) | 尚无匹配主文件；book_section |

## 使用与发布

逐文件 JSON 是本次文件存量的来源；阅读范围以知识索引及逐篇笔记为准。没有改变论文实现或运行状态。下载失败历史保留在 attempts，后续成功不会抹掉先前失败。

本地 PDF 位于 `references/kimble/fulltext/`，GitHub 仅同步中文笔记、元数据、来源链接和文件摘要，不分发整批论文 PDF。公开下载不自动表示获得再次分发许可。JSON 中的 path 用于本机定位；远端用户使用 url 获取原文件。
