# k-agents 合成结果判断实验

[论文解读](../../docs/K_AGENTS_LAB_AUTOMATION.md) · [课题筛选](../../docs/AUTONOMOUS_EXPERIMENTS_FEASIBILITY.md)

2026-11-05 已完成作者合成输入生成：Rabi、共振谱、GMM 读出、DRAG 共 **800 个配置索引、1,600 个 zero/few-shot 分支**。本批替代主模型选定 **`gpt-4o-2024-11-20`，使用 OpenAI 官方 API**；账户访问尚未验证成功。真实模型判断尚未运行，**accuracy 未取得，论文仿真尚未完成**。范围是 Patterns 论文 Fig. 3、补充 Note 3.3 的结果判断模块，不涉及大模型训练或完整实验室流程。

**当前安排：用户确认暂时无法配置有效授权，模型评估暂缓。** 已有输入、作者标签、冲突分析和模型选型全部保留；运行仍为 `evaluation_pending`，没有模型判断成绩。待用户提供可用授权后接续本批。

[运行记录](results/k-agents-synthetic-20261105/run.json) · [本批计数与指标](results/k-agents-synthetic-20261105/metrics.json) · 输入检查（公开版未附） · 论文参考值（公开版未附） · 拟合异常（公开版未附） · 评分与冲突分析（公开版未附） · 模型选型记录（公开版未附） · [生成脚本](scripts/k_agents_synthetic.py)

## 运行前固定的条件

![合成实验输入怎样进入两种判断条件？ 作者生成器，生成 Rabi、共振谱、GMM 和 DRAG 输入 → 分为「零示例，直接呈现实验结果」和「少量示例，先给判断例子，再呈现同一输入」两路 → 与作者标签对照，输入已生成，模型判断及准确率待取得。](figures/k-agents-synthetic-comparison.svg)

| 项目 | 原文及本次采用范围 |
| --- | --- |
| 生成模型 | LeeQ `84947834a02bb2edecf9217b366041d1c0382497` 的 `benchmark/inspection` 和原实验 `run_simulated`；k_agents `50f7bf603906b785a3053dda090d18dd709ae8da` |
| 主指标 | 成功/失败判断 accuracy，保留每类、模型、方法的正确数与总数；不是保真度 |
| 原文方法与基线 | Fitting only（LLM 读拟合报告）、Visual zero/few-shot、Combined zero/few-shot；不另造规则替换原文基线 |
| 样本预算 | 每类每标签 100 个索引，四类共 800 个索引；作者两分支分别实例化，分别保存输入，不当成同一图的配对评测 |
| 随机性 | 沿作者每索引 `np.random.seed(i)`；保留生成失败与所有索引，不挑样本 |
| 结果选取 | 无微调与选模；固定版本和调用参数，保留所有返回、空返回及错误；拟合基线合并分支时同时列分支分母 |
| 可比范围 | 历史模型无法恢复时，只称同任务替换模型实验；小批调用只称试跑，不代替完整预算 |

## 本批生成结果

| 任务 | 成功标签索引 | 失败标签索引 | zero/few-shot 分支合计 | 捕获的拟合异常分支 |
| --- | ---: | ---: | ---: | ---: |
| Rabi | 100 | 100 | 400 | 0 |
| 共振谱 | 100 | 100 | 400 | 10 |
| GMM | 100 | 100 | 400 | 0 |
| DRAG | 100 | 100 | 400 | 0 |

八组生成进程均退出 0，完整命令耗时 **864.66 秒（14.41 分钟）**，不含安装和前置检索。峰值内存未记录。数组、图像和判断提示已保存；输入检查通过不代表成败判断正确。当前模型调用 **0 次**、已评估预测 **0 条**，`accuracy=null`，不能将空值写成 0% 或 100%。

每个索引按作者流程先生成 zero-shot，再另外实例化 few-shot；两分支不是相同图像的配对比较，也不能保证统计独立。保存的 **8,800 次请求出现**包含 4,000 次视觉请求和 4,800 次汇总请求，共 6,800 个唯一模板。这些是离线捕获的输入，不是 API 调用数；缓存、重试和 JSON 修复会影响实际调用数与费用。3,200 个输出图文件、示例图和重复引用也不作为新增样本。

