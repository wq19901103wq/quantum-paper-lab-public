# Birnbaum 补图 1 双峰共用失谐坐标标定

## 结果

针对 Nature 436 (2005) 补充材料第 2 页图 1 黑色 zz 透射曲线，固定原图 T 纵轴和半线宽 `0.0003940859616795514`，将两侧峰区归档稳态分别作为折线，只在 `[-1.03,-0.97]`、`[0.97,1.03]` 的数据支撑内线性插值。原图 72 个顶点的允许横坐标共有 137 个连续区间，其中 65 点有多支区间、没有无解顶点；完整区间逐点见 [comparison.csv](results/birnbaum-calibration-20261218/comparison.csv)。

在所有 72 个点的区间并集约束下，分析没有找到满足 `x′=a x+b, a>0` 的共同变换；仅偏移（a=1）和仅尺度（b=0）也均无解。左峰 35 点和右峰 37 点分别单独分析时，三种形式同样无解。只用左峰的第 49、52、55 号顶点，或右峰的第 257、261、271 号顶点，就能分别排除正比例加平移。编号沿用原图抽取表的 index。每个点的所有分支都在 CSV 中。求解枚举所有 b 区间端点随 a 的交叉位置及相邻开区间，并在有界 a 范围的边界和各单元内检查。现有数据不支持给出可行见证；结论是对这组已归档折线与固定纵容差的连续线性插值诊断，不代表原作者的标定过程。

## 原条件与补充诊断

| 项目 | 论文/原图基线 | 本次实算 | 差值或解释 |
|---|---:|---:|---|
| 全图 T 逐顶点旧纵容差通过数 | 原图曲线比较 | 317/344 | 沿用 `birnbaum-zz-20261215/metrics.json`，不是本次标定后计数 |
| 全图 log10 g²(0) 逐顶点旧纵容差通过数 | 原图曲线比较 | 386/386 | 沿用同一归档；差值不适用于横坐标诊断 |
| 峰区 T 顶点 | 72 | 72 | 0 |
| 峰区可接受连续横坐标区间 | 不适用 | 137 个区间；65 点多支 | 全部分支保存在 CSV |
| 双峰共同仿射坐标 | 未报告 | 无可行参数 | 不改原图纵轴和纵容差 |
| 仅偏移 / 仅尺度 | 未报告 | 均无可行参数 | 每峰单独也均无解 |

论文原图没有给出可直接对齐的连续仿射标定参数；“论文值—本次值—差值”因此只对原图顶点计数列出，不虚构论文的 a、b 数值。原模型、基线和主指标沿用既有记录：Cs F=4→F′=5 全磁子能级，双简并偏振腔、自发辐射及腔衰减，z 偏振驱动，(g₀,κ,γ)/2π=(50,1,1) MHz，空腔共振光子数 0.05；主指标 T、log10 g²(0)，基线是补图 1 黑色虚线。无训练；截断 4 稳态，沿用截断 3/4 的收敛记录。本次没有重跑主稳态，也没有更改原条件下的判定。

## 方法、已纠正问题与限制

有效做法是逐折线段反解固定纵向容差带，合并相邻区间并保留彼此分离的分支，然后对所有点同时约束同一组 a、b。适用于已有稀疏稳态节点、且只允许在节点间线性插值的横坐标校准诊断。CSV 保存每个顶点的全部允许区间；指标 JSON 分开列双峰、单峰和两种受限变换。

实现初稿曾把各顶点自己的允许区间错误当作公共支撑范围，导致有见证的合成单元测试失败；修正为从 b 区间端点的两两交叉划分 a 轴，并用正比例的有限上界覆盖支撑内所有映射值。合成测试另发现区间边界有效，故按闭区间处理。最终诊断和测试通过。缩小冲突点集时发现，两个相同横坐标的点仍可有重叠区间。已改为直接求共同偏移区间，新增相容和不相容两种测试。

这不是对原作者作图采样方式的鉴定：此前作者作图代码检索没有找到可复用代码。结论限于归档折线和固定纵容差；不作卷积，不外推，不允许逐点横移，也不由局部解释推导整篇复现。全图 317/344 与 386/386 仍是原条件结果。

## 来源与复跑

原文：Birnbaum et al., *Nature* 436, 87–90 (2005), DOI [10.1038/nature03804](https://doi.org/10.1038/nature03804)；[补充材料 PDF 第 2 页图 1](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=2)。原文版本、作者代码检索和求解复用范围沿用 [BIRNBAUM_GRID_COMPARISON.md](BIRNBAUM_GRID_COMPARISON.md)、[BIRNBAUM_NORMAL_COMPARISON.md](BIRNBAUM_NORMAL_COMPARISON.md)、`results/birnbaum-grid-20261217/protocol.md`，知识索引稳定 ID 为 `birnbaum-grid-comparison` 和 `birnbaum-normal-comparison`。稳态来源为 `results/birnbaum-grid-20261217/peaks.csv`，图上顶点来源为 `results/birnbaum-zz-20261215/reference.csv`。

在 `research/quantum-paper-lab/directions/control/` 使用 Python 3 标准库复跑：

```sh
python3 -B scripts/birnbaum_calibration.py --output results/birnbaum-calibration-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_birnbaum_calibration.py
```

结果文件：[metrics.json](results/birnbaum-calibration-20261218/metrics.json)、[comparison.csv](results/birnbaum-calibration-20261218/comparison.csv)。
