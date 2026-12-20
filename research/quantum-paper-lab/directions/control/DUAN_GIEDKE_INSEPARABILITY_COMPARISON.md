# Duan、Giedke、Cirac 与 Zoller 不可分判据：EPR 总方差下界、热损耗临界时间与 PPT 等价性对照

**完整复现**　对称热损耗临界时间和部分转置判据一致。另算 123 个非对称损耗点，按两端局域方差选取权重，判定一致。高温近似与精确值之比 0.997845，距 1 为 0.002155。

非对称样例用于检验推广范围，有限采样不能证明一般定理。

## 原文和比较范围

[Inseparability criterion for continuous variable systems](https://arxiv.org/abs/quant-ph/9908056)，Physical Review Letters 84, 2722 (2000)，arXiv:quant-ph/9908056v2。式 (2)–(3)、(8)、(15)–(20)。

原文目标包括式 (3) 可分下界 a^2+a^{-2}、式 (20) 热损耗临界时间与 PPT 判据等价性。

双模可分下界、热损耗与 PPT 判据。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/duan-giedke-inseparability-20261220/protocol.md)。

损耗两端分别传播方差和互相关。对局域方差不等的算例，先确定权重，再将可分下界的符号与部分转置的最小辛值逐点比较。三个热浴占据数下，把式 (20) 的临界时间代入部分转置谱，距 1/2 最大差 8.89×10⁻¹⁶。另以独立压缩热态叠加经典相关位移构造 300 个可分态，全部满足下界。

[本次图](results/duan-giedke-inseparability-20261220/comparison.png) · [逐项数据](results/duan-giedke-inseparability-20261220/comparison.csv) · [计算结果](results/duan-giedke-inseparability-20261220/metrics.json) · [运行记录](results/duan-giedke-inseparability-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/duan_giedke_inseparability.py)及[测试](tests/test_duan_giedke_inseparability.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/duan_giedke_inseparability.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_duan_giedke_inseparability.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/DUAN_GIEDKE_INSEPARABILITY_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/duan-giedke-inseparability-20261220/metrics.json)用于追溯，旧结论已由本页更新。
