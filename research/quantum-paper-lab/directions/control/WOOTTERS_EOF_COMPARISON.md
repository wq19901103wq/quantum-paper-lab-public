# Wootters 双量子比特形成纠缠：自旋翻转并发度闭式与凸顶最优性对照

**部分复现**　Bell 态和乘积态并发度分别为 1、0。12 组随机混态未见下界违背。

数值最优值与闭式最大差 1.25×10⁻⁸，超过 10⁻⁹。随机分解满足下界不足以确认达到最优值。

## 原文和比较范围

[Entanglement of Formation of an Arbitrary State of Two Qubits](https://arxiv.org/abs/quant-ph/9709029)，Physical Review Letters 80, 2245 (1998)，arXiv:quant-ph/9709029v1。式 (1)–(10)、(21)。

原文目标包括双量子比特形成纠缠闭式 E(rho)=E(C(rho)) 及其凸顶最优性。

两比特形成纠缠闭式与凸顶数值优化。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/wootters-eof-20261220/protocol.md)。

[本次图](results/wootters-eof-20261220/comparison.png) · [逐项数据](results/wootters-eof-20261220/comparison.csv) · [计算结果](results/wootters-eof-20261220/metrics.json) · [运行记录](results/wootters-eof-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/wootters_entanglement_of_formation.py)及[测试](tests/test_wootters_entanglement_of_formation.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/wootters_entanglement_of_formation.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_wootters_entanglement_of_formation.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/WOOTTERS_EOF_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/wootters-eof-20261220/metrics.json)用于追溯，旧结论已由本页更新。
