# Zen 图 9b 与图 21 的拟合系数能否同时成立

## 结论

图 9b 与图 21 共用网格 flag 的拟合系数，另一条基线不同。图 21a、b 九比特图例为 all/grid 接受率指数系数 3.42/8.22、错误率系数 3.97/2.98；图 9b 则为 Surface-17 flag 与稳定子测量基线，错误率拟合系数分别为 2.98、15.1。下面仅作条件性检验：在既有图 9b 的 73 类精确曲线对中，是否存在曲线或共同拟合权重能同时落入图 9b 两个印刷数的舍入区间。

**没有。** 73 类中 flag 严格小噪声 (p^2) 系数范围为 2.488889–2.844444；稳定子测量基线系数范围为 12.586667–13.724444（基线曲线也随候选恢复表变化）。相对图 9b 印刷拟合系数，flag 全部低于 2.98（最大差 −0.135556），基线全部低于 15.1（最小差 −2.513333）。两项均不在以末位舍入给出的区间 [2.975,2.985]、[15.05,15.15] 内。严格系数是精确条件错误率级数的渐近项，不是有限区间拟合参数。

| 指标 | 论文图 9b | 本次 73 类结果 | 本次减论文 / 判定 |
|---|---:|---:|---:|
| flag 严格 (p^2) 系数 | 2.98 | 2.488889–2.844444 | −0.491111 至 −0.135556；0/73 类进舍入区间 |
| 稳定子测量严格 (p^2) 系数 | 15.1 | 12.586667–13.724444 | −2.513333 至 −1.375556；0/73 类进舍入区间 |
| 稳定子/flag 严格系数比 | 15.1/2.98 = 5.067114 | 4.55–5.333333 | 比值范围跨过图例比值，但不能令两个分子分别吻合 |

每类电路各取 20 个噪声率，在每一点组成数对 (Q_flag/p², Q_msmt/p²)，两条曲线用同一组非负归一权重。每类 20 个数对的凸包给出该类全部可能的加权结果。73 个凸包均与两个印数的舍入矩形分离。即使放宽到合并所有 1,460 个数对，稳定子测量一轴最高只有 13.664583，距下界 15.05 尚差 1.385417。

初稿先在每类内做等权平均，再跨类取凸包。那只能测试等权结果。已按每类保留全部噪声点后重算。等权的两轴范围分别为 2.682114–2.993300 和 10.323561–11.193223，只作参照。这个结论只针对给定格点和归一的非负权重，不包含其他拟合函数。

[图 21 九比特原对照](ZEN_SURFACE_LAYOUTS_COMPARISON.md)中，21a 为接受率，21b 为条件错误率。网格 flag 在 21b 和 9b 均标为 2.98，作图门序仍不能唯一确定。21b 的全连接基线取自附录 M，9b 另一条曲线则是稳定子测量。两者不能互换，也不能根据本次结果断定作者作图有误。

## 与此前有限电路结果的边界

此前 [ZEN_FITS_COMPARISON.md](ZEN_FITS_COMPARISON.md) 对 8 条已选电路在 20 点拟合，并扫描预先固定的 171 个连续区间；此前 [ZEN_DISTINGUISH_COMPARISON.md](ZEN_DISTINGUISH_COMPARISON.md) 问的是有限轨迹预算能否区分 15 条有限候选曲线。两者均不穷尽任意拟合权重。本次将既有 384 个合格的门序/恢复表组合折叠成 73 类精确曲线对，额外计算严格低噪声系数和 20 点共同权重的可行域；没有扩大原印刷电路判据，也没有把合格替代曲线当作作者实际线路。

原图直接判据保持原样：印刷 flag 线路在图 9b 20 点中 13 点通过，稳定子基线 20 点通过；低噪声倍率为 4.302300，仍低于既定下限 4.5。整篇论文其余主要未完项目包括：表 I 的强化学习搜索与结果选取尚未按原条件复现（Steane 目标最终策略选中 0/10）；图 9b 的作者逐项恢复表和剩余 7 个偏差点原因未知；图 21 的作者实际作图线路、原始计数、恢复表及拟合区间/权重未公开；图 13a 的 25 比特双比特门数正文/附录相差 1。已达标的图 6、13b 等范围仍保留，不能由本次系数判断覆盖替代。

## 方法、来源与局限

沿用 [ZEN_CURVE_CLASSES_COMPARISON.md](ZEN_CURVE_CLASSES_COMPARISON.md) 与 [ZEN_JOINT_RECOVERY_COMPARISON.md](ZEN_JOINT_RECOVERY_COMPARISON.md) 的整数故障路径、式 (1) 门后均匀非恒等 Pauli 模型、理想末测、flag 全零接受规则、全收稳定子基线及固定恢复表。图 9b 印刷门序仍单独作为原文主对照；73 类是此前筛选所得的替代候选曲线族。本次没有新训练、抽样或选择电路。

原文拟合值取正式版 [图 9b，第 14 页](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=14) 及 [图 21，第 31 页](https://journals.aps.org/prx/pdf/10.1103/gqpr-dgz7#page=31)；版本、图像与作者源文件检索记录沿用 [ZEN_SURFACE17_COMPARISON.md](ZEN_SURFACE17_COMPARISON.md)、[ZEN_FITS_COMPARISON.md](ZEN_FITS_COMPARISON.md) 和 [ZEN_SURFACE_LAYOUTS_COMPARISON.md](ZEN_SURFACE_LAYOUTS_COMPARISON.md)。知识索引稳定 ID 为 `arxiv:2402.17761`、`zen-surface17-comparison`、`zen-surface-layouts-comparison`、`zen-curve-classes-comparison`。此前作者仓库检索固定在 `remmyzen/rlftqc` 提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a`，未找到图 9 逐项解码表；本次离线复用既有检索，没有重新取得原文或作者代码。

严格级数按精确整数故障路径展开得到，只有此项称为渐近系数。20 点凸包是指定 20 个 p 上、原尺度 q=Cp² 拟合的可行性判定，不代表论文采用了这些权重，也不证明区间外所有拟合规则都不可能。缺少作者作图原始计数、实际恢复规则和拟合区间，仍无法还原作者图例拟合过程。

## 复跑

在本目录运行：

```sh
python3 -B scripts/zen_coefficients.py --output results/zen-coefficients-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_coefficients.py
```

脚本实际读入：`results/zen-curve-classes-20261218/metrics.json`、`results/zen-joint-recovery-20261218/metrics.json`、`references/zen-fig9.json`、`references/zen-table1.json`、`references/zen-fig21-surface.json`。结果为 [metrics.json](results/zen-coefficients-20261218/metrics.json) 与 [comparison.csv](results/zen-coefficients-20261218/comparison.csv)。标准库测试 3 项通过，CSV 使用 LF。首次测试遇到脚本导入路径遗漏，已按同目录既有测试增加 `scripts/` 到导入路径并重跑通过。经验：比较图例拟合前先确认线路和基线身份；严格低噪声项与有限区间拟合必须分列；跨曲线共同拟合要用一个权重向量检验二维凸包，不可逐曲线挑权重。
