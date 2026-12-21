# Agent 阅读与数据使用指南

公开版从[逐篇书目](AI_QUANTUM_PAPERS.md)和[主题索引](../catalog/knowledge.json)进入，再沿文档中的相对路径找到源码与结果。

[文档分类](README.md) · [知识库](KNOWLEDGE_BASE.md) · [机器可读索引](../catalog/knowledge.json)

从问题找到相关概念，再沿稳定 ID 找原论文、源码项目、实验入口和运行文件。现有文件位置与历史结果保持不变；`catalog/knowledge.json` 只提供分类、别名、关系与数据说明，论文完成状态仍由原目录维护。

Kimble 文件取得情况从[全文清单](../references/kimble/FULLTEXT_STATUS.md)（`kimble-fulltext-status`）进入；逐条 JSON 使用原书目的稳定 ID，文件保存与正文阅读分别记录。新增[1995 条件相移](kimble/conditional-phase-shifts-1995.md)（`kimble-conditional-phase-shifts-1995`）已读正式版全部四页。

![怎样从一句研究问题找到可以引用的结果？ 问题中的现象或方法，在知识索引中匹配主题名、别名与关键词 → 稳定 ID，沿主题关联找到论文、数据或实验条目 → 阅读正文，用文档路径找到方法、比较条件和已读范围 → 追到原始记录，用运行 ID 找脚本、指标文件及其版本。](assets/guide-agent-guide.svg)

## 用中文查 Kimble 原文

