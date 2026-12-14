# Birnbaum 等的光子阻塞，强耦合下的交叉偏振频谱

**补充图 1 的红色透射曲线全部达标。** 零延迟关联曲线在两侧外翼各有 4 个顶点超差。按[事先约定](results/birnbaum-ideal-20261215/protocol.md)，这条关联曲线仍是部分复现。

![原图顶点、稳态仿真和按半线宽标度的残差](results/birnbaum-ideal-20261215/comparison.png)

左栏蓝色是原文折线，橙色虚线是同一横坐标的仿真。右栏绿色带表示允许偏差，红点表示超差。右下图中间的空白来自原图在该区间没有额外的透射折点。

## 原文与计算

K. M. Birnbaum 等，[Nature 436, 87–90 (2005)](https://doi.org/10.1038/nature03804)，[补充材料第 2 页图 1](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=2)。本次核对了补充图及图注。此前[表 I、四个固定点和补充图 2](BIRNBAUM_BLOCKADE_COMPARISON.md)的结果另列。按完整题名搜索 GitHub README，找到 [Gasparotto 的课程项目](https://github.com/GiacomoGasparotto/Cavity-Blockade)和 [Sivakumar 的双能级模型](https://github.com/sahasra-sivakumar/Cavity-Blockade-A-way-to-make-photons-interact)，未确认作者作图代码。采用已有的[双偏振求解器](scripts/birnbaum_blockade.py)和[曲线读取程序](scripts/read_birnbaum_figures.py)。

用 y 偏振相干驱动，读取 z 模，包含铯原子 F=4 和 F′=5 的全部磁子能级、两个简并腔模、自发辐射与腔衰减。按图注取 (g₀,κ,γ)/2π=(50,1,1) MHz，空腔共振光子数为 0.05。由驱动耗散稳态求 T=⟨n_z⟩/0.05 和 g⁽²⁾(0)=⟨n_z(n_z−1)⟩/⟨n_z⟩²。泊松参照为 1。无训练或选优，未做横向对齐。对两个通道的 557 个不同失谐分别取总激发数上限 3、4，主结果均取 4。

| 红线指标 | 原图顶点通过 | 去掉重复接缝后 | 绝对差中位数 | 允许绝对差 |
|---|---:|---:|---:|---:|
| 透射 T | 291/291 | 286/286 | 0.00001869 | 0.00039409 |
| log₁₀ g⁽²⁾(0) | 496/504 | 491/499 | 0.005218 | 0.059698 |

以下各取绝对差最大的点。差值为本次减原图，x=(ωₚ−ω₀)/g₀。

| 指标 | x | 原图 | 本次 | 差值 |
|---|---:|---:|---:|---:|
| 透射 T | 0.975137 | 0.02586274 | 0.02602374 | +0.00016100 |
| log₁₀ g⁽²⁾(0) | −1.435249 | −0.776105 | −0.881825 | −0.105720 |

8 个超差点的 |x| 均大于 1.43。对弱透射的频谱外翼，二阶阶乘矩除以很小的平均光子数平方，透射吻合本身不能保证归一化关联吻合。本次未确定外翼差异的来源。黑色同偏振曲线、其它时延和实验点击记录均不在这次比较中。

## 数值稳定性

初次四阶求解中，三处密度矩阵的厄米性误差超过 10⁻⁹，最大为 1.71×10⁻⁹。保留初始解的统计量，对这三处以带迹约束的原方程残差再解一次线性方程。修正后这三处误差均低于 6×10⁻¹²，关联值的相对变化均小于 6×10⁻⁹。全部失谐的最大主方程残差为 9.47×10⁻¹⁵，最后两档截断在光子数、阶乘矩和关联上的最大相对变化为 0.01996%，低于 1%。未改变判据。

[输入顶点](results/birnbaum-ideal-20261215/reference.csv) · [初次稳态统计](results/birnbaum-ideal-20261215/states.csv) · [修正记录与指标](results/birnbaum-ideal-20261215/metrics.json) · [逐点比较](results/birnbaum-ideal-20261215/comparison.csv) · [运行版本](results/birnbaum-ideal-20261215/run.json)

## 复跑

在 control 目录使用 Python 3.11、QuTiP 5.3.1、NumPy 1.26.4、SciPy 1.12.0、Matplotlib 3.7.2。默认从归档顶点重新求解。指定 `--pdf` 并安装 Poppler 的 pdftocairo 可从原 PDF 开始，原文件摘要见指标。求解时只使用横坐标和物理参数。

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 -B scripts/birnbaum_ideal.py --workers 4 --output replay/metrics.json
python3 -B scripts/plot_birnbaum_ideal.py replay/comparison.csv replay/comparison.png
python3 -B -m unittest discover -s tests -p 'test_birnbaum*.py'
```

快速复核可在第一条 Python 命令加 `--states results/birnbaum-ideal-20261215/states.csv`，读取初次求解的统计量并重新计算未通过数值检查的三处频率。
