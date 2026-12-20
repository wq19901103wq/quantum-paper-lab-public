# Gutiérrez 等：非相干与相干噪声的误差和伪阈值

**部分复现**　已修正 Pol π/8 和距离计算。单层数据与辅助比特旋转得到逻辑系数 3.499、10.123，表 VI 为 558、7870，相对差 99.37%、99.87%。

超过 5%。缺逐门噪声纠错电路。表中系数推算的交点单列，独立伪阈值留空。

## 原文和比较范围

[Errors and pseudo-thresholds for incoherent and coherent noise](https://arxiv.org/abs/1605.03604)，arXiv:1605.03604v1 (2016)。式 (1)–(7)、表 I–XIII、图 1–6。

原文目标包括表 II–IX 物理/逻辑 chi 矩阵与误差度量、表 X–XIII 一级伪阈值、图 5–6 标度律。

物理噪声信道与 Steane 码逻辑误差。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/gutierrez-pseudo-thresholds-20261220/protocol.md)。

把物理信道、简化的一层纠错、按发表系数估算的交点分开。最后一项使用论文输入，无法独立检验同一张阈值表。

[本次图](results/gutierrez-pseudo-thresholds-20261220/comparison.png) · [逐项数据](results/gutierrez-pseudo-thresholds-20261220/comparison.csv) · [计算结果](results/gutierrez-pseudo-thresholds-20261220/metrics.json) · [运行记录](results/gutierrez-pseudo-thresholds-20261220/run.json)

## 复跑

在 `directions/qec` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.9.4。运行[脚本](scripts/gutierrez_pseudo_thresholds.py)及[测试](tests/test_gutierrez_pseudo_thresholds.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/gutierrez_pseudo_thresholds.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_gutierrez_pseudo_thresholds.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/GUTIERREZ_PSEUDO_THRESHOLDS_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/qec/results/gutierrez-pseudo-thresholds-20261220/metrics.json)用于追溯，旧结论已由本页更新。
