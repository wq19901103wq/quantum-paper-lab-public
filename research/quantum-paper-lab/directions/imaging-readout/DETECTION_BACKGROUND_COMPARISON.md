# 为什么原子检测的理论误差率一直偏低

**按固定背景和剂量换算时间，从点扩散函数开始计算，图 4 六条曲线的 72 个方差全部吻合到原表两位小数，图 5 的 48 个误差率也全部通过。** 背景写法由差值推断，尚未取得作者的 Fisher 程序。该结果只覆盖理论计算。公开成像器的像素生成规则保持原样，[图 6–11 的分类结果](DETECTION_HALF_COMPARISON.md)仍有差异。

[原文第 III 节及图 3–5](https://arxiv.org/pdf/2409.16856v1#page=4) · [同版作图表](results/detection-half-20261216/bounds.csv) · [计算约定](results/detection-background-20261216/protocol.md) · [逐点值与差值](results/detection-background-20261216/comparison.csv) · [指标](results/detection-background-20261216/metrics.json)

![上排为方差，下排为误报和漏报率。圆点为原表，实线为固定背景并由剂量换算时间，虚线为按速率计算背景。中排只比较固定背景，两组时间写法的残差。](results/detection-background-20261216/comparison.png)

## 从原图差值查到哪两处约定

[上一轮](DETECTION_HALF_COMPARISON.md)把作者方差作为输入时能重建全部误差率，用本地相机算方差却全部偏低。本次只给预测程序剂量、邻位类型与曝光时间，方差和错误率只在计算完成后比较。

1. 先看图 3 无邻居、中心也为空的图。在背景均匀时所有像素的标量 Fisher 信息 J(b) 相同，中央方差是点扩散矩阵 A 的 (AᵀA)⁻¹ 中央对角元除以 J(b)。用原来的背景速率，5 ms 时只有 6.80854，原表是 24.91。差距在没有原子发光时已经出现。
2. 查[集成配置](https://github.com/jonaswinklmann/imaging-sorting-integration/blob/eab153f2ad5d163ac333f1d7833b5add50adb38a/scripts/simulationSettings.cfg)和[模拟器的 CMOS 分支](https://github.com/caps-tum/neutral-atom-imaging-simulation/blob/c7e2ab25dd763fb16c3881ffe38c124363991f1c/src/createSampleImage.c#L229-L232)。成像器按像素采样暗电流，再和杂散光一起乘秒数。取均值得 b = 0.216t。论文理论公式只写了 b。将配置中的 0.016 作为每帧固定量，另加 0.2t 的杂散光，5 ms 的方差为 24.91232。按标称毫秒数算，方差虽都接近原表，残差随曝光增长。
3. 再查第 IV 节的光子换算。实测斜率约为每秒 2,881 个光电子，理论收集速率为 R = 28,000 × 0.86 × (1−√(1−0.65²))/2 ≈ 2,890.39214。给定原表横轴 k，用 t = k/R 算背景。保持所有参数不变，残差落到半个末位内。这个时间换算是检查过标称时间的残差后提出的，不能证明作者使用了同一实现。

## 按原方程比较

按图 3 的三种邻域分别计算空位与占据。用[已存 81×81 点扩散函数](results/detection-threshold-20261215/frames.npz)构造 101×101 像素、间距 20 的 5×5 阵列。沿用[逐像素 Poisson 与高斯卷积](scripts/atom_fisher.py)，0.1 ADU 网格，增益 0.11 和读出标准差 4。对 25 个待估振幅构建 Fisher 矩阵，解线性方程取逆矩阵中央对角元。按原文等先验在两类高斯密度交点中选总错误率最小者。无训练或拟合。图 4 按全部 12 档比较，图 5 按横轴内 8 档和 0.19925 PDF 点半线宽比较。

| 背景项与时间 | 图 4 最大相对差 | 差值不超过 0.005 | 图 5 通过 | 最大偏差（PDF 点） |
|---|---:|---:|---:|---:|
| 两项均按速率，标称时间 | 72.667% | 0/72 | 0/48 | 37.959 |
| 固定项加杂散光，标称时间 | 0.09746% | 11/72 | 48/48 | 0.04703 |
| 两项均按速率，剂量换算 | 72.697% | 0/72 | 0/48 | 38.062 |
| 固定项加杂散光，剂量换算 | 0.01793% | 72/72 | 48/48 | 0.03195 |

取部分邻位有原子的情况，20 ms 对应 k = 57.627。下表为固定背景和剂量换算结果，差值为仿真减原表。

| 指标 | 论文源表 | 本次 | 差值 |
|---|---:|---:|---:|
| 空位方差 | 49.95 | 49.945844 | −0.004156 |
| 占据方差 | 190.44 | 190.436479 | −0.003521 |
| 误报率 | 0.00175 | 0.00175205 | +0.00000205 |
| 漏报率 | 0.00367 | 0.00367363 | +0.00000363 |

主比较用 10⁻⁸ 的截断量。程序用 Poisson 尾分位数取有限区间，原文还提到单项概率阈值，两者边界可能不同。1,536 点对数网格的 384 个中点上，插值最大相对差为 6.10×10⁻⁵。收紧到 10⁻¹² 后降至 4.57×10⁻⁹。方差和错误率仍分别为 72/72、48/48，图框外 50 ms 的 6 个数也通过。固定背景作为理论计算假设，没有把它替换进图像生成器。图 11 的粒子位置、原始相机配置和阈值程序仍需核对。

## 复跑

在 imaging-readout 目录使用 Python 3.11、NumPy 1.26.4、SciPy 1.12.0、threadpoolctl 3.6.0。绘图另需 Matplotlib。图中间行阴影表示方差差值 ±0.005。

~~~sh
out=replay/detection-background
python3 -B scripts/detection_background.py --output "$out/metrics.json"
python3 -B -m unittest discover -s tests -p test_detection_background.py
python3 -B scripts/plot_detection_background.py "$out"
~~~

[计算](scripts/detection_background.py) · [绘图](scripts/plot_detection_background.py) · [测试](tests/test_detection_background.py) · [运行记录](results/detection-background-20261216/run.json)
