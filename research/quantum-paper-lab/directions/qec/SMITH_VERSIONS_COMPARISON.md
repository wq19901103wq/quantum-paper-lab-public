# Smith 与 Smolin，退化码的两幅主图与零速率阈值

**按发表正文的噪声方向和初版明列的基线精度，两幅主图的仿真达标。** 期刊图 1 散列线 447 个顶点、最佳速率线 670 个顶点均吻合。图 2 两组曲线的 44 个折点、三条参考线和正文五个近似阈值也都符合[本轮事先约定](results/smith-versions-20261218/protocol.md)。同一篇只计一次。若照抄修订图注的比值，图 1 最佳速率只符合 261/670 点。若把未舍入的阈值直接当水平线，图 2 仍只符合 2/3 条。

![期刊图 1 正文方向在散列阈值后仍有正速率，图 2 的单层五比特码只有按正文精度显示时才落入容差。](results/smith-versions-20261218/comparison.png)

[原文坐标及文件摘要](results/smith-versions-20261218/reference.json) · [逐点差值](results/smith-versions-20261218/comparison.csv) · [完整指标](results/smith-versions-20261218/metrics.json) · [程序](scripts/smith_versions.py) · [测试](tests/test_smith_versions.py) · [运行记录](results/smith-versions-20261218/run.json)

## 各版本提供了哪些条件

