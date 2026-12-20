# Osborne 与 Nielsen 量子相变中的纠缠：横场 Ising 链临界点与热纠缠对照

**部分复现**　临界点 λ=1 的单点熵 0.683760 与解析值吻合。最近邻峰 0.258191 位于 λ=0.795986，次近邻峰 0.004354 位于 λ=1。

缺完整 XY 参数族和原文有限温度比较。

## 原文和比较范围

[Entanglement in a simple quantum phase transition](https://arxiv.org/abs/quant-ph/0202162)，Physical Review A 66, 032110 (2002)，arXiv:quant-ph/0202162v1。式 (20)–(26)、(33)–(35)、图 1–3。

原文目标包括横场 Ising 链基态单点熵临界峰、NN/NNN 并发度峰位置与热纠缠临界温度。

横场 Ising 基态熵与两点并发度。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/osborne-nielsen-ising-entanglement-20261220/protocol.md)。

[本次图](results/osborne-nielsen-ising-entanglement-20261220/comparison.png) · [逐项数据](results/osborne-nielsen-ising-entanglement-20261220/comparison.csv) · [计算结果](results/osborne-nielsen-ising-entanglement-20261220/metrics.json) · [运行记录](results/osborne-nielsen-ising-entanglement-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/osborne_nielsen_ising_entanglement.py)及[测试](tests/test_osborne_nielsen_ising_entanglement.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/osborne_nielsen_ising_entanglement.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_osborne_nielsen_ising_entanglement.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/OSBORNE_NIELSEN_ISING_ENTANGLEMENT_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/osborne-nielsen-ising-entanglement-20261220/metrics.json)用于追溯，旧结论已由本页更新。
