# Birnbaum 补图 1 双峰共用失谐坐标标定协议

## 目标和预先固定的判据

目标是解释黑色 zz 透射曲线两侧峰区既有 72 个原图顶点。纵轴固定为透射率 T；每点仍用原图半线宽 `4.17899/(2×5302.13)=0.0003940859616795514` 判定。给归档的左右峰稳态折线，仅在其数据支撑范围内作分段线性插值。对每个图上 `(x,T)`，完整保留满足 `|T_curve(x′)-T|≤半线宽` 的全部连续 x′ 区间，包括多支区间。

依次检查共同坐标 `x′=a x+b` 的 `a>0` 可行性、仅偏移 `a=1` 和仅尺度 `b=0`。多支区间作为并集约束处理，不按误差或峰形挑支；报告可行见证，或给出足以排除的点子集。不得卷积、逐点调参、外推、修改纵轴或改变允差。全图原条件计数 317/344（T）和 386/386（log10 g²）只作独立基准，不能由峰区诊断替代。

## 原文模型、基线、预算与结果选择

来源为 Birnbaum et al., *Nature* 436, 87–90 (2005), DOI [10.1038/nature03804](https://doi.org/10.1038/nature03804)，补充材料 PDF 第 2 页图 1（[Caltech 归档](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=2)）。沿用 `BIRNBAUM_ZZ_COMPARISON.md`、`BIRNBAUM_GRID_COMPARISON.md` 和知识索引 `birnbaum-grid-comparison`、`birnbaum-normal-comparison` 的资料。模型为 Cs F=4→F′=5 全磁子能级、双简并偏振腔模、自发辐射和腔衰减，z 偏振驱动，(g₀,κ,γ)/2π=(50,1,1) MHz，空腔共振光子数 0.05。主指标为图中 T 与 log10 g²(0)；原图黑色虚线为基线，泊松 g²=1 是物理参照。无训练预算；稳态截断 4，沿用截断 3/4 收敛记录。结果按既有 72 个峰区 T 顶点全量计算，不择优。原图纵容差及峰区定义沿用既有记录，不因结果调整。

作者作图代码检索沿用此前记录：未找到。此项只复用归档稳态折线和原图顶点，不重跑物理求解器；与原作者实际横坐标生成方式的对应仍未知。

## 分析和复跑

分析遍历每段线性稳态段，求与 `[T−tol,T+tol]` 相交的全部 x 区间并合并相接区间；在共同仿射变换下检查各顶点对应区间分支。额外报告固定 `a=1`、固定 `b=0` 情形。边界值按闭区间处理，数值仅留浮点运算误差。CSV 按点列出全部区间及分支，不隐藏不确定性。该诊断是坐标标定解释，不提升原条件达标数，也不宣称整篇复现。

在 `research/quantum-paper-lab/directions/control/` 运行：

```sh
python3 -B scripts/birnbaum_calibration.py --output results/birnbaum-calibration-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_birnbaum_calibration.py
```
