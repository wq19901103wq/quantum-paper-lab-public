# Li 等图 5 的 40 个原图标记与两万次模拟

**矩形源、1,024 个目标位点时，图中均值约 34.372 步，正文写 35 步，本地 38.528 步。** 本地比标记中心多 4.156 步，比正文多 3.528 步。图中标准差约 2.987 步，本地为 7.748 步，波动也更大。方形源的差距更明显。两种本地调度都能完成装配，原调度仍未复现。

[Optics Express 33, 50034 (2025)，§3.3](https://doi.org/10.1364/OE.578094) · [正式版第 7 页图 5](https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf#page=7) · [计算约定](results/ppm-markers-20261216/protocol.md)

![每种源的原图均值与本地调度。方形源步数和位移均偏高，矩形源位移更接近原文。误差棒为标准差。](results/ppm-markers-20261216/comparison.png)

## 怎样得到可直接比较的点

沿[原有检索](PPM_COLUMNS_COMPARISON.md)从 DOI 找到机构存档。补查 GitHub README 的 “reduced path-planning” 与 “atomic” 仍未找到作者程序。检查 PDF 时能列出两幅插图的位图，但主曲线保留了矢量路径。用 pdftocairo 提取第 7 页。图注指定方形源为红圆、矩形源为黑方块。图 5b 两个拟合式的颜色和正文列出的归属相反。以下用图例认标记，拟合式按正文归属单列。

用 N=0、1000 和纵轴 0、60 或 600 的主刻度标定。排除图例、插图和原点，以标记外接框中心取值。横坐标与最近的 L² 最多差 0.451 个位点。图中 L 为 10、14、17、20、22、25、27、28、30、32。每条误差棒独立读两端，左图首个黑色标记的误差棒画成两个填充矩形。40 个中心与误差棒中点的纵向差均小于 0.04 PDF 点。保留 0.1 点读图余量。图中数字来自图形，未取得原数组。

[上次预算复算](PPM_BUDGET_COMPARISON.md)的五个规模只有 L=32 与图中标记重合。复用这 2,000 次记录，另外九个规模重新模拟 18,000 次。每种源每个规模 1,000 个独立初态，全部纳入。沿用 50% 独立装载、约 2.5N 个静态位点，方形源边长取 √(N/0.4) 向上取整，矩形源列数取 2.5L 向上取整，目标居中。种子序列为 20261028、源形状编号、L、试次 0 至 999。无训练或择优。

原文用约简匹配与轨迹修正。本次沿用[方形源保序调度](PPM_SQUARE_COMPARISON.md)和[矩形源逐行补足](PPM_RECTANGULAR_COMPARISON.md)，保留碰撞回放。未切换到后续列并行方案。步数为非空搬运批数，位移为各批最远移动距离之和，另存所有原子的路程。后者不能代替原文计分。没有作者逐批轨迹可供核实。

## 原图、仿真和差值

以 N=1,024 为例，差值为本次减原图。位移以格为单位。全尺寸绝对差为十个均值之差取绝对值再平均。

| 方案和指标 | 原图均值 ± 标准差 | 本次均值 ± 标准差 | 均值差 | 全尺寸平均绝对差 |
|---|---:|---:|---:|---:|
| 方形步数 | 63.977 ± 0.198 | 132.283 ± 0.676 | +68.306 | 48.224 |
| 矩形步数 | 34.372 ± 2.987 | 38.528 ± 7.748 | +4.156 | 4.607 |
| 方形位移 | 527.743 ± 24.858 | 1694.851 ± 61.193 | +1167.108 | 626.351 |
| 矩形位移 | 558.633 ± 25.672 | 528.534 ± 29.787 | −30.099 | 17.477 |

按三倍合并标准误加读图余量逐项比较，40 项中仅矩形源 N=196 的位移相容，原图约 111.302 格，本地 111.005 格，差 −0.297 格。这是辅助诊断，未经多重检验校正。图上的误差棒是标准差，不能直接当作均值的容差。原图两种源在 N=900 的平均步数之比为 1.844，本地约 3.344。先查方形源的调度与计分比增加初态数量更有用。

[图上坐标](results/ppm-markers-20261216/reference.csv) · [新增试次](results/ppm-markers-20261216/new.jsonl.gz) · [旧记录](results/ppm-budget-20261215/counts.jsonl.gz) · [全部差值](results/ppm-markers-20261216/comparison.csv) · [指标](results/ppm-markers-20261216/metrics.json) · [运行记录](results/ppm-markers-20261216/run.json)

## 复跑

在 rearrangement 目录用 Python 3.11 标准库重算已归档数据并运行测试。绘图另需 Matplotlib 3.11.2。

```sh
python3.11 -B scripts/ppm_markers.py --output replay/ppm-markers/metrics.json
python3.11 -B -m unittest discover -s tests -p test_ppm_markers.py
python3.11 -B scripts/plot_ppm_markers.py replay/ppm-markers
```

从正式 PDF 复取标记用 Poppler 26.06.0。重新生成九个新增规模用 NumPy 1.26.4，输出路径须为空。压缩包按解压后内容比较。

```sh
mkdir -p replay/ppm-markers
cd replay/ppm-markers
curl -fsSL https://laserspec.sxu.edu.cn/docs/2025-11/62a7770cc09f411e885f7f02d7d3b3d2.pdf -o ppm.pdf
pdftocairo -svg -f 7 -l 7 ppm.pdf ppm.svg
python3.11 -B ../../scripts/read_ppm_markers.py ppm.svg --output reference.csv
cmp reference.csv ../../results/ppm-markers-20261216/reference.csv
python3.11 -B ../../scripts/sample_ppm_markers.py --workers 4 --output new.jsonl.gz
gzip -dc new.jsonl.gz > fresh.jsonl
gzip -dc ../../results/ppm-markers-20261216/new.jsonl.gz | cmp fresh.jsonl -
```

[取数程序](scripts/read_ppm_markers.py) · [生成试次](scripts/sample_ppm_markers.py) · [重算程序](scripts/ppm_markers.py) · [绘图](scripts/plot_ppm_markers.py) · [测试](tests/test_ppm_markers.py)
