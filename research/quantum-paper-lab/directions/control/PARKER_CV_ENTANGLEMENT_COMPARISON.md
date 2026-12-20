# Parker、Bose 与 Plenio 连续变量纠缠量化与纯化：高斯核与双模猫态对照

**部分复现**　μ=a=b=0、d=1 时纠缠从 0.837251 降至 0.799569，差 −0.037682。d=1.5 时才在该组样点中看到正增益。

固定分支扫描 d 没有覆盖图 4、5 在 d=1、μ=0 和 0.5 时的 a、b 曲面。

## 原文和比较范围

[Entanglement quantification and purification in continuous variable systems](https://arxiv.org/abs/quant-ph/9906098)，Physical Review A 61, 032305 (2000)，arXiv:quant-ph/9906098。式 (23)–(47)、图 1–5。

原文目标包括式 (40)–(42) 高斯纠缠与式 (30) 迹，图 2 猫态纠缠最大值与大 d 极限，图 4/5 猫态交换纯化。

连续变量积分核与猫态交换分支。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/parker-cv-entanglement-20261220/protocol.md)。

[本次图](results/parker-cv-entanglement-20261220/comparison.png) · [逐项数据](results/parker-cv-entanglement-20261220/comparison.csv) · [计算结果](results/parker-cv-entanglement-20261220/metrics.json) · [运行记录](results/parker-cv-entanglement-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/parker_cv_entanglement.py)及[测试](tests/test_parker_cv_entanglement.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/parker_cv_entanglement.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_parker_cv_entanglement.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/PARKER_CV_ENTANGLEMENT_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/parker-cv-entanglement-20261220/metrics.json)用于追溯，旧结论已由本页更新。
