# Birnbaum 等补充图 1 的同偏振光子阻塞谱

**黑色虚线的零延迟关联曲线 386/386 个顶点达标。透射曲线通过 317/344，27 个超差点集中在两个共振峰附近。** 两条曲线使用同一组物理参数和求解结果。未对峰位做横向对齐，也没有平移或缩放纵轴。

[论文](https://doi.org/10.1038/nature03804) · [补充材料第 2 页图 1](https://authors.library.caltech.edu/api/records/ev7p1-k4c06/files/nature03804-s1.pdf/content#page=2) · [比较条件](results/birnbaum-zz-20261215/protocol.md) · [原图顶点](results/birnbaum-zz-20261215/reference.csv) · [逐点差值](results/birnbaum-zz-20261215/comparison.csv) · [汇总](results/birnbaum-zz-20261215/metrics.json)

![补充图 1 黑色虚线的原图顶点、仿真与残差](results/birnbaum-zz-20261215/comparison.png)

左栏蓝色空心圆为原图顶点，橙点为相同失谐的仿真。右栏用原图半线宽表示偏差，超过绿色带即超差。原图的虚线空隙不作插值。

## 原图与仿真

沿用[交叉偏振报告中的代码检索和模型](BIRNBAUM_IDEAL_COMPARISON.md)，未找到作者作图代码。用 [Poppler 读图程序](scripts/birnbaum_zz.py)从原 PDF 第二页的 SVG 选取黑色、线宽 4.17899 的折线，排除图例。五条路径分别有 165、166、177、209、13 个顶点。对每个顶点按原坐标 y>3001 与否分配到关联和透射两幅图。用[原图轴刻度](scripts/read_birnbaum_figures.py)换算物理量。主表保留接缝，同时报告去重值。

[双偏振腔求解器](scripts/birnbaum_blockade.py)包含铯原子 F=4 和 F′=5 的全部磁子能级、两个简并腔模、自发辐射与腔衰减。入射和出射都取 z 模，(g₀,κ,γ)/2π=(50,1,1) MHz，空腔共振光子数 0.05。计算 T=⟨n_z⟩/0.05 及 g⁽²⁾(0)=⟨n_z(n_z−1)⟩/⟨n_z⟩²。泊松参照为 1。无训练、参数搜索或择优。

驱动改为 z 后，用磁量子数 m 与 y 模光子数之和的奇偶性划分密度矩阵。对总激发数上限 2 的小系统，分别用两种驱动与全空间解比较。正式仿真对 560 个不同失谐各求两次稳态，上限从 3 提至 4，统一采用 4 的结果。光子数、二阶阶乘矩和关联的最大相对变化为 0.01471%，小于 1% 上限。最大残差 6.44×10⁻¹⁵，无点需要重新求解。

| 黑虚线指标 | 通过顶点 | 去重后通过 | 绝对差中位数 | 半线宽 |
| --- | ---: | ---: | ---: | ---: |
| log₁₀ g⁽²⁾(0) | 386/386 | 382/382 | 0.00401442 | 0.05969815 |
| 透射 T | 317/344 | 314/341 | 0.00002098 | 0.00039409 |

每条曲线偏差最大的点如下。差值取仿真减原值。

| 指标 | 横坐标 | 原图 | 仿真 | 差值 |
| --- | ---: | ---: | ---: | ---: |
| log₁₀ g⁽²⁾(0) | 0.706228 | 1.26131802 | 1.28255114 | +0.02123312 |
| 透射 T | 1.006995 | 0.05438431 | 0.05546405 | +0.00107974 |

透射超差点的横坐标绝对值约为 0.9711 至 1.0270。最大偏差处从截断 3 到 4 的相对变化仅 8.36×10⁻⁹，未显示出同量级的截断影响。偏差成因仍未确定。[红色交叉偏振关联](BIRNBAUM_WINGS_COMPARISON.md)仍有 8 点超差，非零时延尚未覆盖。整篇保留部分复现。

## 复跑

在本方向目录使用 Python 3.11.15、NumPy 1.26.4、SciPy 1.12.0、QuTiP 5.3.1 和 Matplotlib 3.7.2。第一组从[归档稳态量](results/birnbaum-zz-20261215/states.csv)重算并作图，第二组重新求解。按[运行记录](results/birnbaum-zz-20261215/run.json)给第二组加 `--pdf` 和补充 PDF 路径可用 pdftocairo 重新提取顶点，默认用归档坐标。历史红线的原始代码可在[上个公开版本](https://github.com/wq19901103wq/quantum-paper-lab-public/tree/2cce113b4ad211d40f91307927518a8c6cbb8808/research/quantum-paper-lab/directions/control)查阅。当前程序仍默认使用 y 驱动，旧红线数据重绘结果与原图文件相同。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -m unittest discover -s tests -p 'test_birnbaum_zz.py'
python3 scripts/birnbaum_zz.py --states results/birnbaum-zz-20261215/states.csv --output replay/zz/metrics.json
python3 scripts/plot_birnbaum_ideal.py replay/zz/comparison.csv replay/zz/comparison.png --zz

python3 scripts/birnbaum_zz.py --workers 4 --output replay/zz-solve/metrics.json
```

[测试](tests/test_birnbaum_zz.py)同时检查路径筛选、接缝计数、宇称和小截断的全空间结果。
