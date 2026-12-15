# 原子检测图 6–10 的重建方差

**原图 192 个读数对应 216 项本地比较，其中 47 项在原图半线宽内，18 条曲线均未全部达标。** 即使允许每条曲线各用一个任意正常数缩放，也无法同时覆盖它的 12 档曝光。

[Winklmann 等原文第 6–8 页](https://arxiv.org/pdf/2409.16856v1#page=6) · [计算条件和容差](results/detection-variance-20261215/protocol.md) · [完整成像仿真](ATOM_DETECTION_COMPARISON.md) · [图 11 的分类错误率](DETECTION_FIG11_COMPARISON.md)

![原子检测九种配置的重建方差。各图实线为论文，圆圈为仿真。蓝色表示占据，橙色表示空位。](results/detection-variance-20261215/comparison.png)

## 同样是 20 ms 曝光，方差差多少

单位为光电子数的平方。表中按空位和占据分开，差值均为本地减原图。最后两列为各自 12 档曝光内的达标点数。原图中 Gauss–Newton 只有一组，分别与两种本地权重比较，故多出 24 项。未运行的 ROI 半径 2 以及三种其他 Wiener 配置未计入。

| 原图与配置 | 空位原图 | 空位仿真 | 差值 | 占据原图 | 占据仿真 | 差值 | 空位达标 | 占据达标 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 · ROI 半径 5 | 146.055 | 148.643 | +2.588 | 308.033 | 312.571 | +4.538 | 5 | 4 |
| 7 · Wiener 10 | 125.442 | 126.868 | +1.426 | 256.801 | 261.614 | +4.813 | 2 | 2 |
| 8 · RL 2 次 | 103.481 | 104.096 | +0.615 | 262.231 | 265.093 | +2.862 | 5 | 5 |
| 8 · RL 3 次 | 101.993 | 102.077 | +0.084 | 272.817 | 274.695 | +1.878 | 8 | 4 |
| 8 · RL 4 次 | 103.523 | 103.230 | −0.294 | 285.083 | 286.059 | +0.977 | 8 | 3 |
| 9 · SR 不估相位 | 100.401 | 104.423 | +4.022 | 248.902 | 254.844 | +5.942 | 0 | 0 |
| 9 · SR 估相位 | 102.904 | 119.503 | +16.599 | 253.459 | 329.913 | +76.453 | 0 | 0 |
| 10 · GN 正文权重 | 100.342 | 105.026 | +4.685 | 238.052 | 254.175 | +16.124 | 0 | 0 |
| 10 · GN 相机权重 | 100.342 | 111.596 | +11.255 | 238.052 | 232.020 | −6.031 | 0 | 1 |

第 9 图的相位估计在低曝光下偏差尤其明显。20 ms 时，按占据位点的计算，保留相位估计时方差比原图高 76.453，已知相位时只高 5.942。两者各与对应的原图曲线比较。

## 单独调整增益能解决吗

主比较把每种算法的两类均值差对曝光时间过原点拟合，统一换算到原文的每秒 2881 个光电子。作者未给出每个算法的确切换算程序。改为每档曝光各自换算，42/216 项在半线宽内。若再把两个 GN 分支换成直接用相机增益 0.11，则为 41/216 项。这两列只考察刻度的影响。

进一步设一个固定方差倍数 a。对原图点 y、半线宽 h 和仿真原始方差 s，可行范围为 [(y−h)/s, (y+h)/s]。例如 GN 正文权重的空位曲线，5 ms 要求 a 至少为 0.013096，80 ms 要求至多为 0.011305。其余曲线也都存在互不相容的范围。这个结论限于已有样本和原图线宽，不能排除抽样波动或相机配置不同。

## 复算

在 imaging-readout 目录用 Python 3.11 标准库重算。制图另需 Matplotlib。最后两行可选，用 Poppler 26.06 从原文重新读图，同时比对折线顶点与圆形或方形标记中心。

```sh
src=results/detection-variance-20261215
out=replay/detection-variance
python3 -B scripts/detection_variance.py --reference "$src/reference.csv" --output "$out/metrics.json"
python3 -B scripts/detection_scale_bounds.py "$src/reference.csv" "$out/bounds.csv"
python3 -B -m unittest discover -s tests -p 'test_detection_variance.py'
python3 -B -m unittest discover -s tests -p 'test_detection_scale_bounds.py'
python3 -B scripts/plot_detection_variance.py "$out/comparison.csv" "$out/comparison.png"
python3 -B scripts/read_detection_variance.py "$PDF" "$out/reference.csv"
cmp "$src/reference.csv" "$out/reference.csv"
```

[原图读数](results/detection-variance-20261215/reference.csv) · [逐项差值](results/detection-variance-20261215/comparison.csv) · [刻度范围](results/detection-variance-20261215/bounds.csv) · [指标](results/detection-variance-20261215/metrics.json) · [运行记录](results/detection-variance-20261215/run.json) · [计算程序](scripts/detection_variance.py) · [读图程序](scripts/read_detection_variance.py) · [区间求交](scripts/detection_scale_bounds.py) · [绘图](scripts/plot_detection_variance.py) · [方差测试](tests/test_detection_variance.py) · [区间测试](tests/test_detection_scale_bounds.py)
