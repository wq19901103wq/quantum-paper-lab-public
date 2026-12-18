# Zen 图 9b 与图 21 拟合系数对照协议

## 对象、来源与判据

对象为 Zen 等，*Quantum Circuit Discovery for Fault-Tolerant Logical State Preparation with Reinforcement Learning*, PRX 15, 041012 (2025)，正式版图 9b（第 14 页）与图 21（第 31 页）。固定原文数值：图 9b 标注 flag `2.98p²`、稳定子测量 `15.1p²`；图 21a、b 九比特图例分别给出 all/grid 接受率指数系数 `3.42/8.22` 和条件错误率二次系数 `3.97/2.98`，见[原图系数](../../ZEN_FITS_COMPARISON.md)，电路取自 `references/zen-fig21-surface.json`。正式版 PDF 指纹、作者图文件指纹及固定作者仓库提交 `849341f5d7cf9051a721f5beb3bb4a6618e43e2a` 的既有检索记录沿用对应报告；本批离线，不联网。

图 9b 比较图 8e 的网格 flag 制备与图 9a 的稳定子测量。图 21 比较附录 M 的全连接和二维网格布局，网格可沿用图 8e 及作者两种候选门序。两图的网格 flag 错误率系数相同，另一条基线不同。这里只对图 9b 的两个系数做联合权重检验。

## 复跑与实际输入

在 `research/quantum-paper-lab/directions/qec/` 使用 Python 3 标准库：

```sh
python3 -B scripts/zen_coefficients.py --output results/zen-coefficients-20261218/metrics.json
python3 -B -m unittest discover -s tests -p test_zen_coefficients.py
```

程序实际读取的全部数据文件（均相对 qec）：

- `results/zen-curve-classes-20261218/metrics.json`
- `results/zen-joint-recovery-20261218/metrics.json`
- `references/zen-fig9.json`
- `references/zen-table1.json`
- `references/zen-fig21-surface.json`

实现复用 `scripts/zen_curve_classes.py`、`scripts/zen_fault_orders.py` 和 `scripts/zen_orders.py` 的整数计数、电路构造及权重函数；不另造噪声模型或恢复规则。输出为 `metrics.json` 和精简 `comparison.csv`。
