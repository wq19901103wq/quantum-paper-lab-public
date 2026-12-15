# Kimble 干涉仪的固定压缩角能在哪些频率胜过标准量子极限

**中心频率的降噪幅度与正文吻合，固定角频带较窄的结论也成立。图 4 虚线的形状仍有差距。** 逐频优化时，低于标准量子极限（SQL）的带宽按图读为 2.11943，计算为 2.11284。固定角时，图上宽度为 0.50583，计算为 0.39317，少了 0.11266，单位均为臂腔半宽 γ。

Kimble、Levin、Matsko、Thorne 与 Vyatchanin，[期刊版图 4](https://authors.library.caltech.edu/api/records/e57k4-bb344/files/KIMprd02.pdf/content#page=8)及[预印本图 4](https://arxiv.org/pdf/gr-qc/0008026v2#page=9)、表 I、式 (19)、(52) 和紧随其后的说明。[判定约定](results/qnd-source-20261216/protocol.md)和[原有表 II、五张图的对照](QND_OPTICS_COMPARISON.md)均保留。整篇仍为部分复现。

![原图黑色虚线与红色光学仿真在谷底接近，两侧明显分离。下图为公式相对原图的振幅差，绿带表示正负 3%。](results/qnd-source-20261216/comparison.png)

## 正文和图能分别检验什么

取 x=Ω/γ，K=2p/[x²(1+x²)]，p 为分束镜功率相对于 SQL 功率的倍数。用当地 SQL 衡量时，要把图的纵坐标乘以 x。在 x=1，两种方案的理论振幅均为 √0.1=0.316228，比正文约 0.32 低 0.003772，符合末位精度。两条源图折线在该处分别为 0.316683 和 0.320844。

令 s=0.1。逐频优化在 K+1/K=2/s 时与 SQL 相交。固定角按式 (52) 得 K+1/K=2(2−s+1/s)/(s+1/s)。先取互为倒数的两个正根，再反解 x。源图解则在双对数坐标上用相邻顶点连线与 1/x 求交。以下交点为读图值，正文只给定性比较。差值均为计算减原图。

| 方案 | 原图两交点 | 本次两交点 | 两端差值 | 本次交点处振幅相对图线 |
|---|---|---|---|---|
| 逐频优化 | 0.294890、2.414315 | 0.303019、2.415861 | +0.008129、+0.001546 | +2.924%、−0.117% |
| 固定角 | 0.771249、1.277079 | 0.816291、1.209459 | +0.045041、−0.067621 | +23.415%、+26.369% |

逐频优化的两个预测交点都在原图相交线段内。固定角的两个都在相应线段外。固定角与逐频优化的带宽之比在原图上是 23.866%，公式给出 18.608%，低 5.258 个百分点。交点比较是逐点复算后的补充。

## 从作者绘图文件找到完整曲线

按 DOI、预印本编号及 Kimble、variational、interferometer 组合检索 GitHub README，未找到作者作图程序。期刊 PDF 内嵌位图，因而回查 [v1](https://arxiv.org/src/gr-qc/0008026v1) 和 [v2](https://arxiv.org/src/gr-qc/0008026v2) 的 TeX 源包。沿图注旁的文件名找到 Fig4.eps，两版 SHA-256 均为 `c97de759dd67d80d5fb69ddd3074eb5c9f542397e746f78c07b0d0c0ccbcd680`。按换行符拆分后，第 4736 行的 `[4 4 ]0 d` 指定虚线，后面三条相接的路径有 50、51、18 个顶点，去重两个接头得 117 个。以两轴 0.1 和 10 刻度标定对数坐标。最后一点 x=10.0705 略出框，保留并另算框内结果。

先前部分报告把抽取的 101 点称作全部顶点，现已修正。旧 PDF 的 101 点逐一匹配到源图，横、纵坐标相对差分别小于 0.0093%、0.0149%。新增 16 点中 2 点通过。逐频优化实线还多出第 4540、4543 行两个顶点。下表单列全路径，旧抽样仍为 1,173/1,260，两个分母不能相加。

| 图 4 曲线 | 原 PDF 抽样通过 | 源图通过 | 源图最大振幅相对差 |
|---|---:|---:|---:|
| SQL | 25/25 | 25/25 | 0.00861% |
| 常规 | 49/49 | 49/49 | 2.91214% |
| 压缩输入，逐频优化 | 47/47 | 49/49 | 2.37829% |
| 变分输出 | 37/37 | 37/37 | 0.00810% |
| 压缩变分 | 37/37 | 37/37 | 0.00753% |
| 压缩输入，固定 −π/4 | 14/101 | 16/117 | 27.47219% |

最差点 x=1.405380，原图 1.018312，式 (52) 和 GWINC 均为 1.298065，高 0.279753。[源坐标与 GWINC](results/qnd-source-20261216/source.csv) · [逐点差值](results/qnd-source-20261216/comparison.csv)

## 独立传播两路量子噪声

把检索词换成量子噪声和干涉仪工具名，查阅 LIGO 的 [pygwinc 传递矩阵](https://git.ligo.org/gwinc/pygwinc/-/blob/master/gwinc/noise/quantum.py)，按 [0.6.2 发布包](https://pypi.org/project/gwinc/0.6.2/)复跑。它提供后续理论的通用求解器，无法确定原作者当年的绘图配置。使用表 I 的 4 km、30 kg、γ=2π×100 rad/s 和载频 1.8×10¹⁵ rad/s，以公式计算 SQL 功率，避免采用表内近似整数。信号回收镜全透、无失谐、无光损。常规和压缩输入取 p=1，变分输出和压缩变分取 p=10。

调用 shotradSignalRecycledBnC 取光学和信号矩阵，确认损耗矩阵为零，再由 propagate_noise_fc_ifo 传播真空或 10 dB 压缩场。压缩主轴角分别为 −arctan(1/K)、−π/4、π/2。直接给定理想角度，未加滤波腔。普通读出投影到 (0,1)，变分读出投影到 (K,1)，噪声功率除以信号增益平方后还原振幅。SQL 单列为单位换算。与原解析式比较，含表格舍入的最大相对差为 4.34×10⁻¹³，限值为 10⁻⁹。两种算法使用同一套物理条件，无法据此确认作者画图时采用了哪套参数。

## 四个顶点排除常量调参

保持频率坐标、臂腔响应和 SQL 定义不变。取 p=1 的 K。任意固定输入协方差在相位读出下都给出振幅平方 A²=Q(K)/(2Kx²)，其中 Q 是二次多项式。常量功率改标、常量纵轴缩放也能吸收到三个系数里。进一步允许三个任意实系数，取消[物理协方差约束](QND_MINIMAX_COMPARISON.md)。

令第 i 个顶点的原图振幅为 yᵢ，Dᵢ=2Kᵢ(xᵢyᵢ)²，qᵢ=1/∏ⱼ≠ᵢ(Kᵢ−Kⱼ)。任选四个不同的 K，拉格朗日插值的三次项给出 ΣqᵢQ(Kᵢ)=0。把 qᵢDᵢ 的正项和、负项绝对值和记为 P、N。若最大振幅相对偏差为 e<1，则较大和乘 (1−e)² 不得超过较小和乘 (1+e)²。因此 e 至少是 |√P−√N|/(√P+√N)。

旧样本线性规划找到的四个支撑点映回源图后，下界为 3.1620%。重新在源图最小化最大相对功率偏差，选出以下两组支撑点。程序直接对四点求界，再用前三点的交替极值插值得到同一条二次式，在全部相应顶点验证上界，无需求解器。

| 范围 | EPS 行号 | 振幅下界 | 全点上界 | 坐标扰动后保守下界 |
|---|---|---:|---:|---:|
| 全部 117 点 | 4744、4757、4769、4862 | 3.22811% | 3.22811% | 3.21926% |
| 框内 116 点 | 4744、4757、4769、4861 | 3.21110% | 3.21110% | 3.20225% |

固定轴刻度，允许每个横纵坐标独立浮动 ±0.0005 个 EPS 单位，以 K、D 和各差值的端点包围分母与分子。对数映射用浮点，之后用有理数比较两侧是否超过 3% 界。扰动只检验坐标量化，未覆盖作者改动横轴、频率依赖输入或非线性绘图的可能性。放宽约束后的最优曲线不用于物理判定。

## 复跑

在 control 目录，Python 3.11 标准库即可重算归档对照。绘图使用 Matplotlib 3.11.2、NumPy 1.26.4。

```sh
python3.11 -B scripts/qnd_source.py --output replay/qnd-source/metrics.json
python3.11 -B -m unittest discover -s tests -p test_qnd_source.py
python3.11 -B scripts/qnd_source_plot.py replay/qnd-source
```

从两版 EPS 重做光学仿真时，在独立环境安装 gwinc 0.6.2、NumPy 1.26.4、SciPy 1.12.0、h5py 3.14.0、PyYAML 6.0.3。下列命令不覆盖归档。跨平台复算请按上述数值容差比较。

```sh
mkdir -p replay/qnd-source
curl -fsSL https://arxiv.org/src/gr-qc/0008026v2 -o replay/qnd-source/v2.tar.gz
tar -xOzf replay/qnd-source/v2.tar.gz ./Fig4.eps > replay/qnd-source/v2.eps
curl -fsSL https://arxiv.org/src/gr-qc/0008026v1 -o replay/qnd-source/v1.tar.gz
tar -xOzf replay/qnd-source/v1.tar.gz Fig4.eps > replay/qnd-source/v1.eps
cmp replay/qnd-source/v1.eps replay/qnd-source/v2.eps
python3.11 -B scripts/qnd_gwinc.py replay/qnd-source/v2.eps --output replay/qnd-source/source.csv
cmp results/qnd-source-20261216/source.csv replay/qnd-source/source.csv
```

[光学仿真](scripts/qnd_gwinc.py) · [分析](scripts/qnd_source.py) · [绘图](scripts/qnd_source_plot.py) · [测试](tests/test_qnd_source.py) · [指标及系数](results/qnd-source-20261216/metrics.json) · [运行记录](results/qnd-source-20261216/run.json)
