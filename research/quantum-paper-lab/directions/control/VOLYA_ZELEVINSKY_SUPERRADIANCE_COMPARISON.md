# Volya 与 Zelevinsky 开放多体系统超辐射相变：双自旋 Exceptional Point 与宽度分离对照

**部分复现**　本地四粒子八轨道算例宽度和对 35γ 最大差 2.85×10⁻¹³。双自旋临界点两侧的宽度和实部行为符合预期。

单体项和间距与图 5–7 不同。缺原占据数与式 (24) 的分离比例，不能由迹求和推出过渡区吻合。

## 原文和比较范围

[Exploring quantum dynamics in an open many-body system: Transition to superradiance](https://arxiv.org/abs/quant-ph/0303078)，Journal of Optics B 5, S385 (2003)，arXiv:quant-ph/0303078v1。式 (15)–(24)、图 2、5。

原文目标包括开放双自旋 Exceptional Point、多体宽度求和定则与超辐射快慢态分离。

双自旋宽度分离与多体迹求和。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/volya-zelevinsky-superradiance-20261220/protocol.md)。

[本次图](results/volya-zelevinsky-superradiance-20261220/comparison.png) · [逐项数据](results/volya-zelevinsky-superradiance-20261220/comparison.csv) · [计算结果](results/volya-zelevinsky-superradiance-20261220/metrics.json) · [运行记录](results/volya-zelevinsky-superradiance-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/volya_zelevinsky_superradiance.py)及[测试](tests/test_volya_zelevinsky_superradiance.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/volya_zelevinsky_superradiance.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_volya_zelevinsky_superradiance.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/VOLYA_ZELEVINSKY_SUPERRADIANCE_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/volya-zelevinsky-superradiance-20261220/metrics.json)用于追溯，旧结论已由本页更新。
