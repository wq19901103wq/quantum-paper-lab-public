# Colmenarez 加态逻辑错误率随 p 的相邻斜率

**低噪幂次仅作为本地参照。** 原文明确给出逻辑错误率曲线，但在已查阅的正文、补充材料和前作中未找到低噪斜率 `(d+1)/2` 的明确原句或适用区间。本次按每布局、编码和 d 的相邻索引，在真实物理错误率 p 上算 `Δlog(pL)/Δlog(p)`；两版原图各自与固定双批计数分别计算。

两版各有 2 布局 × 3 种编码 × 5 个固定码距 × 14 个相邻区间，共 420 段。其中 332 段两端均可读且与固定双批计数可配对，原图和仿真在这 332 段都上升。另 88 段缺少可比读数，保留空值。正式版原图的 ME 标记有重复，按布局、方案、码距和索引核实读数完全一致后合并。

## 与原图差异最大的区间

两版的最大斜率差都在旋转 ME、码距 11、索引 5→6，即 p 从 0.00517947 增至 0.00719686。该区间的双批计数分别为 27 和 169，分母各 1000 万。下表差值为本地减原图，最后一列为所有 332 段的平均绝对差。

| 原图 | 两端逻辑错误率（每百万次） | 原图斜率 | 双批斜率 | 差值 | 全部平均绝对差 |
|---|---|---:|---:|---:|---:|
| 预印本图 5 加态 | 1.39998 → 17.60063 | 7.695819 | 5.575638 | −2.120182 | 0.152793 |
| 正式版 S4 | 1.39979 → 17.59616 | 7.695453 | 5.575638 | −2.119815 | 0.152801 |

低计数端 2.7 与原图约 1.4 的差异会经对数放大。该处沿用固定双批，不并入[选择性追样](COLMENAREZ_S4_REPEAT_COMPARISON.md)。原逐点比较仍为 360/362。

## 与本地幂次参照的区别

每个系列从最低的可比相邻段开始报告，不跨缺点。30 个起始段的索引从 0→1 到 8→9 不等。离 (d+1)/2 最远的位置在高噪声区，非旋转 UEA、码距 11、索引 13→14。p 从 0.0719686 增至 0.1，预印本逻辑错误率从 0.44060926 增至 0.49479318，正式版从 0.44068799 增至 0.49488290。原图斜率分别为 0.352591、0.352599，双批为 0.355211。这里已接近饱和，不能用高噪段检验低噪幂次。

[计算条件](results/colmenarez-p-slopes-20261218/protocol.md) · [全部相邻区间](results/colmenarez-p-slopes-20261218/comparison.csv) · [分组指标](results/colmenarez-p-slopes-20261218/metrics.json)

模型、ME/UE/UEA 基线及作者 Zenodo v1 程序检索见[原文复现记录](COLMENAREZ_COMPARISON.md)和[相邻码距交点前作](COLMENAREZ_CROSSINGS_COMPARISON.md)。原文主指标是逻辑错误率；斜率、幂次差为本地诊断。原图是近似读数且原始计数/作图预算未确认；本地固定双批有 152 个点各 1000 万次、210 个点各 200 万次，有限样本与读图误差限制斜率解释。没有斜率允差，不以此改写既有逐点比较结果。

实际输入：`results/colmenarez-plus-20261215/comparison.csv`、`results/colmenarez-mirror-20261215/s4.csv`、`results/colmenarez-exact-20261217/comparison.csv`。JSON 与 LF `comparison.csv` 由脚本写在 `--output` 指定 JSON 的同目录；运行结果归档到 `results/colmenarez-p-slopes-20261218/`。

从 `research/quantum-paper-lab/directions/qec/` 复跑：

```sh
outdir="$(mktemp -d)"
PYTHONDONTWRITEBYTECODE=1 python3 -B scripts/colmenarez_p_slopes.py --output "$outdir/metrics.json"
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -p test_colmenarez_p_slopes.py
```
