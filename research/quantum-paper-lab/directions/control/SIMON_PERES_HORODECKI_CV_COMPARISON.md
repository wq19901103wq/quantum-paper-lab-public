# Simon 连续变量 Peres–Horodecki 判据：相空间镜像反射与不变量条件对照

**完整复现**　500 个物理样本中 215 个纠缠，式 (34) 与部分转置谱分歧 0。另有 300 个物理可分样本和 100 组标准形检查。可分组方差和最小 5.29819，高于下界 4。

随机测试只覆盖所列样本，真空方差为 1/2。充分性结论限于两模高斯态。

## 原文和比较范围

[Peres-Horodecki separability criterion for continuous variable systems](https://arxiv.org/abs/quant-ph/9909044)，Physical Review Letters 84, 2726 (2000)，arXiv:quant-ph/9909044v1。式 (10)–(19)、(28)、(34)、定理与引理。

原文目标包括 CV Peres-Horodecki 判据的高斯态必要性充分性、标准形与对易算符下界。

双模协方差物理性、标准形与 Simon 判据。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/simon-peres-horodecki-cv-20261220/protocol.md)。

从物理协方差构造样本，再比较原不等式与最小部分转置辛值。可分组另由物理局域态加经典相关构造，避免把不满足不确定关系的矩阵当成反例。

[本次图](results/simon-peres-horodecki-cv-20261220/comparison.png) · [逐项数据](results/simon-peres-horodecki-cv-20261220/comparison.csv) · [计算结果](results/simon-peres-horodecki-cv-20261220/metrics.json) · [运行记录](results/simon-peres-horodecki-cv-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/simon_peres_horodecki_cv.py)及[测试](tests/test_simon_peres_horodecki_cv.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/simon_peres_horodecki_cv.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_simon_peres_horodecki_cv.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/SIMON_PERES_HORODECKI_CV_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/simon-peres-horodecki-cv-20261220/metrics.json)用于追溯，旧结论已由本页更新。
