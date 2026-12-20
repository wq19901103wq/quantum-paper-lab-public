# Browne 等线性光学驱动非高斯态高斯化：迭代成功概率、保真度与收敛性对照

**部分复现**　λ=0.5 时第三轮条件概率累乘为 0.512707，保真度 0.996261。

该例对应 v5 的文字。登记 v1 图 2、3 举 λ=0.2，图 4 的三轮纠缠增益和最优点未完成。v5 图 4 的完整蒸馏流程也未覆盖。

## 原文和比较范围

[Driving non-Gaussian to Gaussian states with linear optics](https://arxiv.org/abs/quant-ph/0211173)，Physical Review A 67, 062320 (2003)，arXiv:quant-ph/0211173v1。式 (5)–(18)、(23)、(40)、图 2–3。

原文目标包括非高斯态经线性光学与真空投影迭代 Gaussification 的成功概率、保真度与收敛性。

真空投影与 Schmidt 系数迭代。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/browne-gaussification-20261220/protocol.md)。

[本次图](results/browne-gaussification-20261220/comparison.png) · [逐项数据](results/browne-gaussification-20261220/comparison.csv) · [计算结果](results/browne-gaussification-20261220/metrics.json) · [运行记录](results/browne-gaussification-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/browne_gaussification.py)及[测试](tests/test_browne_gaussification.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/browne_gaussification.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_browne_gaussification.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/BROWNE_GAUSSIFICATION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/browne-gaussification-20261220/metrics.json)用于追溯，旧结论已由本页更新。
