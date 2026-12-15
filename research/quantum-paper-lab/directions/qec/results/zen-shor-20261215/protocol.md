# 表 I 的 Shor 码归档电路两轴复核约定

日期：2026-12-15。任务：从作者公开仓库固定提交取全部 18 份 Shor 归档电路，逐份在两条逻辑轴下重算理想态、报警与静默超重故障，并与表 I 的资源对照，确认作者文件名支持哪种逻辑轴，复核正文与表 III 对 Shor 逻辑轴的冲突。

## 来源与输入

- 论文：Zen 等，*PRX* 15, 041012 (2025)，[正式版](https://doi.org/10.1103/gqpr-dgz7)，表 I（第 12 页）、第 IV 节（第 7 页）、第 V.A 节（第 10 页）、表 III（第 21 页）、附录 M（第 27 页起）。
- 作者工程：[remmyzen/rlftqc](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a)，提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`，MIT。只读取 `circuits/integrated-ft-logical-state-preparation/fully-connected/9-1-3-shor/`（8 份，目录名为 `plus-logical`/`zero-logical`）与 `circuits/verification-circuit-synthesis/9-1-3-shor/`（10 份 `9_0_*_combined.stim`，无状态标签）。
- 输入清单：`references/zen-shor.json`（18 份的 stim 文本、路径、blob）。判分目标与资源：`references/zen-table1.json`（表 III Shor 生成子、表 I Shor 0/Shor + 行）。
- 检索记录：`catalog/projects.json` 的 `zen-rlftqc` 项目（MIT）与知识库 `arxiv:2402.17761`（`10.1103/gqpr-dgz7`）；本轮沿用既有对照 `ZEN_TABLE1_COMPARISON.md` 对正文两处不一致的定位，不再联机。

## 方法

隔离环境无 Stim，用纯 Python 3.11 标准库实现 Clifford Pauli：

- Pauli 串为 `i^ph·X^x·Z^z`（位掩码），支持乘、对易、按 H/S/CX/CZ 共轭。
- 稳定子态由「+1 生成子表」表示，从 |0…0> 逐门演化，用 GF(2) 消元求任意可观测量的期望（对易则 ±1，反对易或不在生成子组内则 0）。
- 目标态（复用的判分）：8 个表 III 生成子 + 带符号逻辑算符，两两对易、独立；对偶逻辑算符翻转后应只改变末位期望。CSS 计分只选纯轴生成子（第 V.A 节），flag 沿第 II 节以相对固定读数的翻转计。
- 每个门后注入全部非平凡 Pauli（单比特 3、双比特 15），沿后缀共轭得末态；同时用前缀状态显式插错复核期望与读数，任一例不一致即报错退出。
- 报警：flag 位末态含 X/Y；静默超重：按论文 CSS 分量超出距离 3 的可容忍集且未报警（同时保留完整 Pauli 重量口径）。
- 两条轴：表 III/第 VI.B.1 节通用轴（逻辑 0=+Z⊗9、逻辑 +=+X⊗9）与第 IV 节 Shor 例外轴（逻辑 +=+Z⊗9、逻辑 0=+X⊗9）。同一电路只在一条轴下目标全部 +1 且静默超重为 0。
- 无标签 combined 文件**不**按结果强加状态标签，只报道观测到的逻辑期望、资源与两行差值。

## 验收口径与输出

- 资源：双比特门数与 flag 辅助位数。全连接 `zero-logical` 对照表 I Shor 0（6,0），`plus-logical` 对照 Shor +（11,1）；combined 不选行，只列资源本身。
- `--output DIR/metrics.json`，同目录产 `comparison.csv`（LF）。脚本不依赖临时目录，引用文件按脚本相对路径 `qec/references/zen-shor.json`、`qec/references/zen-table1.json` 解析。
- 结论分三种：文件命名支持第 IV 节轴 / 支持通用轴 / 混合或不可判定；并在文档中复核论文表 I 与原冲突、给出来源链接与复算命令。
