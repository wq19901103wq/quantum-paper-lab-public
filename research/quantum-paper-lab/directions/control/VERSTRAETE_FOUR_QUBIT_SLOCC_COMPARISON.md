# Verstraete、Dehaene、De Moor 与 Verschelde：四比特纯态的九类 SLOCC 等价类

**部分复现**　补上 CKW 归一化因子 4，GHZ 三缠结从 0.25 变为 1。核对九族特征多项式和局域过滤后的不变量。

仍缺 Jordan 块与代表轨道等价性、混态约化三缠结及完整单调量比较。复谱相位不能直接否定单调性。

## 原文和比较范围

[Four qubits can be entangled in nine different ways](https://arxiv.org/abs/quant-ph/0109033)，Physical Review A 65, 052112 (2002)，arXiv:quant-ph/0109033v2。式 (1)–(12)，定理 1–2，第 4 页代表态并发度与混合 3-tangle。

原文目标包括式 (1)–(12)，定理 1–2，第 4 页代表态并发度与混合 3-tangle。

四比特轨道的谱不变量与约化三缠结。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/verstraete-four-qubit-slocc-20261220/protocol.md)。

[本次图](results/verstraete-four-qubit-slocc-20261220/comparison.png) · [逐项数据](results/verstraete-four-qubit-slocc-20261220/comparison.csv) · [计算结果](results/verstraete-four-qubit-slocc-20261220/metrics.json) · [运行记录](results/verstraete-four-qubit-slocc-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/verstraete_four_qubit_slocc.py)及[测试](tests/test_verstraete_four_qubit_slocc.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/verstraete_four_qubit_slocc.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_verstraete_four_qubit_slocc.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/VERSTRAETE_FOUR_QUBIT_SLOCC_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/verstraete-four-qubit-slocc-20261220/metrics.json)用于追溯，旧结论已由本页更新。
