# Duan、Giedke、Cirac 与 Zoller 高斯纠缠纯化：总激发数投影、损耗修正与 QND 时间窗对照

**完整复现**　m 模投影子空间维数为 C(j+m−1,j)。m=16 时每对 2.03237 ebits，初始 2.33691。式 (9) 给出 2.487 至 28.809 ns，原文 8 ns 在窗内。

固定 j 的条件纠缠保持不变，损耗降低选中概率和总产率。有限 m 不等于渐近极限。

## 原文和比较范围

[Entanglement purification of Gaussian continuous variable quantum states](https://arxiv.org/abs/quant-ph/9912017)，Physical Review Letters 84, 4002 (2000)，arXiv:quant-ph/9912017v2。式 (1)–(9)。

原文目标包括纯态渐近最优效率、损耗下 p'_j 修正与式 (9) QND 测量时间窗。

总光子数投影、损耗下的产率与 QND 时间窗。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/duan-gaussian-purification-20261220/protocol.md)。

用总光子数 j 的全部弱分拆计数，j+1 仅适用 m=2。成功分支的熵由子空间维数的以 2 为底的对数给出。两侧损耗按 j 改变选中权重，平均产率必须重新求和。

按总激发数分组，初始总熵 mE 等于分组熵 H(j) 加各组平均纠缠，五个规模最大残差 3.56×10⁻¹⁵。固定均值时几何分布给出熵上界，因此 H(j) 至多按 log m 增长，每对的损失趋于零。m=2、8 的存活概率 0.899896、0.655796，与逐对几何级数的乘积最大差 5.56×10⁻¹⁶。

[本次图](results/duan-gaussian-purification-20261220/comparison.png) · [逐项数据](results/duan-gaussian-purification-20261220/comparison.csv) · [计算结果](results/duan-gaussian-purification-20261220/metrics.json) · [运行记录](results/duan-gaussian-purification-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/duan_gaussian_purification.py)及[测试](tests/test_duan_gaussian_purification.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/duan_gaussian_purification.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_duan_gaussian_purification.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/DUAN_GAUSSIAN_PURIFICATION_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/duan-gaussian-purification-20261220/metrics.json)用于追溯，旧结论已由本页更新。