作者汇总方法将 Fitting only 的两个分支合并，因此本批完整评估时，Fitting 的预定分母为 1,600，Visual/Combined 的每种 zero/few-shot 条件各为 800，合计 4,800 个判断输出。它们共享合成数据，不能当成 4,800 个独立案例。上述分母以全量最终判断记录存在为前提，作者代码不会自动补齐缺失记录。

### 作者评分如何处理标签和缺失

作者 [Inspection_benchmark_summary.ipynb](https://github.com/ShuxiangCao/LeeQ/blob/84947834a02bb2edecf9217b366041d1c0382497/benchmark/inspection/Inspection_benchmark_summary.ipynb) 从文件名取得配置标签（cell 0、3），将各方法结果展开成行（cell 3、5），以 `case.str.contains('success')` 为参考答案，与**最终汇总结果**的 `success` 字段比较（cell 7）。拟合报告的失败文字、中间视觉报告的判断都不会直接覆盖参考答案。最后按模型及方法取布尔正确性的均值（cell 8），分母是**各组实际加载的行数**。cell 从 0 编号。

此前“空返回按作者规则计错”的说法过于笼统，实际需区分：

| 返回情况 | 作者代码的处理 |
| --- | --- |
| 已有一行中 `success=null`，或该行缺少 `success` 字段 | 在数据表已有 `success` 列的前提下，与成功或失败标签比较均为错；字符串 `"true"` 也不会自动转成布尔值 |
| 整条方法结果缺失 | 不生成这一行，不会自动补为错误，也不进入分母 |
| 方法对象本身为 `null` | cell 3 的 `data.update(val)` 抛出 `TypeError`，不能当成已完成评分 |
| 结果文件不是合法 JSON | cell 0 跳过整个文件 |

本次直接用作者单元格运行了人工字段与缺失结构示例，确认上述区别；它们只测试评分规则，不是模型预测。后续保留作者 accuracy，同时单列各任务、标签、分支的完成数、缺失数和执行失败数，不能把少行结果称为完整预算。待响应标记和认证失败不送入评分；原始返回、JSON 修复与重试仍需保留。具体用例见评分与冲突分析（公开版未附）。

### 共振拟合异常如何影响判断

共振谱 400 个分支中，10 个在作者拟合函数内触发 `ufunc 'isnan' not supported for the input types`。作者捕获异常后仍保留图像，并向拟合报告写入：`The experiment has an error fitting phase gradient, implying the experiment is failed.`

其中 **2 个属于成功标签**：`resonator_spec-success/011/few_shot`、`resonator_spec-success/068/zero_shot`；其余 8 个为失败标签，逐项位置见异常清单（公开版未附）。冲突发生在**生成配置的成功标签与模型输入中的拟合失败提示之间**，目前未证明参考标签错误。评分仍沿用作者标签；是否被失败提示带偏，取决于最终模型判断。

沿本批保存的请求和作者 [get_partial_ai_inspection_results](https://github.com/ShuxiangCao/LeeQ/blob/84947834a02bb2edecf9217b366041d1c0382497/benchmark/inspection/experiments.py)、[汇总器](https://github.com/EvoEvolver/k_agents/blob/50f7bf603906b785a3053dda090d18dd709ae8da/k_agents/experiment/experiment.py) 可确认：

| 判断方法 | 实际输入 | 两处失败提示的传播 |
| --- | --- | --- |
| Fitting only | 拟合报告，经语言模型汇总 | 直接进入最终判断的输入，可能推动模型回答失败 |
| Combined | 视觉报告与拟合报告，经语言模型汇总 | 同样收到失败提示；原提示只明确“视觉判断无共振时舍弃拟合”，未保证视觉成功总能覆盖拟合异常 |
| Visual only | 幅度图的视觉报告，经语言模型汇总 | 视觉请求及最终汇总都不含这句拟合失败提示；这不说明 Visual 一定判断正确 |

同一分支中 Combined 与 Visual 共用相同的视觉请求。作者 [共振实验](https://github.com/ShuxiangCao/LeeQ/blob/84947834a02bb2edecf9217b366041d1c0382497/leeq/experiments/builtin/basic/calibrations/resonator_spectroscopy.py) 的 `run_simulated` 先保存响应幅度，`plot_magnitude` 直接画该数组；相位梯度拟合读取相位，并未改写幅度数组。因此已找到的是 Fitting/Combined 的输入冲突路径，不能把它扩展为所有方法的已测准确率损失。

固定标签、采用本批完整分母，且**只有这两处的输出翻转、其余预测不变**时，accuracy 的最大绝对变化如下：

| 统计范围 | Fitting（合并分支） | Combined zero-shot | Combined few-shot |
| --- | --- | --- | --- |
| 四类任务整体 | 2 / 1,600＝**0.125 个百分点** | 1 / 800＝**0.125 个百分点** | 1 / 800＝**0.125 个百分点** |
| 只看共振谱 | 2 / 400＝**0.5 个百分点** | 1 / 200＝**0.5 个百分点** | 1 / 200＝**0.5 个百分点** |

若将范围扩为全部 10 个拟合异常（zero/few-shot 各 5 个），在同样假设下，上述三种条件的整体变化上限各为 **0.625 个百分点**，共振子集各为 **2.5 个百分点**。其中 8 个原本是失败标签，失败提示也可能推动正确判断，影响方向尚不能确定。计算分子分母保存在 `scoring-conflicts.json`；这些是条件限定的算术上限，不是实测下降、置信区间，也不是所有环境差异的影响上限。

上游 `_fit_phase_gradient` 的优化初值含 `dtype=object`，与当前数值依赖的兼容性是一个可能原因；捕获日志没有完整 traceback，根因尚未确认。本次仅分析已有输入与评分代码，未修拟合器、重生成或执行模型评估。原源码、标签和异常输入保持不变；后续主统计保留全量，异常子集另列。不能在未评估时把这些分支直接记为模型错误，也不能删掉它们来提高准确率。

## 与论文 Fig. 3 的对照

下表为 **Fig. 3B 标注的百分数**；本地各栏均未取得 accuracy。

| 原文模型 | Fitting only | Combined few-shot | Combined zero-shot | Visual few-shot | Visual zero-shot |
| --- | ---: | ---: | ---: | ---: | ---: |
| GPT-4o | 54.4% | 90.6% | 81.9% | 96.9% | 80.0% |
| Gemini-1.5-Pro | 58.8% | 83.8% | 81.9% | 87.5% | 78.8% |
| Claude-3-Opus | 55.0% | 90.0% | 63.1% | 88.1% | 50.6% |
| Llama-3-70B + LLaVA-v1.6-34B | 61.9% | 不支持 | 57.5% | 不支持 | 48.8% |

作者归档 `Inspection_benchmark_summary.ipynb` 的 cell 8 缓存小数与这些图标注一致，例如 GPT-4o Visual few-shot 为 0.96875；这只是**作者保存的输出**，没有在本机重算。cell 6 显示 3,360 行判断报告，cell 7 按文件名标签比较 `success`，cell 10 不绘制误差条。cell 从 0 编号，数值和版本见论文参考文件（公开版未附）。

论文补充材料写每类每标签 100 个案例，而 CLI 与 `run_all.sh` 默认为 20。3,360 行与默认预算下三模型双分支、Llama 单分支及三种判断方式相容，但缺少完整原始 `result/*.json`，无法恢复每组真实分母，不能断言图中数值来自完整的 100 次预算。本批使用 100；后续比较须保留这一来源差异。Fig. 2 的约 97% 是另一项 AST 翻译任务，不作为本实验指标。

## 复用范围与环境差异

直接调用 LeeQ 的 `benchmark/inspection/benchmarks.py`、`simulated_setup.py` 及各实验 `run_simulated`，由 k_agents 原提示词、示例图和汇总器组织判断输入。本地只增加输入保存和模型调用拦截，保留作者 `full → fitting_only → visual_only → plot` 顺序。GUI 中依赖真实 `success` 的结果着色显示被省去，图像转换和提示构造仍沿用作者实现。

捕获时返回不含 `success` 的待评估标记，并禁止底层模型调用。未来评估须按请求依赖先生成视觉报告，再用作者 `key: value` 格式替换汇总输入中的标记；不能把占位符交给模型或把它当作预测。作者 `correct_json_by_model=True` 允许模型修复 JSON，实际执行时需另记修复与重试。

| 源码树 | 固定 commit | 采用身份 |
| --- | --- | --- |
| LeeQ | `84947834a02bb2edecf9217b366041d1c0382497` | 论文 Patterns 归档 |
| k_agents | `50f7bf603906b785a3053dda090d18dd709ae8da` | 论文 Patterns 归档 |
| MinimalLLM | `0b6665e431e7d8f03dd8f2f85cbccff868464005` | 截至 2025-06-04 UTC 最后提交，本地重建依赖 |
| LabChronicle | `d6d1d280355afedd47295a1f5c0aaf92c83a1c12` | 同上 |
| Fibers | `705cbdadd95ed49608e3acabbe61d6a502c6c380` | 同上 |

环境为 macOS ARM、Python 3.11.15；主要版本为 NumPy 1.26.0、SciPy 1.15.3、Matplotlib 3.10.3、Plotly 5.24.1、Kaleido 0.2.1、scikit-learn 1.6.1、QuTiP 5.1.1。完整 123 个包版本及源码压缩包 hash 保存在 `run.json`；依赖版本清单（公开版未附）排除五个单独安装的源码包。这是可运行的本地兼容环境，**不是作者锁文件**，不能据此保证与历史输出逐位一致。

各任务/标签使用独立进程，索引 i 固定 NumPy seed i。省去了真实在线调用、重试可能消耗的随机数，因此即使种子相同，也不声称恢复了作者当时的全部输入。few-shot 示例是作者提供的输入条件，没有用本批评估标签选择提示或结果。

先导 [k-agents-synthetic-pilot-20261105（本地保留）](../../../../SYNC_SCOPE.md#未包含的已引用文件) 中的 Kaleido SEGV 与 GUI 缺少真实 `success` 的失败保留；[k-agents-synthetic-pilot2-20261105（本地保留）](../../../../SYNC_SCOPE.md#未包含的已引用文件) 的 8 个索引、16 个分支只用于跑通流程，不并入正式统计。正式运行的 `generator.py` 和 `script_sha256` 保留当时快照。生成结束后仅补充 `scope`、实际父进程 `exit_code=0` 和修改说明；当前入口也补上了这些字段及分支/退出码完成判断，没有重生成本批样本。

## 替代模型与接口条件

OpenAI [官方退役说明](https://developers.openai.com/api/docs/deprecations#2025-11-18-chatgpt-4o-latest-snapshot)确认：作者 inspection 使用的 `chatgpt-4o-latest` 已于 2026-02-17 从 API 移除。用户选择继续确认替代视觉模型后，本次按任务可比性选定以下方案，**未依据本批预测成绩选模**。这是研究选型记录，尚未接入执行器，也未修改原始生成配置。

| 用途 | 本批选定值 | 依据与限制 |
| --- | --- | --- |
| 视觉报告、文字汇总 | `gpt-4o-2024-11-20` | 原 inspection 的 normal、expensive、vision 三个角色都指向 GPT-4o；选同系列固定快照，保留这一分工。固定版本便于记录，但不能证明与历史 `chatgpt-4o-latest` 权重相同 |
| JSON 修复 | `gpt-4o-mini-2024-07-18` | 本地重建的 MinimalLLM `parse_options.cheap_model` 默认为 `gpt-4o-mini`，独立于上述三角色。保留其条件触发的修复分工并固定当前快照；论文没有锁定该依赖，不能据此断言历史修复模型完全一致 |
| 服务与接口 | OpenAI 官方 `https://api.openai.com/v1/chat/completions` | 两模型的官方页面均列出 Chat Completions 支持；此接口对应已保存的作者消息格式 |
| 参数与图像 | temperature 0.2、timeout 600 秒；保留原 PNG、顺序、示例图及省略的 `detail` | 参数来自本批 `model-defaults.json`；当前 API 对省略 `detail` 使用 `auto`。不改变分辨率或改成 `low` 来压缩费用 |
| 输出处理 | 沿用 `parse="dict"` 与 `correct_json_by_model=True` | 在该版本 MinimalLLM 中，固定快照名的视觉请求不自动加 `response_format`；纯文本汇总/修复使用 `json_object`。不替换为严格 JSON Schema；原始返回、解析、修复与重试分开保存 |

选择 GPT-4o 是为了保留原模型系列与调用方式，不是认定它最先进或本任务最准确。[GPT-4.1](https://developers.openai.com/api/docs/models/gpt-4.1) 也支持图像和该接口，标准输入/输出单价更低，但换代对本基准的影响未知，本次不增加第二组模型实验。模型能力与固定 ID 见 [GPT-4o](https://developers.openai.com/api/docs/models/gpt-4o)、[GPT-4o mini](https://developers.openai.com/api/docs/models/gpt-4o-mini)；多图与 `detail` 规则见[视觉输入文档](https://developers.openai.com/api/docs/guides/images-vision)。

截至 **2026-11-05**，这两个选定快照仍在官方公告的服务期内，但已于 2026-10-14 宣布弃用，计划 **2027-01-14 关停**；GPT-4.1 同样在该关停批次，官方迁移推荐是 `gpt-6-luna`。见[退役时间表](https://developers.openai.com/api/docs/deprecations#2026-10-14-gpt-4-series-model-deprecations)。本次为这批论文对照选历史同系列模型；若届时无法访问，需重新记录替代方案，不能静默换型号继续同一统计。

**选型完成不代表账户已可调用。** 2026-11-05 前阶段对官方 `/v1/models` 的只读探测返回 HTTP 401、`invalid_api_key`，不能据此判断某个模型是否已给账户开放。本次没有重新探测凭据或发送模型请求；账户可用性仍未确认。后续需先恢复有效认证并确认两个固定 ID 的访问，再做小批真实调用；小批通过也不代替完整预算结果。原模型已退役，最终结果仍应称**同任务替换模型实验**。

### 补充访问授权

选型完成后，用户于 2026-11-05 选择补充有效模型访问授权。再次仅请求官方 `/v1/models`：项目根目录 `.env` 没有非空的 `OPENAI_API_KEY`，使用进程中的现有值仍返回 **HTTP 401、`invalid_api_key`**；本次没有发送生成请求，也未取得两个型号的账户访问结果。该记录不改变本批 `evaluation_pending` 和 `accuracy=null`。

用户随后确认暂时无法配置授权，因此暂缓模型评估，停止重复访问探测。后续具备授权时，可在完整项目根目录已有的 `.env` 中添加或更新 `OPENAI_API_KEY`，保留其他配置。该文件已被 Git 忽略；不要把密钥放进聊天、文档或看板。若使用其他本地配置，只需提供文件位置。下一次读取授权时，显式使用所指定位置的非空值，避免继续使用旧的进程变量；模型调用前仍须确认固定型号可访问。MinimalLLM 自动寻找的是 `.mllm.env`，不能假定它会自动读取项目 `.env`。

根据 [OpenAI 官方认证说明](https://developers.openai.com/api/reference/overview#authentication)及[错误码说明](https://developers.openai.com/api/docs/guides/error-codes#api-errors)，密钥通过服务端环境变量传入；`invalid_api_key` 需要有效凭据，不能靠重试恢复。此次只记录来源类别、HTTP 状态与错误码，没有输出或保存密钥。

### 本批输入与费用估算

全部唯一视觉模板中，1,200 个包含一图、800 个包含三图；三图条件包括作者示例和待判断图。图像最大尺寸为 700×500 像素，单请求引用的 PNG 原始文件大小合计最大 99,956 bytes（不含 base64 和消息开销）。这些输入可用官方多图接口表达，尚未做真实请求验证。作者缓存按消息内容与模型名称查找，不以模板总数保证实际命中；请求选项未包含在该缓存键中，因此后续应保持批内参数固定并记录真实命中。

按[当前标准价格](https://developers.openai.com/api/docs/pricing)，GPT-4o 输入 **US$2.50 / 百万 tokens**、输出 **US$10.00 / 百万 tokens**；GPT-4o mini 修复输入/输出分别为 **US$0.15 / US$0.60**。本次不采用 Batch 价格或预先计入服务端缓存折扣。

以下仅计算**每个唯一视觉模板各调用一次**的图像输入部分；不是总费用，也不是费用上限。当前官方 `auto` 规则下，这些图无需缩放，每图按 `85 + 170 × ceil(宽/512) × ceil(高/512)` 计 tokens：

| PNG 尺寸 | 图像引用次数 | 每次图像 tokens | 小计 |
| --- | ---: | ---: | ---: |
| 640×480 | 800 | 425 | 340,000 |
| 700×350 | 400 | 425 | 170,000 |
| 300×300 | 800 | 255 | 204,000 |
| 700×500 | 1,600 | 425 | 680,000 |
| 合计 | 3,600 | — | 1,394,000 |

图像输入部分为 **US$3.485（约 US$3.49）**。尚未计入提示文字、视觉报告回填后的汇总输入、全部输出、修复、重试及未命中的重复视觉调用；总费用仍未知，实际按返回的 token usage 和账单记录。图像引用次数不等于唯一文件数，6,800 个唯一请求模板也不等于未来真实 API 调用数。计算假设与选型来源一起保存在 model-selection.json（公开版未附）。

## 如何读取和复跑

从索引 `control-k-agents-synthetic` 进入正式结果。每个 `<任务>-<标签>/<索引>/<分支>/` 包含 `sample.npz`、`sample.json`、`request_templates.json`、`pending_results.json` 和图像；组目录的 `images/` 保存内容哈希命名的提示图。`.npz` 用 `allow_pickle=False` 读取；请求中的 `artifact:` 图片路径相对对应组目录解析。

现有 `.venv-kagents` 可直接复用。需要重建时，在本方向目录创建 Python 3.11.15 环境，再按已保存版本安装：

```sh
uv venv --python 3.11.15 .venv-kagents
uv pip install --python .venv-kagents/bin/python --no-deps -r results/k-agents-synthetic-20261105/requirements-environment.txt
uv pip install --python .venv-kagents/bin/python --no-deps -e third_party/LeeQ-patterns -e third_party/k-agents-patterns -e third_party/MinimalLLM-patterns -e third_party/LabChronicle-patterns -e third_party/Fibers-patterns
```

从完整项目根目录生成一份新输入，输出目录必须尚不存在；该命令不调用模型：

```sh
research/quantum-paper-lab/directions/control/.venv-kagents/bin/python research/quantum-paper-lab/directions/control/scripts/k_agents_synthetic.py --output research/quantum-paper-lab/directions/control/results/k-agents-synthetic-new --samples 100
```

无需为了继续评估再生成数据。安装与绘图依赖的跨平台兼容性未测试；源码许可及采用差异见[第三方说明](THIRD_PARTY.md)。

## 来源

- [正式正文 Fig. 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC12546452/)
- [补充 Document S1，Note 3.3](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12546452/supplementaryFiles)
- [LeeQ 论文版 inspection](https://github.com/ShuxiangCao/LeeQ/tree/84947834a02bb2edecf9217b366041d1c0382497/benchmark/inspection)
- [k_agents 论文版](https://github.com/EvoEvolver/k_agents/tree/50f7bf603906b785a3053dda090d18dd709ae8da)
