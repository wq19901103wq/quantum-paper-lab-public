# Wolf 等高斯形成纠缠：对称态闭式、rim 全局极小化与损耗光纤传输对照

**部分复现**　修正熵换算后，图 2 原点由 5.2136 改为 2.336909 ebits，与 Fock 概率谱差 4.45×10⁻¹⁶。对称态闭式与优化最大差 6.67×10⁻¹⁵。

可加性只对纯态做了独立检查。图 2–4 尚缺完整的原曲线比较。

## 原文和比较范围

[Gaussian Entanglement of Formation](https://arxiv.org/abs/quant-ph/0306177)，Physical Review A 69, 052320 (2004)，arXiv:quant-ph/0306177v2。式 (8)、(15)、(26)–(35)、图 2–4。

原文目标包括对称态 E_G 闭式与可加性、损耗光纤对称/非对称交叉与压缩饱和。

双模高斯形成纠缠与纯态可加性。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/wolf-gaussian-eof-20261220/protocol.md)。

[本次图](results/wolf-gaussian-eof-20261220/comparison.png) · [逐项数据](results/wolf-gaussian-eof-20261220/comparison.csv) · [计算结果](results/wolf-gaussian-eof-20261220/metrics.json) · [运行记录](results/wolf-gaussian-eof-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/wolf_gaussian_eof.py)及[测试](tests/test_wolf_gaussian_eof.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/wolf_gaussian_eof.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_wolf_gaussian_eof.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/WOLF_GAUSSIAN_EOF_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/wolf-gaussian-eof-20261220/metrics.json)用于追溯，旧结论已由本页更新。
