# 图 1 原始曲线的码长可辨性协议

## 来源、模型与规则

- 来源页与图表：Smith 与 Smolin，arXiv:quant-ph/0604107v2，第 3 页 Fig. 1 及相邻正文（https://arxiv.org/pdf/quant-ph/0604107v2#page=3）。图注给出 hashing rate、`max over m≤33`、阈值约 0.295，并称最优 m 随总错误率增加；正文与图注比值方向冲突，故按既有记录同时保留正文 `qx/qz=9` 与图注字面 `qz/qx=9`。
- 模型：独立 X/Z 翻转率 `qx,qz`，物理 Pauli 概率 `px=qx(1-qz)`、`py=qx*qz`、`pz=qz(1-qx)`，总错误率 `p=qx+qz-qx*qz`。Z 重复码纠正 X，保留全部 X 综合征，逻辑 Z 为物理 Z 奇偶。
- 指标与基线：每物理位相干信息 `[1-H(Xlogical|all X syndromes)-H(Zlogical)]/m`，绘图曲线截在零；原文 hashing 基线为 `1-H2(qx)-H2(qz)`。本任务仅分析 best 曲线，不更改模型、阈值或作者选择规则。
- 结果选择：作者曲线是每个 p 对 `m=1..33` 的速率取最大值。本任务另外问：各真实有值图点在读图容差内分别兼容哪些单一码长，以及覆盖全部有效图点所需的最少不同码长数。后者是对读数集合的集合覆盖诊断，不解释为作者优化准则。
- 预算：每个方向、每个原始顶点，使用 `scripts/smith_rates.py` 同一坐标拟合和速率函数计算 m=1..33，共 766×33 个单长度候选；只纳入 reference.csv 中真实有值的 best 曲线顶点。无训练、抽样或外部数据。
- 容差与轴：沿 `SMITH_RATES` 的横轴七刻度拟合、纵轴端点标定及原图半线宽 3 个 EPS 坐标单位；纵轴半容差为 `3*0.1/(3315-307)` rate。正文方向和图注方向分别计算；图注方向无兼容长度的点单独报告。
- 最小集合：允许长度集若均为连续整数区间，使用右端点贪心求精确最小覆盖数，并以互不相交区间下界核对；否则实现有限集合精确覆盖搜索并保留覆盖见证。测试核验见证确实覆盖全部可解释点，并检查下界/最优数。

## 资料检索与复用

先读项目 `AGENTS.md`、研究 `docs/AGENT_GUIDE.md`，从 `catalog/knowledge.json` 的稳定 ID `smith-rates-comparison`、`smith-transitions-comparison`、`smith-lengths-comparison` 进入前作和原论文条目。离线检查可复用项目与作者程序记录：既有协议记载本地未确认作者专用代码；复用 `scripts/smith_rates.py` 的概率映射、曲线公式、读图标定与参考坐标，不把图 2 的退极化模型当作图 1 实现。

## 复跑

在 `research/quantum-paper-lab/directions/qec/` 下运行：

```sh
outdir="$(mktemp -d)"
python3 -B scripts/smith_plot_lengths.py --output "$outdir/metrics.json"
python3 -B -m unittest discover -s tests -p test_smith_plot_lengths.py
```

脚本将 `comparison.csv`（LF 行尾）写在 metrics.json 旁边。计算只依赖 Python 3 标准库；上述命令将结果写到临时目录。
