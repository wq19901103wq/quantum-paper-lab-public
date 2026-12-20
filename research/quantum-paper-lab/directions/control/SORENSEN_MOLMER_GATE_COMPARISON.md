# Sørensen 与 Mølmer 热运动离子纠缠门：密度矩阵、快门与保真度对照

**部分复现**　表 I 最大差 1.78×10⁻¹⁵ μs。图 7 峰值 0.923139，对原文 0.92 高 0.003139。

图 5(a) 的 1537 点和图 7 的 317 点全部保留，最大偏差 5.242 和 81.748 个 EPS 单位，均超过上限 5。

## 原文和比较范围

[Entanglement and quantum computation with ions in thermal motion](https://arxiv.org/abs/quant-ph/0002024)，Physical Review A 62, 022311 (2000)，arXiv:quant-ph/0002024。式 (fga)–(density)、式 (tid)、表 I、式 (fidelld)–(fidheatmany)、图 5(a) ours.eps 与图 7 ld.eps。

原文目标包括图 5(a) 弱场区四密度矩阵曲线，图 7 非 Lamb-Dicke 保真度曲线（峰值 0.92），表 I 门时间与式 (fidheat2) 加热公式。

热运动离子门的密度矩阵、表 I 和 EPS 全曲线。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/sorensen-molmer-gate-20261219/protocol.md)。

只比较峰高会掩盖峰两侧的位移。这里使用全部可提取点，以每张图的纵轴标定换算 EPS 单位。没有去掉偏差大的端点。

本地复跑读取[矢量原图坐标](results/sorensen-molmer-gate-20261219/reference.csv)。

[本次图](results/sorensen-molmer-gate-20261219/comparison.png) · [逐项数据](results/sorensen-molmer-gate-20261219/comparison.csv) · [计算结果](results/sorensen-molmer-gate-20261219/metrics.json) · [运行记录](results/sorensen-molmer-gate-20261219/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/sorensen_molmer_gate.py)及[测试](tests/test_sorensen_molmer_gate.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/sorensen_molmer_gate.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_sorensen_molmer_gate.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/SORENSEN_MOLMER_GATE_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/sorensen-molmer-gate-20261219/metrics.json)用于追溯，旧结论已由本页更新。
