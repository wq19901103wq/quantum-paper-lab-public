# Lewenstein、Kraus、Cirac 与 Horodecki：纠缠见证的优化

**部分复现**　按式 (24) 变换后保留复数相位，W₁ 归一到迹 1。b=0.2、0.5、0.8 时均检出目标态，每档 5000 个随机积态未见负期望，最小 0.010353。

交替最小化只给出乘积态下确界的数值上界。后续见证优化、正映射和图 1、2 的检出与容噪边界未完成。

## 原文和比较范围

[Optimization of entanglement witnesses](https://arxiv.org/abs/quant-ph/0005014)，Physical Review A 62, 052310 (2000)，arXiv:quant-ph/0005014v3。定理 1–2、引理 5–6，式 (10)–(26)。

原文目标包括定理 1–2、引理 5–6，式 (10)–(26)。 图 1 和图 2 的检出范围与容噪边界。

PPT 边沿态与引理 6 的首步见证。按脚本所列种子和样本数计算，未按结果筛选。无模型训练。对照条件和容差沿用[原协议](results/lewenstein-entanglement-witnesses-20261220/protocol.md)。

按式 (15) 构造两核投影，式 (16) 在复积态上交替最小化。因 Wδ 的迹为 1，减去 εI 后要除以 1−8ε。检出负期望与对所有积态非负是两个条件，随机检查只涉及有限样本。

[本次图](results/lewenstein-entanglement-witnesses-20261220/comparison.png) · [逐项数据](results/lewenstein-entanglement-witnesses-20261220/comparison.csv) · [计算结果](results/lewenstein-entanglement-witnesses-20261220/metrics.json) · [运行记录](results/lewenstein-entanglement-witnesses-20261220/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/lewenstein_entanglement_witnesses.py)及[测试](tests/test_lewenstein_entanglement_witnesses.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/lewenstein_entanglement_witnesses.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_lewenstein_entanglement_witnesses.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/LEWENSTEIN_ENTANGLEMENT_WITNESSES_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/lewenstein-entanglement-witnesses-20261220/metrics.json)用于追溯，旧结论已由本页更新。
