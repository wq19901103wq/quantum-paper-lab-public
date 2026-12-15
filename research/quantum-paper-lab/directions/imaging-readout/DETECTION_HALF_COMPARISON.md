# 原子检测的理论误差率和图像分类结果

[Winklmann、Alberti 与 Schulz，预印本 v1](https://arxiv.org/pdf/2409.16856v1#page=5) · [作图源包](https://arxiv.org/src/2409.16856v1) · [计算条件](results/detection-half-20261216/protocol.md) · [运行记录](results/detection-half-20261216/run.json)

**给定作者表中的方差，图 5 的六条理论曲线全部吻合。** 这一步只使用剂量与方差求阈值和两类错误概率。换成本地相机模型计算的方差，48 点全部超差。图 6–11 也未全部达标，整篇仍有缺口。

## 图 5 的差距从哪一步开始

![图 5 三种邻位条件。作者表值为空心圆，代入作者方差为绿色曲线，代入本地相机 Fisher 方差为橙色虚线。](results/detection-half-20261216/theory.png)

在第 III 节给定的等先验、单阈值模型中，空位均值为 0，占据均值为 k。只读 [varianceBound 的剂量和方差](results/detection-half-20261216/bounds.csv)求两均值间的高斯密度交点 t，再按 FP = Q(t/√v₀)、FN = Q((k−t)/√v₁) 计算两侧尾概率。另用[闭式求根](scripts/fisher_joint.py)比较全部交点与端点。两种算法所得的最优阈值之差均小于 10⁻⁹。未用作者错误率求解参数。

表中取邻位约半满、k = 57.627，作者空位和占据方差为 49.95、190.44，求得 t = 20.63437。本地[相机计算](FISHER_JOINT_COMPARISON.md)在相同剂量插值得 38.95177、179.34508，对应 t = 19.40898。差值均为计算减原表。

| 指标 | 原表 | 用作者方差 | 差值 | 用本地方差 | 差值 |
|---|---:|---:|---:|---:|---:|
| 误报率 | 0.00175 | 0.00175240 | +0.00000240 | 0.00093592 | −0.00081408 |
| 漏报率 | 0.00367 | 0.00367424 | +0.00000424 | 0.00215999 | −0.00151001 |

[逐点结果](results/detection-half-20261216/theory.csv)包括三种邻位条件。图内横轴所涵盖的 48 个原表数值均在 0.19925 PDF 点半线宽内，最大偏差 0.03475 点。单独与可见的 47 个 PDF 点比较也全部通过。余下一个无邻居的误报率 3.74×10⁻⁸ 位于图框下方。横轴外另有 50 ms 的六个源表数值，六个均通过。本项仅复现给定理论方差后的分类计算。上游相机、点扩散函数和 Fisher 信息矩阵的差异还需分别定位。

## 图 11 用的是哪五条线

用预印本号在 GitHub 没查到完整作者程序。沿同版 TeX 的图注进入 chapters/evaluation.tex，查到两组 PGFPlots 指令分别从 falsePositiveRateByAlg 和 falseNegativeRateByAlg 取同样的五列。按图例顺序是 gns、roi5、rl2、erNP、wiener10。再查 chapters/detectionMethods.tex，图 9 的 NPR 指关闭相位搜索，沿用已知位置。图 11 的 RL 是两轮，三、四轮另与自己的源表列比较。两张错误率表和两张方差表的[数值摘录](results/detection-half-20261216/source.csv)保留了末位零。五种方法的 80 个折点与[原 PDF 读数](DETECTION_FIG11_COMPARISON.md)至多相差 0.00378 点。

![原表与两种装载下图 11 的五条方法曲线。左列为误报，右列为漏报。横轴按表中同一行的曝光时间显示。](results/detection-half-20261216/comparison.png)

在 GitHub 搜索含 neutral-atom-imaging-simulation 的 README，找到[公开集成配置](https://github.com/jonaswinklmann/imaging-sorting-integration/blob/eab153f2ad5d163ac333f1d7833b5add50adb38a/scripts/simulationSettings.cfg)和[模拟器的装载参数](https://github.com/caps-tum/neutral-atom-imaging-simulation/blob/c7e2ab25dd763fb16c3881ffe38c124363991f1c/pip_project/neutral_atom_imaging_simulation/Experiment.py#L64-L65)。配置写的是 0.55，程序传入的 fill_rate 可覆盖配置。原文只给出“约一半”。本次按 0.50 独立装载，固定与原 0.55 批次相同的七种实现和种子编号。两个批次的光子噪声不作配对。

新批次共生成 1,440 张 1,024² 图像，十二档曝光，每档 120 张。取后 100 张测试。图 11 用前八档，另各取前 20 张确定校准集总错误最少的阈值。每种方法在 128 万个位点上统计误报与漏报。图 11 的实际阈值程序未知。这里列出 20 ms 的五组[原表与本次差值](results/detection-half-20261216/comparison.csv)。

| 配置 | 原表 FP | 50% FP | 差值 | 原表 FN | 50% FN | 差值 |
|---|---:|---:|---:|---:|---:|---:|
| GNS | 0.00878 | 0.012061 | +0.003281 | 0.0130 | 0.011628 | −0.001372 |
| 已知相位 SR | 0.00982 | 0.009265 | −0.000555 | 0.0135 | 0.013821 | +0.000321 |
| RL 2 | 0.00985 | 0.013102 | +0.003252 | 0.0161 | 0.012550 | −0.003550 |
| Wiener 10 | 0.0133 | 0.014569 | +0.001269 | 0.0187 | 0.017560 | −0.001140 |
| ROI 5 | 0.0212 | 0.020699 | −0.000501 | 0.0282 | 0.028141 | −0.000059 |

| 图 11 五种方法 × 八档 | 误报率通过 | 漏报率通过 | 两者同时通过 | 换为校准高斯交点后同时通过 | 允许事后任选阈值的 PDF 上限 |
|---|---:|---:|---:|---:|---:|
| 50% | 1 | 5 | 1 | 2 | 16 |
| 55% | 3 | 2 | 2 | 3 | 14 |

最后一列穷举[所有合法切分](DETECTION_THRESHOLD_COMPARISON.md)，以原 PDF 为准，只判断固定排序下是否还有可能。50% 的主阈值只有 10 ms 的 Wiener 同时通过。所有 56 组与原图的旧比较也保留在表中，源表口径看带 source 的列，并按 plotted = 1 选取图 11 的 40 组。

正文称 GNS 最好，SR 紧随其后。按八档合并的本地错分数，50% 时 GNS 64,035、SR 64,084，顺序与正文相同。按曝光分层，固定校准阈值，对同一测试帧的错分差估计标准误为 76.91，差值 −49 的近似 95% 区间为 [−199.75, 101.75]，不足以确认优势。55% 时两者分别为 64,466 和 64,409。

## 分母能解释哪些差别

按图线宽看，新批次的实测分母能让 80/80 个读数对应整数次错误，旧批次只有 69/80。再用源表末位精度收紧范围。假定各方法在同一档共用 16 万个位置，枚举 1 至 159,999 个占据位。对每个报出的非零率，若分母乘以该数的舍入区间包含整数，就保留该分母。区间两端均保留。零次错误不限制正分母。

| 曝光 | 用未画出的 12 列后候选数 | 加入五条曲线后候选数 | 共同占据位总数 | 本次实际数 |
|---|---:|---:|---|---:|
| 25 ms | 338 | 63 | 九段，详见[指标](results/detection-half-20261216/metrics.json) | 80,225 |
| 30 ms | 58 | 46 | 80,000–80,045 | 79,775 |
| 35 ms | 16 | 4 | 79,867–79,870 | 80,289 |
| 40 ms | 10 | 3 | 79,679–79,681 | 79,870 |

末两档也排除了恰好 80,000。这支持接近半满、分母随档位变化的解释，不能确定作者的随机种子或每帧占据图。没有从测试集中重选帧。

## 图 6–10 的十二档方差

[方差表](results/detection-half-20261216/variance.csv)按每种算法的两类均值差对时间过原点拟合，统一换算为每秒 2,881 个光电子。七种相同配置各有 192 万个测试位置。按[既有半线宽](DETECTION_VARIANCE_COMPARISON.md)，50% 装载时 60/168 点通过，55% 时 46/168 点通过，均无完整曲线通过。例如图 6 的 20 ms 空位方差为 146.053，本次 146.151，差 +0.098。旧批次的其他七种配置另列。为单独考察装载概率，本次保留 41² 的 GNS 窗口，过原点光电子率为 2717.89，比正文低 163.11。[81² 的窗口实验](DETECTION_REPLAY_COMPARISON.md)另列。

## 复跑

在 imaging-readout 目录，Python 3.11、NumPy 1.26.4 可从[压缩档](results/detection-half-20261216/ranks.npz)重算。档案包含分数排序后的类别、同分位置、校准量、逐帧错误数和方差计算用的分组矩，不能还原原始像素。[帧表](results/detection-half-20261216/frames.csv)按种子和图像摘要核对抽样。绘图另需 Matplotlib。

~~~sh
out=replay/detection-half
python3 -B scripts/detection_half.py --output "$out/metrics.json"
python3 -B -m unittest discover -s tests -p test_detection_half.py
python3 -B scripts/plot_detection_half.py "$out"
~~~

需要重取作者数值时，用[读取程序](scripts/read_detection_half.py)从 v1 源包读三个章节和五张表，逐文件核对内容。不会把排版源文件复制到仓库。

~~~sh
curl -fsSL https://arxiv.org/src/2409.16856v1 -o "$out/source.tar"
python3 -B scripts/read_detection_half.py "$out/source.tar" "$out/source.csv"
cmp "$out/source.csv" results/detection-half-20261216/source.csv
cmp "$out/bounds.csv" results/detection-half-20261216/bounds.csv
~~~

重新生成图像时，按[模拟器与 Wei 投影器的固定版本](ATOM_DETECTION_COMPARISON.md)准备环境，使用[既有 C 补丁](results/author-detection-full-20261102/run.json)的 config.source_diff。CFG 指向上述集成配置。相同 C 随机数实现、编译选项及数值库才适合核对图像摘要。按配置使用新缓存目录。

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 NUMBA_NUM_THREADS=1
python3 -B scripts/sample_detection_half.py --config "$CFG" --cache "$out/cache" --workers 6
python3 -B scripts/detection_half.py --cache "$out/cache" --output "$out/rebuilt/metrics.json"
cmp "$out/rebuilt/frames.csv" results/detection-half-20261216/frames.csv
~~~
