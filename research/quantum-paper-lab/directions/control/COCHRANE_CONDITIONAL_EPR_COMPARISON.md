# Cochrane、Ralph 与 Milburn 条件测量 EPR 传态：相干态保真度、纠缠增强与数差-相位和协议对照

**部分复现**　按原文第 16 页最大化绝对差，λ=0.372026，两保真度为 0.790866、0.686013，差 0.104853，提升 15.28%。另以相对提升为目标，峰值 15.57% 出现在 λ=0.322185。

两种最优点不能互换。图 4、5 的扫描尚未对齐。

## 原文和比较范围

[Teleportation improvement by conditional measurements on the two-mode squeezed vacuum](https://arxiv.org/abs/quant-ph/0108051)，Physical Review A 65, 062306 (2002)，arXiv:quant-ph/0108051v1。式 (1)–(3)、(12)–(13)、(52)–(63)、图 3、6–9。

原文目标包括图 9 相干态平均保真度与 2/3 量子窗口、图 3 冯·诺依曼熵增强、图 6 相位和锐化、图 7-8 数差-相位和协议排序。

条件 EPR 传态的保真度、熵及相位分布。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/cochrane-conditional-epr-20261220/protocol.md)。

[本次图](results/cochrane-conditional-epr-20261220/comparison.png) · [逐项数据](results/cochrane-conditional-epr-20261220/comparison.csv) · [计算结果](results/cochrane-conditional-epr-20261220/metrics.json) · [运行记录](results/cochrane-conditional-epr-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/cochrane_conditional_epr.py)及[测试](tests/test_cochrane_conditional_epr.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/cochrane_conditional_epr.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_cochrane_conditional_epr.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/COCHRANE_CONDITIONAL_EPR_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/cochrane-conditional-epr-20261220/metrics.json)用于追溯，旧结论已由本页更新。
