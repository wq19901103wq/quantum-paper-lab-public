# Bennett 等图 1 的折线和对数轴边界

按原图内点横坐标推断作图网格，**114 个顶点和 110 个相邻顶点中点都在原线条半宽内**。仅用 E 的横坐标间距生成另一套网格时，D₀ 有 4 个顶点超差。作者的采样与连线程序尚未确认，保留[直接模型](BBPSSW_COMPARISON.md)的 113/114 和部分复现结论。

[Bennett 等 v2 第 5 页图 1](https://arxiv.org/pdf/quant-ph/9511027v2#page=5) · [勘误](https://doi.org/10.1103/PhysRevLett.78.2031) · [预先约定](results/bbpssw-20261214/protocol.md) · [源图顶点](results/bbpssw-20261214/vertices.csv) · [前次网格比较](BBPSSW_GRID_COMPARISON.md)

## 两个不同的交点

纵轴反变换为 10^(3y/0.618034−3)。初稿把 y=0 当作零产率，代回坐标式发现图框底边对应产率 0.001。对 Werner 态的单态占比 F，另外三个 Bell 分量各为 (1−F)/3。直接 breeding 的净率为 1−S，S 是以 2 为底的四项熵。分别二分求出两处交点，横坐标为 log₅[(F−0.5)/0.1]。

| 量 | 原文 | 本次 | 差值 |
|---|---:|---:|---:|
| 正文零净率阈值 F | 0.8107 | 0.81071038 | +0.00001038 |
| D₀ 在图框底边的 x | 0.704381 | 0.70494429 | +0.00056329 |
| 该交点对应的 F | 由图上 x 反算约 0.810700 | 0.81098176 | +0.000282 |

正文四位小数的阈值换算得 x=0.70438109，恰好接近原图起点。按物理模型求底边交点的差值小于半线宽 0.002，大于坐标末位的一半 0.000005。不能据此断定作者采用了哪种裁切方法。

## 比较方法和限制

沿用[原代码检索和密度矩阵仿真](BBPSSW_COMPARISON.md)及 [Bell 分量递推](scripts/bbpssw_grid.py)。比较 D₀、标准递推 Dᴿ、保留不同误差分量的 Bₓ 递推 Dᴹ 和形成纠缠上界 E。递推从零轮开始最大化累计存留率乘终段净率，平局取最早轮。后续产率上界不超过最佳值时停止，64 轮只作报错保护。无训练。逐点与[四比特矩阵结果](results/bbpssw-20261214/figure1.csv)对比，产率最大差 8.88×10⁻¹⁶，切换轮次全部一致。原公式 101 个采样点的判定不变。

- 由 E 内点横坐标的舍入区间推得 F 步长 49/2400，从 1 开始取 25 个粗网格点。各曲线内部横坐标用最粗的相符二分层级恢复，至多 12 层。只从模型计算纵坐标。连接有限对数坐标并裁切到图框。D₀ 跨过无对数值区时，从净率 0.001 的交点起画。
- 沿横、纵任一方向检验半线宽，另查两坐标同时满足末位舍入的情况。连续模型原先漏掉 Dᴹ 左端，前次折线漏掉 D₀ 下端。本次两端均满足半线宽，严格舍入仍有 D₀ 下端一处偏差，合计 113/114。中点检查只覆盖相邻顶点的中点。
- 另作独立比较，只借用 E 的步长，完全可见的每个粗区间等分 256 段，保留跨边界的粗弦。114 个顶点中 110 个通过半线宽，未通过的四个都在 D₀ 底边附近，详见逐点表的 uniform_visual 列。两套网格分别报告。

在 qec 目录使用 Python 标准库复跑。

```sh
python3 -B scripts/bbpssw_segments.py --output results/bbpssw-segments-20261215/metrics.json
python3 -B -m unittest discover -s tests -p test_bbpssw_segments.py
```

[脚本](scripts/bbpssw_segments.py) · [测试](tests/test_bbpssw_segments.py) · [逐点表](results/bbpssw-segments-20261215/comparison.csv) · [汇总](results/bbpssw-segments-20261215/metrics.json) · [运行记录](results/bbpssw-segments-20261215/run.json)
