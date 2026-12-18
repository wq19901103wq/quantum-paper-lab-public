# Colmenarez 加态三编码共同最优选择（事前协议）

## 目标、原文与来源

论文为 Colmenarez、Zen、Olle、Marquardt 与 Müller，*Unitary fault-tolerant encoding of Pauli states in surface codes*，npj Quantum Information 12, 159 (2026)，DOI [10.1038/s41534-026-01362-4](https://doi.org/10.1038/s41534-026-01362-4)。比较逻辑加态的预印本图 5 与正式版补充材料 S4（正式补充 PDF 第 4 页），分别对 ME、UE、UEA 三种编码选逻辑错误率最低者。预印本图及作者代码检索、读取范围和复用实现见 [COLMENAREZ_COMPARISON.md](../../COLMENAREZ_COMPARISON.md)、[COLMENAREZ_PLUS_COMPARISON.md](../../COLMENAREZ_PLUS_COMPARISON.md)、[COLMENAREZ_MIRROR_COMPARISON.md](../../COLMENAREZ_MIRROR_COMPARISON.md) 与 [THIRD_PARTY.md](../../THIRD_PARTY.md#表面码编码电路)。作者电路来自 Zenodo 记录 [10.5281/zenodo.18014961](https://doi.org/10.5281/zenodo.18014961) v1；项目此前已按论文题名、数据声明和代码仓检索，代码身份、采用范围及未取得的后续版本记录在上述材料中。本次离线分析只重用已有归档，不下载或改动作者实现。

## 模型、基线和固定预算

物理模型沿作者表面码编码电路：CX 后双比特退极化、Pauli 态制备翻转、理想末端读出，按论文定义统计逻辑错误率。ME 是测量编码基线；UE 和 UEA 是两种幺正编码。原文主指标是逻辑错误概率。原图曲线是原文比较值，本地固定参照是 `COLMENAREZ_LAYOUT` 与 `COLMENAREZ_EXACT` 固定双批的合并错误数/分母。每条件沿用两批合计 10,000,000 次（高 p 条件 2,000,000 次）；不追加样本、不混合不同版本或选择性追样。论文未公布逐点原始计数、可确认的作图预算及机器可读最优选择表，故不把本地预算说成原文预算。

## 输入与逐点容差

使用以下归档输入：

- `results/colmenarez-layout-20261218/comparison.csv`：优先使用固定双批和两版本逐点并列的布局对照行；只覆盖两种布局都有值的条件。
- `results/colmenarez-plus-20261215/comparison.csv`：预印本图 5 的读数 `figure`、半误差棒 `half_bar`、原逐点容差 `limit`，并为布局对照未覆盖的单侧值补全网格。

- `results/colmenarez-mirror-20261215/s4.csv`：正式版 S4 的逐标记中心 `journal`；同一基线的重复标记须完全一致。按各版中心与原图半误差棒重新计算该版本的容差。
- `results/colmenarez-exact-20261217/comparison.csv`：固定双批本地 `local_grid_errors/local_grid_shots`，不取其选择性追样字段；用于补齐布局对照未覆盖的单侧值。

所有输入按布局、编码、码距和物理错误率连接；加态表建立索引至 p 的对应，布局表也有 p 时核对数值。S4 与双批表没有独立 p 列，按布局、方案、码距和原始横轴序号匹配，同时核对与布局表重叠的读数和计数。预印本图 5 和正式版 S4 各自独立计算，不能当成两份本地样本。原值和差值均按每个编码逐点保留，不以方案排序代替数值比较。

对每个编码，原文和本地最优分别取其三种逻辑错误率的最小值，精确相等时保留并列。原文最优与本地最优的差为“本地最优率减原文最优率”；并记录原文/本地各自最优方案之间的本地次优差（次优率减最优率），以及最优方案是否改变。所有三编码都有原图和固定双批值的组才进行选择；缺任一编码的组逐项列出，不插值、不删除。

稳健选择只评估已有原容差所允许的逐项变化。每种方案的本地率以该版本对应原图率 q 及固定分母 N 计算容差 `T = 3*sqrt(h*h + q*(1-q)/N) + 0.002*q`，h 为原图半误差棒。取三方案最低本地率的上界 `local_rate + T`；只有它严格小于另两方案各自下界 `local_rate - T`，才计为稳健选择。允许范围相交或并列均不算稳健。此规则是容差区间的确定性逐点比较，不是抽样显著性检验。

## 输出与复跑

脚本输出每个完整组三方案的逐点表、单侧不全组清单、两个原文版本分别汇总的三方案选中次数、原文与本地最优逆转数、稳健选择数、最大最优差与最坏条件。完整网格由含空读数行的 450 条输入构造，保留三方案都缺失的组。

从 `research/quantum-paper-lab/directions/qec/` 离线运行，仅需 Python 3 标准库：

```sh
python3 -B scripts/colmenarez_best.py --output "$TMPDIR/colmenarez-best/metrics.json"
python3 -B -m unittest discover -s tests -p test_colmenarez_best.py
```

脚本同步写 JSON 同目录的 `comparison.csv`，UTF-8、LF 行尾。测试使用内存构造数据检查三方缺项、并列、逆转、容差稳健规则及 CSV 输出格式，不重跑仿真。

## 范围限制

原图数值为数字化读图值，原文未公开逐点真实错误数和采样预算；图示容差不是原作者给出的编码选择标准。本分析回答的是按图中各自逻辑错误率的逐点最低方案及其在已有读图/采样容差下是否分离，不证明统一优越性、统计显著性或整篇复现完成。缺少任一编码的点无法判定共同最优，保持单列。
