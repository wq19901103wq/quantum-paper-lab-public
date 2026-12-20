# Ralph 与 Huntington：无条件连续变量密集编码

**部分复现**　三个交点为 0.477967、1、1.883486，符合 0.478、1、1.88。

平均光子数 5 时，两阈值 0.486446、0.335289 对原文约 0.48、0.33 高 0.006446、0.005289，均超原 ±0.005，未找到覆盖全组的统一取点依据。

## 原文和比较范围

[Unconditional Continuous Variable Dense Coding](https://arxiv.org/abs/quant-ph/0208117)，arXiv:quant-ph/0208117v1 (2002)。式 (1)–(8)、脚注 1、图 2–3。

原文目标包括五种信道容量、图 2（n=5）曲线、图 3 阈值曲线、渐近压缩阈值与最小探测效率。

五种容量的交点与压缩阈值。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/ralph-unconditional-dense-coding-20261220/protocol.md)。

[本次图](results/ralph-unconditional-dense-coding-20261220/comparison.png) · [逐项数据](results/ralph-unconditional-dense-coding-20261220/comparison.csv) · [计算结果](results/ralph-unconditional-dense-coding-20261220/metrics.json) · [运行记录](results/ralph-unconditional-dense-coding-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/ralph_unconditional_dense_coding.py)及[测试](tests/test_ralph_unconditional_dense_coding.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/ralph_unconditional_dense_coding.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_ralph_unconditional_dense_coding.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/RALPH_UNCONDITIONAL_DENSE_CODING_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/ralph-unconditional-dense-coding-20261220/metrics.json)用于追溯，旧结论已由本页更新。
