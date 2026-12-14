# Moon 等图 5 的随机搜索基线

**每种方法各 2,500 次。随机搜索有 163 次进入末阶段，完整策略有 249 次，相差 3.44 个百分点。**

[计算约定](results/moon-random-20261215/protocol.md) · [逐项对照](results/moon-random-20261215/comparison.csv) · [完整指标](results/moon-random-20261215/metrics.json) · [运行记录](results/moon-random-20261215/run.json) · [程序](scripts/moon_random.py) · [测试](tests/test_moon_random.py)

## 对照条件

按[正式版图 5 与 Device tuning](https://www.nature.com/articles/s41467-020-17835-9#Fig5)的随机基线，在整个栅压空间均匀抽点并保留峰筛选。采用[作者 AutoDot v1.0.1 的三维演示配置](https://github.com/oxquantum-repo/AutoDot/blob/34e0fcc6ddc2da39b65a2fe16065ffa5b278c6f7/mock_device_demo_config.json)，沿用[已有完整策略](MOON_SIMULATION_COMPARISON.md)的 5 轮和每轮 500 次，种子 424242–424246。各轮重置历史，不训练、不择优。两算法随机数调用顺序不同，同轮不作逐点配对。

每次用 Python Random 分别从 −2000 至 0 mV 均匀抽取三个坐标，跳过夹断搜索。后两个坐标都在开区间 (−1000, 0) 才过峰，理论概率 1/4。分数为 100 除以到 (−500, −250) 的欧氏距离。仅当整轮第一次调查就过峰时，沿用默认停止。此后即使先前全部未过峰，也启用动态门限。先前过峰分数不超过 10 个时门限为 0.001，超过后取 0.001 和历史 85% 线性分位数中的大者。分数不低于门限即进入末阶段。逐次决策与计数须完全一致。

本地比较末阶段次数及占 2,500 次调查的比例。论文主指标为三人盲评成功图数与估计耗时，演示模型没有对应图像，不定义两者之间的容差或数值差。

[上游调查循环](https://github.com/oxquantum-repo/AutoDot/blob/34e0fcc6ddc2da39b65a2fe16065ffa5b278c6f7/Investigation/Investigation_factory.py#L61-L99)按调查次数启用动态判定，过峰与打分采用[演示器判据](https://github.com/oxquantum-repo/AutoDot/blob/34e0fcc6ddc2da39b65a2fe16065ffa5b278c6f7/Investigation/condition_functions.py#L15-L45)。完整策略保留布朗采样、条件高斯过程、剪枝和夹断搜索。随机基线直接从调查阶段开始，无法对应真实器件的噪声和延时。可查[每次抽取的三维栅压与判定](results/moon-random-20261215/trials.csv)。

## 同一演示器上的次数

| 轮次 | 随机搜索过峰 | 随机进入末阶段 | 完整策略进入末阶段 | 完整减随机 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 139 | 27 | 45 | +18 |
| 2 | 118 | 26 | 42 | +16 |
| 3 | 136 | 38 | 58 | +20 |
| 4 | 145 | 38 | 50 | +12 |
| 5 | 138 | 34 | 54 | +20 |
| 合计 | 676 | 163 | 249 | +86 |

随机搜索过峰 676/2,500（27.04%），比理论 25% 高 2.04 个百分点。进入末阶段的比例为 6.52%，完整策略为 9.96%。初版令每轮首次过峰都停在第二阶段。检查上游循环后，改为仅在没有任何调查历史时停下。第 1、2、3、5 轮各纠正一次。

## 论文的器件数据

按[补表 1 第 4 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-020-17835-9/MediaObjects/41467_2020_17835_MOESM1_ESM.pdf#page=4)，完整策略五轮中，三位评阅者在器件 1 各认出 28、37、33 张双量子点图，器件 2 各为 9、26、21 张。折合每轮平均 6.53 和 3.73 张。图 5 两台器件找到双量子点所需时间的后验中位数为 2.8 和 1.1 小时。演示器只给出两轴坐标，无法计算上述两项。两种方法进入末阶段的次数之差不能说明成功率或耗时改善了多少。

## 复算

从本方向目录执行。使用 Python 3.11.15，输出到新目录。

```sh
python3 -B scripts/moon_random.py --output results/moon-random-replay/metrics.json
python3 -B -m unittest discover -s tests -p test_moon_random.py
```
