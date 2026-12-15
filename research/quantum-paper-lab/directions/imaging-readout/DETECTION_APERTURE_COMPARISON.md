# 扩大拟合窗口，能否同时对齐空位和占据位点

在同一批图像上，Gauss–Newton 拟合窗口从 41×41 扩大到 81×81 后，**图 10 空位方差由 1/12 提高到 11/12，占据位点仍为 0/12**。图 11 八档共少错 1,026 次，每档错数都下降。只有 15 ms 的误报、漏报同时在原图半线宽内。整篇仍为部分复现。

[Winklmann 等 §IV–V](https://arxiv.org/pdf/2409.16856v1#page=7) · [图 6–11 的作图表](results/detection-half-20261216/source.csv) · [条件与预算](results/detection-aperture-20261216/protocol.md) · [逐点方差](results/detection-aperture-20261216/comparison.csv) · [误报、漏报](results/detection-aperture-20261216/rates.csv)

![横轴是曝光毫秒数。左上空位方差接近原表，右上占据方差随曝光增加逐渐偏高，底部两图分别比较误报与漏报。](results/detection-aperture-20261216/comparison.png)

## 如何确定这次只改窗口

按预印本编号和模拟器依赖名查 GitHub README，从[作者团队的成像器](https://github.com/caps-tum/neutral-atom-imaging-simulation/tree/c7e2ab25dd763fb16c3881ffe38c124363991f1c)追到[集成项目配置](https://github.com/jonaswinklmann/imaging-sorting-integration/blob/eab153f2ad5d163ac333f1d7833b5add50adb38a/scripts/simulationSettings.cfg)。§IV.E 在讨论耗时时提到把点扩散函数缩至 41×41。原表用 gns 列，未注明对应的窗口。上次[55% 装载下的重算](DETECTION_REPLAY_COMPARISON.md)显示放大窗口后光电子率接近正文。本次在[50% 装载](DETECTION_HALF_COMPARISON.md)下重建全部 1,440 帧，逐张核对图像摘要及占据数，复用已存的 41×41 和已知相位 SR 结果。没有额外择优或训练。

12 档曝光，每档 20 张校准、100 张测试，每张 1,600 个位点。Gauss–Newton 的权重沿用[已有实现](scripts/author_detection.py)，由读出噪声方差加非负模型灰度决定，含全局偏置。前置光学模型、负振幅处理和迭代上限不变。论文没有公开完整拟合程序，公开相机配置也未确认与论文完全相同。图 4、5 能解释理论界的[固定背景假设](DETECTION_BACKGROUND_COMPARISON.md)没有带入成像器。

## 光电子率与方差

按两类分数均值之差乘增益 0.11，拟合带截距直线，单位为每秒光电子。正文约 2,881，41×41 得 2,717.91，差 −163.09。81×81 得 2,888.43，差 +7.43。比较方差时另用每种方法的过原点斜率归一到 2,881。两种斜率用途不同。下表为 20 ms 下的方差，括号内为仿真减原表，末列按全部 12 档分别计数。

| 图和方法 | 空位原表 | 本次（差值） | 占据原表 | 本次（差值） | 空位 / 占据通过点数 |
|---|---:|---:|---:|---:|---:|
| 10 · GN 41×41 | 100.328 | 103.789 (+3.461) | 238.045 | 250.407 (+12.362) | 1 / 0 |
| 10 · GN 81×81 | 100.328 | 100.214 (−0.114) | 238.045 | 247.352 (+9.307) | 11 / 0 |
| 6 · ROI 半径 2 | 234.916 | 238.769 (+3.853) | 753.760 | 758.451 (+4.691) | 4 / 1 |
| 7 · Wiener 3 | 127.773 | 128.544 (+0.771) | 284.449 | 286.230 (+1.781) | 9 / 4 |
| 7 · Wiener 35 | 136.385 | 135.924 (−0.461) | 249.930 | 249.667 (−0.263) | 6 / 4 |

81×81 仅有 70 ms 的空位方差超差，差 −1.442，容许 ±1.432。占据位点从 5 ms 偏高 1.490 到 80 ms 偏高 87.986。事后按两类方差分别求分数需要乘的系数，结果只有 5、10 ms 存在交集。20 ms 要同时满足系数至少 0.993404 且至多 0.983953。因此在这批样本上，即使每档各自校准一个倍数，也解释不了后十档的差距。这个检查不能排除读出噪声、权重或原子亮度模型不同。

## 图 11 的方法排序和逐档错误

每种算法独立用校准帧令总错误最少。只用图 11 的前八档测试帧，共 128 万个位点。为便于比较原表和仿真的总幅度，另将八档、两类各自等权平均，不用这个平均代替逐点比较。

| 配置 | 原表平均错误率 | 本次 | 差值（百分点） | 实际错数 | 两率同时通过 |
|---|---:|---:|---:|---:|---:|
| GN 41×41 | 4.8718% | 5.0053% | +0.1335 | 64,035 | 0/8 |
| GN 81×81 | 4.8718% | 4.9241% | +0.0523 | 63,009 | 1/8 |
| 已知相位 SR | 4.9012% | 5.0077% | +0.1066 | 64,084 | 0/8 |

GN 优于 SR 的排序与正文相同。把阈值固定后，按同一帧错数相减，在每档内估计方差。GN 81×81 减 41×41 的总错数差为 −1,026，近似 95% 区间 [−1,228, −824]。减 SR 为 −1,075，区间 [−1,250, −900]。区间不含重新校准阈值的变化。20 ms 时 GN 的误报从原表 0.00878 变成 0.007748，差 −0.001032，漏报从 0.0130 变成 0.014270，差 +0.001270。两类偏差在平均值中会部分抵消。

## 复跑

在成像方向目录用 Python 3.11、NumPy 1.26.4 读取[每档统计量与逐帧错数](results/detection-aperture-20261216/moments.npz)。绘图另用 Matplotlib。参见[指标](results/detection-aperture-20261216/metrics.json)和[版本与输入摘要](results/detection-aperture-20261216/run.json)。

~~~sh
out=replay/detection-aperture
python3 -B scripts/detection_aperture.py --output "$out/metrics.json"
python3 -B -m unittest discover -s tests -p test_detection_aperture.py
python3 -B scripts/plot_detection_aperture.py "$out"
~~~

从模拟器重建时，沿用[原生依赖](ATOM_DETECTION_COMPARISON.md)及[已有 C 补丁](results/author-detection-full-20261102/run.json)中的 config.source_diff。另需 SciPy 1.12.0 和 scikit-image 0.23.2。CFG 指向上文固定版本的 simulationSettings.cfg。逐帧摘要依赖相同的 C 随机数实现、平台和编译选项。程序在首张不一致图像处退出。

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python3 -B scripts/sample_detection_aperture.py --config "$CFG" --cache "$out/cache" --workers 5
python3 -B scripts/detection_aperture.py --cache "$out/cache" --output "$out/rebuilt/metrics.json"
cmp "$out/rebuilt/metrics.json" results/detection-aperture-20261216/metrics.json
~~~
