# Cavalcanti、Jones、Wiseman 与 Reid：EPR 导引的实验判据

**部分复现**　式 (74) 按 (1+4n)/(4√(n(1+n))) 计算，n=1 得 0.883883。式 (64) 在 μ=0.65 的比值由 1.30 改为 0.919239。式 (57)、(66) 独立求根均为 0.577350。

普通导引理论界 μ=1/2 仍为引用值，图 2 的完整边界尚未独立对照。

## 原文和比较范围

[Experimental criteria for steering and the Einstein-Podolsky-Rosen paradox](https://arxiv.org/abs/0907.1109)，Physical Review A 80, 032112 (2009)，arXiv:0907.1109v2。式 (39)、(57)、(64)、(66)、(69)–(78)，图 2。

原文目标包括式 (39)、(57)、(64)、(66)、(69)–(78)，图 2。

EPR 导引的协方差边界和 Werner 阈值。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/cavalcanti-steering-criteria-20261220/protocol.md)。

[本次图](results/cavalcanti-steering-criteria-20261220/comparison.png) · [逐项数据](results/cavalcanti-steering-criteria-20261220/comparison.csv) · [计算结果](results/cavalcanti-steering-criteria-20261220/metrics.json) · [运行记录](results/cavalcanti-steering-criteria-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/cavalcanti_steering_criteria.py)及[测试](tests/test_cavalcanti_epr_steering.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/cavalcanti_steering_criteria.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_cavalcanti_epr_steering.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/CAVALCANTI_STEERING_CRITERIA_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/cavalcanti-steering-criteria-20261220/metrics.json)用于追溯，旧结论已由本页更新。
