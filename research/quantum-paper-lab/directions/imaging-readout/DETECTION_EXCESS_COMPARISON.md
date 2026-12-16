# 占据方差的二次残差能否在原半线宽内解释

**七种方法都没有一种能在原图半线宽内同时容纳空位和占据两类。** 仅 `gn81` 的空位曲线本身可由共享常数项 `a` 拟合（最小倍数 0.841）；它的完整 `a+bt+ct²` 模型仍需原半线宽的 2.213 倍。其余方法连空位常数项都超过 1。所有方法的占据减空位差曲线在 2 倍原半线宽下也超过 1，因此没有“差分相容掩盖整体超差”的情形。

[Winklmann 等原文第 6–8 页](https://arxiv.org/pdf/2409.16856v1#page=6) · [输入对照表](results/detection-aperture-20261216/comparison.csv) · [固定协议](results/detection-excess-20261216/protocol.md) · [逐模型结果](results/detection-excess-20261216/comparison.csv) · [指标](results/detection-excess-20261216/metrics.json) · [运行记录](results/detection-excess-20261216/run.json)

## 来源、模型和单位

输入是 [DETECTION_APERTURE 对照表](results/detection-aperture-20261216/comparison.csv) 的全部 168 行，涵盖图 10 的 `gn81`、`gn_paper`，图 6 的 `roi2`、`roi`，图 7 的 `wiener3`、`wiener10`、`wiener35`；每种方法 12 档曝光（5–80 ms）、空位与占据两类。原表读数与半线宽容差沿用自 [Winklmann 等](https://arxiv.org/html/2409.16856v1) 图 6、7、10：0.19925 pt 的图形半线宽换算到 (pe)²，图 10 为 1.4321、图 6 为 1.9156、图 7 为 0.8314。它是读图几何误差范围，不是抽样置信区间。已有模拟与公开实现的发现路径是沿 [知识索引](../../catalog/knowledge.json)、[全尺寸对照](ATOM_DETECTION_COMPARISON.md) 与 [窗宽报告](DETECTION_APERTURE_COMPARISON.md) 追到固定版本：复用 [CAPS 光学和相机模拟器](https://github.com/caps-tum/neutral-atom-imaging-simulation/tree/c7e2ab25dd763fb16c3881ffe38c124363991f1c)、[集成配置](https://github.com/jonaswinklmann/imaging-sorting-integration/blob/eab153f2ad5d163ac333f1d7833b5add50adb38a/scripts/simulationSettings.cfg)与 Wei 状态重建（`a4cdc3b3`）；作者未公开完整 Gauss–Newton 程序。先看到占据方差 0/12 的行，再沿用本地全局拟合的两种窗口检验残差。图像为 50% 装载、每档 20 张校准加 100 张测试、每帧 1,600 位点；所有方差按既有方法换算至 2881 pe/s，不再改标度。

记残差 `d = simulated − source`（按原表，单位 pe²），曝光 `t` 用秒。检验三个嵌套模型：

- `A`：空位 `a`，占据 `a`；
- `AB`：空位 `a`，占据 `a + b t`；
- `ABC`：空位 `a`，占据 `a + b t + c t²`。

`a` 为两类共享的读出方差偏差（pe²），`b` 为占据额外线性项（pe²/s），`c` 为二次项（pe²/s²），均允许任意符号；若用毫秒，`b_ms=b/1000`、`c_ms=c/10⁶`。每个方法只有一条半线宽 `h`；最小容差倍数 `m = min_{参数} max_i |pred_i − d_i| / h`，`m≤1` 才算原半线宽内可行。计算在消去 `a` 后化成加权极差极小化，精确枚举折线交点；另算空位仅 `a` 的 `m_empty`，以及空位不达标时的差分 `d_O−d_E ≈ b t+c t²`（含零项、仅 `b t`、全二次项，容差取两曲线之和 `2h`）。

## 结果

括号内为 `m`；`ok` 表示 `m≤1`。完整三模型都未达标，差分列是 `ABC` 对应的 `2h` 最小倍数。

| 图/方法 | 空位仅 `a` | `A` | `AB` | `ABC` | 差分 `bt+ct²` |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 · gn81 | 0.841 | 31.224 | 5.321 | 2.213 | 1.405 |
| 10 · gn_paper | 8.484 | 38.788 | 11.882 | 8.484 | 1.251 |
| 6 · roi2 | 1.883 | 6.530 | 6.439 | 5.948 | 3.256 |
| 6 · roi | 1.264 | 3.078 | 2.724 | 2.472 | 1.477 |
| 7 · wiener3 | 2.695 | 7.118 | 6.302 | 5.726 | 3.559 |
| 7 · wiener10 | 2.906 | 6.642 | 6.143 | 5.696 | 3.526 |
| 7 · wiener35 | 2.188 | 5.877 | 5.834 | 5.629 | 2.760 |

81×81 窗口下 `gn81` 的空位在 70 ms 单点超原半线宽（11/12 点在原半线宽内），但常数 `a=−0.23747 pe²` 能把 12 档空位整体压到 0.841 倍半线宽，限制点是 70、80 ms；这区分了“单点残差超线宽”和“共享常数不可行”。它的全二次模型见证为 `a=1.21265 pe²`、`b=377.66 pe²/s`、`c=9274.45 pe²/s²`，限制点 `occupied@20/50` 与 `35/70` 交替达到 `±2.213h`（约 ±3.169 pe²），是该三参数模型的最小值见证，也说明原半线宽下无解。例如 20 ms 占据预测残差为 `a+b(0.02)+c(0.02)²=12.476 pe²`，实测残差 9.307，差 −3.169；35 ms 预测 25.792、实测 28.961，差 +3.169。41×41 窗口下 `gn_paper` 的三参数模型倍数等于空位单独的 8.484（占据项可调到不增加极值），差分也需 1.251 倍 `2h`，整体仍不可行。

## 适用条件与复跑

结论只针对这批既有 50% 装载模拟、7 种方法、12 档和原图半线宽；没有重新采样或重新拟合图像，也未计算统计置信区间。`m` 是几何线宽倍数，不是显著性水平；`a,b,c` 只是残差诊断见证，不解释为作者相机参数或物理机制。差分数值只有在两类各自约束同时满足时才代表整体相容，本表已分别报告空位和完整模型。

在 `directions/imaging-readout` 用 Python 3.11 标准库运行。

```sh
python3 -B scripts/detection_excess.py --output replay/detection-excess/metrics.json
python3 -B -m unittest discover -s tests -p test_detection_excess.py
```

第一条同时写入 [metrics.json](results/detection-excess-20261216/metrics.json) 与同目录 [comparison.csv](results/detection-excess-20261216/comparison.csv)；测试含常数/线性/二次独立算例、AB 区间独立核对及本归档回归。整篇论文状态不升级。
