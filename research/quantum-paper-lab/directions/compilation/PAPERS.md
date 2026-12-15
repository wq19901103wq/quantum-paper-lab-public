# 编译与调度：逐篇实现状态

10 项运行记录；完整复现 0 篇。共享基线运行不代表论文方法已实现。

![编译与调度的论文任务与评测路径](figures/papers.svg)

由总仓库 scripts/render_catalog.py 生成；修改 catalog/papers.json 后重新生成。
清单 SHA256：`d3521cdedf4f0efb67a454f7cb49f78588f1170780494d03219001a40e135d0e`

## Reinforcement learning for ion shuttling on trapped-ion quantum computers

[论文](https://doi.org/10.1103/b7ck-8wh4) · `doi:10.1103/b7ck-8wh4`

平台：囚禁离子 QCCD；跨路线参考。材料：正文摘录。收录：候选，未升级。角色：method。

当前状态：**作者工程部分已运行**。作者 14 项测试通过；重算 778389 行归档编译数据的 RL/启发式/SAT 对照。未执行新策略编译或训练。按印刷精度，RLIonS 为 4/20 格、启发式和 SAT 为 10/10 格吻合。10 秒档最优率原文 57.52%，重算 57.16%，低 0.36 个百分点。在 0.1 秒档，归档重排中比最优方案多用至少 3 步的期望比例为 2.20554%，原文为 1.82%。按归档重排，得到 1.82% 或更低的概率约为 0.355%。422 条动作序列全部完成，正文表 I 的 30 行和补表 393 行全部吻合。相对启发式减少 19.754%，原文为 19.8%。图 4–6 的 84 个均值和表 III 的 5 项规模上限吻合。6 至 50 比特的步数降幅从 16.197% 增至 36.286%。84 个均值与 167 个可读端点中的 164 个在容差内。

运行记录：

- [RLIonS 作者测试](results/rlions-20261027/metrics.json)：5 个测试文件共 14 项通过，无跳过。 限制：离子阱平台；测试不等于完整策略训练或端到端编译复现。
- [RLIonS 作者归档结果表重算](results/rlions-author-table-20261102/metrics.json)：100 个问题、每时间预算 50 次 shuffle，复用作者 RL、启发式与 SAT 数据。 限制：时间为作者归档；本机仅聚合，非新策略编译。没有策略权重和原预算训练。
- [RLIonS 表 II 的最优步数差距](results/rlions-gaps-20261215/metrics.json)：按印刷精度，RLIonS 为 4/20 格、启发式和 SAT 为 10/10 格吻合。10 秒档最优率原文 57.52%，重算 57.16%，低 0.36 个百分点。 限制：差距分布仅为作者归档重排，未验证新电路表现。
- [Schier 等表 II 的 0.1 秒重排](results/rlions-short-20261215/metrics.json)：比最优方案多用至少 3 步的比例为 2.20554%，原文为 1.82%。按归档重排，得到 1.82% 或更低的概率约为 0.355%。 限制：只分析作者日志的重排波动，未重训策略。期望值与原文 5 格均超出原容差。
- [RLIonS 表 I 和图 3 的 MQT 搬运步数](results/rlions-mqt-20261215/metrics.json)：422 条动作序列全部完成，正文表 I 的 30 行和补表 393 行全部吻合。相对启发式减少 19.754%，原文为 19.8%。 限制：图 3 降幅 13.942% 对原文 14.0%，超差。两题 SAT 初态不同。
- [RLIonS 图 4–6 和表 III 的规模效应](results/rlions-qv-20261215/metrics.json)：图 4–6 的 84 个均值和表 III 的 5 项规模上限吻合。6 至 50 比特的步数降幅从 16.197% 增至 36.286%。 限制：没有重训策略或按原文时限重新搜索，图中置信区间未复现。
- [RLIonS 图 4–6 的置信区间](results/rlions-bands-20261215/metrics.json)：84 个均值与 167 个可读端点中的 164 个在容差内。 限制：图 4 的 3 个端点超差，图 6 缺 1 个下界顶点，绘图随机种子未知。

可复用源码：

- [RLIonS](https://github.com/m-schier/rlions)（作者源码；许可：AGPL-3.0-or-later；数据 CC-BY-4.0）：已运行作者测试并重算作者归档结果表；无发布策略权重，未重训。

可实现部分：作者环境、测试及 Table 归档聚合；本地 50 次 shuffle 使用明确种子，作者未固定该种子。

缺少的条件：未取得 agent.pckl，未重训原 100 万 PPO 更新、100 亿环境步；归档时间不代表本机推理时间。差距分布仅为作者归档重排，未验证新电路表现。0.1 秒档的五项期望与原文的差值均超出原容差。图 3 降幅 13.942% 对原文 14.0%，超差。两题 SAT 初态不同。没有重训策略或按原文时限重新搜索，置信区间另见图 4–6 的重算。图 4 的 3 个端点超差，图 6 缺 1 个下界顶点，绘图随机种子未知。

比较方式与限制：离子搬运步数与编译耗时；不得标为中性原子重排或真实离子脉冲实验。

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

缺少的条件：作者仓库未提供训练器、GNN、数据生成器或权重，也未声明许可。本地使用 64 个小电路和三个 seed 各 2,048 步；图细节、停止条件、软件版本与原文不同，未完成论文规模训练。本次只回放本地短训练输出，未按原文数据量、版本和预算重训九个种子。

比较方式与限制：11 种方法在同一批验证、测试、外推输入上比较，保留三个 seed 的训练前后、增门结果和动作。训练后策略偏向单一 pass，尚无稳定自适应优势；顺序单次计时不支持稳定加速结论，无 QPU 测量。

来源与版本：

- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：电路表示与动作
- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：网络训练与数据
- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：同分布与外推
- [2601.21629v1](https://arxiv.org/html/2601.21629v1)：成本与局限
- [归档摘要；未必与正文摘录版本一致](https://doi.org/10.1088/2632-2153/aeb2a2)：Abstract（归档文本）
- [6d6ad91fda4a95eebeae0b2ce748747042cdfcbc](https://github.com/Quantinuum/rl-for-adaptive-circuit-optimisation/tree/6d6ad91fda4a95eebeae0b2ce748747042cdfcbc)：README、compilers/、rewards/；支持代码与未公开训练部分
