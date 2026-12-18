# Birnbaum 补充图 1 黑色 zz 双峰的峰高与宽度

范围是 Nature 436 (2005) 补充材料第 2 页图 1 黑色 zz 透射曲线。原文仅给图，没有峰高、峰位或半高宽数值；以下均为本地读图量，不是作者报告值。条件与复跑方式见[协议](results/birnbaum-width-20261218/protocol.md)，结果归档目录为[results/birnbaum-width-20261218/](results/birnbaum-width-20261218/)。详见[逐项差值](results/birnbaum-width-20261218/comparison.csv)和[扰动后的峰与交点](results/birnbaum-width-20261218/metrics.json)。

## 原图读数与固定模型参照

| 指标 | 原图左峰 | 本次左峰 | 差值 | 原图右峰 | 本次右峰 | 差值 |
|---|---:|---:|---:|---:|---:|---:|
| 峰高 T | 0.058914177 | 0.059564240 | +0.000650063 | 0.059975378 | 0.059993705 | +0.000018327 |
| 峰位 x | −1.003012978 | −1.003012978 | 0 | 1.000026264 | 1.000026264 | 0 |
| FWHM x | 0.041626321 | 0.041165690 | −0.000460630 | 0.041010808 | 0.040832368 | −0.000178441 |

半高交点分别由运行生成的 comparison.csv 提供；原文没有对应数字。x 是原图无量纲失谐，T 和峰高无量纲，FWHM 用 x 单位。T 半线宽为 0.0003940859616795514，不能拿来直接比较 x 宽度差。

344 个原图顶点合并同横坐标后得到 330 个节点，峰距均为 2.003039242，差为 0。本次在相邻节点间连线，不区分虚线空隙。这是为估算半高宽采用的本地插值，与[原图逐点对照](BIRNBAUM_ZZ_COMPARISON.md)分开。

仅考虑每个纵坐标 ±0.000394086，左、右半高宽的保守范围分别为 [0.0388273, 0.0438576] 和 [0.0378317, 0.0438576]。区间覆盖本身不足以说明能达到目标。为直接检验宽度，在每侧把超过原峰高 75% 的点抬高 δ，把高于 25% 且不超过 75% 的点降低 δ，其余点不动。用 δ=0.000195445 和 0.0000813010 分别调整左、右峰，按未舍入 δ 重算，两宽度与本地稳态的差均小于 10⁻¹⁴。

这个构造只匹配宽度。左峰高即使取原图上界也只有 0.059308263，仍低于本地的 0.059564240，右峰高差在半线宽内。不能同时用读图误差解释全部差异。全图原判定保持透射 317/344、关联 386/386。

复跑目录为 research/quantum-paper-lab/directions/control：

```sh
python3 -B scripts/birnbaum_width.py --output "$TMPDIR/birnbaum-width/metrics.json"
python3 -B -m unittest discover -s tests -p test_birnbaum_width.py
```

脚本从 results/birnbaum-zz-20261215/comparison.csv 读数，将 comparison.csv 与 JSON 写到同一输出目录。输入文件名：results/birnbaum-zz-20261215/comparison.csv。复用 scripts/birnbaum_blockade.py、scripts/read_birnbaum_figures.py；不重求解。

原文及代码检索记录见 BIRNBAUM_IDEAL_COMPARISON.md、BIRNBAUM_ZZ_COMPARISON.md；相关诊断见 BIRNBAUM_CALIBRATION_COMPARISON.md 和 BIRNBAUM_QUANTIZATION_COMPARISON.md。
