# Colmenarez 补图 S4 的剩余偏差与匹配图边权

**仅换边顺序未改变任何一次预测。** 改用分解图的权重，旋转 ME 码距 11、索引 5 从 177 次错误降到 170 次，仍超过原图容差。相邻两点仍在容差内。保持[全图已核对的 361/362](COLMENAREZ_S4_REPEAT_COMPARISON.md)，未改变作者方法的判定。

## 同一批探测结果上的比较

[正式版补图第 4 页](https://static-content.springer.com/esm/art%3A10.1038%2Fs41534-026-01362-4/MediaObjects/41534_2026_1362_MOESM1_ESM.pdf#page=4)的 ME 基线重复绘制，以下按[预印本源图](results/colmenarez-plus-20261215/reference.csv)标定，正式版各标记取最大绝对差后判定相同。单位为每百万次逻辑错误数，差值是本地减原图。各行的四个解码器共用电路和每一次探测结果，分母只计一次。

| 物理错误率 | 次数 | 原图 | 未分解 | 差值 | 分解 | 差值 | 允许差 | 改对 / 改错（次） |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00517947 | 6,000 万 | 1.4000 | 2.9500 | +1.5500 | 2.8333 | +1.4334 | 1.2151 | 13 / 6 |
| 0.00719686 | 1,000 万 | 17.6006 | 16.9000 | −0.7006 | 17.6000 | −0.0006 | 5.6624 | 6 / 13 |
| 0.01000000 | 1,000 万 | 111.6056 | 116.8000 | +5.1944 | 116.5000 | +4.8944 | 14.4014 | 28 / 25 |

[原文与版本](COLMENAREZ_MIRROR_COMPARISON.md) · [事先约定](results/colmenarez-dem-20261218/protocol.md) · [四种组合逐项值](results/colmenarez-dem-20261218/comparison.csv) · [分组计数](results/colmenarez-dem-20261218/paired.json) · [汇总](results/colmenarez-dem-20261218/metrics.json)

用 Stim、PyMatching 读取 [v1](https://doi.org/10.5281/zenodo.18014961) 加态 ME 电路。保留探测事件、逻辑真值和测量顺序，分别用作者示例的未分解探测器错误模型和可选分解模型构图。两图各 161 条边，端点与逻辑标记逐条相同。三点各有 22 条边的权重改变超过 10⁻¹²，最大变化约 0.693。分别按两套顺序和权重交叉重建图。按每次逻辑失败与否编码为四位，低位到高位依次为作者原图、仅换顺序、仅换权重、全部更换。八个种子中只有 0、3、12、15 四种模式有质量，因此在这批输入上，两套权重下换顺序都无效。仅比较总错误数会掩盖方向相反的变化。

本次重放 8,000 万次已有样本。旧主结果逐点恢复为 177、169、1168 次错误。分解只是诊断，作者公开示例明确使用未分解模型。没有确认作者最终作图版本、试次分母或原始计数，不能用替代模型更新达标数。

## 复跑

在 qec 目录用 Python 3.11 重算分组记录。测试另用 NumPy。最后一条从上述压缩包按固定种子重放，使用 NumPy 1.26.4、Stim 1.16.0、PyMatching 2.4.0，库版本或处理器指令集不同可能影响随机流。原始压缩包放在 `.upstream/zenodo-18014961/surface_code_encodings.zip`，也可用 `--archive` 指定。原始作者包不随库分发。

```sh
python3 -B scripts/colmenarez_dem.py --output replay/dem/metrics.json
python3 -B -m unittest discover -s tests -p test_colmenarez_dem.py
python3 -B scripts/colmenarez_dem.py --sample --workers 4 --output replay/dem-new/metrics.json
```
