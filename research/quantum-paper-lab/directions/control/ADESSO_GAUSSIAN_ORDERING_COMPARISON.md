# Adesso 与 Illuminati：高斯纠缠度量与负性的排序

**部分复现**　式 (42) 的大于等于对应排序保持。纠正方向后，图 2 本地网格有 90 个反转点。200 个样本未见式 (43) 违背。

式 (39) 低 g 分支未解，图 3、4 未与原曲线完整对照。

## 原文和比较范围

[Gaussian measures of entanglement versus negativities: the ordering of two-mode Gaussian states](https://arxiv.org/abs/quant-ph/0506124)，Physical Review A 72, 032334 (2005)，arXiv:quant-ph/0506124v2。式 (17)–(18)、(30)–(43)，图 1–4。

原文目标包括式 (35)–(43) 分离边界、最优行列式、图 2 排序反转区、式 (43) 不等式与对称态饱和。

高斯态最优行列式与排序反转区域。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/adesso-gaussian-ordering-20261220/protocol.md)。

式 (42) 的方向要与两种排序的定义一起看。只在两族都存在且均纠缠的区域判定反转，等号属于边界。

[本次图](results/adesso-gaussian-ordering-20261220/comparison.png) · [逐项数据](results/adesso-gaussian-ordering-20261220/comparison.csv) · [计算结果](results/adesso-gaussian-ordering-20261220/metrics.json) · [运行记录](results/adesso-gaussian-ordering-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/adesso_gaussian_ordering.py)及[测试](tests/test_adesso_gaussian_ordering.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/adesso_gaussian_ordering.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_adesso_gaussian_ordering.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/ADESSO_GAUSSIAN_ORDERING_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/adesso-gaussian-ordering-20261220/metrics.json)用于追溯，旧结论已由本页更新。
