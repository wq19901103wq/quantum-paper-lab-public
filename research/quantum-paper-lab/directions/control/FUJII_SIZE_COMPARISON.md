# 量子储备池从 2 个自旋增到 7 个，容量如何变化？

[原文图 8](https://arxiv.org/pdf/1602.08159v2#page=11)中，短时记忆的 48 条曲线都显示 7 自旋容量高于 2 自旋。本次仿真的 48 条曲线也都如此，但逐条比较数值，只有 **29/48 条短时记忆曲线达标**。奇偶校验的 **260 个可读点全部偏高**，其中 24 个仍在允许范围内，整线为 0/48。

![图 8 各点的偏差除以容差。红色偏高，蓝色偏低，黑点表示达标，灰色为没有原图读数的位置。](results/fujii-size-20261215/comparison.png)

[模型、预算和判定规则](results/fujii-size-20261215/protocol.md) · [原图坐标](results/fujii-size-20261215/reference.csv) · [逐点差值](results/fujii-size-20261215/comparison.csv) · [各曲线的判定](results/fujii-size-20261215/metrics.json)

## 对照 12 个面板

沿用[图 5 中栏](FUJII_MIDDLE_COMPARISON.md)的全连接模型。每组平均 20 个独立随机系统，同一系统共享输入与不同时间间隔的耦合。五自旋沿用此前的 20 个系统，另外五种尺寸新增 100 个系统。每个系统都计算 8 个时间间隔、6 个虚节点数和两种容量。

V 为每步的虚节点数。每条线在固定的 V 和 τΔ 下比较六个尺寸。表中点数的分母仅包含能读出均值和标准差的位置，缺点的曲线不判为整线通过。

| V | 短时记忆达标点 | 达标线 | 奇偶校验达标点 | 达标线 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 36/48 | 3/8 | 0/27 | 0/8 |
| 2 | 47/48 | 7/8 | 0/45 | 0/8 |
| 5 | 47/48 | 6/8 | 0/46 | 0/8 |
| 10 | 47/48 | 5/8 | 8/47 | 0/8 |
| 25 | 46/48 | 4/8 | 9/47 | 0/8 |
| 50 | 42/48 | 4/8 | 7/48 | 0/8 |
| 合计 | 265/288 | 29/48 | 24/260 | 0/48 |

下表取两种容量各自绝对差最大的点。差值为仿真减原图。STM 为短时记忆，PC 为奇偶校验。判定使用未舍入数据。

| 指标 | N | V | τΔ | 原图 | 仿真 | 差值 | 允许差 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| STM | 6 | 50 | 1 | 16.59054 | 23.03049 | +6.43996 | 6.42809 |
| PC | 7 | 1 | 128 | 0.00000 | 2.11134 | +2.11134 | 0.42679 |

原图和仿真都支持短时记忆在两个端点间增长。若进一步要求每次增加一个自旋时均值都不下降，原图读数有 39 条符合，仿真为 16 条。这是对均值的直接计数，微小波动也计入，不能推断每一处下降都有统计意义。

## 奇偶校验的偏差来自哪里

奇偶校验按正文包含当前输入。在同一组读出上去掉 d=0 项，260 个可读点的均方根误差从 1.10188 降至 0.30452。V=1 时仍为 0.65741。与[开链模型图 6](FUJII_CHAIN_COMPARISON.md)一样，这可以解释一部分偏移。原文没有提供作图代码，保留含 d=0 的主结果。

原图部分线段省略了共线顶点。读图程序用每个方形标记的中心配对误差棒，跳过只用于绘制图例的放大副本。28 个位置没有可配对的标记，保留仿真并将原值留空。每个尺寸首个系统的 8 个时间间隔与完整密度矩阵短轨迹核对，48 次读出的最大绝对差为 1.44×10⁻¹³ 以内。全部样本的最大迹漂移为 5.30×10⁻¹² 以内。

## 复算

在 control 目录中用 Python 3.11 标准库从归档算表。绘图另用 Matplotlib 和 NumPy。重新读图需要 Poppler 26.06 和原论文 PDF。

```sh
src=results/fujii-size-20261215
out=replay/fujii-size
python3 -B scripts/fujii_size.py --reference "$src/reference.csv" --output "$out/metrics.json"
python3 -B scripts/plot_fujii_size.py "$out/comparison.csv" "$out/comparison.png"
python3 -B scripts/read_fujii_size.py "$PDF" "$out/reference.csv"
cmp "$src/reference.csv" "$out/reference.csv"
```

重做五个新增尺寸的仿真用 Python 3.11.15、NumPy 1.26.4 和 SciPy 1.12.0。基础种子 160208159 和实例序号共同生成耦合与输入两个随机流。按尺寸保存进度，复跑时可读取同目录已完成的尺寸。全新仿真请用空输出目录。

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
python3 -B scripts/fujii_size.py --simulate --workers 4 --reference results/fujii-size-20261215/reference.csv --output replay/new-size/metrics.json
python3 -B -m unittest discover -s tests -p 'test_fujii_size.py'
```

[全部实例](results/fujii-size-20261215/trials.json) · [运行记录](results/fujii-size-20261215/run.json) · [仿真](scripts/fujii_size.py) · [读图](scripts/read_fujii_size.py) · [绘图](scripts/plot_fujii_size.py) · [测试](tests/test_fujii_size.py)
