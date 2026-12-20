# Dür、Briegel、Cirac 与 Zoller：基于纠缠纯化的量子中继器

**部分复现**　递推和交换的独立计算最大差分别为 2.23×10⁻¹⁶、3.17×10⁻¹⁵。第 12 页 12 个资源及时间项中，只有 C 的两项嵌套信道数 7、10 达标。

A 的 128 段资源 1.692×10⁸ 对 1.58×10⁹。B 的 128、1024 段为 692.49、8357.49，对原文 329、4118 差 +363.49、+4239.49。C 的两项时间未算，图 12、13 未逐点对照。

## 原文和比较范围

[Quantum repeaters based on entanglement purification](https://arxiv.org/abs/quant-ph/9808065)，Physical Review A 59, 169 (1999)，arXiv:quant-ph/9808065v1。式 (5)–(7)、(9)–(26)，图 3–14，第 12 页大陆级/洲际级资源与时间表格。

原文目标包括式 (9) 纯化映射、式 (11)–(12) 不动点与门阈值、式 (19) 交换保真度、式 (20)–(21) 嵌套资源、第 12 页表格与图 13 资源曲线。

密度矩阵纯化、交换与嵌套中继资源。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/dur-quantum-repeaters-20261220/protocol.md)。

时间与资源分列。原文第 12 页的仿真时间与式 (26) 的估算来源不同。C 的式 (21) 若包含初始槽得到 8、11，单列初始槽后嵌套层数为 7、10。缺失时间不参与数值拟合，也不计为通过。

[本次图](results/dur-quantum-repeaters-20261220/comparison.png) · [逐项数据](results/dur-quantum-repeaters-20261220/comparison.csv) · [计算结果](results/dur-quantum-repeaters-20261220/metrics.json) · [运行记录](results/dur-quantum-repeaters-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/dur_quantum_repeaters.py)及[测试](tests/test_dur_quantum_repeaters.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/dur_quantum_repeaters.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_dur_quantum_repeaters.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/DUR_QUANTUM_REPEATERS_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/dur-quantum-repeaters-20261220/metrics.json)用于追溯，旧结论已由本页更新。
