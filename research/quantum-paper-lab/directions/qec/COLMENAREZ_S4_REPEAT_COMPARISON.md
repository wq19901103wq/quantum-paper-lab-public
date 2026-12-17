# Colmenarez 补图 S4，两个码距 7 的偏差随采样缩小

**两处各追加 5,000 万次后，新批和累计值都落在原容差内。** 把此前另外两处追样也计入，正式版和预印本均为 361/362。旋转 ME 码距 11 仍超差。另有 88 个条件无可读图值，整篇保持部分复现。

[正式版补图第 4 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41534-026-01362-4/MediaObjects/41534_2026_1362_MOESM1_ESM.pdf#page=4) · [原文模型和基线](COLMENAREZ_COMPARISON.md) · [检索与版本差别](COLMENAREZ_MIRROR_COMPARISON.md) · [事前约定](results/colmenarez-s4-repeat-20261217/protocol.md)

采用作者 [Zenodo v1](https://doi.org/10.5281/zenodo.18014961) 逻辑加态电路。制备后按基翻转，CX 后双比特退极化，末端理想读出，未分解的探测器错误模型交给 PyMatching。ME 是测量基线，UE 和 UEA 是两种幺正编码。没有改动复位噪声、训练或挑种子。

## 每百万次试验的逻辑错误数

原图列取[预印本源图](results/colmenarez-plus-20261215/reference.csv)。双批每项 500 万加 500 万次，追样各 5,000 万次，累计各 6,000 万次。表中差值为累计减原图。上两行是本轮追样，下两行只复用原始计数。

| 布局、方案、码距、索引 | 原图 | 双批 | 追样 | 累计 | 差值 | 允许差 |
|---|---:|---:|---:|---:|---:|---:|
| 旋转 UEA 7，4 | 40.9002 | 30.8000 | 35.6400 | 34.8333 | −6.0668 | 6.6298 |
| 非旋转 ME 7，3 | 2.0000 | 4.1000 | 3.0200 | 3.2000 | +1.2000 | 1.4531 |
| 旋转 UE 3，5 | 434.1017 | 458.6000 | 452.6600 | 453.6500 | +19.5483 | 22.1888 |
| 旋转 ME 11，5 | 1.4000 | 2.7000 | 3.0000 | 2.9500 | +1.5500 | 1.2151 |

旋转 UEA 的新批为 899+883 次错误，差 −5.2602，允许差 6.7228。非旋转 ME 为 86+65 次，差 +1.0200，允许差 1.4736。[原双批全网格](COLMENAREZ_SLICE_COMPARISON.md)仍为 360/362。新批只检查两个原先超差的位置，混合预算的 361/362 不能代替一次完整的独立重复。

Codex Astra 指出的关键区别在于，不同汇总的样本重叠。两批都减同一个原图读数，两次差值相关。若原图和本地分别有 N 和 n 次独立同率试验，两批残差的相关系数是 n/(N+n)。按[可能的千万次预算](COLMENAREZ_COUNTS_COMPARISON.md)和本地各 500 万次估算为 1/3。图值的实际分母仍未知。本次对照[正式版全部 487 个标记](results/colmenarez-mirror-20261215/s4.csv)，每组取差值绝对值最大者，仍用源图半棒和原容差，结论不变。

[另两处追样](results/colmenarez-highcount-20261216/metrics.json)中的 5,500 万次已含首批，合并只取新增次数。码距 11 是 17+10+150=177 次错误。此前按首批加追样得到 167/5,500 万，本次补齐第二批。它在双批中通过，追样后超差。有限采样能解释部分偏移，仍不能确认作图电路或统一修改噪声。[已有噪声敏感度分析](ASTRA_COLMENAREZ_REVIEW.md)保留。

## 复跑

在 directions/qec 下运行。前两条只需 Python 3.11。最后一条从作者压缩包重采样，需 NumPy 1.26.4、Stim 1.16.0、PyMatching 2.4.0。换指令集或版本可能改变固定种子的样本。

```sh
python3 -B scripts/colmenarez_s4_repeat.py --output replay/check/metrics.json
python3 -B -m unittest discover -s tests -p test_colmenarez_s4_repeat.py
.venv/bin/python -B scripts/colmenarez_s4_repeat.py --sample --archive surface_code_encodings.zip --output replay/fresh/metrics.json
```

[新批计数](results/colmenarez-s4-repeat-20261217/sampled.json) · [逐项差值](results/colmenarez-s4-repeat-20261217/comparison.csv) · [汇总](results/colmenarez-s4-repeat-20261217/metrics.json) · [版本与运行记录](results/colmenarez-s4-repeat-20261217/run.json)