先从[按问题找原文](KIMBLE_READING_INDEX.md#按问题找原文)选到具体图、页或笔记章节。要按中文关键词、英文题名、DOI 或已知来源 ID 查更多记录，可在研究目录运行下例。把 `光子阻塞` 换成 `扣背景`、`按钮式传态`、`传态保真度`、`密集编码` 或 `不可分性` 即可换题。

```sh
jq -c --arg term '光子阻塞' --slurpfile ft references/kimble/fulltext-status.json '
  (.documents | INDEX(.id)) as $docs
  | (.sources | INDEX(.id)) as $sources
  | ($ft[0].records | INDEX(.source_id)) as $files
  | .topics[] | select(.id == "kimble-lab") | .relations[]
  | select(.catalog == "sources")
  | . as $relation | $sources[.id] as $source
  | select(([$relation.reason, $source.title, $source.id, $source.doi, $source.read_scope] | join(" ") | ascii_downcase)
           | contains($term | ascii_downcase))
  | $files[$source.id] as $record
  | {id: $source.id, title: $source.title, reason: $relation.reason,
     source_url: $source.url, doi: $source.doi,
     notes: [((($relation.document_ids // $source.document_ids // []) +
               ($record.reading_document_ids // [])) | unique[]) as $id | $docs[$id].path],
     reading_level: ($record.reading_level // $source.reading_level),
     reading_url: $source.reading_url, read_scope: $source.read_scope,
     reading_file: $source.reading_file, citations: ($source.citations // []),
     cited_by: [$sources[] as $other | $other.citations[]? | select(.source_id == $source.id)
                | {source_id: $other.id, locator}],
     file_status: $record.status, files: [$record.files[]? | {role, url}]}
' catalog/knowledge.json
```

输出每项都保留来源 ID，`notes` 给出相应解读的路径。查实验读数时先看期刊原图，查推导时看理论稿。`files` 列出已取得文件的角色，`different_paper` 表示馆藏里的另一篇论文。独立收录且不在原组出版清单里的来源也会返回，此时 `file_status` 为 `null`，可从 `reading_url` 打开选读版本，从 `read_scope` 找到图、页或定理。`reading_file` 记录新增五篇原文的页数和文件指纹。`publisher-preview` 仅覆盖列明的两页。`citations` 给出这篇文献引用的来源 ID 和文内位置，`cited_by` 列出本库已核对的反向引用。

## 找 AI 与量子计算论文

问“补读解码器换芯片后的表现”可一次找到四篇。[按训练与测试芯片读四篇结果](QEC_CHIP_TRANSFER.md)

遇到“哪些问题已经能回答、还缺哪篇论文”，先读[自动实验、量子纠错与神经解码的内容盘点](CORE_TOPIC_COVERAGE.md)。三个主题在机器索引中都关联到文档 ID `core-topic-coverage`。

在研究目录运行下面的命令。把问题换成自己的问法、英文题名、DOI 或书目 ID 都可以。只需 Python 3 标准库。

```sh
python3 scripts/find_papers.py '有些比特丢了，3D CNN 能赢过最大似然译码吗？' --limit 1
python3 scripts/find_papers.py '丢失标记怎样送进三维卷积，和 MLE 怎么比？' --limit 1
```

先读返回的 `reason` 和 `reading_scope`，判断文章与提问的关系及可引用的范围。有 `question_route` 时，核对里面的示例问题，再打开 `path` 定位章节，或沿 `run` 取得对应脚本、指标与运行记录。其他文章可沿 `notes`、`related_sources` 或原文 `url` 继续查。实现条目的 `code[].relationship` 标明作者源码、工具或独立示例，`related_runs` 也可能包括共用基线。所有本地路径从研究目录起算。

这两种问法都会找到同一篇丢失感知解码论文。打开 `question_route.reading_url` 可到[预印本第 4 页的图 2a–b](https://arxiv.org/pdf/2611.34891v1#page=4)，`reading_scope` 说明图中固定了丢失错误占比 λ = 0.98，比较的是码块逻辑错误率。

[按问题找材料](AI_QUANTUM_PAPERS.md#按问题找材料)列出可以直接打开的章节和运行。自由提问可以混用已收录的中英文术语和缩写，也能用目录里已有的作者、旧题名、图表说明和任务线索。普通检索默认最多返回三篇，命中已整理的跨论文问题会返回整组。可用 `--limit` 限制条数。若只记得一个通用方法，加上实验平台或比较对象有助于定位。按任务名或任务 ID 浏览时，可用 `--limit 200` 查看更多条目。

先用读者原句查。例如从研究目录运行

```sh
python3 scripts/find_papers.py '超导腔里能制备指定的光子数态，也能延长编码的寿命吗？'
```

检索器会分别查制备和寿命，再按论文 ID 合并结果。每篇的 `retrieval_goals[].query` 说明是哪条补查找到了它。已有专题标出原图时，同一项还有 `contribution`、`locator` 和 `url`。打开原图确认它测的是哪一个目标。量子点的工作区粗调与 Rabi 振荡也可这样查。可识别的对象、目标和别名记在 [search_goal_groups](../catalog/knowledge.json)；明确的题名、编号和已整理的跨论文问题优先走原入口。[三组联网回答与原图核对](RESEARCH_PRACTICE.md#自动补查后联网-gpt-少漏了论文吗)

若前三篇只对上平台，仍可按动作或计时终点补查。例如“把空格看成有原子”对应空位误报，“量完到做门”要区分解码判决和实际反馈门。[九道实际问法](RESEARCH_PRACTICE.md#只凭实验现象怎样找齐多篇论文)

### 从检索到作答

写跨论文回答时，把原问和补查词交给同一条命令。例如想同时查清电路训练有多深、测试又有多深，可以运行

```sh
python3 scripts/find_papers.py '跨码块解码器能用在更宽、更深的逻辑电路上吗？' --for-answer --limit 3 --followup '逻辑电路解码 训练深度 测试深度'
```

原问、每次补查和自动拆出的每个目标各取最多三篇，再按论文 ID 合并。每篇的 `found_by` 记录它在哪几次查询出现，`passages` 给出命中目标的段落。打开主图表及 `also_read` 里的方法或数据说明，判断这一篇能回答哪部分。只有其他专题入口或书目信息时，先回原文找依据。将每篇相关研究独有的结果写在对应结论旁，给出该版本的图表链接。遇到训练范围记载冲突，两处原文都要留给读者。比较耗时曲线时，逐个查看端点和交叉处，再写明哪种方法在什么条件下更快。[两道实题的逐篇引用](comparisons/answer-coverage/README.md) · [只给原图时，怎样读低噪声拟合、浅层耗时和失败比分母](comparisons/answer-coverage/final/README.md)

同一张图分左右两列时，先认清每列固定了什么。量子储备池的图 7 左列固定每组采样次数再扩组，右列固定每步特征数，再比较五组各读一次和一组读五次。想查两种方案哪个误差更低，沿右下图的对角线看两侧各有哪些任务。[自旋读出的四份联网回答与图 7 的例外点](comparisons/reservoir-readouts/README.md)

比较散点图时，先写出横轴、纵轴和分母，再沿等值线查看两侧各是谁占优。若看见偏离总体趋势的点，从图例读出任务或条件，给出两轴约数。图上没有标出的参数先保留为未知。[图 7 的读图步骤与实际答卷](comparisons/reservoir-readouts/counterexamples/README.md)

结论需要这些未标参数时，可以从 arXiv 源包（`https://arxiv.org/e-print/编号`）解出矢量原图，按坐标轴刻度线标定后逐个读标记位置，再与附录里按条件分开画的图逐点对照，把点归到具体参数。图 7 的两个反例点就是这样定为 5 自旋、τΔ=16 和 32 的。两处教训：标定要用刻度线，用刻度文字中心会差出 0.01，足以排错相邻的点；同一篇论文不同图的同名数据可能对不上（该文图 7 中 5 自旋点的横轴与图 A2、图 5 都不一致），定位只用各图一致的那一轴，不一致处如实写出。[定位脚本与逐点数据](comparisons/reservoir-readouts/counterexamples/identify_counterexample.py)

如果联网只读到了正文或图注，从自己的初稿里选出决定结论的 PDF 图页，保留版本和 `#page=N`。在研究库根目录用下面的命令渲染，然后把整页 PNG 交给能看图的模型连同初稿再读一次。如果还看不清，说清能辨认到哪一步。命令需要 Poppler 的 `pdftoppm`，已有同版 PDF 时可追加 `--pdf 文件路径`。[图页渲染脚本](../scripts/render_figure_page.py)

```sh
python3 scripts/render_figure_page.py 'https://arxiv.org/pdf/1803.04574v1#page=12' figure.png
```

若两个研究目标的首篇恰好相同，回看各自第二、第三篇，检查另一目标有没有独立结果可引用。七比特逻辑零态制备这一题，两次补查都把同一篇线路论文排在第一，单故障枚举论文排在第二次补查的第三位，合并后丢失。写答复时，按两个目标看哪些论文进了候选、哪些进了回答，再逐篇标出所引版本的图表。[七比特制备的四份原答、补查记录与原图](comparisons/steane-preparation/README.md)

现在查询这道已整理的问题，先读 Zen 的线路，再读 Lahiri 与 Marquardt 表 I 的四行。要找手工线路的出处，查 Goto 的 DOI `10.1038/srep19578`，沿 `cited_by` 可以反查两篇后续研究。每条关系的 `reason` 说明后来的研究怎样使用早先的线路，`evidence_url` 直达出现这项比较的原图或原表。[三篇论文的关系图与阅读表](AI_QUANTUM_PAPERS.md#七比特逻辑零态只用一个辅助比特够吗未触发警报的单故障还能纠正吗)

```sh
python3 scripts/find_papers.py '原子占据读出，空位误报率与占据位漏报率'
python3 scripts/find_papers.py '纠错末轮测量到判决的延迟，是否执行条件门'
```

想用多篇论文回答同一个问题，可直接试下面的问法。命中[跨论文问题](AI_QUANTUM_PAPERS.md#一次提问读多篇论文)后，按返回顺序阅读各篇的 `matched_question.contribution`，再沿 `matched_question.url` 打开标出的图表。新问题组在 `catalog/knowledge.json` 的 `paper_questions` 里通过书目 ID 关联已有论文。

```sh
python3 scripts/find_papers.py '解码来得及给下一次条件门用吗？'
python3 scripts/find_papers.py '不同纠错论文的逻辑错误率可以直接比吗？'
```

第二个问题会返回四篇。打开 `matched_question.path` 可读整组的[错误率对照表](QEC_ERROR_RATE_COMPARISON.md)，每条的 `matched_question.url` 指向该篇原图。

例如，问“超导比特复位的平均循环次数和初始化错误率在哪张图？”，打开结果的 `question_route.reading_url` 会到 Reuer 等人预印本的图 3。图 3d 同时画出学习策略与固定阈值策略。查它的 `cited_by` 可以回到两篇引用它的论文，查这两篇各自的 `citations` 又能向前找到它们所引的研究。每条关系的 `citation_url` 都指向引用方的参考表。

```mermaid
flowchart LR
    T["用 Transformer 做量子反馈"] -->|"参考文献 8"| R["Reuer 等的实时反馈实验"]
    G["用强化学习控制里德堡门"] -->|"参考文献 88"| R
    R --> F["图 3d · 复位错误率与平均循环次数"]
```

同一个“强化学习控制振子”的问题可能需要两种材料。想看控制器如何从测量反馈中学会制备三光子态，读仿真论文。想知道纠错后逻辑比特能多存多久，读后来那篇超导腔实验。沿实验论文的参考文献 [41] 可以回到仿真论文，两篇条目都能打开作者的代码。

```mermaid
flowchart TD
    E["超导腔实验 · 用测得的奖励调节纠错参数"] --> A["图 3d · 比较 GKP 逻辑比特与同一腔内物理比特的寿命"]
    E -->|"参考文献 41"| S["振子仿真 · 用测量反馈选择下一步控制"]
    S --> B["图 5 · SNAP 门有误差时比较开环和反馈制备"]
```

[超导腔纠错实验图 3d](https://arxiv.org/pdf/2211.09116v1#page=4) · [振子模拟图 5](https://arxiv.org/pdf/2104.14539v1#page=9) · [两项研究共用的作者代码](https://github.com/v-sivak/quantum-control-rl/tree/5e66a08f7cd52ce78bfcb938915aabdaddbdbb2a)

打开[逐篇书目](AI_QUANTUM_PAPERS.md)，按任务查方法、原文和本地对照。程序从 [knowledge.json](../catalog/knowledge.json) 的 `ai-quantum-papers`、`ai-quantum-context` 两个主题读取 `relations`。每条关系用 `catalog` 和 `id` 定位一篇论文。若 `catalog` 为 `papers`，查 `catalog/papers.json` 的 `papers[]`；若为 `sources`，查 `catalog/knowledge.json` 的 `sources[]`。`task_ids` 包含适用任务，`reason` 说明文章用什么方法解决什么问题，`document_ids` 指向本地解读或实验报告。实现进度从 [papers.json](../catalog/papers.json) 查询，运行和指标沿该条的 `experiments` 继续找。

新增常问问题时，在对应书目关系的 `answer.question` 写下用户的问法。有具体章节就填已有的 `document_id` 和标题原文 `section`，有直接对应的运行才填 `run_id`。运行入口优先沿同 ID 的实验配置查找，独立运行可由 `runs[].script_path` 指向实际使用的脚本。问题若能由某张原图回答，可在来源上填固定版本的全文 `reading_url`，在 `answer.page` 填该图所在的 PDF 页序。沿引用扩展时，在引用方的书目关系上记下 `citations[].source_id`、参考编号 `locator` 和参考表链接 `url`。反向关系由查询程序生成。执行 `python3 scripts/render_catalog.py` 即可更新人读书目。

补充资料时先按 DOI、arXiv 编号和题名查重。同一论文沿用已有 ID，期刊版、预印本和补充材料保留各自的版本说明。能从摘要或正文说明具体问题与方法的论文可先进入书目；在来源条目写明实际读到的范围，已有解读、代码与运行继续使用原目录的 ID。

本轮逐项核对了观察站清单、实现目录、已有专题来源和测量反馈报告。三条观察站命中保留在书目计数之外：[解码器功耗侧信道](https://doi.org/10.1145/3857307.3857309)目前只核到题录；[竞争情报流程](https://doi.org/10.37380/jisib.v16i2.3510)分析企业情报工作；[相干哈密顿量材料搜索](https://arxiv.org/abs/2611.16016)以机器学习方法作对照。

## 第一次进入项目

1. 读仓库 [AGENTS.md](../AGENTS.md)，再按任务进入本页或[文档分类](README.md)。研究仓库在完整项目中的位置是 `research/quantum-paper-lab/`。
2. 在 [knowledge.json](../catalog/knowledge.json) 的 `topics` 中用中英文别名找主题。按 `document_ids` 读取少数相关笔记；每条 `relations` 解释它为何关联某篇论文、项目或运行。
3. 需要论文完成情况时查 `catalog/papers.json`；需要数字时从 `catalog/runs.json` 打开对应 `metrics_path`、`run_path` 和对照报告。不要从导航摘要猜测结果。
4. 继续已有研究前，先看[实现问题记录](IMPLEMENTATION_ISSUES.md)和已有结果目录，确认哪些工作已经做过。公开范围见[仓库首页](../../../README.md)。

## 每类信息只维护一个来源

| 信息 | 主要位置 | 使用方式 |
| --- | --- | --- |
| 文档、主题与数据字段 | `catalog/knowledge.json` | `documents` 定位文档，`topics` 连接关系，`data_cards` 解释数据；不存论文实现状态或重复结果数字 |
| 论文与实现范围 | `catalog/papers.json` | `id` 是已有论文 ID；`code[].project_id` 连项目，`experiments[]` 连运行目录条目 |
| 公开工程、许可、用途 | `catalog/projects.json` | `id` 连到工具或作者工程；`repository`、`sourceUrl`、`license` 保留来源身份 |
| 可运行配置 | `catalog/experiments.json` | 实验 `id` 连脚本、环境与方向；`script` 和 `environment` 相对 `directions/<direction>/` 解析 |
| 目录收录的运行 | `catalog/runs.json` | `id` 是稳定目录键；`metrics_path`、`run_path` 相对研究仓库根目录解析 |
| 某次实际运行 | 对应 `run.json`、`metrics.json`、模型与轨迹 | 命令、版本、随机性、预算、实际样本和指标；优先于导航中的简写 |
| 原文与本地差异 | `directions/*/*COMPARISON.md` | 解释结果身份、模型、基线、预算和限制；失败原因仍需对应分析支持 |
| 运行历史 | 各方向 `results/` | 按登记路径读取指标和运行记录，未随公开版分发的附件见各报告说明 |

`PAPERS.md` 是 `scripts/render_catalog.py` 生成的视图；源码目录由 `scripts/render_code_index.py` 维护。修改相应来源后再生成，不手工覆盖生成内容。新学习材料可以先进入 `knowledge.json.sources`，不自动加入算法清单或增加“已实现论文”计数。

查 Kimble 实验室时按 `kimble-lab` 进入[专题](KIMBLE_LAB.md)，再沿 `cavity-qed`、`quantum-networks`、`quantum-nanophotonics` 或 `quantum-squeezing` 选主线。已收录出版记录都有独立来源 ID，学位论文已移出收录；[书目](KIMBLE_BIBLIOGRAPHY.md)集中列出处，[代码与资料](KIMBLE_RESOURCES.md)说明阅读范围、输入和仍缺的材料。三项公开视频的数据卡只描述电影文件，不能当作轨迹数组或已完成仿真。

[阅读索引](KIMBLE_READING_INDEX.md)（`kimble-reading-index`）分别连接原书目相关 41 篇笔记（34 篇通读、7 篇选读）与相关团队二十二篇近期来源（均已通读所列版本正文并有独立笔记），共 63 篇笔记；[图解](KIMBLE_VISUAL_GUIDE.md)（`kimble-visual-guide`）解释时间线、网络接口和计算流程，并以独立分支连接 NBI 实验、暗态控制、光子纠缠、集体辐射、原子运动、Markov 光源干涉、频率模式操作、莫尔激子、神经网络辐射动力学、Laughlin 态、固态公共磁库、Λ 原子弛豫与网络随机性认证。相关成果使用 `related-` 开头的来源 ID，二十二篇均有同名独立文档 ID，不计入原实验室 257 条书目；此前八篇所列版本的可得附录和 SI 已整理完；此前三篇可得配套材料已整理，Markov 正式附录 A–G 已读并补充局部读出限定，莫尔正式正文与 SI 已读且所比较的关键结果与 v2 一致，频率分束器正式 SI 未取得，范围见[新增阅读表](KIMBLE_READING_INDEX.md#本次扩展光源频率操作与莫尔激子)；此前两篇正文和可得附录已读，jVMC 为通用库，Laughlin 作者包只读未运行、Fig. 17 参数差异待澄清，见[此前阅读表](KIMBLE_READING_INDEX.md#本次扩展神经网络辐射动力学与-laughlin-态)；此前固态公共磁库与 Λ 原子弛豫的预印本正文已读，固态接受稿只比较关键模型与图，Λ 正式全文未取得且符号疑点待核，见[此前阅读表](KIMBLE_READING_INDEX.md#本次扩展固态公共库与-λ-原子弛豫)；本次[网络随机性认证](kimble/related-network-randomness-2026.md)正式正文与关键版本差异已读，正式 SI 与作者归档包未取得，代码只读目录、许可与 README；正式版本比较、原图、代码与数据的缺口逐篇说明，自组织四份源数据表仅确认入口、未读取或重算。逐篇文档与来源关联，实际阅读版本写在来源的 `reading_version`、`reading_url` 和 `read_scope` 中；团队、年份及资料缺口见[覆盖范围](KIMBLE_READING_INDEX.md#补录八篇正文阅读与覆盖范围)。2005 光子阻塞理论稿有独立 ID，不能当成 Nature 实验全文；阅读与图解不增加算法实现或运行计数。

现有特殊情况需要保留：`rearrangement-hipars` 有运行记录，但无统一实验入口条目；部分导入运行的 `run_path` 为 null，例如 `qec-rl-steering`。null 表示该字段没有单独文件，应继续读指标与报告，不能解释为实验没做或指标为零。`qec-delayed-loss`、`qec-waiting-cost`、`qec-delayed-loss-stability`、`qec-waiting-stability` 与 `qec-neutral-atom-rounds` 也只有运行目录条目，按[晚到标记报告](../directions/qec/DELAYED_LOSS_COMPARISON.md)、[等待代价报告](../directions/qec/WAITING_COST_COMPARISON.md)、[稳定性报告](../directions/qec/WAITING_STABILITY_COMPARISON.md)和[ED8a 约定](../directions/qec/NEUTRAL_ATOM_DECODING_PROTOCOL.md)直接运行脚本；其 `--output` 接收尚不存在的目录，与统一 runner 预建目录并传入指标文件的接口不同，不登记不兼容的实验入口。这些条目用 `run_format=standalone` 标明直接脚本格式；`status=passed` 只说明脚本内部完成，外层退出码仍读本目录执行说明，未知值保持未知。未标记格式的统一运行器记录仍要求退出码 0 与匹配的实验 ID。

`control-k-agents-synthetic` 同样采用 `standalone`，但 `status=evaluation_pending` 专指输入生成完成、模型评估尚未执行，要求明确 `exit_code=0`。不能将它计为判断正确或论文完成；`metrics.json` 中的 `accuracy=null` 表示未取得，生成数与模型调用数分别读取。原始快照和后补运行字段的说明留在该次 `run.json`。

## 机器索引的约定

索引的 `schema_version` 为 1，`path_base` 为 `.`，即**研究仓库根目录**，不是 `catalog/`。`documents[].path`、来源中的可选 `workspace_cache_path` 都遵循这一约定；包含 `../../` 的缓存或外层资料只在完整项目工作区存在。公开 URL 是外部资料的持久入口，临时缓存不作为唯一来源。

| 字段 | 含义 |
| --- | --- |
| `catalogs` | 原四份目录的位置和数组键；动态状态从这里读取 |
| `categories` | 学习、方法、实现、问题、维护、来源六类；与人工导航一致 |
| `documents` | 稳定 ID、路径、分类、简短摘要、主题 ID；覆盖主文档和五个方向顶层文档 |
| `topics` | 主题 ID、别名、阅读顺序和带理由的关系；关系的 `catalog` 指明目标命名空间 |
| `sources` | 专题论文和其他阅读来源的 DOI/URL、版本、读到哪里；原论文已在 `papers` 中则引用原 ID |
| `data_collections` | 五个方向结果目录与目录解析规则，不另列一次所有运行 |
| `data_cards` | 外部作者数据或本地数据的格式、语义、指标分母和缺项；本地卡通过 `run_id` 找真实路径 |

索引范围不包括每个原始结果文件、依赖库文档或第三方源码副本，它们分别从结果目录、代码目录和第三方说明进入。文档摘要用于定位；精确数字回到原始文件。

## 数据和结果应怎样解释

**复现成功后要提交代码。** 整篇论文或单张图、单项仿真达到事前标准后，把实际运行的脚本、入口、配置、测试和可核对的结果提交到本地 Git。在报告中写明复跑命令、依赖版本和外部输入的获取方式。核对提交里的文件能支撑这项结果，尤其要查入口导入的本地模块，避免只提交目录记录。沿用已提交版本时直接引用原提交。汇报列明达标范围和提交号，部分结果保留部分复现标记。公开发布前移除私人信息，发布后核对远端提交号并附链接。

**公开前检查运行记录。** 密钥、收件人和通知地址只从本地环境或未跟踪配置读取。外部输入目录用参数传入，结果文件只写参数占位符和相对文件名。成功和缺输入两条路径都要检查，避免直接保存原始命令行或解析后的本机路径。发布前检查公开副本的目录、运行记录、压缩包和提交说明。替换路径后核对结果不变，更新相应文件摘要。发现历史提交含私人信息时单独说明影响范围，改写历史需另获授权。

已有数值偏差时，可[按偏差找案例](REPRODUCTION_DIAGNOSIS.md#按偏差找案例)，查看改动前后的结果与适用条件。复现前先看[怎样上网找复现材料](REPRODUCTION_DIAGNOSIS.md#怎样上网找复现材料)。按图例或表行追到产生数字的人和文件。缺代码、网页打不开、仓库文件名与脚本不符或已有结果偏离时，按对应情形换线索，再决定哪些计算可以沿用。

本项目以**仿真复现**为目标。完成情况按原论文可对齐的仿真任务判断：模型、方法、基线、主指标、训练预算及结果选取规则。硬件搭建、板上测试与装置闭环不作为完成条件；历史报告中的相关缺项只说明结果不能外推到真实设备，不阻止仿真完成。

### 每篇论文怎样判定完成

这套规则适用于所有模型，包括批量处理、接手他人的结果和合并多个运行。负责人逐篇读原文和实际输出，复核人用原始材料独立计算关键量。简单的图表提取、独立复算和单篇修订可分给不同助手。交接时给版本、题目、范围和容差，留一份已知答案给最后核对。

**整篇看核心结论。** 从 2026 年 12 月 21 日起，按原文条件实算后，核心结论一致即可计为完整复现。旧记录随逐篇复核更新，原数值和单项判定保留。

- 开始前从摘要、研究问题和结论列出核心主张，标明原文位置、成立条件、对照方法及判断依据。看过结果后不能把相反的主张移到次要项。复核旧结果时说明这是事后复核。
- 论文主张某个阈值、量级、优势或适用范围时，直接核对这一点。例如“多数条件更优”要检查各条件的胜负，“精度不降低”要比较同条件的误差与不确定度。不能只凭曲线外形或一次有利的随机结果认定一致。
- 不要求每个读图点、末位数字、额外随机种子或不同机器的绝对耗时都吻合。逐项保留原容差、未算项和失败，说明它们是否改变判断。支持核心结论所需的仿真缺失、差异足以改变结论或结果尚不能区分时，有局部成果的仍列为部分复现。
- 论文原算法的数值重现和统一指标后的独立分析分列。发现论文错误可单独报告。只有影响核心主张的分歧才影响整篇判定。

1. **先列全目标。** 根据摘要、正文结论、主图各面板、表格和附录列出主指标与基线。固定论文版本、作者代码版本、适用模型、单位、训练或采样预算、取点和选模规则。查找作者实现及可复用项目并记录采用范围。缺一幅主图也要写明。按需区分仿真、理论推导和实验数据重算。
2. **分清每个数从哪里来。** 每个目标并列原文位置、原值、本次计算值、差值、事先容差和结论。标出论文输入、引用值、推断和本地扩展。直接填入表格、由论文首项系数反算交点、同一个表达式写入两列，均不能证明独立复现。图、表、判定读取同一计算结果，保留原图坐标或提取方法。
3. **主动找能使结论失败的例子。** 用另一种推导、求解器、直接矩阵演化或小规模穷举检验关键结果。对零输入、可分态、边界点、非对称情形和未收敛分支按适用性选测。至少验证一项错误输入能触发失败。对数底、真空方差、归一化、符号和相对误差分母要与原文一致。
4. **保留失败。** 不裁剪超差点，不排除坏种子，不用局部极值替换原指标。相对误差按参考值绝对值作分母，参考值为零时按事先约定的绝对误差判断。提高求积阶数或截断后并列两次结果。未算项写明原因，不填零。只有原文约数符合[整组推断条件](#近似数和推断设置)才可采用推断，并保留原判据。排版或作者错误需有独立依据，否则写“差异未解”。
5. **分别判断运行、单项和整篇。** 命令退出、单测通过只说明相应检查成功。逐项读脚本里真正执行的分支、原始输出和失败列表。对照各项核心主张，说明哪些得到支持、哪些相反或尚不能判断。局部模型或少量随机样本不能替原比较或数学证明。若单次或多次仿真已支持全部核心结论，但原记录仍有单项未通过，可在论文的 `reproduction_validation.core_conclusions` 逐条写明主张及出处（`claim`）、对应的实算运行编号列表（`runs`）和是否一致（`consistent`）。保留原记录，不能把失败改成通过。已有整篇运行和 `combined_runs` 登记继续有效。
6. **提交前对齐登记。** 从干净输出目录运行归档命令和测试，核对脚本与依赖、原始参考点、输出、报告、目录、累计清单和首页。同步更新文件摘要。执行 `python3 -B -m unittest discover -s tests` 和 `python3 -B scripts/render_catalog.py --check`。自动检查能识别状态矛盾，论文主目标是否齐全仍需读原文。
7. **经验只写可以复查的结论。** 写明适用条件、原错误、暴露错误的反例、修正后的数值与仍未解决之处，链接到报告或运行记录。技能只收可跨论文使用的操作，效果须另做未泄露答案的对照试验。

[这次复核的八组案例](REPRODUCTION_DIAGNOSIS.md#复算后怎样修订结论)给出从原错误到修正的具体计算。

### 论文复现进度分类

**每次汇报先给全项目累计进度，再说本次变化。** 即使只补了一张图，或本次没有新增达标论文，也先报累计数。同步更新[全项目逐篇清单](SIMULATION_PROGRESS.md)，保留每篇已达标的图表、未解决的问题与报告链接。

1. **累计成果。** 写明截至时间、五个方向共登记多少篇、已有仿真成果多少篇，以及其中完整复现和仅部分复现各多少篇。按[论文目录](../catalog/papers.json)的稳定 ID 去重。每篇只取已达到的最高程度，部分转完整时从累计部分数中扣除。续跑不抹去已有成果。
2. **当前状态。** 按下表列出全项目四类篇数和逐篇进展，另列背景与综述。四类与另列项合计应等于登记总数。清单较长时，消息中列各类总数、全部完整复现论文、正在运行和本次变化的条目，并附全项目逐篇清单链接。没有对应论文的类别写 0 篇。
3. **本次变化。** 分开写新增整篇、首次部分达标、已达标论文新增图表及仍有偏差的结果。补充图表和重复运行不增加累计论文数。只重算公开实验记录的结果单列。

| 类别 | 怎么判断 | 逐篇写什么 |
|---|---|---|
| **完整复现** | 按原文模型、方法、基线、主指标、预算和选取规则进行对照，实算结果支持论文的核心结论。 | 列出覆盖的图表、关键结果、复跑入口和提交号。 |
| **部分复现** | 已有可独立比较的仿真成果，仍有核心结论未验证、不能判定或与实算结果不一致。 | 分开写已达标范围、剩余图表、偏差及已知原因。 |
| **正在运行** | 已确认原文仿真或对照计算正在执行，整篇尚未达标。 | 写明任务、已完成量与总预算、剩余步骤。中间结果不作最终判定。 |
| **缺少条件** | 缺少关键输入或配置，现有材料不足以按原文继续仿真或判断结果。 | 写明缺什么、影响哪项比较、已查过哪些来源，以及补齐后如何继续。 |

**近似数的单项决定。** [连续变量密集编码](../directions/control/DENSE_CODING_COMPARISON.md)只接受了式 (14) 后派生光子数的末位差异，仍列原协议 5/6。此决定不更改其他指标或其他论文的范围。见[逐篇容差复核](TOLERANCE_REVIEW.md)。

**同一篇只列一次。** 已完整复现的论文加跑扩展实验，若不改变核心结论，仍归「完整复现」。其余论文有仿真在跑时归「正在运行」，已有成果写在同一行。没有仿真在跑时，有达标项的归「部分复现」，并注明剩余条件。尚无达标项且缺少必要输入或配置的归「缺少条件」。

例如，图 2 已达标，图 3 仍在训练。这篇计入累计部分复现。当前四类只在「正在运行」下列出它，写明图 2 已达标及图 3 已完成的轮数。累计成果和当前状态是同一批论文的两种统计，不能相加。

有数值时，按原单位并列原文值、本次值、差值（本次减原文）和允许偏差，注明原文出处。只有图形时对照曲线或分布。累计成果与本次进度分开报告，篇数不能与运行次数相加。

仅跑通基线、小规模试跑、本地扩展或程序正常退出，均不足以认定复现成功。排队、暂停、中断和运行失败的任务如实注明，不能计为正在运行。结果超差本身也不能证明缺少条件。公开实验数据的离线重算单列。纯实验论文若无可对齐的仿真目标，说明可重算的范围，不另造简化模型。

#### 近似数和推断设置

论文给出约数却没有写清扫描步长、截位或换算次序时，先按原文模型和阈值求未舍入结果。结合指标定义、显示精度和整组差值的规律推断统一的取点或显示方法，连同原本已通过的项目一起复算。同一套有依据的规则能解释整组相关约数时，可采用该推断。整篇仍按核心结论判断。

在累计清单、单篇报告和汇报结论中明确写 **“含推断设置，作者未确认”**。列出推断了什么、依据、适用范围、何时作出的推断、其他可能解释，以及论文值、复算值、差值和原判据结果。若只有部分行吻合、需要逐点调参，或与原文明示条件冲突，保留未解决的差异，不能据此认定完整复现。不能用此规则补猜训练预算、噪声模型或筛选标准。

[宽带传态](../directions/control/BROADBAND_COMPARISON.md)按推断步长 0.1 扫描，十个近似带宽都吻合。连续求根仍为 1/10。其他论文根据各自的数据判断步长。

### 如何解读运行记录

先分清四种身份：**原论文方法、原文基线、本地固定参照、本地扩展**。同一个工具可能在多篇论文中扮演不同角色；用 Stim 生成数据不等于复现了 AlphaQubit 或中性原子硬件实验。`run.json` 中 `status=passed` 表示程序完成，不代表 `paper_reproduced=true`。

每次引用数字至少带上任务与版本、码距/规模、噪声、轮数、分母、测试数据与比较对象。保真度还要说明是否保留泄漏；解码时间要说明单次延迟还是批量吞吐。原主指标保留，额外分析单独标为补充。

| 数据例子 | 应如何读取 | 不能据此推断什么 |
| --- | --- | --- |
| atommovr Fig. 4 的 `success_rate`、`ratio_h_over_bc` 与 `mean_success_time_s` | 按算法、交接参数、寿命定位；完整 144 目标成功率以每点全部 shots 为分母，初态原子不足时重采；时间只平均成功样本。归档重算和新仿真分目录，见[图 4 对照](../directions/rearrangement/ATOMMOVR_COMPARISON.md) | 不是单次随机装载直接形成目标的概率；物理时间不是 CPU 耗时，零成功时 null 不是 0；原 ratio/√shots 误差条不是 95% 区间，共享初态的网格点不是独立重复；`sufficient_rate` 受数组别名和动作后检查影响，不能当作纯初态数量统计或删样依据 |
| `control-spin-summary` 的 `fits`、`timing` 与 `time_summary` | cell 从零编号；频率/误差为 MHz、时间为 h，`std_h` 为总体标准差。成功标签继承作者清单；补测和 chevron 平均拟合单列。非有限值编码为 null，须结合协方差标志与警告；详见 `local-spin-summary` | 有限协方差不保证拟合良好；运行成功不表示每项拟合成功。归档计时不是本地重算耗时，缓存一致不表示正式 Table 1 已对齐或获得新的调参成功率 |
| `control-spin-rabi-chevron` 的 `observed` 与 `supplemental_sampling` | 固定作者实测示例；磁场为 T、频率为 Hz，索引从零起算。原输出沿作者采样轴，实际时间间隔重标单列，详见 `local-spin-rabi-chevron` 数据卡 | FFT 峰不是带误差的 Rabi 拟合或门保真度；匹配 Notebook 缓存不等于正式图、全部运行或全论文仿真已复现 |
| `control-measurement-ghz4-early-exploration` 的 `policies` 与 `training` | 第一层为训练权重、第二层为测试采样规则；三测试种子单列，`supplemental_pooled` 只合并两个补充种子。F 为 [0,1]，相干分解用实部；日志计数阈值单列 | 轨迹 SE 不是训练稳定性；`normal_full_training_discovery_count=null` 不是零；训练单次最高 F 不代替最终策略。详见 `local-ghz-early-exploration` 数据卡 |
| `qec-mwpm` 的 `records[].logical_error_rate` | `[0,1]` 概率，分母为该条 `shots`，是整个存储实验的每 shot LER；`wilson95` 同单位 | 不是每轮 LEPR，也不是中性原子丢失实验 |
| `qec-neural-decoders` 的 `test_ler`、`mwpm_ler` | 同一 held-out 集的每 shot LER；`ler_wilson95` 属于网络 | 未保存配对错例时不能从两个总错误数恢复配对显著性；不能仅因点估计低就称稳定优势 |
| `qec-neutral-atom-decoding` 的 `table` 与 `suppression_ratio` | 作者四轮存储数据；`lepr` 为概率/轮，`lepr_percent` 为 %/轮，`lepr_standard_error` 为标准误；抑制比按原 Notebook 另行聚合 | 不是训练复现；MLE 来自作者缓存；抑制比不是方法间提升倍数，CPU 整流程耗时也不是实时解码延迟 |
| Fig. 2e 的 `paper-figure-2e/curves.npz` 与 `figure-2e.json` | 复用同批预测，横轴为累计子集的平均丢失测量时隙比例；按记录加权，`>0.5` 计错，末点 N−1 条 | 不同于 Fig. 2d 配置等权和 `>=0.5`；原区间名义覆盖率 65.865%，修正版只改 d3 MLE 阴影引用，不能叫 95% 区间 |
| `qec-neutral-atom-rounds` 的 `records` 与 `ratios` | 每个码距/轮数独立采样；errors/shots 为整段逻辑错误概率，`lepr` 为概率/轮；`ratio` 是相邻码距比，`change_from_four` 是相对四轮的比例变化 | Pauli 模型无丢失、训练或 MLE；近似 95% 变化区间为逐点区间，各点共享四轮参考，不是同时区间；CPU 墙钟不是实时延迟 |
| 同一运行的 `paper-comparison/comparison.json` | 原图四轮/二十轮人工读图范围与本地绝对比值并列；`local_decrease=1−r(20)/r(4)`，正值表示抑制比变差，与 `change_from_four` 符号相反 | 读图容差不是作者原始数据或置信区间；再分析不增加 shots，不能仅凭本地区间包含论文百分比判定复现；全网格最大值也没有同时区间 |
| `qec-neutral-atom-decoding-cost` 的 `accuracy` 与 `costs` | 固定 K=1/2/5/10 前缀；效果沿用原 LEPR，CPU 时间分别报告 batch 中位数、IQR 与两遍结果 | 只研究这一组模型前缀；批量摊销不是单条延迟，缓存融合不含 MLE 求解；仍为本地扩展 |
| `qec-snowflake-stream` 的 `records`、`summaries` 与 `trace` | 每条记录是一条连续流，主指标为每 d 轮逻辑翻转频率；分母含起止边界，本设置是稳态 n+2；SD 描述三流波动 | 不是独立 shot 概率或中性原子 LEPR；`floor_bits` 是图边修正，timestep 不是秒；小网格不能代表论文全图 |
| `qec-delayed-loss` 的 `conditions` 与 `commits` | 四轮有限重复码，每 shot 错误概率；同批数据的 delay/hold 组合，提交值固定，晚到后修订另存。`hidden_history` 的 0/1/2 对应无丢失/r2/r3 | 不是真实中性原子或 Snowflake 适配；interval 不是毫秒，早期概率是最终标签的预测，不是当前物理门，九条件不是九份独立数据 |
| `qec-waiting-cost` 的 `conditions`、`thresholds` 与 `hypothetical_time_budgets` | 复用旧样本并解析平均有效通道；sample/exact 分别是样本/模型期望。conditional_error 为幸存条件错误，failure 包含不可恢复丢失；提前释放与共同截止分别作对照 | 不是新电路 LER 或新采样整数错误数；样本区间只反映旧采样波动，负阈值保留。假设 hazard 未实测，不能换成设备允许等待时间 |
| `qec-delayed-loss-stability` 的 shots 与时序回放 | 新 seed 104–113 各 20,000 shots，沿原电路和精确 Bayes；`replay_streams` 是同批输入的重复回放。新旧样本单列，执行情况读本目录说明 | 不能混入旧 60,000 shots 或把回放数计成独立样本；新进程成功不覆盖旧退出码未知 |
| `qec-waiting-stability` 的 `old/new`、`repeated_model_probabilities` 与 `waiting_conditions` | 新旧配对统计分别读取；重复实验的正/零/负概率由固定模型解析求和。等待通道只解析平均，区间只含 shots 波动 | 解析概率不是新增采样、置信度或硬件成功率；网格区间是逐条件区间，不是同时区间，也不含通道参数误差 |
| `qec-graphqec` 的 `logical_block_error_rate` | 多逻辑位块中任一个逻辑观测错误即计为块错误 | 不能当成单逻辑比特 LER |
| `qec-rl-steering` | 先读 `primary_metric`、`grid` 和 `per_run_records`；是独立 Qiskit 模型的漂移研究 | 不是 Willow 真机数据，也不是中性原子丢失解码 |
| 作者归档 Notebook 的已存输出 | 标作“作者归档输出”，保留版本、cell 和聚合顺序 | 下载或阅读文件不等于本机运行成功 |
| `control-k-agents-synthetic` 的输入与待评估输出 | 按任务、成功/失败标签、索引及 zero/few-shot 分支定位；每分支分别生成。Fitting 合并两分支时另列分母，Visual/Combined 按各分支统计，详见 `local-k-agents-synthetic` 数据卡 | 索引、分支、请求出现、唯一模板和图片不是同一计数单位；离线模板不是模型调用；待响应标记不是预测，认证失败不是模型判断错误 |

随机性、划分和缺少字段也属于数据语义。写“未记录”或“未取得”，不要把未知种子补为 0，不要把相同超参数当成相同采样数据。历史 `qec-neural-decoders` 未向 Stim 采样器传种子，为 OS 熵采样；新增作者模型入口已固定 Stim seed 并保存原始 shots。不要推广成“Stim 不支持 seed”，也不要把新代码的修正追溯到旧结果。汇总中的电路/样本哈希可标识当时输入，但哈希不能还原未保存的原始 shots。

[解码成本报告](../directions/qec/NEUTRAL_ATOM_DECODING_COST_COMPARISON.md)对应 `local-author-surface-code-cost` 数据卡。计时字段 `median_batch_seconds`、`iqr_batch_seconds` 已归一到一次 batch 调用；`raw_times_seconds` 则为每块总耗时，须除以 `number_per_run`。单块 IQR=0 不表示稳定，`median_seconds_per_record` 只是批量摊销。四个区域分别测量，中位数不能相加当作完整流程；模型张量、checkpoint 文件大小与进程峰值 RSS 也应分别读取。

回答实时能力时先读[实时解码条件](NEUTRAL_ATOM_REALTIME_DECODING.md)：作者输入依赖最后的数据比特读出，完整四轮 shot 耗时不能除以四当作流式轮时，也不能直接与量子处理轮时比较。持续容量、反馈截止时间和最终错误率分别说明；现有计时没有完整 MLE、通信/控制器开销或逐任务响应轨迹，不能从块耗时补出在线 p99。

查真实装置的等待条件时读[实际等待条件与损耗](NEUTRAL_ATOM_WAITING_CONDITIONS.md)，按 `neutral-atom-waiting-conditions` 找文档，再沿主题关联找四项实验来源。先分清信息类型与计时起止，再区分实测响应、运行预留和作者概率估计；等时空闲与操作对照使用同一统计口径。物理 contrast、衰变或占据检测时延不能直接换算成本地逻辑等待上限。

查可复用的逐轮实现时读[逐轮解码方案](NEUTRAL_ATOM_STREAMING_DECODING.md)：逐层输入不保证逐层输出修正，需分别追踪跨窗状态、提交范围与末端处理。localuf 的 timestep 是模拟步数，CUDA-Q 公开滑窗在预定整段完成后才对外返回累计结果；它们都尚未接入本项目的延迟丢失数据。固定版本与范围在 `sources` 中维护；localuf 三个作者集成测试文件的 22 项测试已运行通过，CUDA-Q 仍仅完成源码阅读。

[Snowflake 实际运行](../directions/qec/SNOWFLAKE_COMPARISON.md)从运行 `qec-snowflake-stream` 和数据卡 `local-snowflake-stream` 进入。每流稳态 n 不是完整指标分母；三流 SD 不能替代独立 shot 区间，两方法也不是配对噪声轨迹。`round-trace.jsonl` 的 `floor_bits` 在 drop 时、当前输入加载前产生，按 `trace-metadata.json` 的 `floor_edge_order` 对应图边，包含时间方向，不能直接解释为装置门指令。Python 仿真墙钟含采样与真值统计，RSS 为进程累计峰值，均须按数据卡所列范围使用。

## 中性原子作者数据的读取示例

研究逐轮解码迁移时先读[中性原子适配条件](NEUTRAL_ATOM_STREAMING_ADAPTATION.md)：测量列或逻辑轮次不代表输入实际到达时间，丢失标记也不确定真实丢失时刻。沿数据卡区分原始读数、herald、检测事件和 frame；固定图上的输出不能直接处理条件检查关系。说明输出是暂定、最终还是已被控制器采用，不能把可修改的经典记录等同于可撤销的硬件反馈。该研究未新增运行或改变部分复现状态。后续[晚到标记模拟](../directions/qec/DELAYED_LOSS_COMPARISON.md)另有 `qec-delayed-loss` 运行及 `local-delayed-loss` 数据卡：采用理想 herald 和完整有限历史，旧 60,000 shots 收益区间跨零；[稳定性研究](../directions/qec/WAITING_STABILITY_COMPARISON.md)单列新增样本，区分平均小收益、批次波动和等待净收益。不能将本地有标记答案与原论文 LEPR 或 Snowflake 连续流指标排名。

[Zenodo 15685795](https://zenodo.org/records/15685795) 的 `SurfaceCodeAnalysis.ipynb` 使用 NPZ 字段 `measurement_events`、`gaps`、`predictions`、`observable_flips`，以及 `gaps_lossto0`、`predictions_lossto0`、`observable_flips_lossto0`。前者包含测量和预先算好的 MLE 结果，`lossto0` 对应不利用丢失标记的分析。[研究笔记](NEUTRAL_ATOM_DECODING.md)记录读取范围与版本差异。

`measurement_events` 的一行是一整个 shot，列是**测量时隙**，不只是不同原子的个数。本文四轮排列先放每轮 `d²−1` 个辅助测量，再放最后 `d²` 个数据比特测量：d=5 是 `4×24+25=121` 列，d=3 是 `4×8+9=41` 列。值 0、1、2 分别表示两个读出态及丢失。真实列顺序还须与原归档布局/基底说明一起读取，不能只凭形状猜电路。

预处理保留三值读数，计算逻辑行列值，并加入 detector；只有计算二值奇偶值时按约定将丢失映射为 0。`delete_loss=True` 是移除丢失信息的消融条件，不是默认清洗坏数据。训练/验证/测试以及预训练/微调的数据不能混用；Notebook 缓存的 MLE 结果也不能作为网络输入偷偷引入额外信息。

本地 `qec-neutral-atom-decoding` 保存每个配置的 `*-predictions.npz`，可直接做后续统计，无需重新加载模型。下例在研究仓库根目录使用 QEC 的 `.venv/bin/python`（完整相对路径为 `directions/qec/.venv/bin/python`）运行，只读取已有文件：

```python
import json
from pathlib import Path
import numpy as np

root = Path.cwd()
runs = json.loads((root / "catalog/runs.json").read_text())["runs"]
run = next(r for r in runs if r["id"] == "qec-neutral-atom-decoding")
result_dir = (root / run["metrics_path"]).parent
with np.load(result_dir / "d5-X-predictions.npz", allow_pickle=False) as result:
    print("逐模型输出形状：", result["model_predictions"].shape)
    for method in ("MLE", "ML", "Hybrid", "MLEbare", "MLbare", "Hybridbare"):
        scores = result[method]
        print(method, "错误数：", int(np.count_nonzero(scores >= 0.5)),
              "配置记录数：", scores.size)
```

`model_predictions` 的形状为 `[2,10,n]`：首轴依次为保留丢失信息、bare，第二轴为 checkpoint 0–9，末轴沿该配置原始 NPZ 的记录顺序。六个方法字段均为 `[n]`；`num_losses [n]` 计丢失测量时隙，不是不同丢失原子数。d=3 的不同象限可能来自同一硬件实验，不能把所有配置记录之和解释为独立 shots 数。

本次 `apply_flips=False, delete_loss=False`，逻辑目标全为 0，bare 输入在预处理前将 2 映射为 0。六方法分数用于作者的判错流程，MLE 已经用 `observable_flips` 对齐；不能直接当成无标签对齐的在线概率。按原表 `score < 0.5` 成功，等于 0.5 算错。上述示例只打印单配置四轮错误数；最终 LEPR 先对各配置错误概率等权平均，再作非线性换算，抑制比则先按象限聚合。完整公式和边界见[重算报告](../directions/qec/NEUTRAL_ATOM_DECODING_COMPARISON.md)，字段语义见 `local-author-surface-code` 数据卡。

## 按问题检索的示例

以下命令只读取目录，不运行训练；工作目录为研究仓库根目录。

```sh
# 查主题、别名和相关文档
rg -n '中性原子解码|delayed erasure|neutral-atom-decoding' catalog/knowledge.json
```

```python
import json
from pathlib import Path

root = Path.cwd()
knowledge = json.loads((root / "catalog/knowledge.json").read_text())
topic = next(t for t in knowledge["topics"] if t["id"] == "neutral-atom-decoding")
documents = {d["id"]: d for d in knowledge["documents"]}
for doc_id in topic["document_ids"]:
    print(documents[doc_id]["path"])

runs = json.loads((root / knowledge["catalogs"]["runs"]["path"]).read_text())["runs"]
run = next(r for r in runs if r["id"] == "qec-neutral-atom-decoding")
print(run["metrics_path"], run["run_path"], run["paper_reproduced"])
```

要回答“里德堡控制与论文哪里不同”，查主题 `rydberg-control`，打开控制对照与问题记录，再通过论文 `arxiv:2605.04628` 的 `experiments` 追踪运行。要回答“AI 解码是否已有中性原子结果”，查 `neutral-atom-decoding`，阅读正式版、作者数据卡与重算报告，沿 `qec-neutral-atom-decoding` 打开本地作者权重推理结果。旧通用 Stim 参照仍通过 `neural-decoding` 主题中的 `qec-neural-decoders` 定位；两种任务分别报告，不能按数字大小直接排名。

要回答“GHZ 为什么只有约 50%”，查主题 `measurement-feedback`，先读[GHZ 知识页](MEASUREMENT_FEEDBACK_GHZ.md)理解初态与相干，再沿 `control-measurement-ghz4-early-exploration` 打开最终比较和 `local-ghz-early-exploration` 数据卡。正文、补充和通用 PPO 框架分别是来源，不能将 PureJaxRL 称作这篇论文的完整作者代码。要总结“复现中做得不够好的地方”，查 `reproduction-methods` 和[诊断方法](REPRODUCTION_DIAGNOSIS.md)，区分已经纠正的问题、有限对照支持的解释与仍未知设置；不要从历史猜测直接启动新训练。

需要选择研究方法时，先查主题 `method-selection`，读[跨专题方法对照](METHOD_SELECTION.md)。按输出、可用信息、状态变化与成本定位候选，再沿原报告和代码判断可复用范围；主题关联不是同条件性能排名，也不授权启动新训练。

## 后续新增内容的简短范式

查找、读图或复现时，如果一次实际尝试改变了下次的做法，把遇到的问题、试过的办法、观察和适用条件记入[研究实践笔记](RESEARCH_PRACTICE.md)，链接到对应论文或运行。遇到同类问题时，优先补到已有案例旁。

文档开头说明问题、结论和适用范围，接着给方法与示例、原指标与比较对象、结果条件、限制、来源和已有工作的联系。在索引中添加路径、分类和主题；已有 ID 不重命名。

数据说明可沿用下面的字段，不要求给每份历史结果额外生成文件。共同信息写在主题数据卡，实际数值保留在原结果。

```text
id / kind / run_id 或 source_id
任务、平台、物理模型、版本与取得方式
记录单位、输入字段、取值编码、标签与数组维度
train / validation / test 划分、随机性、预算与结果选取规则
主指标的定义、单位、分母、统计方式、基线及计时范围
数据/权重/配置/运行是否具备，以及仍缺的条件
关联文档与原始来源
```

仅在任务需要时补字段；空缺应解释，不另造维护负担。当前用 JSON 和 Markdown 已能把主题、论文、实现和数据接起来。
