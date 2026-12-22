# 编译与调度：第三方来源与许可

优先直接调用固定版库或作者 checkout；不复制上游实现到本仓库。环境锁文件固定传递依赖，以下列出主要算法来源。

- [pytket](https://github.com/CQCL/tket)：Apache-2.0；版本 `见 requirements.lock 与 run.json`。3 种优化 pass × 8 电路通过等价性检查。
- [RLIonS](https://github.com/m-schier/rlions)：AGPL-3.0-or-later；数据 CC-BY-4.0；版本 `0ff54cb1252b3fda1a7024ac42c8ca355c486d01`。作者 14 项环境、动作、编码器与门深度测试通过。

RLIonS 的 AGPL-3.0-or-later 代码与 CC-BY-4.0 数据分别适用其许可；本仓库通过外部 checkout 调用，未复制或重新授权作者代码。

![两套编译工具各自解决什么问题？ 电路优化 pass，复用作者封装的 pytket 操作 → 改写门序列，对等价电路比较双比特门数。另一路从离子搬运环境，固定 RLIonS 版本和作者测试 → 检查搬运与归档，环境测试和作者已有结果分别记录。](figures/third-party.svg)

[图 4 的 50 比特基线动作](references/rlions-qv50-heuristic.json.gz)来自 [Schier 等 v1.0](https://github.com/m-schier/rlions/tree/61cc190395ff237ec31de9d72a8d596ee711270a/Data/qv/heuristic)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。只保留 100 题的原始动作编号，每步压为一个十六进制字符，包内保留完整署名。电路和初态见[原归档](references/rlions-qv.jsonl.gz)。

[表 II 的 6 比特搜索记录和两组基线](references/rlions-qv6-batches.npz)来自 [Schier 等的 Data/qv6_long](https://github.com/m-schier/rlions/tree/61cc190395ff237ec31de9d72a8d596ee711270a/Data/qv6_long)。按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。按题保留原顺序的批次秒数和步数，合并同题的电路、初态、启发式及 SAT 动作与用时。包内 metadata 保存署名和来源。[重建方法](RLIONS_DEADLINE_COMPARISON.md#复跑)

## 自适应编译参考实现

- [作者 pass、奖励与搜索](https://github.com/Quantinuum/rl-for-adaptive-circuit-optimisation/tree/6d6ad91fda4a95eebeae0b2ce748747042cdfcbc)：固定提交 `6d6ad91fda4a95eebeae0b2ce748747042cdfcbc`（2026-10-20）。README 关联论文；仓库无 LICENSE/COPYING，项目元数据也未声明许可。通过忽略的外部 checkout 调用，不复制作者源码。公开内容没有 PPO/GNN、数据生成器或权重。
- [Stable-Baselines3](https://github.com/DLR-RM/stable-baselines3)：MIT，2.7.1；复用 PPO 更新、actor/critic、策略推断与模型存取。
- [PyTorch Geometric](https://github.com/pyg-team/pytorch_geometric)：MIT，2.6.1；复用 GINEConv、图批次与均值池化。
- [PyTorch](https://github.com/pytorch/pytorch)：BSD-3-Clause，2.5.1；自动微分与神经网络模块。
- [pytket-quantinuum](https://github.com/Quantinuum/pytket-quantinuum)：Apache-2.0，0.58.0；作者包装调用其离线默认编译流程。本地选择离线设备名 `H2-1`，并跳过仅用于 QASM 的 `FlattenRelabelRegistersPass`，以保留原输入量子位布局；门优化步骤不变。

自适应编译环境的 pytket 为 2.18.5，与论文 2.9.3 不同；全部传递依赖见 `requirements-rl.lock`。本地新增图表示、任务环境、四族小电路生成器与对照入口，其选择和论文差异见 [ADAPTIVE_COMPILATION_COMPARISON.md](ADAPTIVE_COMPILATION_COMPARISON.md)。
