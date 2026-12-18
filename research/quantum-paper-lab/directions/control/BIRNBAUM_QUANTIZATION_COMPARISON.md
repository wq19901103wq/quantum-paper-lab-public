# Birnbaum 补图 1 峰区坐标量化条件

[原文 DOI 10.1038/nature03804](https://doi.org/10.1038/nature03804) · [Caltech 正式补充材料第 2 页图 1](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=2) · [固定协议](results/birnbaum-quantization-20261218/protocol.md) · [逐点区间与最小横移](results/birnbaum-quantization-20261218/comparison.csv) · [汇总](results/birnbaum-quantization-20261218/metrics.json)

## 本次对照

固定条件沿用 Nature 正式版及补充图 1 黑色 zz 曲线：铯 F=4→F′=5 全磁子能级、双简并偏振腔、自发辐射与腔衰减，z 偏振入射/出射，`(g₀,κ,γ)/2π=(50,1,1) MHz`，空腔共振光子数 0.05。主指标是透射 `T` 和 `log₁₀g²(0)`，基线为原图黑虚线；泊松 `g²=1` 仅作物理参照。无训练或参数搜索，沿用截断 4 稳态及截断 3/4 收敛记录。每个点仍按原图半线宽作同横坐标纵差比较；横移诊断不改写原通过数。

| 项目 | 原图/原判据 | 本次条件比较 | 差值或结论 |
|---|---:|---:|---|
| 峰区透射顶点 | 72 | 27 个原坐标超差 | 原判据下仍是 27 个；每点所需横移及所有可行区间见 CSV |
| 峰区逐点允许横坐标 | 未报告 | 72/72 有区间 | 仅在归档截断 4 峰曲线分段线性插值、纵差半线宽不变的条件下可行 |
| 峰区最小横移 | 未报告 | 超差点逐点求解 | 27 点所需横移绝对值范围 `0.000008602` 至 `0.000483483`，中位数 `0.000141996`；逐点值不以残差拟合网格 |
| 峰区坐标顺序 | 未报告 | 严格递增指派存在 | 72 个峰点能共同按序满足原纵容差 |
| 关联 `log₁₀g²(0)` | 386/386 原条件通过 | 386 个约束均保留 | 严格递增的共同横坐标指派也存在；原判据计数仍 386/386 |
| 峰与关联共用坐标 | 未报告 | 最大横移限制在 0.000483483 时已有严格递增解 | 仅证明该插值条件下存在，不证明作者实际使用此量化 |

全图既有主结果保持：黑色 zz 透射 317/344，关联 386/386。论文没有给这 72 点的实测量化步长或逐点精确值，故表中没有虚构“论文横移”或差值。27 点原坐标超差仍未按原判据达标；只有在逐点允许区间内重新解释失谐后，模型纵差才可满足。

## 原始坐标能说明什么

使用正式补充 PDF 的黑色矢量路径和图轴刻度（`x` 轴零点路径坐标 668.631562，每失谐单位 262.2256），以及既有同偏振模型和结果。知识索引稳定 ID 包括 `birnbaum-zz-comparison`、`birnbaum-grid-comparison`、`birnbaum-normal-comparison`、`birnbaum-calibration-comparison`。此前按论文题名检索到两个独立双模/单模课程实现，但未找到作者绘图代码；既有比较已记录该检索范围。本次沿用 `scripts/birnbaum_blockade.py` 的物理模型、`scripts/read_birnbaum_figures.py` 的原图刻度、`results/birnbaum-zz-20261215/reference.csv` 的原图顶点及 `results/birnbaum-grid-20261217/peaks.csv` 的峰区精细稳态；未另建物理求解器。

矢量图把黑色数据保留为五条路径，点数分别为 165、166、177、209、13；接缝保留，图线读取时不跨接缝补点，横移诊断另对稳态曲线插值。这是图形路径分段与绘图稀疏化的线索，但不能确认作者在原始采样中怎样抽点。路径导出的 560 个失谐间距为 0.000943 至 0.047840，明显非均匀；这些状态就是按已发表图顶点运行的本地全扫描，不能当成作者隐藏的采集网格。峰区 `0.001` 均匀节点来自本地诊断网格，同样不能反推作者步长。原 PDF 顶点和轴刻度只确立发表图上的坐标，不确立作者绘图前的舍入区间或原始采样步长。因此当前结论是“所需逐点横移区间与可确认的图坐标信息相容”，实际量化精度未知，不能说已确认量化解释了超差。

## 整篇范围、经验与复跑

目前可判定的是补图 1 零时延黑色 zz 的透射与关联顶点：关联满足原半线宽；透射峰区 27/72 超差，外翼结果见 [同偏振报告](BIRNBAUM_ZZ_COMPARISON.md)，红色 yz 曲线见[交叉偏振报告](BIRNBAUM_IDEAL_COMPARISON.md)。正文表 I 能谱及固定关联点的既有对照见[图 2/表 I 报告](BIRNBAUM_BLOCKADE_COMPARISON.md)，其中加入双折射和光阱后的关联点有 1/4 超差；补图 2 四条曲线及有限时延也未全部吻合（见 [FORT](BIRNBAUM_FORT_COMPARISON.md)、[SIGNS](BIRNBAUM_SIGNS_COMPARISON.md)、[DELAY](BIRNBAUM_DELAY_COMPARISON.md)、[TIMING](BIRNBAUM_TIMING_COMPARISON.md)）。故整篇仍属部分复现，不能由本项坐标诊断升为完整复现。

可复用经验：先由固定纵容差反求全部横坐标区间，保留多支解，再按原横坐标顺序联合约束；将所需误差与来源实际给出的坐标精度分开。原图只有矢量顶点时，不能把顶点非均匀性直接当作实验采样网格。已知的旧错误是曾把图上纵轴零点误读为横轴单位，现按刻度分别使用 262.2256/失谐单位和 5302.13/T 单位；本次直接沿用已更正标定，不另作校正。初稿在多个允许区间中按横坐标取最小值，可能跳到峰的另一侧。改为按与原坐标的绝对距离取最小值，补测右侧区间和原点已在区间内的情况。将各点最小距离中的最大值用作下界，又在该距离内构造出满足两条曲线的严格递增指派，故在此插值模型下下界可达。

在 `research/quantum-paper-lab/directions/control/` 使用 Python 3 标准库复跑；全部直接输入路径列于[协议](results/birnbaum-quantization-20261218/protocol.md)。

```sh
python3 -B scripts/birnbaum_quantization.py --output results/birnbaum-quantization-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_birnbaum_quantization.py
```

四项测试通过。脚本生成小型 LF `comparison.csv` 与 `metrics.json`；不重算稳态、不联网。本次没有提交 Git，按本任务要求仅保留本地文件。
