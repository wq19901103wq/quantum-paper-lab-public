# Birnbaum 等补充图 2 的同偏振光谱

**零延迟关联有 30/121 点达标，透射有 3/166 点达标。两条曲线的最高采样点均在原图峰位的另一侧。**

[计算约定](results/birnbaum-fort-20261215/protocol.md) · [逐项对照](results/birnbaum-fort-20261215/comparison.csv) · [完整指标](results/birnbaum-fort-20261215/metrics.json) · [运行记录](results/birnbaum-fort-20261215/run.json) · [程序](scripts/birnbaum_fort.py) · [测试](tests/test_birnbaum_fort.py)

## 对照条件

[Birnbaum 等补充材料第 3 页图 2、式 (3)](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=3)。沿用[作者代码检索和红线对照](BIRNBAUM_BLOCKADE_COMPARISON.md)及[同偏振求解](BIRNBAUM_ZZ_COMPARISON.md)。铯 F=4 与 F′=5 的全部磁子能级，双偏振腔，z 入射、z 输出，含双折射和各磁子能级的光阱位移。(g₀,κ,γ,ΔωC₁,U₀)/2π=(33.9,4.1,2.6,4.4,−43) MHz，空腔共振光子数 0.05。泊松参考 g²=1。无训练、扫描拟合或择优。

[提取程序](scripts/read_birnbaum_fort.py)用原图黑色虚线的所有顶点，保留接缝，不在断开处插值。按同图红线的半线宽比较 log₁₀ g²(0) 与透射 T=⟨n_z⟩/0.05，容差分别为 0.0355 和 0.00164。差值为仿真减原图。总激发上限 4 为主结果，与上限 3 比较光子数、二阶阶乘矩及关联，要求相对变化不超过 1%。

固定另算总激发上限 4 且 z≤2、y≤1 的敏感性。这个附加条件取自[同组另一项研究](https://arxiv.org/abs/quant-ph/0507065v1)，原图作者未明确采用。保留两个偏振方向，不交换上限，也不依据结果替换主模型。

![Birnbaum 等补充图 2 的同偏振光谱，蓝色为论文，橙色为本次仿真](results/birnbaum-fort-20261215/comparison.png)

[原图读数](results/birnbaum-fort-20261215/reference.csv) · [读图脚本](scripts/read_birnbaum_fort.py) · [绘图程序](scripts/plot_chain_fort.py)

## 峰值与偏差

以下位置只在原图折点上比较，不估计连续极值。横坐标为 (ωₚ−ω₀)/g₀。每个位置均用相同失谐比较两列。

| 读数 | 横坐标 | 论文 | 仿真 | 差值 |
|---|---:|---:|---:|---:|
| log₁₀ g²，原图最大处 | -0.235737 | 3.587545 | 1.398232 | -2.189313 |
| log₁₀ g²，仿真最大处 | 0.147856 | 1.476730 | 3.291759 | 1.815028 |
| 透射，原图最大处 | 0.531399 | 0.266517 | 0.010073 | -0.256444 |
| 透射，仿真最大处 | -0.646370 | 0.017359 | 0.363808 | 0.346448 |

按式 (3) 取 ωCz−ωCy 为正，位移为 U₀β，保留 U₀ 的负号。239 个不同失谐各解三次，共 717 次。标准模型 287 个顶点的物理性与总激发上限 3→4 的收敛均通过。总上限为 2 时，另在 x=−0.64637、0、0.53140 附近将对称性分块与全空间对照，透射和 g² 的差小于 10⁻¹²。这只检查了分块实现，不能由此推断作者采用的参数。

标准模型的关联和透射最大绝对差分别为 2.65733 和 0.34645。限制单模光子数后各自仍只通过 30 和 3 个点，该附加截断未作独立收敛比较。

## 复算

从本方向目录运行，输出到新目录。使用 Python 3.11.15 和 numpy 1.26.4、scipy 1.12.0、qutip 5.3.1。复算直接使用归档坐标。重新提取需要 Poppler，将 PDF 环境变量指向上文的原文文件。绘图使用 Matplotlib 3.7.2。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/birnbaum_fort.py --reference results/birnbaum-fort-20261215/reference.csv --workers 4 --output results/birnbaum-fort-replay/metrics.json
python3 -B scripts/plot_chain_fort.py results/birnbaum-fort-replay/comparison.csv results/birnbaum-fort-replay/comparison.png
# 可选，使用原 PDF 独立读取坐标
python3 -B scripts/read_birnbaum_fort.py "$PDF" results/birnbaum-fort-replay/reference.csv
cmp results/birnbaum-fort-replay/reference.csv results/birnbaum-fort-20261215/reference.csv
python3 -B -m unittest discover -s tests -p test_birnbaum_fort.py
```
