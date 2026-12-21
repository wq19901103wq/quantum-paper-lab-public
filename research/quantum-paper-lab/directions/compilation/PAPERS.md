# 编译与调度：逐篇实现状态

13 项运行记录；完整复现 0 篇。共享基线运行不代表论文方法已实现。

![编译与调度的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`a6394e3ed0ca898efa874b64c19762e76303728cc5999ed3872ac19232f02df7`

## Reinforcement learning for ion shuttling on trapped-ion quantum computers

[论文](https://doi.org/10.1103/b7ck-8wh4) · `doi:10.1103/b7ck-8wh4`

平台：囚禁离子 QCCD；跨路线参考。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**作者工程部分已运行**。按核心结论重判，仍为部分复现。图 4 给定动作在 1,200 题中均比启发式更短，50 比特节省 36.286%，原文 36.3%。原文要求编译时间可比。50 比特逐题时限平均 65.75 秒，整次编译平均 160.12 秒。未记录时限内的最佳方案，无法确认当时能否达到同样降幅。图 4–6 的 84 个均值和表 III 的 5 个规模上限均吻合。图 3 有 26 题更短、3 题持平。表 I 平均少用 19.754% 的步数，原文为 19.8%。表 II 从 0.1 秒到 100 秒的平均最优差距由 0.72 降至 0.42 步。

运行记录：

- [RLIonS 作者测试](results/rlions-20261027/metrics.json)：5 个测试文件共 14 项通过，无跳过。 限制：离子阱平台；测试不等于完整策略训练或端到端编译复现。
- [RLIonS 作者归档结果表重算](results/rlions-author-table-20261102/metrics.json)：100 个问题、每时间预算 50 次 shuffle，复用作者 RL、启发式与 SAT 数据。 限制：时间为作者归档；本机仅聚合，非新策略编译。没有策略权重和原预算训练。
- [RLIonS 表 II 的最优步数差距](results/rlions-gaps-20261215/metrics.json)：按印刷精度，RLIonS 为 4/20 格、启发式和 SAT 为 10/10 格吻合。10 秒档最优率原文 57.52%，重算 57.16%，低 0.36 个百分点。 限制：差距分布仅为作者归档重排，未验证新电路表现。
- [Schier 等表 II 的 0.1 秒重排](results/rlions-short-20261215/metrics.json)：比最优方案多用至少 3 步的比例为 2.20554%，原文为 1.82%。按归档重排，得到 1.82% 或更低的概率约为 0.355%。 限制：只分析作者日志的重排波动，未重训策略。期望值与原文 5 格均超出原容差。
- [RLIonS 表 I 和图 3 的 MQT 搬运步数](results/rlions-mqt-20261215/metrics.json)：422 条动作序列全部完成，正文表 I 的 30 行和补表 393 行全部吻合。相对启发式减少 19.754%，原文为 19.8%。 限制：图 3 降幅 13.942% 对原文 14.0%，超差。两题 SAT 初态不同。
- [RLIonS 图 4–6 和表 III 的规模效应](results/rlions-qv-20261215/metrics.json)：图 4–6 的 84 个均值和表 III 的 5 项规模上限吻合。6 至 50 比特的步数降幅从 16.197% 增至 36.286%。 限制：没有重训策略或按原文时限重新搜索，图中置信区间未复现。
- [RLIonS 图 4–6 的置信区间](results/rlions-bands-20261215/metrics.json)：84 个均值与 167 个可读端点中的 164 个在容差内。 限制：图 4 的 3 个端点超差，图 6 缺 1 个下界顶点，绘图随机种子未知。
- [RLIonS 图 6 的置信区间](results/rlions-source-20261216/metrics.json)：图 6 的 24 个均值与 48 个区间端点全部吻合。42 比特 X 型下界比原图低 0.000069 步/门。 限制：本次固定随机流在图 4、5 分别有 4、1 个端点超差。训练和等时搜索差异仍在。
- [RLIonS 图 4、5 的区间端点](results/rlions-ranks-20261216/metrics.json)：图 4 的 X 型六比特下界有 13.50% 的概率落入原容差。启发式十八比特下界落在容差外的概率为 0.79%。 限制：原随机种子和策略权重仍未知，没有重训或重新搜索。
- [RLIonS 表 II 的五项联合重放](results/rlions-joint-20261216/metrics.json)：0.1 秒档的五项期望均超差。两万次整行重放中没有一行同时达标，联合尾概率为 7.67%。 限制：不能据此排除重排随机性，原始选取与训练条件仍不确定。

可复用源码：

- [RLIonS](https://github.com/m-schier/rlions)（作者源码；许可：AGPL-3.0-or-later；数据 CC-BY-4.0）：已运行作者测试并重算作者归档结果表；无发布策略权重，未重训。

可实现部分：作者环境、测试及 Table 归档聚合；本地 50 次 shuffle 使用明确种子，作者未固定该种子。

缺少的条件：50 比特缺少能还原截止时方案的逐批时间记录，也未取得可用于重新搜索的策略权重。图 4 的整次编译耗时来自作者归档。没有重训 100 万次 PPO 更新或在新电路上验证。

比较方式与限制：离子搬运步数与编译耗时分列。图 4–6 的 84 个均值和表 III 的 5 个规模上限均吻合。表 II 与图 4 的 6 比特输入有 84/100 题电路和初态相同。仅在这些题的时限内单批记录中比较，逐题取最差的步数，仍比同题启发式合计少 15.72%。[图表和预算对照](RLIONS_QV_COMPARISON.md#核心结论复核)。

来源与版本：

- [arXiv:2605.22463v1](https://arxiv.org/html/2605.22463v1)：问题与芯片
- [arXiv:2605.22463v1](https://arxiv.org/html/2605.22463v1)：表示与强化学习
- [arXiv:2605.22463v1](https://arxiv.org/html/2605.22463v1)：MQT与QV结果
- [arXiv:2605.22463v1](https://arxiv.org/html/2605.22463v1)：架构与消融边界
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1103/b7ck-8wh4)：Abstract（归档文本）

## Reinforcement learning for adaptive composition of quantum circuit optimisation passes

[论文](https://doi.org/10.1088/2632-2153/aeb2a2) · `doi:10.1088/2632-2153/aeb2a2`

平台：通用量子电路编译。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**参考实现已运行**。作者 pass/奖励/搜索 + 本地 PPO/GINE 参考实现已运行，11 种方法共 715 条结果；训练后同分布/外推平均去门 45.47%/37.81%，两步搜索 50.52%/39.96%。论文同分布与外推平均去门率为 57.7% 和 55.7%，本地短训练三种子为 45.47% 和 37.81%。离线选择规则比固定 KAK 分别高 0.52 和 0.00 个百分点。

运行记录：

- [PPO/GINE 自适应编译参考实现](results/adaptive-20261028-r2/metrics.json)：3 个 seed 各训练 2,048 步，11 种方法共 715 条结果；训练后同分布/外推平均去门 45.47%/37.81%，两步搜索 50.52%/39.96%。 限制：本地小电路与短训练，策略偏向重复单一 pass；顺序单次计时不支持稳定加速结论。作者训练代码与数据未公开，未复现论文，无 QPU 实验。
- [tket 优化 pass](results/tket-20261028-shared/metrics.json)：3 种 pass × 8 电路；去全局相位后 unitary 误差 < 1e-8。 限制：本条仅为固定 pass 基线；策略训练与搜索对照单列为 compilation-adaptive。
- [Mills 等第 4 节的自适应编译](results/adaptive-replay-20261215/metrics.json)：论文同分布与外推平均去门率为 57.7% 和 55.7%，本地短训练三种子为 45.47% 和 37.81%。离线选择规则比固定 KAK 分别高 0.52 和 0.00 个百分点。 限制：本次只回放本地短训练输出，未按原文数据量、版本和预算重训九个种子。

可复用源码：

- [pytket](https://github.com/CQCL/tket)（可借用工具；许可：Apache-2.0）：复用电路表示、原生门转换与优化 pass；本地 PPO/GINE 使用 SB3/PyG。
- [Adaptive circuit optimisation · 作者支持代码](https://github.com/Quantinuum/rl-for-adaptive-circuit-optimisation/tree/6d6ad91fda4a95eebeae0b2ce748747042cdfcbc)（作者源码；许可：未声明）：作者公开 pass、奖励和搜索；已固定版本并调用。训练器、GNN、数据生成器与权重未公开，本地另补参考实现。

可实现部分：已直接复用作者 pass、奖励与搜索，使用 SB3/PyG 补齐 PPO/GINE；新旧任务共用矩阵误差，自适应编译的环境与评估共用原生门计数。

缺少的条件：作者仓库未提供训练器、GNN、数据生成器或权重，也未声明许可。本地使用 64 个小电路和三个 seed 各 2,048 步；图细节、停止条件、软件版本与原文不同，未完成论文规模训练。本次只回放本地短训练输出，未按原文数据量、版本和预算重训九个种子。已从作者项目与 DataCite 找到 Zenodo 18786469 的训练和测试电路目录，尚未下载或运行这些电路。

比较方式与限制：11 种方法在同一批验证、测试、外推输入上比较，保留三个 seed 的训练前后、增门结果和动作。训练后策略偏向单一 pass，尚无稳定自适应优势；顺序单次计时不支持稳定加速结论，无 QPU 测量。

来源与版本：

- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：电路表示与动作
- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：网络训练与数据
- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：同分布与外推
- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：成本与局限
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1088/2632-2153/aeb2a2)：Abstract（归档文本）
- [6d6ad91fda4a95eebeae0b2ce748747042cdfcbc](https://github.com/Quantinuum/rl-for-adaptive-circuit-optimisation/tree/6d6ad91fda4a95eebeae0b2ce748747042cdfcbc)：README、compilers/、rewards/；支持代码与未公开训练部分
