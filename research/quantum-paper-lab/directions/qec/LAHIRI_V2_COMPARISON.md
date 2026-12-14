# Lahiri 与 Marquardt 第二版的逻辑 H 和制备电路

## 运行前约定（2026-12-13）

按 [v2 表 II](https://arxiv.org/pdf/2611.18504v2#page=8) 和[表 I](https://arxiv.org/pdf/2611.18504v2#page=6) 分别核对一条作者电路和两条 Zen 基线。三条均为全连接。下表为运行前固定的目标，辅助比特为可用数 / 实用数。整数要求完全相同，代价按原表四舍五入至两位小数后相同，所有理想分支必须通过带符号的目标稳定子检查。差值按本次减论文计算。

| 原文电路 | 辅助比特 | 检测器 | 静默单 / 双故障 | 深度 | 双比特门 | 不可解码代价 | herald / waste |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 表 II，15 比特 Reed–Muller 逻辑 H，ours | 2 / 2 | 3 | 0 / — | 37 | 46 | 0.00 | — |
| 表 I，5 比特完美码逻辑一态，Zen | 2 / 2 | 2 | 0 / — | 12 | 12 | — | 2.47 / 14.67 |
| 表 I，19 比特色码逻辑零态，Zen | 5 / 5 | 5 | 0 / 0 | 16 | 52 | — | 14.67 / 7.13 |

- 逻辑 H 固定用[第 20 页图 6 和同页程序](https://arxiv.org/pdf/2611.18504v2#page=20)。借助一个无噪声参考比特检验 14 个码稳定子和两项逻辑关联。按附录 B 对 X、Z 分量各允许一个等价残差。另用同一批故障计算联合重量判据作对照。
- 两条基线用 [Zen 等正式版](https://doi.org/10.1103/gqpr-dgz7)附录 M 第二条和附录 S 的 19 比特门序。五比特另列[作者仓库](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a/circuits)中同任务、同双比特门数的线路，保留两组结果。五比特码检验完整 Pauli，19 比特 CSS 零态只计 X 分量。保留[第一版四条零态基线](LAHIRI_STATE_PREPARATION_COMPARISON.md)的独立比较。
- 逐项枚举物理输入和 H 门后的 X、Y、Z（各 1/3），CX、CZ 门后非恒等 Pauli（各 1/15）和读出翻转（1）。辅助测量不重置，条件 Pauli 不另外注错。距离 5 再枚举不同位置的全部双故障。
- 原论文用无种子的多岛 FunSearch 按分数元组的字典序择优。本文复算已发表的固定门序，无训练、抽样或择优。未取得原搜索器、验证器和该行的完整搜索记录，不据此判断搜索成功率或成本。

## 三条电路的结果

| 指标（按上表顺序，末尾只列适用的代价） | 论文值与出处 | 本次 | 差值 | 结论 |
| --- | --- | --- | --- | --- |
| Reed–Muller 逻辑 H | v2 表 II，2/2，3，0，37，46，0.00 | 2/2，3，0，37，46，0.00 | 各项 0 | [两辅助比特行一致](results/lahiri-rm-hadamard-20261213/metrics.json) |
| 五比特逻辑一态 | v2 表 I，2/2，2，0，12，12，2.47/14.67 | 2/2，2，0，12，12，2.47/14.67 | 各项 0 | [附录 M 第二条一致](results/lahiri-zen-v2-20261213-r2/metrics.json) |
| 19 比特逻辑零态 | v2 表 I，5/5，5，0/0，16，52，14.67/7.13 | 5/5，5，0/0，16，52，14.67/7.13 | 各项 0 | [附录 S 一致](results/lahiri-zen-v2-20261213-r2/metrics.json) |

[逻辑 H 程序](scripts/lahiri_rm_hadamard.py)的 64 种理想分支都满足 16 项要求。819 种单故障各走 64 种分支，共 52,416 条，667 种单故障触发检测，无不可解码或放弃的事件。用 X、Z 联合重量作对照，静默单故障仍为 0。

[五比特与 19 比特程序](scripts/lahiri_zen_v2.py)分别检查 233 和 884 种单故障。去掉报警后，分别有 33 和 172 种残差超重。19 比特码另查了 384,727 对不同位置的故障。v1 的 19 比特基线使用 4 个辅助比特，深度 18，双比特门 49，herald / waste 为 12.53 / 8.87。v2 换成 5 辅助比特行，两版分别对照。

**为什么同样的 12 个双比特门会给出不同的 waste？** 五比特码的七个仓库文件中只有 `5_3_5.stim` 也是 12 门，去掉空线后首个 CX 为 4→0，附录为 0→2。两条线路的带符号目标（含 −ZZZZZ）、辅助读数 00 和除 waste 外的表列指标都相同。仓库版 waste 为 16.80，比论文多 2.13。具体到有报警但残差仍轻的单故障，输入从 8 增至 10，H 从 14 增至 16，CX 从 52 增至 64，CZ 和读出仍为 28 和 2。权重增量是 2/3 + 2/3 + 12/15 = 32/15。按报警掩码 1、2、3 分组，权重分子从 90、101、29 变成 84、119、49，分母均为 15。这解释了数值差异，不能由此推断作者实际读取了哪个文件。

## 复跑和版本

在研究目录使用 Stim 1.16.0，第二条命令的仓库指向上文固定提交的干净副本。每次使用新输出目录。[逻辑 H 运行记录](results/lahiri-rm-hadamard-20261213/run.json) · [Zen 基线运行记录](results/lahiri-zen-v2-20261213-r2/run.json)

```sh
python3 scripts/run_experiment.py qec-lahiri-rm-hadamard --output /tmp/lahiri-rm-h-replay
python3 scripts/run_experiment.py qec-lahiri-zen-v2 --upstream /path/to/rlftqc --output /tmp/lahiri-zen-v2-replay
```

[第二版源包](https://arxiv.org/src/2611.18504v2)给出了上述逻辑 H、[原生表面码制备](LAHIRI_SURFACE_COMPARISON.md)和 [144 比特 gross 码制备](LAHIRI_GROSS_COMPARISON.md)的程序。第二版图 6 对应逻辑 H。[第一版图 6a 的失败门序](LAHIRI_CODE_SWITCH_COMPARISON.md)属于码转换任务。另见[表 II 立方码三条基线](LAHIRI_CUBE_HADAMARD_COMPARISON.md)。
