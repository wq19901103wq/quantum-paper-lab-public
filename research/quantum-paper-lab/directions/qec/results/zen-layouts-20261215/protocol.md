# 图 10 七比特 Steane 逻辑零态布局复核约定

日期：2026-12-15。任务：从作者固定提交取全部 20 份 `integrated-ft-logical-state-preparation` 的 7-1-3 候选（5 个 2d-grid 布局 + 5 个 IBM Guadalupe 目录），逐份用 Steane 生成子、Z 轴、CSS 计分核算理想态与单故障，统计（双比特门数、实际活跃 flag 数），按布局分组对照正式版图 10a/10b 的资源原值（容差 0），并复核物理编号与 3×3 相邻边。

## 来源与输入

- 论文：Zen 等，*PRX* 15, 041012 (2025)，[正式版](https://doi.org/10.1103/gqpr-dgz7)，[图 10（第 15 页）](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=15)、附录 P。
- 作者工程：[remmyzen/rlftqc](https://github.com/remmyzen/rlftqc/tree/849341f5d7cf9051a721f5beb3bb4a6618e43e2a)，提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`，MIT。读取 `circuits/integrated-ft-logical-state-preparation/2d-grid/7-1-3/{15-16,2-3,2-9,8-14,9-14}/`（8 份 stim + 5 份位置表）与 `ibm/7-1-3-guadalupe/{1..5}/`（12 份 stim + 5 份位置表）。
- 输入清单：`references/zen-layouts.json`（20 份 stim 文本、路径、Git blob、MIT）。判分目标：`references/zen-table1.json` 的 `code_generators["Steane"]`（6 个生成子，字长 7）。
## 判定及读图修订

初次读数为 a 组 (11,1)、(12,1)、(13,1)、(14,1)、(14,2)，b 组 (22,2)、(27,2)、(28,3)。首次尝试以目录和门数组合对应原图，有两行不能同时满足颜色位置。放大期刊图 10a 并逐线核对附录 P 第 32 页，第四行是中左蓝、中右灰，第五行是右下蓝、上中灰。两行的原值都应为 (14,1)。改用附录原门序另算，保留所有旧候选。门数和辅助位数量的容差仍为零。

以实际位置表映射所有双比特门，两端必须相邻。按物理布局先分组，再取最小双比特门数。目录 2 和 5 属于同一 IBM 布局。原图之外的布局单列，不能调换以匹配门数。

按六个稳定子及逻辑 Z 的期望均为 +1、使用的辅助位有确定的 Z 读数检验理想电路。对每个门后的非平凡 Pauli 故障按作者 CSS 规则检验未报警且有害的故障数为零。无重新训练、随机采样或额外基线。输出 metrics.json 和 comparison.csv。
