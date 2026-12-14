# Zen 等人表 I 的容错逻辑态制备

在距离 3、全连接的条件下，按 Zen 等人附录 M 的电路逐门仿真，表 I 两种方法、十个目标态的双比特门数和报警辅助比特数全部重现。联合搜索选出的电路在两个目标上节省资源，其余八个持平。对理想输出和门故障再做检查，按表 I 同页的态定义有 16/20 组通过。余下四组都是 Shor 码，按第 IV 节明写的 Shor 态定义也全部通过。原定的全表无条件验收仍未通过，整篇论文保留为部分复现。[正式版表 I](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12) · [逐组结果](results/zen-table1-20261211/metrics.json)

另从空电路出发重训表 I 的 Steane 逻辑零态联合搜索。训练中找到 7 条通过容错检查、与论文同为 11 个双比特门和 1 个报警辅助位的电路。按作者规则用训练结束后的策略重新生成，十个智能体最终入选 0 条。这一格的独立搜索仍未通过。[训练与最终选取的对照](#训练中找到的电路与最终选取)

## 运行前约定

按正式版第 12 页表 I 的十个目标态，分别取附录 M 指定的分步 LSP + VCS 电路和联合 IFT-LSP 电路。两列各十格，每格的双比特门数、报警辅助比特数都须精确相等。按表 III 独立指定带正负号的目标态，理想输出须逐项满足该态且辅助比特不报警。按照第 9 页式 (3) 的距离 3 条件，对每个门逐一注入全部非平凡 Pauli 故障，每例均须报警或在数据上等价于至多一个单比特错误。二十格全部满足才判定这项仿真通过。训练预算、跨随机种子的选优及文献电路另行说明。

## 首轮试算后的原文核对

首轮按全 Pauli 重量、无故障 flag 全零和表 III 的统一逻辑轴判定，20 格中通过 3 格。复核表 I 原页和附录 M 全部电路后，正式计算保留这个结果，同时对同一批门后故障按下列原文约定重算。

- 第 II 节将报警定义为相对于无故障固定读数的翻转。每个 flag 的理想读数必须确定；把原始串和翻转分别记录。
- 第 V.A 节对 CSS 目标只计算末态中能翻转指定逻辑轴的物理误差分量。所有门后仍注入全部 3 或 15 种 Pauli；非 CSS 仍计算全部分量。两种错重分别保留。
- 第 VI.B.1 节和表 III 的通用约定在 Shor 码上与第 IV 节明说的例外相冲突。首轮采用表 I 同页的逻辑轴。复核后，用第 IV 节的 Shor 定义对同一批故障再算一次。两次都检查全部带符号生成子，并保留首轮选定的验收标准。

## 十个逻辑目标态的资源对照

数对依次为双比特门数和实际使用的报警辅助比特数（flag），差值取本次减论文。分步方法 LSP+VCS 先找编码电路，再合成验证电路；联合方法 IFT-LSP 一次搜索完整的容错电路。论文列取正式版表 I，本次列取附录 M 门序逐门计数。最后一列是分步和联合所枚举的单故障数，用于下节的容错检查。[附录 M 电路](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=27)

| 码及逻辑态 | 分步论文 | 分步本次 | 差值 | 联合论文 | 联合本次 | 差值 | 单故障数（分步／联合） |
| --- | --- | --- | --- | --- | --- | --- | ---: |
| Perfect 1 | (14, 2) | (14, 2) | (0, 0) | (12, 2) | (12, 2) | (0, 0) | 240／210 |
| Perfect − | (12, 2) | (12, 2) | (0, 0) | (12, 2) | (12, 2) | (0, 0) | 213／207 |
| Steane 0 | (11, 1) | (11, 1) | (0, 0) | (11, 1) | (11, 1) | (0, 0) | 174／174 |
| Steane + | (11, 1) | (11, 1) | (0, 0) | (11, 1) | (11, 1) | (0, 0) | 183／183 |
| Shor 0 | (6, 0) | (6, 0) | (0, 0) | (6, 0) | (6, 0) | (0, 0) | 99／99（同一电路） |
| Shor + | (11, 1) | (11, 1) | (0, 0) | (11, 1) | (11, 1) | (0, 0) | 171／171 |
| Surface-17 0 | (11, 1) | (11, 1) | (0, 0) | (11, 1) | (11, 1) | (0, 0) | 177／177 |
| Surface-17 + | (11, 1) | (11, 1) | (0, 0) | (11, 1) | (11, 1) | (0, 0) | 186／186 |
| Reed–Muller 0 | (29, 2) | (29, 2) | (0, 0) | (25, 1) | (25, 1) | (0, 0) | 447／387 |
| Reed–Muller + | (31, 1) | (31, 1) | (0, 0) | (31, 1) | (31, 1) | (0, 0) | 486／486 |

联合方法在 Perfect 逻辑 1 上少用 2 个双比特门，两种方法均用 2 个 flag。在 Reed–Muller 逻辑 0 上，联合方法少用 4 个双比特门和 1 个 flag。

表 I 的文献基线列有四项。Goto 的 Steane 0 原表为 (11, 1)，项目此前按 Goto 自己的电路也数得 (11, 1)，差 (0, 0)。此处仅复用可比的门数和辅助位数。其余三项只有论文值，分别是 Perfect − 的 (20, 6)、Reed–Muller 0 的 (25, 1) 和 Reed–Muller + 的 (32, 1)，本轮未独立仿真这些文献电路。表下注明 Surface-17 0 的 (8, 0) 来自无额外辅助比特的 3×3 布局，单列于脚注。[Goto 电路的实际计数](results/lahiri-goto-preparation-20261211/metrics.json) · [原表与脚注](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12)

## 单故障仿真与 Shor 码的两种定义

从表 III 取每种码的生成子，加上带符号的逻辑算符，独立构造完整目标态。对这个目标施加逻辑翻转后，所有码稳定子仍为 +1，目标逻辑算符期望变为 −1，五种码都能检出错误。对附录电路，从全零输入仿真无故障输出，再在每个单比特门后注入三种、双比特门后注入十五种非平凡 Pauli。每例同时用误差传播和电路显式插错计算末态读数，两种计算一致。Shor 0 的两个表格单元共用同一电路，故合计取 19 条不同电路、4,557 个“门位置 × Pauli”故障。[表 III](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=21) · [门序、稳定子及原表转录](references/zen-table1.json)

| 按哪一处原文定义 Shor 态 | 理想态和单故障均通过的表格项 | 末端超出可容忍重量且未报警的故障 |
| --- | ---: | ---: |
| 第 VI.B.1 节及表 III，逻辑 0 取 Z⊗9，逻辑 + 取 X⊗9 | 16/20 | 84，均出在目标态本身已不符的三条 Shor 电路 |
| 第 IV 节的 Shor 例外，逻辑 + 取 Z⊗9，相应的逻辑 0 取 X⊗9 | 20/20 | 0 |

三条 Shor 电路的八个码稳定子都是 +1。附录 M 中标为 Shor 0 的电路给出 ⟨Z⊗9⟩ = 0、⟨X⊗9⟩ = +1。两条标为 Shor + 的电路均给出 ⟨X⊗9⟩ = 0、⟨Z⊗9⟩ = +1。用第 VI.B.1 节的目标计分，三条电路分别出现 42、20、22 个未报警超重故障。这 84 个数反映按那一套书面目标计分的后果。第 IV 节的例外同时解释了三条电路输出，故四个表格项仅在这个约定下通过。[第 IV 节](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=7) · [第 VI.B.1 节](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12)

首轮试算还暴露出两个可独立定位的错误。

- **把非零读数当成报警。** Perfect 1 分步电路中，q5、q6 的无故障 Z 期望分别为 +1、−1，故原始读数固定为 01。五个带符号的目标生成子全部为 +1。按第 II 节，以相对固定读数的翻转报警，35 个超重故障均能检出。把 01 一律拒绝会连理想制备一起舍弃。[第 II 节的 flag 定义](https://doi.org/10.1103/gqpr-dgz7)
- **把完整 Pauli 重量用于全部 CSS 态。** 第 V.A 节对 Z 目标计 X/Y 分量，对 X 目标计 Z/Y 分量，非 CSS 的 Perfect 码计全部分量。例如 Steane 0 分步电路第六个门 CX(0, 6) 后若在 q6 注入 Y，传播到数据端为 Z5 Y6。flag 未翻转，Z 目标只受到 q6 上一个翻转分量。按完整重量该电路有 10 个静默超重例，按论文计分为 0。采用第 IV 节的 Shor 约定，在相同的 4,557 例上，完整重量给出 438 个静默超重例，论文计分给出 0。按论文计分共有 864 个有害故障，全部触发报警；总报警 2,228 次，包含可容忍故障。[第 V.A 节的 CSS 计分说明](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=10) · [作者实现中的 Pauli 重量](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/simulators/pauli_string.py#L257-L288)

## 电路来源、训练范围与复跑

按附录 M 印刷顺序给 19 条电路编号并转录门序，与固定提交下两个候选目录的 Stim 文件逐线比对。联合方法的十项中有六项能匹配；分步方法在验证电路目录的候选中未找到逐线相同的文件。门数相等的文件也可能有不同门序，因此本次统一以附录为仿真输入。[附录转录](references/zen-table1.json) · [作者电路目录](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/circuits)

原文用 PPO 并行训练 10 个智能体，每个使用 16 个环境，默认 100 万步，难例增至 1,000 万或 3,000 万步。原文从一个可用 flag 开始搜索，未收敛时增加 flag，表 I 报告找到的最少双比特门数。上面的二十格从已选定的线路开始，验证了线路资源和单故障性能。下节另从空电路出发，检验 Steane 逻辑零态的联合搜索。[正式版与训练附录](https://doi.org/10.1103/gqpr-dgz7)

在研究项目根目录运行以下命令。使用 rlftqc 的完整检出目录（提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`）和一个新的输出目录。正式运行使用 Stim 1.16.0，第二次从同一输入重新运行，指标文件逐字节相同。[仿真脚本](scripts/zen_table1.py) · [运行环境](results/zen-table1-20261211/run.json) · [完整指标](results/zen-table1-20261211/metrics.json)

```sh
python3 scripts/run_experiment.py qec-zen-table1 \
  --upstream /path/to/rlftqc \
  --output directions/qec/results/zen-table1-replay
```

## 从空电路搜索 Steane 逻辑零态

正式版第 VI.B.1 节表 I 给出的联合 IFT-LSP 结果是 **11 个双比特门、1 个实际使用的报警辅助位**。本次检验同一格。以七个数据位和一个可用辅助位的全零态开始，搜索中不提供附录门序，不以 11 门作为奖励或停止条件。最终策略按作者的规则生成电路后，先独立检验带符号的目标态、辅助位理想读数和所有单门故障，再比较双比特门和实际用到的辅助位能否分别小于或等于论文值。[表 I 与第 VI.B.1 节](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12)

**搜索条件。** 沿用作者的 PPO、Clifford 稳定子环境与 Steane 示例的七个生成子，逻辑算符为 +Z⊗7。八个比特全连接，H、S、CZ、CX 共 100 个动作。态距离使用 Jaccard 距离，三个奖励分量（目标态、故障、辅助位分离）的权重为 7、3、1。CSS 零态按翻转逻辑 Z 读数的误差分量计分。按附录 B 的标准预算训练十个独立智能体，每个智能体 16 个环境、1250 次更新、每个环境每次 50 步，共 100 万步。沿用作者代码的根种子 42，拆成十个随机流。每回合最多 50 个门，三项得分平均超过 0.9999 时提前终止。两层各 128 个 ReLU 单元，所有正交权重的缩放系数 0.01。Adam 学习率从 0.001 退火，熵系数 0.05，每次更新 4 个 epoch、4 个 minibatch。[附录 B](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=19) · [完整 PPO 参数](results/zen-steane-search-20261211/ppo.json)

作者发布类的默认值是 70 万步、最长 30 步和阈值 0.999999，CSS 默认门集也与本节列出的门集有差异。各层初始化在源码中使用不同系数。本次有明确书面设定的参数均取论文值。附录还列出难例可用每智能体 1000 万或 3000 万步、最长 100 步，改用学习率 0.0005、熵系数 0.1。公开材料未给这一格对应的历史配置文件、最终权重或逐种子成功率，故采用标准预算。论文的扩展搜索会在失败时增加可用辅助位，本轮固定一个，以检验原表资源。[训练类与最终选取](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/ft_logical_state_preparation.py) · [发布版 PPO](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/agents.py)

### 同一条已知电路在训练环境中能否得满分

把附录 M 第 6 条电路（3 个 H、11 个 CX）放入与训练分开的环境，观察每一步。用 Stim 从独立定义的目标计算，七个生成子均为 +1，辅助位的 Z 读数固定为 +1。174 个非平凡单门故障中，有 20 个在忽略报警时有害，20 个全部触发报警，静默有害故障为 0。总报警 80 次，其中也包括可纠正的故障。[逐步回放与独立插错](results/zen-steane-search-20261211/reward-replay.json)

| 同一公开电路 | 第 14 门后的故障得分 | 三项均值 | 首次越过 0.9999 |
| --- | ---: | ---: | --- |
| 发布版训练环境 | 0.961905 | 0.987302 | 14 门内未达到 |
| 只修正动作与故障的对应关系 | 1 | 1 | 第 14 门 |
| 再按实际故障数计算分母，正式训练使用 | 1 | 1 | 第 14 门 |

在固定版本中，单比特门的三个故障及十二个空位构造后没有加入查找表。100 个动作只生成了 84 行，按实际动作编号取出的故障集合全部错位。例如 H(0) 得到作用在 0、1 两个位上的 15 种故障。修正前后，附录电路的故障得分首次分歧发生在第 6 门 CX(1,6)，两者分别为 0.955556 和 1。只修正映射就能让这条公开电路入选。[动作表实现](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/envs/ft_logical_state_preparation_env.py#L308-L377)

还可独立检出计分分母的问题。单比特门只有 3 个非平凡故障，发布实现为每个门统一累计 15 个位置，填充的恒等操作稀释了有害故障的比例。修正映射后，依次施加 H(2)、CX(0,1)，实际 18 个故障中有 4 个有害且未报警，按实际数为 14/18 = 0.777778，按填充后的数为 26/30 = 0.866667。正式训练剔除填充项，并在含四种门的六步序列上逐步与作者的显式 Pauli 计算对照。上述结果定位了发布版本对已知解的误判，作者生成原表时的具体版本仍待确认。[六步对照与动作表](results/zen-steane-search-20261211/ppo.json) · [单故障分母实现](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/envs/ft_logical_state_preparation_env.py#L711-L720)

### 训练中找到的电路与最终选取

修正两处计分后，按附录 B 的标准预算从空电路训练，共 1,000 万步。下表每个数对依次为双比特门数和实际使用的报警辅助位数。论文原值取自表 I 的 Steane 逻辑零态行。[原表](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12) · [本次运行汇总](results/zen-steane-search-20261211/run.json)

| 比较对象 | 论文值 | 本次结果 | 本次减论文 |
| --- | --- | --- | --- |
| 联合搜索，按作者最终规则选取 | (11, 1) | 10 个智能体中 0 个选出电路 | 无入选电路，无法计算 |
| 联合搜索，查看训练过程中的候选 | (11, 1)，以原表作资源参照 | 最少 (11, 1)，共 7 条达到该用量 | (0, 0) |
| 附录 M 第 6 条联合搜索电路，固定门序重放 | (11, 1) | (11, 1) | (0, 0) |
| 表 I 引用的 Goto 电路，文献基线 | (11, 1) | (11, 1) | (0, 0) |

作者的代码先筛选末次平均回合长度小于 50 的智能体，再用最终策略在每步选概率最高的门。生成的电路须在第 50 门前结束。仅 6 号通过第一步，末次平均回合长度为 47.875。它从第 16 门到第 50 门连续选择同一个 CX(4,7)，触及上限。其余九个智能体的末次平均长度都是 50。论文未报告这一格的逐智能体成功数，无法比较最终入选率。[作者的选取规则](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/ft_logical_state_preparation.py#L153-L194) · [十个结果与最终门序](results/zen-steane-search-20261211/ppo.json)

正式训练共结束 200,040 个回合，其中 95 个在第 50 门前结束。对有这类回合的三个智能体沿原随机流复跑，补记每一步动作。这 300 万步用于追溯原来的回合，独立训练数仍为十个。95 条门序各不相同，全部满足带符号的目标态、无故障辅助读出和单门故障容错条件。下表只统计提前结束的回合。[3、6 号逐电路结果](results/zen-steane-search-20261211/training-traces-3-6.json) · [9 号逐电路结果](results/zen-steane-search-20261211/training-traces-9.json)

| 智能体编号 | 提前结束且物理检查通过 | 与表 I 资源相同 | 最少双比特门数 | 该用量的报警辅助位数 |
| --- | ---: | ---: | ---: | ---: |
| 3 | 24 | 3 | 11 | 1 |
| 6 | 64 | 4 | 11 | 1 |
| 9 | 7 | 0 | 13 | 1 |
| 其余七个合计 | 0 | 0 | — | — |

将每根导线上的门分别按顺序比较，7 条达标门序仍各不相同，也都与附录 M 第 6 条不同。这里仅区分门序，未判定它们在其他电路等价变换下是否相同。以 3 号的一条电路为例，它有 3 个 H 和 11 个 CX，七个目标生成子的期望值均为 +1，辅助位 Z 读数确定为 +1。枚举 174 个单门故障，忽略报警时有 28 个会留下超重错误，28 个均触发报警。附录电路同样枚举 174 个，有害的 20 个也全部报警。按论文的 CSS 零态判据，两条电路的未报警超重故障数都为 0。[3 号电路文件](results/zen-steane-search-20261211/training-example-agent3.stim) · [两条电路的独立检查](results/zen-steane-search-20261211/run.json) · [附录电路逐项结果](results/zen-steane-search-20261211/reward-replay.json)

本次 CPU 顺序训练十个智能体用时 867.4 秒，编译另计 18.6 秒。论文在一块 NVIDIA Quadro RTX 6000 上报告联合搜索约 150 秒，硬件与并行方式不同。原表该格的实际预算和权重仍未知。按预先约定，技能在这项独立搜索上尚未通过。此前图 13b 的逻辑错误率仿真已通过，整篇维持部分复现。[图 13b 对照](ZEN_DISTANCE5_COMPARISON.md) · [论文的耗时说明](https://doi.org/10.1103/gqpr-dgz7)

### 为什么训练中能找到合格电路，最终却没有入选

训练时按每个门的概率抽样，最后生成时每步取概率最高的门。沿 3 号和 6 号的两个原随机流补记动作概率，两者提前结束的 24 和 64 条门序及出现次数与旧档逐一相同，6 号最终的 50 门也逐门相同。补记使用 2 × 100 万步，新增独立训练 0 次。7 条达到表 I 资源用量的电路，在发现当时各有 **3 至 7 步**选了非首选门。沿同一前缀换成最终权重再计算，7 条电路首次偏离首选门的位置全部与发现时一致。后续训练确实改变了若干门的概率和排名，但这 7 条路径从被发现时起就需要抽样才能走出。[3 号发现时的动作](results/zen-steane-search-20261211/policy/replay-3.json) · [6 号发现时的动作](results/zen-steane-search-20261211/policy/replay-6.json) · [相同前缀的逐门对照](results/zen-steane-search-20261211/policy/comparison.json)

6 号是唯一通过末次回合长度筛选的智能体。它的一条 14 门达标电路与最终策略的前 10 个门完全相同。下表沿这条成功路径比较三个关键门，概率取该门在全部 100 个可选动作中的概率。

| 门序号 | 成功路径使用的门 | 发现时（第 1123 次更新）的概率与名次 | 训练结束时的概率与名次 | 两时刻的首选门 |
| ---: | --- | ---: | ---: | --- |
| 11 | CX(4,7) | 11.59%，第 3 | 17.17%，第 2 | CX(0,7) |
| 12 | CX(1,7) | 7.31%，第 2 | 3.72%，第 5 | CX(5,6) |
| 14 | CX(6,7) | 13.52%，第 2 | 13.39%，第 2 | CX(4,7) |

固定最终权重，只把第 11 门改成成功路径上的 CX(4,7)，其余步继续取首选门，仍走满了 50 门。把第 11、12、14 门都改为表中的动作，其余步仍取首选门，就在第 14 门完成，三项得分全为 1，用量与论文同为 11 个双比特门和 1 个报警辅助位。[固定权重的逐步干预](results/zen-steane-search-20261211/policy/comparison.json)

原规则下，6 号从第 16 门到第 50 门连续选择 CX(4,7)。这 35 次决策中，网络看到的稳定子及符号只有两组，交替出现，CX(4,7) 在两组上的概率分别为 13.60% 和 10.87%，均排第一。网络输入不含步数和已传播的故障记录。虽然观测重复，故障得分仍随门数变化。这段轨迹的三项均分最高为 0.994398，低于提前终止阈值 0.9999。[逐步观测与得分](results/zen-steane-search-20261211/policy/comparison.json) · [作者的网络输入和终止条件](https://github.com/remmyzen/rlftqc/blob/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/rlftqc/envs/ft_logical_state_preparation_env.py#L793-L825)

最后用两个智能体各自的最终权重、相同初态和 50 门上限，将取门方式改为按概率抽样。每个智能体各跑 1,024 个新评估回合，根种子 20261211。每个提前结束的电路都用 Stim 独立检验目标态、理想辅助读出和全部单门故障。3 号在正式运行中未过筛，此处也评估它，以检查另外三条训练候选来自的策略。

| 冻结的最终权重 | 每步取首选门 | 按概率抽样，提前结束且通过容错检查 | 其中与表 I 同为 (11, 1) |
| --- | --- | ---: | ---: |
| 3 号 | 正式未过筛，补做生成走满 50 门 | 11/1,024 | 2/1,024 |
| 6 号 | 正式过筛，生成走满 50 门 | 30/1,024 | 8/1,024 |

由此可以在同一组最终权重上重现差别。部分合格电路仍有机会被抽到，逐步取首选门则进入循环。两组抽样率只描述这两个已有成功轨迹的智能体。正式对照仍取作者规则的 **0/10 入选**，没有可与表 I 相减的最终门数。论文仅报告选出电路的资源，未提供这一格的逐种子结果、最终权重或完整训练配置，因此尚不能解释作者当年的成功概率。[表 I 原值](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=12) · [冻结权重评估及抽样门序](results/zen-steane-search-20261211/policy/comparison.json)

### 复跑独立搜索

在 `research/quantum-paper-lab` 目录运行。先准备作者仓库的完整检出和 Python 环境。已有相同提交及依赖时可直接运行搜索。以下示例使用新的输出目录，包版本取自正式运行记录。

```sh
git clone https://github.com/remmyzen/rlftqc.git /tmp/zen-rlftqc-replay
git -C /tmp/zen-rlftqc-replay checkout 849341f5d7cf9051a721f5beb3bb4a6618e43e2a
uv venv --python 3.11.15 directions/qec/.deps/zen-ppo
python3 -c 'import json; from pathlib import Path; p = Path("directions/qec/results/zen-steane-search-20261211/run.json"); print("\n".join(k + "==" + v for k, v in json.loads(p.read_text())["environment"]["packages"].items()))' > /tmp/zen-ppo-requirements.txt
uv pip install --python directions/qec/.deps/zen-ppo/bin/python -r /tmp/zen-ppo-requirements.txt
```

```sh
checkout=/tmp/zen-rlftqc-replay
output=directions/qec/results/zen-search-replay
python3 scripts/run_experiment.py qec-zen-steane-search \
  --upstream "$checkout" --output "$output" --timeout 3600
directions/qec/.deps/zen-ppo/bin/python directions/qec/scripts/zen_steane_reward_replay.py \
  --upstream "$checkout" --output "$output/reward-replay.json"
directions/qec/.deps/zen-ppo/bin/python directions/qec/scripts/zen_steane_training_traces.py \
  --upstream "$checkout" --run "$output/metrics.json" --agents 3 6 9 \
  --output "$output/training-traces.json"
```

首次正式运行直接调用训练脚本，主指标保存在 `ppo.json`。上面的统一入口将同样的指标写入新目录的 `metrics.json`。最后一条命令按本轮出现提前结束回合的编号追溯门序。[实际命令、依赖与文件指纹](results/zen-steane-search-20261211/run.json) · [训练脚本](scripts/zen_steane_ppo.py) · [轨迹重放脚本](scripts/zen_steane_training_traces.py)

下面的命令使用已归档的最终权重重算逐门和抽样对照。要从原随机流重新补记权重与发现时的动作概率，可先调用同一个脚本的 `recover` 阶段，将 `--output` 指向新目录，再对该目录运行 `evaluate`。[诊断脚本](scripts/zen_steane_policy_diagnosis.py)

```sh
run=directions/qec/results/zen-steane-search-20261211
directions/qec/.deps/zen-ppo/bin/python directions/qec/scripts/zen_steane_policy_diagnosis.py evaluate \
  --upstream "$checkout" --run-dir "$run" --output "$run/policy"
```
