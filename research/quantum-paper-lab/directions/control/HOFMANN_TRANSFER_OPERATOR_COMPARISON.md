# Hofmann 等连续变量传态转移算符：相干态表示、八端口零差基与保真度-信息对照

**完整复现**　式 (13) 原计算误差 1.55×10⁻⁵，升至 Fock 数 0–80 和 160 点求积后为 2.49×10⁻¹⁴，低于 10⁻⁹。式 (18) 最大差 1.39×10⁻¹⁶，相位模长距 1 不超过 3.34×10⁻¹⁶。平均保真度符合 (1+q)/2。

保留原精度失败记录。增加截断和求积阶数只改善数值精度，输入、物理模型和容差保持原样。

## 原文和比较范围

[Fidelity and information in the quantum teleportation of continuous variables](https://arxiv.org/abs/quant-ph/0003053)，Physical Review A 62, 062304 (2000)，arXiv:quant-ph/0003053v3。式 (5)–(13)、(18)。

原文目标包括转移算符的相干态表示、八端口零差有效测量基与相干态平均保真度。

Fock 展开、相干态求积和八端口测量。按所列参数和取点计算。无模型训练。对照条件和容差沿用[原协议](results/hofmann-transfer-operator-20261220/protocol.md)。

按式 (7) 先做 Fock 求和，另按式 (13) 做变量缩放后的高斯求积。原 64×64 积分不足。式 (18) 的相位只允许单位模，不能用自由缩放吸收归一化误差。

[本次图](results/hofmann-transfer-operator-20261220/comparison.png) · [逐项数据](results/hofmann-transfer-operator-20261220/comparison.csv) · [计算结果](results/hofmann-transfer-operator-20261220/metrics.json) · [运行记录](results/hofmann-transfer-operator-20261220/run.json)

## 复跑

在 `directions/control` 下使用 Python 3.11.15、NumPy 1.26.4, SciPy 1.12.0, Matplotlib 3.7.2。运行[脚本](scripts/hofmann_transfer_operator.py)及[测试](tests/test_hofmann_transfer_operator.py)。

~~~sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
out=$(mktemp -d)
.venv/bin/python -B scripts/hofmann_transfer_operator.py --output "$out/metrics.json" --plot
.venv/bin/python -B -m unittest discover -s tests -p test_hofmann_transfer_operator.py
~~~

2026-12-20 复核。保留[复核前报告](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/HOFMANN_TRANSFER_OPERATOR_COMPARISON.md)与[原始输出](https://github.com/wq19901103wq/quantum-paper-lab-public/blob/399552cbfe6a79b105366bbad529ff0277e4bfde/research/quantum-paper-lab/directions/control/results/hofmann-transfer-operator-20261220/metrics.json)用于追溯，旧结论已由本页更新。
