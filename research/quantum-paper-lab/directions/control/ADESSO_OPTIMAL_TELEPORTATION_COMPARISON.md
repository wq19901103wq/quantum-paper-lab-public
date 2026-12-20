# Adesso 与 Illuminati 连续变量最优传态：纠缠与最优保真度等价对照

**部分复现**　真空极限的熵由 1 改为 0。图 1 六条主线最大差 0.00205，插图最优线最大差 0.000963。

插图两种非最优资源尚未分别重建，不能用同一条等压缩参照代替。

## 原文和比较范围

[Equivalence between Entanglement and the Optimal Fidelity of Continuous Variable Teleportation](https://arxiv.org/abs/quant-ph/0412125)，Physical Review Letters 95, 150503 (2005)，arXiv:quant-ph/0412125v4。式 (eta)–(et)、图 1 及 finopt.eps。

原文目标包括图 1 主图 N=2,3,4,8,20,50 最优保真度曲线，N=3 插图最优实线，以及 E_F、f(eta)、E_T、E_tau 的解析关系。 插图还包括两条非最优参照线。

高斯传态最优增益与熵函数。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/adesso-optimal-teleportation-20261219/protocol.md)。

本地复跑读取[矢量原图坐标](results/adesso-optimal-teleportation-20261219/reference.csv)。

[本次图](results/adesso-optimal-teleportation-20261219/comparison.png) · [逐项数据](results/adesso-optimal-teleportation-20261219/comparison.csv) · [计算结果](results/adesso-optimal-teleportation-20261219/metrics.json) · [运行记录](results/adesso-optimal-teleportation-20261219/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/adesso_optimal_teleportation.py)及[测试](tests/test_adesso_optimal_teleportation.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/adesso_optimal_teleportation.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_adesso_optimal_teleportation.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/ADESSO_OPTIMAL_TELEPORTATION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/adesso-optimal-teleportation-20261219/metrics.json)用于追溯，旧结论已由本页更新。
