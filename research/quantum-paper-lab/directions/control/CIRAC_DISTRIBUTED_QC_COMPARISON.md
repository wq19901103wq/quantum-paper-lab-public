# Cirac、Ekert、Huelga 与 Macchiavello：噪声信道上的分布式量子计算

**部分复现**　X=100、1000 时连续交点为 10.8165、92.7174，最小整数规模 11、93。

纯化区间采用本地代表参数。v2 图 3 的退相位比较未对齐，原协议所列图 4 未在该版定位。

## 原文和比较范围

[Distributed Quantum Computation over Noisy Channels](https://arxiv.org/abs/quant-ph/9803017)，Physical Review A 59, 4249 (1999)，arXiv:quant-ph/9803017v2。式 (1)–(27)、图 2–4。

原文目标包括式 (1)–(27) 成本比、图 2 阈值、图 3 纯化区间与退相位影响。

分布式计算成本交点和退相位算例。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/cirac-distributed-qc-20261220/protocol.md)。

[本次图](results/cirac-distributed-qc-20261220/comparison.png) · [逐项数据](results/cirac-distributed-qc-20261220/comparison.csv) · [计算结果](results/cirac-distributed-qc-20261220/metrics.json) · [运行记录](results/cirac-distributed-qc-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/cirac_distributed_qc.py)及[测试](tests/test_cirac_distributed_qc.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/cirac_distributed_qc.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_cirac_distributed_qc.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/CIRAC_DISTRIBUTED_QC_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/cirac-distributed-qc-20261220/metrics.json)用于追溯，旧结论已由本页更新。
