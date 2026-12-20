# Macchiavello：QPA 程序的解析收敛性

**部分复现**　四比特密度矩阵与映射最大差 1.45×10⁻¹⁵，5000 个区域内样本无单调性违背。

三次方程根 0.205122744 对正文 0.205122 差 7.44×10⁻⁷，超过原限 5×10⁻⁷，未按事后截位修正。

## 原文和比较范围

[On the analytical convergence of the QPA procedure](https://arxiv.org/abs/quant-ph/9807074)，arXiv:quant-ph/9807074v1 (1998)。式 (1)–(11)、图 1。

原文目标包括 QPA 映射、式 (6)–(11) 单调性与恒等式、图 1 轨迹、各边界分量 >0.5 与全 <0.5 的收敛行为。

QPA 映射、区域内单调性与边界。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/macchiavello-qpa-convergence-20261220/protocol.md)。

[本次图](results/macchiavello-qpa-convergence-20261220/comparison.png) · [逐项数据](results/macchiavello-qpa-convergence-20261220/comparison.csv) · [计算结果](results/macchiavello-qpa-convergence-20261220/metrics.json) · [运行记录](results/macchiavello-qpa-convergence-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/macchiavello_qpa_convergence.py)及[测试](tests/test_macchiavello_qpa_convergence.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/macchiavello_qpa_convergence.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_macchiavello_qpa_convergence.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/MACCHIAVELLO_QPA_CONVERGENCE_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/macchiavello-qpa-convergence-20261220/metrics.json)用于追溯，旧结论已由本页更新。
