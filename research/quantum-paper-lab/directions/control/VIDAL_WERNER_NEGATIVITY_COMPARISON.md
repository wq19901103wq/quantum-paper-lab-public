# Vidal 与 Werner 可计算纠缠度量：负性、同向态与传态容量上界对照

**完整复现**　纯态与同向态负性公式最大误差分别为 1.00×10⁻¹⁵、6.67×10⁻¹⁶。传态上界成立。r=0.6、透射率 0.7 时对数负性 0.969068 bit，符合解析值。

高斯算例使用部分转置后的谱。同向态的 PPT 与可分等价不外推至任意混态。

## 原文和比较范围

[A computable measure of entanglement](https://arxiv.org/abs/quant-ph/0102117)，Physical Review A 65, 032314 (2002)，arXiv:quant-ph/0102117v1。式 (1)–(4)、(39)–(40)、(48)、(51)–(53)、(57)。

原文目标包括负性与对数负性定义、纯态与同向态显式公式、传态容量上界。

纯态、同向态和高斯态部分转置谱。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/vidal-werner-negativity-20261220/protocol.md)。

真空方差为 1/2 的损耗高斯例中，最小部分转置辛值为 0.255418，对数负性按 −log₂(2ν) 取非负部分。普通协方差的辛谱不能代替这一计算。

[本次图](results/vidal-werner-negativity-20261220/comparison.png) · [逐项数据](results/vidal-werner-negativity-20261220/comparison.csv) · [计算结果](results/vidal-werner-negativity-20261220/metrics.json) · [运行记录](results/vidal-werner-negativity-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/vidal_werner_negativity.py)及[测试](tests/test_vidal_werner_negativity.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/vidal_werner_negativity.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_vidal_werner_negativity.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/VIDAL_WERNER_NEGATIVITY_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/vidal-werner-negativity-20261220/metrics.json)用于追溯，旧结论已由本页更新。
