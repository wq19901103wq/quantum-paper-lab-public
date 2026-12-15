# 同一阈值能同时对齐图 11 的误报和漏报吗？

[Winklmann 等 v1 第 8 页](https://arxiv.org/pdf/2409.16856v1#page=8)按算法比较两种错误。固定已有的全尺寸重建分数，72 组中只有 16 组存在能同时对齐两种错误的阈值。**其余 56 组即使知道测试标签也无法靠移动阈值对齐。** 另用 12 张留存测试图改动点扩散函数窗口，拟合光电子率与正文的差距由约 150 降至 17 个光电子每秒。图 10 的方差仍有明显差异。

[计算约定](results/detection-threshold-20261215/protocol.md) · [图 11 逐项差值](results/detection-threshold-20261215/comparison.csv) · [图 10 逐项差值](results/detection-threshold-20261215/window.csv) · [运行记录](results/detection-threshold-20261215/run.json)

## 从作者工程找到可以分开检验的两个条件

在 GitHub README 搜索 `neutral-atom-imaging-simulation`，找到 [CAPS 模拟器](https://github.com/caps-tum/neutral-atom-imaging-simulation/tree/c7e2ab25dd763fb16c3881ffe38c124363991f1c)及 [Winklmann 的集成工程](https://github.com/jonaswinklmann/imaging-sorting-integration/tree/eab153f2ad5d163ac333f1d7833b5add50adb38a)。前者给出光学和相机实现，后者提供 qCMOS 配置。沿用[完整模拟](ATOM_DETECTION_COMPARISON.md)的 1024² 图像和 40² 位点，未确认这就是论文生成数据的完整配置。重新用同版 PDF 的矢量路径核对图 11 的 80 个可见点，与[原坐标](results/detection-fig11-20261215/reference.csv)一致。

首先查看模拟器输出。程序保留了每个位置的标签、连续分数和帧序号，因此能在同一批输入上改动判决阈值。再查原文第 7 页式 (13) 之后的运行时间说明，发现作者还比较了两种点扩散函数窗口。[归档的无噪声分析](ATOM_DETECTION_COMPARISON.md#已完成的全尺寸短跑与中间量)已显示窗口改变会影响振幅，所以在有噪声的同一张图上配对计算两次，检验拟合光电子率及方差。

## 图 11 的 72 组对照

每档前 20 帧用于独立校准，后 100 帧测试。空位上的误报数除以空位总数，占据位置的漏报数除以占据总数。每档测试 160,000 个位点。原文只画了较好的配置，9 种本地配置均保留，按 [5 至 40 ms 的 8 档曝光](DETECTION_FIG11_COMPARISON.md)分别与对应方法比较。上下两幅图各用本身的对数刻度和 0.19925 PDF 点半线宽，无误报或无漏报时保留零值。

- 原阈值取使独立校准集总错误最少的位置。
- 两类校准分数分别用正态最大似然拟合，以均值之间的等先验密度交点作新阈值。这是结合 §III 理论界与 §IV.E 高斯拟合的本地方案。作者未明确图 11 的阈值程序。
- 对测试分数按升序排列，阈值每跨过一个空位分数，误报减少一次。每跨过一个占据分数，漏报增加一次。同分不能拆开。遍历 11,520,072 个合法切分，取两种绝对纵向偏差中较大者的最小值。最小值仍超半线宽即可排除所有单阈值。这一步用到了测试真值及原图，仅给出可行性上限。

| 每项共 8 档 | 原校准同时吻合 | 高斯交点同时吻合 | 存在可行阈值的曝光（ms） |
| --- | ---: | ---: | --- |
| GN 正文权重 | 0 | 0 | 5 |
| GN 相机权重 | 0 | 1 | 5 |
| ROI | 1 | 1 | 5、10、15、20 |
| Wiener 10 | 1 | 1 | 5、10、15、25 |
| RL 2 次 | 0 | 1 | 5、10、20 |
| RL 3 次 | 0 | 0 | 5 |
| RL 4 次 | 0 | 0 | 无 |
| SR 已知相位 | 0 | 0 | 5、25 |
| SR 估计相位 | 0 | 0 | 无 |
| 合计 | 2/72 | 4/72 | 16/72 |

例如 20 ms 的 GN 正文权重，空位 71,786 个，占据 88,214 个。差值为本次减原图。

| 指标 | 图 11 | 原校准 | 高斯交点 | 高斯交点差值 |
| --- | ---: | ---: | ---: | ---: |
| 条件误报率 | 0.00878001 | 0.00879001 | 0.00984872 | +0.00106870 |
| 条件漏报率 | 0.01300028 | 0.01576847 | 0.01435146 | +0.00135118 |

该档最小的最大偏差为 1.41966 PDF 点，原半宽 0.19925 点。调阈值能让漏报更接近原图，同时使误报偏高。只要保持排序不变，严格递增的分数变换也无法突破这一下界。不同图像抽样、相机参数和重建方法仍会改变排序。

## 图 10 与 §IV.E 的配对实验

每档只保留了编号 119 的一张测试图，12 档共 19,200 个位点。用同一套[加权 Gauss–Newton](scripts/author_detection.py)重做两种窗口，按论文权重、全局偏置求解，至多 8 次迭代。两类高斯最大似然均值差乘 0.11 e⁻/ADU，再对曝光秒数做带截距直线拟合。另列过原点结果。[图 10](DETECTION_VARIANCE_COMPARISON.md) 的两类方差沿用以过原点斜率统一换算的规则，相关误差受单帧波动影响。

| 窗口 | 原文约值（e⁻/s） | 本次斜率 | 差值 | 过原点斜率 | 方差吻合 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 41×41 | 2881 | 2731.24 | −149.76 | 2718.67 | 1/24 |
| 81×81 | 2881 | 2897.91 | +16.91 | 2886.45 | 2/24 |

20 ms 的占据方差原图为 238.052 e⁻²。扩大窗口后由 245.456 变为 241.798，仍高 3.747，超过半线宽 1.432。需要每档 100 张测试图才能按原预算评价大窗口对方差及错误率的影响。大窗口的斜率也略高于论文约 2890 的理想收集率，保留原拟合值，未按物理上限截断。

## 离线复算

在 imaging-readout 目录用 Python 3.11、NumPy 1.26.4、SciPy 1.12.0。第一条仅读取排序压缩档和已有指标，第二条用留存的 12 张模拟图重新做加权拟合。

```sh
python3 -B scripts/detection_threshold.py --output replay/threshold/metrics.json
OPENBLAS_NUM_THREADS=1 python3 -B scripts/detection_window.py --output replay/threshold/window.json
python3 -B -m unittest discover -s tests -p test_detection_threshold.py
```

[排序压缩档](results/detection-threshold-20261215/ranks.npz)包含按分数排列的类别、同分位置、校准均值和标准差、两种阈值旁的分数与位置。可重算每个切分的误报和漏报，不能反演全部分数。若保有原模拟输出，第一条加 `--scores results`，第二条加 `--frames results/author-detection-full-20261102` 可重新生成该档及[模拟图档](results/detection-threshold-20261215/frames.npz)。模拟图逐张核对原 SHA-256。

[阈值计算](scripts/detection_threshold.py) · [窗口计算](scripts/detection_window.py) · [测试](tests/test_detection_threshold.py) · [阈值统计](results/detection-threshold-20261215/metrics.json) · [窗口统计](results/detection-threshold-20261215/window.json)
