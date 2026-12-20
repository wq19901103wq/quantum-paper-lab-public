# Bose 未调制自旋链量子通信：最大保真度与共享纠缠对照

**部分复现**　图 2 的 79 根柱和 79 个纠缠点最大绝对差分别为 0.000457、0.000787。N=80 时保真度 0.687688，高于 2/3。

旧报告将绘图顶点数写成 320 个独立值。图 3 的最优时间尚未逐点对照。

## 原文和比较范围

[Quantum Communication Through an Unmodulated Spin Chain](https://arxiv.org/abs/quant-ph/0212041)，Physical Review Letters 91, 207901 (2003)，arXiv:quant-ph/0212041v2。式 (fid)–(dct)、式 (line) 后渐近式、图 2 及 QTransplot1rfinal.eps。

原文目标包括图 2（N=2..80）最大保真度柱、最大共享纠缠曲线，N=2,4,8,80 的数值结论，四自旋环完美传态与 Airy 渐近式。 图 3 的最优时间。

单激发谱演化和图 2 矢量坐标。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/bose-spin-chain-20261219/protocol.md)。

按 N=2 到 80 各取一个最大值。路径绘制命令中的重复坐标不增加样本数。位点振幅由正交本征基的首末两行相乘再加权求和。

本地复跑读取[矢量原图坐标](results/bose-spin-chain-20261219/reference.csv)。

[本次图](results/bose-spin-chain-20261219/comparison.png) · [逐项数据](results/bose-spin-chain-20261219/comparison.csv) · [计算结果](results/bose-spin-chain-20261219/metrics.json) · [运行记录](results/bose-spin-chain-20261219/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/bose_spin_chain.py)及[测试](tests/test_bose_spin_chain.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/bose_spin_chain.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_bose_spin_chain.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/BOSE_SPIN_CHAIN_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/bose-spin-chain-20261219/metrics.json)用于追溯，旧结论已由本页更新。