Graeme Smith 与 John A. Smolin 的 *Degenerate Quantum Codes for Pauli Channels* 发表于 [Physical Review Letters 98, 030501](https://doi.org/10.1103/PhysRevLett.98.030501)。用[期刊版第 2、3 页](https://authors.library.caltech.edu/api/records/x6j2s-2z911/files/SMIprl07a.pdf/content#page=2)的矢量路径直接比较，另按两个预印本各自的预算和坐标计算。

- [初版第 2 页图 1](https://arxiv.org/pdf/quant-ph/0604107v1#page=2)明确写出 `qz=qx/9`，搜索到 40。[修订版第 3 页](https://arxiv.org/pdf/quant-ph/0604107v2#page=3)和期刊版把上限改为 33，图注写成 `qz/qx=9`，但正文仍讨论 `qx≫qz`。两版图 1 源文件不同。分别按两个方向计算，固定使用 Z 重复码。
- [初版第 1 页](https://arxiv.org/pdf/quant-ph/0604107v1#page=1)写出散列、单层五比特码、5 in 5 的三个五位小数。逐字节比较[初版源包](https://arxiv.org/src/quant-ph/0604107v1)和[修订版源包](https://arxiv.org/src/quant-ph/0604107v2)中的图 2，`ConCatFigureFinal.eps` 完全相同，SHA-256 为 `3e3a079c78ff2fec7f3330be45d59f5313c5abf017ac8429340659e3fd075d42`。因此可独立检验按作者正文精度显示的参考值。两版共享的图只算一份对照。
- 先前的[噪声偏置反演](SMITH_FIG1_BIAS_COMPARISON.md)和[基线精度分析](SMITH_OUTER_COMPARISON.md)已知。本轮从早期原文取得数值，先写下比较方法，再用模型求根。测试把正文目标全部改成零，算出的根和显示值均不变。未确认作者作图代码或正式勘误。

## 图 1 的独立 X、Z 错误

独立翻转率为 qx、qz，总错误概率 p=qx+qz−qxqz。Z 重复码保留全部 X 综合征，逻辑 Z 取物理 Z 奇偶。每物理位相干信息为 `[1−H(X逻辑|综合征)−H(Z逻辑)]/m`，散列基线为 `1−h₂(qx)−h₂(qz)`。交换 qx、qz 不改变散列率，最佳编码曲线能区分两种方向。每个 p 遍历所有允许的整数码长，逐点取最高速率。仅绘图时将负值截为零。各长度在 [0, 0.30] 上用带符号速率二分 60 次，再取最高阈值。没有训练、采样或从曲线拟合物理参数。

| 指标 | 论文报告 | 本次 | 本次减原文 |
|---|---:|---:|---:|
| 散列阈值 | <0.274 | 0.273589529372 | −0.000410470628，相对上界 |
| 正文方向最佳阈值 | 约 0.295 | 0.295170720410 | +0.000170720410 |
| 修订版与期刊版最佳码长 | 33 | 33 | 0 |
| 修订图注字面方向最佳阈值 | 约 0.295 | 0.273589529372 | −0.021410470628 |
| 修订图注字面方向最佳码长 | 33 | 1 | −32 |

初版写「约 40」。搜遍 1…40 后峰值仍在 33。固定 m=40 得 0.295105334015，也在 0.295±0.0005 内，但比峰值低 0.000065386395。修订版和期刊版的 33 对应实际最优整数。[延长到 128](SMITH_LENGTHS_COMPARISON.md)时结论不变，延长搜索只作核对。

| 来源与对象 | 通过顶点 | 最大绝对差 | 速率半线宽 |
|---|---:|---:|---:|
| 初版蓝线，散列 | 1260/1260 | 0.00010861 | 0.00021994 |
| 初版红线，m=2…40 | 1260/1260 | 0.00009638 | 0.00021994 |
| 初版两线上包络，m=1…40 | 1260/1260 | 0.00010861 | 0.00021994 |
| 修订版散列 | 766/766 | 0.00005179 | 0.00009973 |
| 修订版正文方向，m=1…33 | 766/766 | 0.00005119 | 0.00009973 |
| 期刊版散列 | 447/447 | 0.00005497 | 0.00016968 |
| 期刊版正文方向，m=1…33 | 670/670 | 0.00005286 | 0.00016968 |

横轴按标注刻度线性标定，纵轴按端点换算。期刊图的两条路径顶点数不同，逐条保留。改用修订版更窄的半线宽，期刊版两条曲线仍全部符合。图注字面方向只有修订版 348/766 和期刊版 261/670 符合，后者用更窄限值则为 256/670。图注估算的码长 36 与精确最优值分开，参见[参数与取值位置](SMITH_RATES_COMPARISON.md)。

**数值修正。** 在图注方向，长码的逻辑相位熵非常接近 1。直接做两次相减会把接近零的速率算错，早期双精度结果中 m=33 的根为 0.26718751。令 z=(1−2qz)ᵐ，小 z 时直接算 `[z·atanh(z)+log1p(−z²)/2]/ln(2)`，再减去条件熵。修正后得 0.246023244034。两方向共 73 个根与[独立 110 位计算](results/smith-lengths-20261218/comparison.csv)逐个相差小于 10⁻¹³，根左右各 10⁻¹² 处符号相反。两方向的最佳码长和全部顶点判定均未改变。

## 图 2 的退极化信道

各物理位独立，I 的概率为 1−p，X、Y、Z 各为 p/3。内层用 Z 重复码，外层用 X 重复码。按原文的综合征条件熵，求每物理位相干信息为零的 p。在 [0, 0.24] 二分 36 次，内码为 3 时遍历外码长 1…28，内码为 5 时遍历 1…16。各取原图范围内最高阈值，不用画外的峰值替换末点。

| 原文位置及编码 | 正文近似值 | 仿真未舍入根，表内显示 12 位 | 本次减正文 |
|---|---:|---:|---:|
| 初版第 1 页，散列 | 0.18929 | 0.189289624915 | −0.000000375085 |
| 初版第 1 页，单层五比特码 | 0.19036 | 0.190356088046 | −0.000003911954 |
| 初版第 1 页，5 in 5 | 0.19056 | 0.190561422870 | +0.000001422870 |
| 第 3 页，3 in 19 | 0.19086 | 0.190856907742 | −0.000003092258 |
| 第 3 页，5 in 16 | 0.19088 | 0.190876697957 | −0.000003302043 |

五项均在正文半末位 0.000005 内。曲线用未舍入根直接对图，预印本与期刊版均为 44/44，最大绝对差分别为 5.60×10⁻⁷ 与 5.41×10⁻⁷，低于原图容差 0.000002。

| 期刊版水平线 | 图上 p | 未舍入根减图 | 根按正文精度显示后减图 |
|---|---:|---:|---:|
| 散列 | 0.189289630698 | −0.000000005783 | +0.000000369302 |
| 单层五比特码 | 0.190359987917 | −0.000003899871 | +0.000000012083 |
| 5 in 5 | 0.190559685816 | +0.000001737054 | +0.000000314184 |

三条水平线统一按初版正文保留五位小数，预印本与期刊版均为 3/3。原始直接比较仍为 2/3。单层五比特码也出现在曲线的 5 in 1 折点，期刊图读数为 0.190355547159，与水平线相差 0.000004440758，超过两处容差之和。物理根只有一个，能够同时解释未舍入的折点和按正文精度显示的水平线。保留[早期逐项结果](SMITH_SMOLIN_COMPARISON.md)。

## 适用范围与复跑

完整复现覆盖两幅主图、基线和所报告的仿真阈值。正文对画外 m≈25 的[外推](SMITH_OUTER_COMPARISON.md)、[渐近近似](SMITH_ASYMPTOTIC_COMPARISON.md)、[降解矩阵符号](SMITH_CHOI_COMPARISON.md)及没有给出搜索集合的[双 Pauli 容量猜测](SMITH_TWO_PAULI_COMPARISON.md)另列。扩大搜索后五位内码峰值在 51，后作构造也给出高于双 Pauli 散列率的例子。仿真达标不代表这些推测或印刷公式全部成立。

按论文编号和英文题名检索 GitHub，未确认作者的作图程序。沿用[图 1](scripts/smith_rates.py)的概率映射和[条件熵](scripts/smith_asymptotic.py)、[图 2](scripts/smith_smolin.py)与[猫码](scripts/cat_capacity.py)的综合征枚举。数值计算和测试只需 Python 3.11 标准库。在本目录执行以下命令。最后一条绘图命令另用 Matplotlib 3.9.4 和中文字体。

```sh
python3 -B scripts/smith_versions.py --output replay/smith-versions/metrics.json
python3 -B -m unittest discover -s tests -p 'test_smith*.py'
MPLBACKEND=Agg python3 -B scripts/plot_smith_versions.py replay/smith-versions/comparison.csv replay/smith-versions/comparison.png
```

复跑默认读取归档坐标。要从原件重新取点，按上方链接把两版源包和期刊 PDF 放入当前目录。本次用 Poppler 26.06.0 的 pdftocairo。不同 PDF 转换器可能拆分路径，脚本检查页变换、路径数和顶点数。修订版图 2 复用[同版 PDF 的坐标](results/smith-smolin-20261217/protocol.md)。

```sh
python3 -B scripts/read_smith_versions.py v1.tgz v2.tgz prl.pdf reference-check.json
cmp reference-check.json results/smith-versions-20261218/reference.json
tar -xOf v2.tgz Indep10PercentBestRateFig.eps > v2-rates.eps
python3 -B scripts/read_smith_rates.py v2-rates.eps rates-check.csv
cmp rates-check.csv results/smith-rates-20261217/reference.csv
```
