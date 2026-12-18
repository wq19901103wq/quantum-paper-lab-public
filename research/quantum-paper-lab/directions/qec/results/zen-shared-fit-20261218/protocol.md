# Zen 图 21a/21b 联合拟合协议

## 固定对象与判断规则

论文固定为 Zen 等，*Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning*, PRX 15, 041012 (2025) 正式版。图 9b 在第 14 页，图 21 在第 31 页。原文主指标是接受概率 A 与接受条件下逻辑错误率 Q；本次关注图 21a 网格标注的 `A≈exp(−8.22p)` 和图 21b/图 9b 网格共用的 `Q≈2.98p²`。图 9b 另一条稳定子测量基线为 15.1，明确不是图 21a 的全连接基线。

固定门序至少包括图 8e 印刷网格线路、作者仓库提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a` 的 `9_0.stim` 和 `9_5.stim`。印刷 8e 由 `references/zen-fig9.json` 构造；作者门序的精确整数路径沿用 `results/zen-surface-layouts-20261216/metrics.json`。正式版 PDF、作者代码及可复用实现检索范围沿用 [ZEN_GRID_COMPARISON.md](../../ZEN_GRID_COMPARISON.md)、[ZEN_SURFACE_LAYOUTS_COMPARISON.md](../../ZEN_SURFACE_LAYOUTS_COMPARISON.md) 和 [ZEN_COEFFICIENTS_COMPARISON.md](../../ZEN_COEFFICIENTS_COMPARISON.md)，本轮离线。

物理模型沿正文式 (1)：每个 H/CX 门后独立施加均匀非恒等 Pauli 错误；全旗标零接受，按既定 Z 检查和固定恢复表计算逻辑错误。线路均为 4 个 H、16 个 CX；标签数为 `3^4·15^16`。预算固定为相同的 20 个 `p=10^(−3+2.5i/19)`，不采样、不训练、不择优。图例末位舍入区间取接受指数 `[8.215,8.225]`、C `[2.975,2.985]`。

每条线路分别在 20 个 p 点配对 `x=−ln(A)/p` 与 `y=Q/p²`，由同一个非负归一权重向量可得到的集合是这些配对点的凸包。检验该凸包是否与印刷舍入矩形相交。再将纵坐标替换为 `ln(Q/p²)`，检验目标矩形 `[8.215,8.225]×[ln 2.975, ln 2.985]`。两种坐标均不相交才排除该固定候选线路上的共同权重。禁止按相同 Q 合并线路：每条线路独立保留其 A、Q 配对及凸包。

## 复跑、依赖与输入

在 `research/quantum-paper-lab/directions/qec/` 执行：

```sh
python3 -B scripts/zen_shared_fit.py --output results/zen-shared-fit-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_shared_fit.py
```

Python 标准库，无第三方依赖。主脚本实际使用 `scripts/zen_fault_orders.py` 的线路计数与精确噪声权重函数，并读入 `references/zen-fig9.json`、`references/zen-table1.json`、`results/zen-surface-layouts-20261216/metrics.json`。协议参考的 `results/zen-grid-20261215/metrics.json` 是前序结果目录，不是本次程序输入。产物为本目录的 `metrics.json` 与 LF 换行 `comparison.csv`。测试文件：`tests/test_zen_shared_fit.py`。

## 既有候选的逐项核对

按同一对门序和恢复表对照图 21a、b。扩展候选来自 `results/zen-joint-recovery-20261218/metrics.json`，共 384 组。通过 `scripts/zen_orders.py`、`scripts/zen_curve_classes.py`、`scripts/zen_surface17_lookup.py` 构造，按未归一的两条计数多项式逐项相等分组。凸包判定后，另找三个点的重心坐标作回代示例，逐一检查权重非负、和为 1、回算值均在原区间内。
