# Adesso、Serafini 与 Illuminati 多部位连续变量纠缠：GHZ 态层级与标度对照

**部分复现**　从同一 12 模全态取约化矩阵，两个分区的对数负性为 0.085729、0.601671。解析式和直接计算最大差 1.45×10⁻¹⁵，极限 ln√5=0.804719。

原计算曾改变全态大小。图 1 和图 2 原曲线还未逐点核对。

## 原文和比较范围

[Quantification and scaling of multipartite entanglement in continuous variable systems](https://arxiv.org/abs/quant-ph/0406053)，Physical Review Letters 93, 220504 (2004)，arXiv:quant-ph/0406053v2。式 (1)–(13)、图 1–2。

原文目标包括多体 GHZ 态对数负性层级、1xN 不随 N 变化、无穷压缩上界 ln sqrt(5)。

多模纯高斯态的约化协方差与纠缠层级。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/adesso-multipartite-cv-entanglement-20261220/protocol.md)。

[本次图](results/adesso-multipartite-cv-entanglement-20261220/comparison.png) · [逐项数据](results/adesso-multipartite-cv-entanglement-20261220/comparison.csv) · [计算结果](results/adesso-multipartite-cv-entanglement-20261220/metrics.json) · [运行记录](results/adesso-multipartite-cv-entanglement-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/adesso_multipartite_cv_entanglement.py)及[测试](tests/test_adesso_multipartite_cv_entanglement.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/adesso_multipartite_cv_entanglement.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_adesso_multipartite_cv_entanglement.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/ADESSO_MULTIPARTITE_CV_ENTANGLEMENT_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/adesso-multipartite-cv-entanglement-20261220/metrics.json)用于追溯，旧结论已由本页更新。
