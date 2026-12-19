# Peters 的版本和整篇判断范围

2026-12-19，图 4 五份仿射重训与图 7 独立训练尚在运行。沿用[最早的项目说明](../../CAVITY_COMPARISON.md)、[原训练判据](../peters-sac-20261212/protocol.json)与[整组重训约定](protocol.md)。按[项目指南](../../../../docs/AGENT_GUIDE.md#论文复现进度分类)，整篇以作者修订仓库 ad938ca 的主要仿真为准。

[作者修订说明](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/commit/ad938ca8c7643891f7e21e0e93caba17471b89c9)更正了腔噪声，重算图 3，用控制器比较替换旧图 4，移除了表 I。[同版 README](https://github.com/math2peters/deep_RL_cavity_feedback_cooling/tree/ad938ca8c7643891f7e21e0e93caba17471b89c9#rerun-the-simulation-benchmarks)指定图 3、4 为仿真基准。保留以下要求。

- 图 3a、b 的两种工况扫描均符合作者结果。图 4 要求冻结控制器复算、三种传统控制器从初值开始选择和重测、两种工况三种 SAC 的全预算独立训练全部通过。独立训练按 12 根柱、3 条各 100 个时点的整线及高温 546 μs 的能量排名联合判断。首轮仿射的三个超差点始终列出。本次整组若有一项超差，整篇仍为部分复现。
- [修订图 5](../../CAVITY_COMPARISON.md#peters-calibration)的模型标定曲线需要吻合。图 3c、d 的实测输入重放及温度反演单列。图 4d 来自作者的静态计数估算，保留逐项不符之处。
- 图 7 的蓝线有独立意义。[初版第 11 页](https://arxiv.org/pdf/2606.30765v1#page=11)称其为一条训练样例。初始发布至更正噪声后的三个仓库版本均沿用同一份原始日志。[按旧模型另跑](../peters-online-20261219/protocol.md)，逐点对照并检查正文的 2,250±50 回合。无论是否达标，均单列，不以此改变修订版主要仿真的通过与否。
- 以上结论不外推到初版旧图 4、表 I 或后续全部版本。若另有修订正文明确将旧图列为独立主要仿真，须另按其要求核对。
