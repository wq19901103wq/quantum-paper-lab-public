# Raussendorf、Browne 与 Briegel 簇态单向量子计算：稳定子、测量模拟通用门与持久性对照

**部分复现**　归一化后检查 384 个旋转和 Hadamard 门分支，最低保真度在数值精度内为 1。四比特链在指定 Z 测量后剩余并发度为 1。

尚缺步骤 3 的 π/2 相位门与最少局域测量数。

## 原文和比较范围

[Measurement-based quantum computation on cluster states](https://arxiv.org/abs/quant-ph/0301052)，Physical Review A 68, 022312 (2003)，arXiv:quant-ph/0301052v2。式 (1)–(8)、(25)–(31)、图 2。

原文目标包括簇态稳定子、单比特测量模拟通用门及副产物修正公式。

簇态稳定子与条件测量分支。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/raussendorf-cluster-qc-20261220/protocol.md)。

[本次图](results/raussendorf-cluster-qc-20261220/comparison.png) · [逐项数据](results/raussendorf-cluster-qc-20261220/comparison.csv) · [计算结果](results/raussendorf-cluster-qc-20261220/metrics.json) · [运行记录](results/raussendorf-cluster-qc-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/raussendorf_cluster_qc.py)及[测试](tests/test_raussendorf_cluster_qc.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/raussendorf_cluster_qc.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_raussendorf_cluster_qc.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/RAUSSENDORF_CLUSTER_QC_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/raussendorf-cluster-qc-20261220/metrics.json)用于追溯，旧结论已由本页更新。
