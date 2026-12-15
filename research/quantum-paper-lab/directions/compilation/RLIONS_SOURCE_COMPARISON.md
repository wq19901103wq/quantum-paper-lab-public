# RLIonS 图 6 的缺失顶点与三幅图的区间复算

**图 6 的 24 个均值和 48 个区间端点全部达标。** 其中 X 型 42 比特下界，原图每门 7.345034 步，本次 7.344964 步，相差 −0.000069 步。图 4 和图 5 合计仍有 5 个端点超差。

## 找回原始端点

[上次提取](RLIONS_BANDS_COMPARISON.md)把整篇 PDF 转成 SVG 后，图 6 阴影的一段长边只留下两个顶点。在 [v1 源包](https://arxiv.org/src/2605.22463v1)按[作者脚本](https://github.com/m-schier/rlions/blob/61cc190395ff237ec31de9d72a8d596ee711270a/eval_plot_qv.py#L261)的文件名查到 figures/qv-full-comparison-ablation_x-rel-line.pdf。直接读取压缩流中蓝色填充路径，第十个下界顶点仍为 (368.990447,142.236409)。纵轴 3 和 10 的网格线在 37.205673 和 206.413835，线性换算得到 7.345033616。无需在两个相邻规模间插值。另两图按同一办法重读，167 个重叠端点最大变化 0.00022147，均低于各自容差。

沿用[已验证的编译动作和启发式基线](RLIONS_QV_COMPARISON.md)。6 到 50 比特每隔 4 比特一档，每档 100 题，图 4 除以同档启发式的平均时长，图 5 和 6 除以同档平均双比特门数。按[作者锁定的版本](https://github.com/m-schier/rlions/blob/61cc190395ff237ec31de9d72a8d596ee711270a/requirements.txt)回查 [seaborn 0.13.2 的 lineplot](https://github.com/mwaskom/seaborn/blob/v0.13.2/seaborn/relational.py#L477)，入口传入的重抽次数为 1,000，底层函数单独调用的默认次数为 10,000。用同一随机流调用[公开重抽函数](https://github.com/mwaskom/seaborn/blob/v0.13.2/seaborn/algorithms.py)，84,000 个均值逐个一致。原文没有指定种子。

## [论文第 10–12 页](https://arxiv.org/pdf/2605.22463v1#page=10)与本次结果

[原约定](results/rlions-source-20261216/protocol.md)按图号与规模推进同一随机流，固定种子 20261216。上一版三个超差的记录保留。本次没有挑选更接近原图的随机种子。

| 图 | 均值 | 重抽 1,000 次的端点 | 经验分布卷积的端点 | 原容差 |
|---|---:|---:|---:|---:|
| 4 | 24/24 | 44/48 | 47/48 | 0.001 |
| 5 | 36/36 | 71/72 | 72/72 | 0.01 |
| 6 | 24/24 | 48/48 | 48/48 | 0.01 |

| 重抽超差的端点 | 原图 | 本次 | 差值 |
|---|---:|---:|---:|
| 图 4 X 型 6 比特下界 | 0.817204 | 0.814294 | −0.002910 |
| 图 4 X 型 6 比特上界 | 0.860727 | 0.862097 | +0.001370 |
| 图 4 启发式 6 比特下界 | 0.972350 | 0.968924 | −0.003426 |
| 图 4 启发式 18 比特下界 | 0.992634 | 0.991422 | −0.001212 |
| 图 5 Q 型容量 3、6 比特上界 | 3.552159 | 3.564788 | +0.012629 |

时长为四分之一步的整数倍。把单次经验分布的生成多项式取 100 次幂，用足够长的快速傅里叶变换求系数，就得到有放回抽 100 题的总时长分布。取累积概率首次达到 2.5% 和 97.5% 的值，按同一分母归一。这样去掉有限重抽次数的波动后，图 4 X 型 6 比特下界仍为 0.814985，相差 −0.002219。卷积为补充计算。作者的种子和训练权重未确认，等时搜索预算与表 II 的差异仍在，整篇保持部分复现。

## 复跑

在 compilation 目录用 Python 3.11、NumPy 1.26.4。最后一条命令另需 seaborn 0.13.2、pandas 2.2.3 及 Matplotlib。归档已含原始读数，前四行仅在重读图形时需要。

```sh
mkdir -p replay/rlions-source
curl -fsSL https://arxiv.org/src/2605.22463v1 -o replay/rlions-source/source.tar.gz
python3 -B scripts/read_rlions_source.py replay/rlions-source/source.tar.gz replay/rlions-source/reference.json
cmp replay/rlions-source/reference.json results/rlions-source-20261216/reference.json
python3 -B scripts/rlions_source.py --output replay/rlions-source/metrics.json
python3 -B -m unittest discover -s tests -p test_rlions_source.py
python3 -B scripts/rlions_source.py --check-seaborn --output replay/seaborn/metrics.json
```

[读取原图](scripts/read_rlions_source.py) · [原图端点](results/rlions-source-20261216/reference.json) · [复算](scripts/rlions_source.py) · [测试](tests/test_rlions_source.py) · [逐项对照](results/rlions-source-20261216/comparison.csv) · [结果](results/rlions-source-20261216/metrics.json) · [运行记录](results/rlions-source-20261216/run.json)
