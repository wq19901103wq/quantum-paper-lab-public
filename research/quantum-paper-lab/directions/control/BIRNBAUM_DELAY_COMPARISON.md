# 双偏振腔探测到第一个光子后，多久恢复到泊松值？

按 [Birnbaum 等理论稿第 8 页图 6](https://arxiv.org/pdf/quant-ph/0507065v1#page=8)，相关函数从下方第一次穿过 1 的时刻约为 80 ns。仿真得到 **79.993 ns**，比正文少 0.007 ns，符合预先约定的 ±5 ns。整条曲线仍有 51 个点超差。[Nature 论文](https://doi.org/10.1038/nature03804)中的约 45 ns 是运动原子的实验读数，单列，不用来判定固定原子仿真。理论稿给出的是同组对这项工作的展开说明，不另计论文篇数。

![原图与仿真在前 180 ns 和整个 1 μs 内的曲线及差值](results/birnbaum-delay-20261216/comparison.png)

上图蓝色为原图，橙色虚线为仿真。下图绿带为原图纵向半线宽，红点表示还超出了原图在该时刻实际覆盖的范围。后一个读法只解释陡坡对横向取整的敏感性。

| 量 | 原文或源图 | 本次 | 差值 |
|---|---:|---:|---:|
| 第一次上穿 1，正文（ns） | 约 80 | 79.99336 | −0.00664 |
| 第一次上穿 1，图 6 线性插值（ns） | 79.97915 | 79.99336 | +0.01420 |
| g²(0) | 0.028887 | 0.028587 | −0.000300 |
| g²(26 ns)，最大绝对差 | 0.334604 | 0.363008 | +0.028404 |
| g²(80 ns) | 1.000201 | 1.000096 | −0.000105 |
| g²(1 μs) | 1.195186 | 1.192361 | −0.002824 |

## 从静态补充材料找到动态参数

[Caltech 记录](https://authors.library.caltech.edu/records/ev7p1-k4c06)同时列出 Nature 补充材料和 0507065.pdf。前者图 2 只有零时延。后者的[源包](https://arxiv.org/src/quant-ph/0507065v1)中，沿 ph_blk_10.tex 的图 6 标签到 g2_of_tau.eps，发现图 6 图注沿用图 5 的频率，但单独指定驱动和截断。按题名检索到的[课程实现](https://github.com/GiacomoGasparotto/Cavity-Blockade)和[另一双能级实现](https://github.com/sahasra-sivakumar/Cavity-Blockade-A-way-to-make-photons-interact)不包含完整的双偏振铯原子模型。复用[原双模算符](scripts/birnbaum_blockade.py)与 [QuTiP 5.3.1 的三算符关联](https://github.com/qutip/qutip/blob/v5.3.1/qutip/solver/correlation.py)，未找到作者数值求解程序。

源图里 125 个倾斜段是填充六边形，375 个水平段是单独描边。只提取描边会漏掉上升段。扣除两端各 0.5 pt 的笔画延伸后，500 段的端点连续，横向与 2 ns 网格相差不超过 0.2 pt。以纵轴 0 和 1.2 刻度中心定标，半线宽为 0.00300903。**450/501 点通过**。如果改看固定横坐标下整支笔画覆盖的纵向范围，有 490 点落在其中，仍有 11 点超出。没有用后一个数字替换原判据。

## 条件演化

按式 (8) 和图 5，(g₀, κ, γ, Δω, U₀)/2π = (33.9, 4.1, 2.6, 4.4, −43) MHz，探针取第 V 节讨论的红侧失谐 −g₀，图 6 没有重述这个值。固定原子处于最大耦合位置，用 y 模驱动，z 模探测。图 6 指定空腔共振光子数 0.21，保留 z 的 0 至 2 光子和 y 的 0 至 1 光子。不能把这里的截断当作[静态图](BIRNBAUM_BLOCKADE_COMPARISON.md)的作者设置。

先解 120 维空间的稳态 ρ，再把 aρa†/⟨n_z⟩ 作为一次 z 探测后的状态。保持驱动和耗散不变，按相同的主方程传播，读出条件平均光子数并除以稳态均值 0.01117408。泊松参照为 1。稳态残差 1.02×10⁻¹⁵，零时延与二阶阶乘矩相差 3.47×10⁻¹⁸。八个固定时刻另用 QuTiP 全空间积分，和分块指数传播最大差 2.12×10⁻⁹。两者共享物理模型。初版测试假定奇偶两块各 60 态，枚举后发现是 62 和 58 态，现已改为核对 7,208 个矩阵元及与其余元素间的零耦合。

[预定条件](results/birnbaum-delay-20261216/protocol.md) · [原图端点](results/birnbaum-delay-20261216/reference.csv) · [逐点差值](results/birnbaum-delay-20261216/comparison.csv) · [指标](results/birnbaum-delay-20261216/metrics.json) · [运行环境](results/birnbaum-delay-20261216/run.json) · [取点](scripts/read_birnbaum_delay.py) · [演化](scripts/birnbaum_delay.py) · [绘图](scripts/plot_birnbaum_delay.py) · [测试](tests/test_birnbaum_delay.py)

在本方向目录使用 Python 3.11，NumPy 1.26.4、SciPy 1.12.0、QuTiP 5.3.1、Matplotlib 3.7.2。默认用归档端点，最后两行可在解出原源包后单独复查取点。

```sh
python3.11 -B scripts/birnbaum_delay.py --output replay/birnbaum-delay/metrics.json
python3.11 -B scripts/plot_birnbaum_delay.py replay/birnbaum-delay
python3.11 -B -m unittest discover -s tests -p test_birnbaum_delay.py
python3.11 -B scripts/read_birnbaum_delay.py g2_of_tau.eps replay/birnbaum-delay/reference.csv
cmp replay/birnbaum-delay/reference.csv results/birnbaum-delay-20261216/reference.csv
```
