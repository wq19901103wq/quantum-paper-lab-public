# 1,200 张测试图上的重建方差和误报漏报

按 [Winklmann 等第 7–8 页](https://arxiv.org/pdf/2409.16856v1#page=7)把 Gauss–Newton 拟合的点扩散函数窗口扩大到 81×81 后，光电子率从 2716.13 变为 **2886.71 e⁻/s**，和正文约 2881 相差 +5.71（+0.20%）。图 10 的方差从 0/24 点吻合提高到 7/24。图 6、7 先前缺少的四个配置已经按原图预算跑完。新增的十条方差曲线都未全部达标，整篇仍待对齐。

![图 6、7、10 的十二档曝光。线为论文，圆点为仿真，蓝为空位，橙为占据。半径 2 的纵轴另设，虚点线为图例遮挡或越出图框的 PDF 路径。](results/detection-replay-20261215/comparison.png)

[计算约定](results/detection-replay-20261215/protocol.md) · [仿真条件与依赖](results/detection-replay-20261215/run.json) · [逐点方差](results/detection-replay-20261215/comparison.csv) · [误报和漏报](results/detection-replay-20261215/rates.csv) · [六档参数](results/detection-replay-20261215/balance.json)

## 哪个原文条件改变了结果

从 GitHub README 中的 `neutral-atom-imaging-simulation` 找到 [CAPS 模拟器](https://github.com/caps-tum/neutral-atom-imaging-simulation/tree/c7e2ab25dd763fb16c3881ffe38c124363991f1c)，再从同一作者的[集成项目配置](https://github.com/jonaswinklmann/imaging-sorting-integration/blob/eab153f2ad5d163ac333f1d7833b5add50adb38a/scripts/simulationSettings.cfg)查到光学和相机设置。原文式 (13) 附近的运行时间比较还提到两种窗口。先在[留存的 12 帧](DETECTION_THRESHOLD_COMPARISON.md)上配对试算，再按旧运行说明核对模拟器版本、C 补丁和配置哈希。重新生成全部 1,440 张 1024² 模拟图，每一张都与[已存哈希](results/detection-replay-20261215/frames.json)一致。

每帧 40×40 个位点，间距 20 像素。5 至 80 ms 共 12 档曝光，每档前 20 张独立校准阈值，后 100 张测试。共 864,184 个空位和 1,055,816 个占据位，装载率约 55%，原文为约一半。各档复用完全相同的输入。未取得论文相机配置全表、阈值程序和 GN 源码。[本地 GN](scripts/author_detection.py)按正文权重和全局偏置联合求解，保留负振幅，至多八次迭代。局部区域用圆盘积分，Wiener 用 scikit-image 0.23.2 和 81² 核，取每个位点中心像素，关闭截断。无监督版使用默认采样参数及每帧种子。这些细节仍有本地选择。

## 方差和光电子率

两类分数分别用高斯最大似然估计。按 §IV.E，GN 的均值差乘 0.11 e⁻/ADU，拟合带截距直线。41² 和 81² 的斜率对原文差值分别为 −164.87 和 +5.71 e⁻/s。若约束过原点，斜率分别为 2717.24 和 2887.69。比较方差时沿用[既有方法](DETECTION_VARIANCE_COMPARISON.md)，按每种算法的过原点斜率一次性换算到 2881 e⁻/s，不能据此检验拟合率。表内为 20 ms 下的光电子数方差和 12 档中落入半线宽的点数，括号内是本次减原图。

| 图与配置 | 空位原图 | 空位本次（差值） | 占据原图 | 占据本次（差值） | 空位 / 占据吻合数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 6 · 半径 5 | 146.055 | 148.643（+2.588） | 308.033 | 312.571（+4.538） | 5 / 4 |
| 6 · 半径 2 | 234.912 | 240.912（+6.000） | 753.784 | 765.995（+12.211） | 0 / 3 |
| 7 · Wiener 3 | 127.773 | 129.163（+1.390） | 284.445 | 290.350（+5.904） | 3 / 1 |
| 7 · Wiener 10 | 125.442 | 126.868（+1.426） | 256.801 | 261.614（+4.813） | 2 / 2 |
| 7 · Wiener 35 | 136.379 | 137.564（+1.185） | 249.923 | 253.091（+3.169） | 2 / 4 |
| 7 · 无监督 | 149.109 | 139.770（−9.340） | 269.873 | 254.493（−15.380） | 1 / 0 |
| 10 · GN 41² | 100.342 | 105.026（+4.685） | 238.052 | 254.175（+16.124） | 0 / 0 |
| 10 · GN 81² | 100.342 | 101.057（+0.716） | 238.052 | 250.738（+12.686） | 6 / 1 |

图 6 红色占据曲线只有七个方形标记，直接要求每条曲线各有十二个标记会失败。放大原页后可见 20–30 ms 被图例挡住，35 ms 有遮挡，40–80 ms 越界。[读取程序](scripts/read_detection_replay.py)从 PDF 路径取十二个顶点，核对七个标记中心。表内计入完整路径。若只比较完全可见的点，这条占据曲线吻合 1/3。五个新配置的全部路径合计 21/120，完全可见点 19/111。原文图 7 三档固定 Wiener 的方差排序，在两类共 24 个条件中有 22 个与本次一致。差异在 5 ms 占据、35 ms 空位。

## 图 11 和正文的参数选择

主阈值用独立校准帧使错分数最小，另用等先验两条拟合密度在均值之间的交点。五个新配置各与图例对应的方法比较，不逐档挑选最好的配置。原文图 11 只画较好的版本。按上下图各自刻度和 0.19925 PDF 点半线宽，5 至 40 ms 的 40 对比较中，两种阈值都没有误报与漏报同时达标的点。20 ms 大窗口 GN 换用高斯交点，误报为 654/71786 = 0.0091104，图 11a 为 0.0087800，差 +0.0003304。漏报为 1166/88214 = 0.0132179，图 11b 为 0.0130003，差 +0.0002176。

论文第 6 页称 balance 约为 10 时错误率最低。对表 I 的全部六档固定参数，另按相同输入和两种校准方式复算。下表合并全部 12 档的 192 万个测试位点。

| balance | 主阈值误报 | 主阈值漏报 | 主阈值错分 | 高斯交点错分 |
| ---: | ---: | ---: | ---: | ---: |
| 3 | 35213 | 40550 | 75763 | 76540 |
| 5 | 30447 | 43118 | 73565 | 73950 |
| 10 | 33914 | 37870 | 71784 | 72413 |
| 15 | 33279 | 38467 | 71746 | 72320 |
| 35 | 35522 | 37423 | 72945 | 73578 |
| 60 | 37957 | 36488 | 74445 | 74962 |

两类等权计算时两种规则也都在 15 取最小值。主阈值的 15 比 10 少错 38 个，差 −0.00198 个百分点。事后按同帧求差，各档曝光内用 100 张图估计差值的样本方差，乘 100 后跨档相加再开方。标准误约 97 次，正态近似区间为 −228 至 +152 次。该范围只描述固定校准下的抽样波动，不能判定 15 优于 10。balance 10 的全部 24 个分类计数与旧模拟一致。表 I 的机器用时未复现。

## 从公开副本复算

在 imaging-readout 目录，用 Python 3.11、NumPy 1.26.4、SciPy 1.12.0。制图用 Matplotlib 3.7.2。前两条从归档统计重算。读图可选用 Poppler 26.06 和 [v1 PDF](https://arxiv.org/pdf/2409.16856v1)。

```sh
out=replay/detection-replay
python3 -B scripts/detection_replay.py --output "$out/metrics.json"
python3 -B scripts/replay_wiener.py --output "$out/balance.json"
python3 -B scripts/plot_detection_replay.py "$out/comparison.csv" "$out/comparison.png"
python3 -B -m unittest discover -s tests -p 'test_detection*.py'
python3 -B scripts/read_detection_replay.py "$PDF" "$out/reference.csv"
```

**从模拟器重新生成**还需上述固定版本的两个上游项目，FFTW3 和 scikit-image 0.23.2。在模拟器源码根目录构建共享库，使用[原运行说明](results/author-detection-full-20261102/run.json)的 config.source_diff 补丁限制已下溢为零的高斯项遍历。将含库的 pip_project 加到 PYTHONPATH，CFG 指向集成项目 scripts/simulationSettings.cfg。原平台为 Apple Silicon macOS，C 随机数、数值库或编译参数改变可能使哈希不符，程序会停止。缓存需约 6 GB，每次更换版本用新目录，原图不随公开库重复分发。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MPLBACKEND=Agg
cache=replay/detection-cache
out=replay/from-frames
python3 -B scripts/replay_detection_frames.py --config "$CFG" --cache "$cache" --workers 4
python3 -B scripts/replay_unsupervised.py --cache "$cache" --workers 4
python3 -B scripts/detection_replay.py --cache "$cache" --output "$out/metrics.json"
python3 -B scripts/replay_wiener.py --cache "$cache" --workers 4 --output "$out/balance.json"
```

[每档统计](results/detection-replay-20261215/scores.json) · [配对计数](results/detection-replay-20261215/balance_scores.json) · [方差和错误率计算](scripts/detection_replay.py) · [Wiener 比较](scripts/replay_wiener.py) · [测试](tests/test_detection_replay.py)
