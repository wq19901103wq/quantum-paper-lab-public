# 表 1 的同费用解对照

固定历史方阵 60 个初态和平方距离和最优值，搜索同费用中的最短瓶颈。每个初态从几何瓶颈到原解最长边二分，比较最小可行整数平方半径与其前一档，不固定已占据目标。4 μm 格距，每帧 0.5 μm，逐例向上取整。无训练或筛样。主指标为三组 dmax 和 T 均值与 TDH 表值之差，沿用半个末位容差 0.005 μm 和 0.05。作者初态与实际费用定义尚未确定。

在 rearrangement 目录用 Python 3.11 标准库运行。

```sh
python3 -B scripts/mmh_ties.py --outdir replay/mmh-ties
python3 -B -m unittest discover -s tests -p test_mmh_ties.py
```

[原文、比较与算法](../../MMH_TIES_COMPARISON.md)
