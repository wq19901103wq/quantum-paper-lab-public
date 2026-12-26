# Adesso、Serafini 与 Illuminati 的多模连续变量纠缠标度

**完整仿真复现**。把十模态的一部分丢掉，余下模式间的纠缠会减弱。固定单模方差 b=1.5，随着总模数增加，两两纠缠趋于零，丢掉一个模式后其余两部分的纠缠却趋于 0.632227 nat。原图两排柱子和六条曲线都支持这个变化。

[论文](https://doi.org/10.1103/PhysRevLett.93.220504) · [quant-ph/0406053v2](https://arxiv.org/abs/quant-ph/0406053v2)（2004-10-15） · [比较范围、资料检索和事先判据](results/adesso-scaling-20261226/protocol.md) · [运行记录](results/adesso-scaling-20261226/run.json) · [汇总](results/adesso-scaling-20261226/metrics.json)

论文编号为 `doi:10.1103/PhysRevLett.93.220504`。采用原文第 3 页给出的全对称纯高斯 GHZ 型母态，真空协方差为单位阵。所有分区保留同一组相关块，先取约化协方差，再翻转第一个模式的动量。按自然对数求负性。原文对照是同一母态的其他分区和不同总模数，无训练、随机抽样或最优样本选择。未找到可确认的作者程序，沿用[原脚本](scripts/adesso_multipartite_cv_entanglement.py)的矩阵计算，新增[读图和标度计算](scripts/adesso_scaling.py)。

![图 1 六线与图 2 两组柱高的同坐标对照。空心圆为原图读数，实线为计算](results/adesso-scaling-20261226/scaling.png)

## 逐项结果

| 原文核心结论 | 原文目标和允许偏差 | 实算及实算减原文 | 判断与记录 |
|---|---|---|---|
| 第 2–3 页式 (1)–(13)，对称块可化为等效双模 | 直接求谱与不变量法差为零，容差 10⁻⁹ | 纯态及其约化态最大差 2.10×10⁻¹³。16 个部分对称混态转置谱最大差 2.67×10⁻¹⁴，负性差 6.94×10⁻¹⁵ | 支持。[纯态母体](results/adesso-scaling-20261226/hierarchy.csv)及[混态](results/adesso-scaling-20261226/mixed.csv) |
| 第 3 页图 1，N=9，K 增大时纠缠不减 | b=1…8，六条曲线的折点偏差 ≤0.0101 nat | 256/256，最大偏差出现在 K=9、b=1，0−0.00076944=−0.00076944。162 个不同 b 各算九个 K，真空全部为零，其余最小增量 0.010557 | 支持。[六条原线](results/adesso-scaling-20261226/fig1.csv)，K=1、3、5、7、8、9 各 47、47、45、44、41、32 点 |
| 第 3 页完整分区与 N 无关 | 与 acosh(b) 差 ≤10⁻⁹ | b=1.5 时 2–12 模均为 0.962424，最大绝对差 2.45×10⁻¹⁵。图 1 所有 b 最大绝对差 2.10×10⁻¹³ | 支持。[全分区](results/adesso-scaling-20261226/metrics.json) |
| 第 3 页极限，只有完整分区随压缩发散 | K<N 时趋于原式且 ≤ln√5，允许差 10⁻⁹ | b=10⁶ 时 190/190，最大绝对差 3.14×10⁻¹³。N≤20 的最大极限 0.784308，低于上界 0.804719 | 支持。[全部极限](results/adesso-scaling-20261226/limits.csv) |
| 第 4 页图 2，1×1 下降，1×(N−1) 上升 | 原图各柱差 ≤0.005 nat | 16/16。最大偏差在四模浅柱，0.508556−0.508870=−0.000314。无穷模浅柱 0.632227−0.632242=−0.000015 | 支持。[所有柱的三条竖边](results/adesso-scaling-20261226/fig2.csv) |

## 怎样区分两种极限

设 t=b²−1。保留 1+K 模后，等效双模协方差行列式为 D=1+(K+1)(N−K)t/N，部分转置后的不变量为 T=1+D+4Kt/N。由原式 (13) 有 E=½ ln[(T+√(T²−4D))/(2D)]，分母用有理化形式避免相近大数相减。K=N 时 D=1，化为 acosh(b)。

- 固定 N 取 b→∞。K<N 时得到 ½ ln[1+4K/((K+1)(N−K))]，与第 3 页原式等价。因 N−K≥1，括号内小于 5。完整分区的 acosh(b) 则无界。
- 固定 b=1.5 取 N→∞。K=1 时 T/D→1，E→0。K=N−1 时 D=b²，T→5b²−3，得 0.63222696。总模数 1000 时只有 0.63190122，差 0.000326，小于图上能分辨的量。趋势由未舍入的数值确定。两模无 1×(N−1) 柱，无穷模的 1×1 只有底面，这两处不计入 16 个可测高度。

## 读图和适用条件

图 1 直接解读作者 EPS 的坐标和线条。图 2 在 PDF 第 4 页，按 11 层网格的 33 个点还原投影，另留前轴 10 个刻度，不用柱高拟合。网格和留出刻度的最大偏差分别为 0.368 和 0.678 图形单位，都小于 2.885 的轮廓线宽。每根柱的三边读数极差最大 0.001037 nat。三模的两个分区其实相同，原图读出 0.430755 与 0.430862，计算均为 0.430993。图线是有限精度读数，不能据此推断两个分区有差异。

部分对称混态由本地设置的非均匀热损耗生成，未当作作者数据。最小辛值 1.01639，式 (3) 和双模约化重建对称块谱的最大误差 1.39×10⁻¹³，纯度差 7.22×10⁻¹⁵。补充按第 3 页及[文献 8](https://doi.org/10.1103/PhysRevA.70.022318)用等效态的两局部纯度及总纯度求界。设三个纯度的倒数为 a、c、d，双模 Δ 在 (a−c)²+2d 和 min(1+d²,(a+c)²−2d) 之间，代入转置公式得到上下界。16/16 个精确值落入其中。最宽的一例为 N=9、b=3、环境方差 1.2，区间 [0.407872, 0.481132]，精确值 0.470757。这个区间说明只看纯度仍有不确定性。文中没有给出计数噪声模型或误差目标，未把这批结果外推到任意混态、测量误差或传态实验。

## 复跑

在 directions/control 使用 Python 3.11.15、NumPy 1.26.4、Matplotlib 3.7.2。默认读取归档的[折点与原始投影坐标](results/adesso-scaling-20261226/geometry.json)。从[源包](https://arxiv.org/src/quant-ph/0406053v2)及 [PDF](https://arxiv.org/pdf/quant-ph/0406053v2)重取坐标时，在同一目录放置 nghz.eps 和 paper.pdf，使用 Poppler 26.06.0 执行 `pdftocairo -f 4 -l 4 -svg paper.pdf f4.svg`，给第一条 Python 命令追加 `--source 该目录`。[测试](tests/test_adesso_scaling.py)另用合成投影和错误母态检查实现。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/adesso_scaling.py --plot --output "$out/metrics.json"
.venv/bin/python -B -m unittest discover -s tests -p 'test_adesso*.py'
~~~

## 早期结果和已修正的问题

早期实现曾随 K 改变母态大小。12 月 20 日版本（本地 ff3e258c，公开 [12877e16](https://github.com/wq19901103wq/quantum-paper-lab-public/commit/12877e16)）已改成从同一个 12 模全态取约化矩阵，得到 0.085729 和 0.601671，但只核对到 12 模，未读两张原图。此次沿用该修正，补齐原图全部可读值。以十模丢掉一个模式为例，保留九模得到 0.594597，重建九模纯态却会得到 0.962424。

[12 月 20 日的图](results/adesso-multipartite-cv-entanglement-20261220/comparison.png) · [逐项数据](results/adesso-multipartite-cv-entanglement-20261220/comparison.csv) · [计算结果](results/adesso-multipartite-cv-entanglement-20261220/metrics.json) · [运行记录](results/adesso-multipartite-cv-entanglement-20261220/run.json)

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/adesso-multipartite-cv-entanglement-20261220/metrics.json)用于追溯，旧结论已由本页更新。
