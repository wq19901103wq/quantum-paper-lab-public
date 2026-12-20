# Fiurášek 高斯完全正映射与蒸馏：Schur 补变换、条件位移与双拷贝无增益对照

**部分复现**　Schur 补和直接计算最大差 6.67×10⁻¹⁶。独立副本投影前后普通最小辛值均为 0.578894，部分转置后均为 0.255418。

旧报告混用了两种谱并引入副本间相关。该对称算例只验证这一操作，尚未覆盖一般高斯操作的优化。

## 原文和比较范围

[Gaussian transformations and distillation of entangled Gaussian states](https://arxiv.org/abs/quant-ph/0204069)，Physical Review Letters 89, 137904 (2002)，arXiv:quant-ph/0204069v1。式 (3)–(13)、图 1–2。

原文目标包括高斯 CP 映射的协方差 Schur 补公式、条件位移与双拷贝高斯蒸馏不可行性。

高斯映射的 Schur 补与独立双拷贝。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/fiurasek-gaussian-cp-maps-20261220/protocol.md)。

[本次图](results/fiurasek-gaussian-cp-maps-20261220/comparison.png) · [逐项数据](results/fiurasek-gaussian-cp-maps-20261220/comparison.csv) · [计算结果](results/fiurasek-gaussian-cp-maps-20261220/metrics.json) · [运行记录](results/fiurasek-gaussian-cp-maps-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/fiurasek_gaussian_cp_maps.py)及[测试](tests/test_fiurasek_gaussian_cp_maps.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/fiurasek_gaussian_cp_maps.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_fiurasek_gaussian_cp_maps.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/FIURASEK_GAUSSIAN_CP_MAPS_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/fiurasek-gaussian-cp-maps-20261220/metrics.json)用于追溯，旧结论已由本页更新。
